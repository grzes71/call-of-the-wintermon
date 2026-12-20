"""Validate memory map and bounds for Atari 8-bit executable (.xex).

Enforces project rules:
1. All user segments must end at or below $BFFF (OS ROM $C000-$CFFF / $E000-$FFFF
   and hardware registers $D000-$DFFF must never be overwritten).
2. No two loaded segments may overlap.
3. No loaded segment may overlap a runtime-only (BSS) buffer such as the gameplay
   VRAM or the active PMG area. Those buffers come from the MADS label table, so the
   check follows `main.asm` when a buffer moves.
4. Every display list must stay inside one 1 KB page, and the screen memory each
   LMS run fetches must stay inside one 4 KB block (ANTIC counter wrap rules).
5. The sprite/render segment keeps room for at least one typical sprite.
6. Reports segment allocations, free blocks and remaining headroom.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:  # executed as `python scripts/check_memory.py`
    from memory_layout import (
        DLIST_SYMBOLS,
        USER_RAM_END,
        USER_RAM_START,
        Region,
        bss_regions,
        default_lab_path,
        load_labels,
        memory_image,
        parse_raw_segments,
        walk_display_list,
    )
except ImportError:  # imported as `scripts.check_memory` (pytest)
    from scripts.memory_layout import (
        DLIST_SYMBOLS,
        USER_RAM_END,
        USER_RAM_START,
        Region,
        bss_regions,
        default_lab_path,
        load_labels,
        memory_image,
        parse_raw_segments,
        walk_display_list,
    )

VECTOR_ADDRS = (0x02E0, 0x02E2)
TYPICAL_SPRITE_COST = 44  # 20 rows x 2 frames + 2 frame pointers x 2 bytes


def parse_xex_segments(data: bytes) -> list[tuple[int, int, int]]:
    """Parse segments from an Atari DOS XEX binary file.

    Returns list of (start_addr, end_addr, size) exactly as stored in the file.
    """
    return [(start, end, end - start + 1) for start, end, _ in parse_raw_segments(data)]


def _segment_name(start: int, labels: dict[str, int]) -> str:
    """First label sitting exactly at the segment start (if any)."""
    names = sorted(n for n, v in labels.items() if v == start and "." not in n and not n.startswith("@"))
    # Prefer the code/data label over an equate with the same value.
    preferred = [n for n in names if not n.endswith(("_ADDR", "_SIZE"))]
    return (preferred or names or ["?"])[0].lower()


def _free_blocks(used: bytearray) -> list[Region]:
    blocks: list[Region] = []
    addr = USER_RAM_START
    while addr <= USER_RAM_END:
        if used[addr]:
            addr += 1
            continue
        start = addr
        while addr <= USER_RAM_END and not used[addr]:
            addr += 1
        blocks.append(Region(start, addr - 1, "free"))
    return blocks


def check_memory(xex_path: Path, lab_path: Path | None = None) -> int:
    """Validate memory segments against Atari hardware and engine architecture rules."""
    if not xex_path.exists():
        print(f"Error: XEX file '{xex_path}' not found.", file=sys.stderr)
        return 1
    lab_path = lab_path or default_lab_path(xex_path)
    if not lab_path.exists():
        print(f"Error: label table '{lab_path}' not found (build with MADS -t).", file=sys.stderr)
        return 1

    data = xex_path.read_bytes()
    raw = parse_raw_segments(data)
    labels = load_labels(lab_path)
    image, loaded = memory_image(raw)
    errors: list[str] = []

    print("=" * 72)
    print(f"ATARI MEMORY VALIDATION: {xex_path.name}  (symbols: {lab_path.name})")
    print("=" * 72)

    payload = [(s, e) for s, e, _ in raw if s not in VECTOR_ADDRS]
    for start, end, _ in raw:
        kind = "VECTOR (RUNAD/INITAD)" if start in VECTOR_ADDRS else _segment_name(start, labels)
        print(f"Segment: ${start:04X} - ${end:04X}  ({end - start + 1:5d} bytes)  [{kind}]")

    # Rule 1: user RAM window
    for start, end in payload:
        if end > USER_RAM_END or start < 0x0200:
            errors.append(f"Segment ${start:04X}-${end:04X} leaves the user RAM window ($0200-$BFFF)!")

    # Rule 2: loaded segments must not overlap (checked in address order, the XEX may be out of order)
    prev: tuple[int, int] | None = None
    for start, end in sorted(payload):
        if prev is not None and start <= prev[1]:
            errors.append(
                f"Segment ${start:04X}-${end:04X} overlaps the previous segment ${prev[0]:04X}-${prev[1]:04X}!"
            )
        prev = (start, end)

    # Rule 3: loaded segments must not overlap runtime-only buffers
    try:
        bss = bss_regions(labels)
    except KeyError as exc:
        errors.append(str(exc))
        bss = []
    print("-" * 72)
    for region in bss:
        print(f"BSS:     ${region.start:04X} - ${region.end:04X}  ({region.size:5d} bytes)  [{region.name}]")
        for start, end in payload:
            if start <= region.end and end >= region.start:
                errors.append(
                    f"Segment ${start:04X}-${end:04X} overlaps runtime buffer "
                    f"${region.start:04X}-${region.end:04X} ({region.name})!"
                )
        if region.end > USER_RAM_END:
            errors.append(f"BSS buffer ${region.start:04X}-${region.end:04X} runs past $BFFF!")

    # Rule 4: display lists inside one 1 KB page, LMS runs inside one 4 KB block
    for sym in DLIST_SYMBOLS:
        if sym not in labels:
            errors.append(f"Display list symbol {sym} missing from the label table")
            continue
        start = labels[sym]
        try:
            end, lms_runs = walk_display_list(image, loaded, start)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if start >> 10 != end >> 10:
            errors.append(f"Display list {sym.lower()} ${start:04X}-${end:04X} crosses a 1 KB boundary!")
        for addr, nbytes in lms_runs:
            if addr == 0:  # patched at runtime (e.g. the scene title card)
                continue
            last = addr + nbytes - 1
            if addr >> 12 != last >> 12:
                errors.append(
                    f"Display list {sym.lower()}: LMS ${addr:04X} fetches up to ${last:04X} "
                    "and crosses a 4 KB boundary!"
                )

    # Rule 5 / reports: headroom of the growing segments
    print("-" * 72)
    seg_end = {s: e for s, e in payload}
    scene_tables = labels.get("SCENE_TABLES")
    if scene_tables in seg_end:
        st_end = seg_end[scene_tables]
        print(
            f"Scene Data Tables (${scene_tables:04X}-$BFFF) used {st_end - scene_tables + 1} bytes, "
            f"{USER_RAM_END - st_end} bytes left for additional scenes"
        )
    render_code = labels.get("RENDER_CODE")
    if render_code in seg_end:
        r_headroom = 0x8000 - (seg_end[render_code] + 1)
        print(
            f"Sprite/Render Engine Segment (${render_code:04X}-$7FFF) Headroom before $8000: "
            f"{r_headroom} bytes (Typical sprite cost: {TYPICAL_SPRITE_COST} B)"
        )
        if r_headroom < TYPICAL_SPRITE_COST:
            errors.append(
                f"Krytyczny brak pamięci: rezerwa segmentu danych sprite'ów (${render_code:04X}) wynosi tylko "
                f"{r_headroom} B (wymagane minimum {TYPICAL_SPRITE_COST} B na 1 typowy sprite)!"
            )

    # Accounting over $2000-$BFFF: loaded bytes + BSS buffers
    used = bytearray(0x10000)
    for start, end in payload:
        used[start : end + 1] = b"\x01" * (end - start + 1)
    for region in bss:
        used[region.start : region.end + 1] = b"\x01" * region.size
    window = USER_RAM_END - USER_RAM_START + 1
    total_used = sum(used[USER_RAM_START : USER_RAM_END + 1])
    low_bss = sum(r.size for r in bss if r.end < USER_RAM_START)
    free = _free_blocks(used)
    largest = max(free, key=lambda r: r.size, default=None)

    print("-" * 72)
    print(f"XEX Binary File Size:     {len(data):,} bytes")
    print(f"Total User RAM Allocated: {total_used:,} bytes in $2000-$BFFF (loaded + BSS)")
    if low_bss:
        print(f"BSS below $2000:          {low_bss:,} bytes (runtime only, DOS area reused after load)")
    print(f"Estimated Available Headroom below $C000: {window - total_used:,} bytes in {len(free)} blocks")
    if largest:
        print(f"Largest free block:       ${largest.start:04X}-${largest.end:04X} ({largest.size:,} bytes)")
    print("=" * 72)

    if errors:
        for err in errors:
            print(f"FAILED: {err}", file=sys.stderr)
        return 1

    print("SUCCESS: All segments pass memory architecture validation.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Atari 8-bit XEX memory boundaries.")
    parser.add_argument("xex", type=Path, help="Path to .xex file to validate")
    parser.add_argument("--lab", type=Path, default=None,
                        help="MADS label table (default: gen/main.lab, or gen/main_en.lab for *_en.xex)")
    args = parser.parse_args()
    return check_memory(args.xex, args.lab)


if __name__ == "__main__":
    sys.exit(main())
