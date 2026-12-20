"""Shared helpers describing the game's memory layout.

The single source of truth for addresses is the MADS symbol table (``gen/main.lab``
for the PL build, ``gen/main_en.lab`` for the EN build). These helpers read it so
the memory tools never hard-code addresses that change when ``main.asm`` moves a
block around.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

USER_RAM_START = 0x2000
USER_RAM_END = 0xBFFF  # inclusive

# Uninitialized runtime buffers: they are never part of the XEX file, but the
# hardware (ANTIC/GTIA DMA) or the engine owns them while the game runs, so no
# loaded segment may ever overlap them. (label of start, label of size, name)
BSS_SYMBOLS: tuple[tuple[str, str, str], ...] = (
    ("GAME_VRAM", "GAME_VRAM_SIZE", "Gameplay VRAM + HUD (BSS; title bitmaps / Game Over overlay)"),
    ("PMG_MISSILES", "PMG_ACTIVE_SIZE", "Active PMG, single-line DMA (BSS)"),
)

# Display lists the engine points ANTIC at. Each one must stay inside a single
# 1 KB page (ANTIC's DL counter only carries across the low 10 bits).
DLIST_SYMBOLS: tuple[str, ...] = (
    "DLIST_INTRO",
    "DLIST_GAME",
    "DLIST_SCENE_TITLE",
    "DLIST_TITLE",
    "DLIST_GAMEOVER_FAILURE",
)

# Bytes fetched per mode line at normal playfield width (narrow fetches less,
# so this is the safe upper bound for the 4 KB screen-memory rule).
MODE_LINE_BYTES = {0x2: 40, 0x3: 40, 0x4: 40, 0x5: 40, 0x6: 20, 0x7: 20, 0x8: 10, 0x9: 10,
                   0xA: 20, 0xB: 20, 0xC: 20, 0xD: 40, 0xE: 40, 0xF: 40}

_LAB_LINE = re.compile(r"^[0-9A-Fa-f]{2}\t([0-9A-Fa-f]{4})\t(\S+)\s*$")


@dataclass(frozen=True)
class Region:
    start: int
    end: int  # inclusive
    name: str

    @property
    def size(self) -> int:
        return self.end - self.start + 1


def parse_raw_segments(data: bytes) -> list[tuple[int, int, bytes]]:
    """Return every XEX segment as (start, end, payload), in file order."""
    segments: list[tuple[int, int, bytes]] = []
    pos = 0
    while pos + 4 <= len(data):
        start = data[pos] | (data[pos + 1] << 8)
        if start == 0xFFFF:
            pos += 2
            continue
        end = data[pos + 2] | (data[pos + 3] << 8)
        pos += 4
        size = end - start + 1
        if size <= 0 or pos + size > len(data):
            break
        segments.append((start, end, data[pos : pos + size]))
        pos += size
    return segments


def memory_image(segments: list[tuple[int, int, bytes]]) -> tuple[bytearray, bytearray]:
    """Build a 64 KB image of the loaded data plus a mask of loaded bytes."""
    image = bytearray(0x10000)
    loaded = bytearray(0x10000)
    for start, end, payload in segments:
        image[start : end + 1] = payload
        loaded[start : end + 1] = b"\x01" * len(payload)
    return image, loaded


def default_lab_path(xex_path: Path) -> Path:
    """gen/main.lab for the PL build, gen/main_en.lab for the EN build."""
    gen_dir = xex_path.parent / "gen"
    if xex_path.stem.endswith("_en"):
        return gen_dir / "main_en.lab"
    return gen_dir / "main.lab"


def load_labels(lab_path: Path) -> dict[str, int]:
    """Parse a MADS ``-t`` label table into {UPPERCASE_NAME: value}."""
    labels: dict[str, int] = {}
    for line in lab_path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = _LAB_LINE.match(line)
        if match:
            labels.setdefault(match.group(2).upper(), int(match.group(1), 16))
    return labels


def bss_regions(labels: dict[str, int]) -> list[Region]:
    """Runtime-only buffers, resolved from the symbol table."""
    regions: list[Region] = []
    for start_sym, size_sym, name in BSS_SYMBOLS:
        if start_sym not in labels or size_sym not in labels:
            raise KeyError(f"symbol {start_sym} or {size_sym} missing from the label table")
        start = labels[start_sym]
        regions.append(Region(start, start + labels[size_sym] - 1, name))
    return regions


def walk_display_list(image: bytearray, loaded: bytearray, start: int) -> tuple[int, list[tuple[int, int]]]:
    """Follow a display list until its JVB/JMP.

    Returns (address of its last byte, [(lms_address, screen_bytes_fetched_until_next_lms)]).
    Raises ValueError if the walk leaves the loaded image or never terminates.
    """
    pc = start
    lms_runs: list[tuple[int, int]] = []
    for _ in range(512):
        if not loaded[pc]:
            raise ValueError(f"display list at ${start:04X} runs into unloaded memory at ${pc:04X}")
        op = image[pc]
        mode = op & 0x0F
        if mode == 0x01:  # JMP / JVB: 3 bytes, ends the list
            return pc + 2, lms_runs
        if mode == 0x00:  # blank lines
            pc += 1
            continue
        if op & 0x40:  # LMS
            lms_runs.append((image[pc + 1] | (image[pc + 2] << 8), MODE_LINE_BYTES[mode]))
            pc += 3
        else:
            if lms_runs:
                addr, nbytes = lms_runs[-1]
                lms_runs[-1] = (addr, nbytes + MODE_LINE_BYTES[mode])
            pc += 1
    raise ValueError(f"display list at ${start:04X} has no JVB/JMP within 512 bytes")
