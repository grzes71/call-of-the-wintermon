"""Automated py65 integration test suite for Atari 8-bit Unified DLI & Double Buffer Engine.

Validates:
1. Shared Display List (dlist_game) structure, line count (96), and DLI flags on lines 7, 23, 39, 55, 71, 87.
2. Memory bounds, Zero Page allocations ($B8-$BE), and ascending segment placement ($6100-$676E < $6800).
3. dli_init: PMG initialization (solid platform pas scanlines), VDSLST hook, NMIEN ($C0).
4. dli_stage_scene: Double-buffered scene staging into inactive buffer without affecting active buffer.
5. dli_vblank_update: Atomic buffer swap, Zone 0 initialization, upper background palette in hardware & shadows.
6. dli_handler: 3-phase execution across all 6 pas:
   - Faza A (pre-pas scanline, ~57 cycle Mode D DMA budget): PMG platform sizes (x4),
     missile widths and player positions (HPOSP1..3).
   - Faza B: 8 scanlines platform color profiles committed to BOTH COLPM1..3 (player
     platforms) and COLPF3 (5th player / missile platforms); iteration 0 also commits
     the platform missile positions HPOSM0..3.
   - Faza C: Background palette (COLPF0..2), lower palette switch at Pas 40, upper palette restore at Pas 88;
     enemy/secret PMG setup in guard line (x1 sizes, HPOSP1..3, COLPM1..3, HPOSM0..3, COLPF3, PRIOR bit 4).
7. Strict hardware invariants: Hero P0 (HPOSP0, SIZEP0, COLPM0) never touched; COLBK strictly black ($00).
8. Zero stack usage during DLI, registers preserved in Zero Page ($B8-$BA).
9. Row colour profile completeness: scanline 0 of every pas reaches every colour channel
   (COLPM1..3 + COLPF3), so missile platforms honour the same row profile as players.
"""

from __future__ import annotations

from pathlib import Path
import pytest
from py65.devices.mpu6502 import MPU
from py65.memory import ObservableMemory

from scripts.check_memory import parse_xex_segments
from scripts.compile_scenes import load_catalogues, parse_scene_json
from tests.scene_expectations import (
    scene_background_palette,
    scene_files,
    scene_index_with_missile_platform,
    scene_index_with_platforms,
)

# The DLI tests stage a scene that carries platforms (the expected background colours are read
# from that scene's JSON, never hardcoded). The scene is picked by content, so reordering scenes
# in scenes/scenes.json cannot break these tests.
DLI_TEST_SCENE_INDEX = scene_index_with_platforms()


def scene_with_sprite_platform_on_pas1_row() -> int:
    """First scene with a sprite platform on the row DLI pas 1 sets up (y = 24).

    The double-buffer isolation test checks that staging a scene fills the inactive buffer
    with that scene's player data, so the fixture must actually define a player platform
    there (a scene whose row y=24 only carries missiles would stage zeros).
    """
    from tests.scene_expectations import scene_platforms

    for index in range(len(scene_files())):
        if any(p["y"] == 24 and p["type_code"] == 0 for p in scene_platforms(index)):
            return index
    raise AssertionError(
        "no scene in scenes/scenes.json defines a sprite platform on the first platform row "
        "(y = 24) that DLI pas 1 sets up"
    )

# Per-scanline CPU budget on a Mode D line with SDMCTL = $3E (full playfield +
# single-line PMG DMA): ANTIC steals 3 (DL fetch) + 40 (playfield) + 5 (PMG) +
# 9 (refresh) = 57 of the 114 CPU slots, leaving ~57 cycles for the CPU.
# Exceeding this inside Faza A (or Faza B iteration 0) pushes the next STA WSYNC
# past the end of the scanline and slips the whole kernel by one scanline, which
# makes platform colours appear one scanline late.
# NOTE: the "~85 cycles remain after the trigger" figure in
# .agents/skills/atari8bit/hardware/antic/dli-wsync.md §3.9 counts CPU *slots*,
# not usable cycles. On a Mode D line with SDMCTL = $3E ANTIC steals most of them;
# see the "Per-scanline CPU budget" table in that section and in dma-timing.md.
MODE_D_DMA_CYCLE_BUDGET = 57
MODE_D_REPEAT_SCANLINE_BUDGET = 100

# Design contract of Faza B iteration 0: the four colour commits (COLPF3 for the
# 5th player / missile platforms and COLPM1..3 for player platforms) come first
# and complete within 20 CPU cycles of scanline 2L, before any missile position.
COLOR_COMMIT_CYCLES = 20


def load_xex_and_symbols() -> tuple[bytearray, dict[str, int]]:
    """Load call_of_the_wintermon.xex into a 64 KB memory array and parse symbols from main.lab."""
    xex_path = Path("call_of_the_wintermon.xex")
    lab_path = Path("gen/main.lab")
    assert xex_path.is_file(), "Executable call_of_the_wintermon.xex must be built before testing"
    assert lab_path.is_file(), "Symbol file gen/main.lab must exist"

    mem = bytearray(65536)
    data = xex_path.read_bytes()
    pos = 2 if len(data) >= 2 and data[:2] == b"\xff\xff" else 0
    while pos + 4 <= len(data):
        start = data[pos] | (data[pos + 1] << 8)
        end = data[pos + 2] | (data[pos + 3] << 8)
        pos += 4
        if start == 0xFFFF:
            if pos + 4 > len(data):
                break
            start = data[pos] | (data[pos + 1] << 8)
            end = data[pos + 2] | (data[pos + 3] << 8)
            pos += 4
        size = end - start + 1
        if size <= 0 or pos + size > len(data):
            break
        mem[start : start + size] = data[pos : pos + size]
        pos += size

    import re
    labels: dict[str, int] = {}
    pattern = re.compile(r"^[0-9a-fA-F]{2}\t([0-9a-fA-F]{4})\t([^\s]+)")
    for line in lab_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = pattern.match(line)
        if m:
            labels[m.group(2).upper()] = int(m.group(1), 16)

    return mem, labels


def step_until_rts_or_rti(mpu: MPU, max_cycles: int = 50000, target_sp: int | None = None) -> int:
    """Step 6502 MPU until RTS ($60) or RTI ($40) instruction executes at the target stack depth."""
    cycles = 0
    while cycles < max_cycles:
        opcode = mpu.memory[mpu.pc]
        mpu.step()
        cycles += 1
        if opcode in (0x60, 0x40):  # RTS or RTI
            if target_sp is None or mpu.sp == target_sp:
                return cycles
    raise TimeoutError(f"Subroutine at PC=${mpu.pc:04X} did not return within {max_cycles} cycles (SP=${mpu.sp:02X}, target_sp={target_sp})")


def run_subroutine(mpu: MPU, addr: int, max_cycles: int = 50000) -> int:
    """Execute a subroutine ending with RTS, preserving stack pointer."""
    sp = mpu.sp
    mpu.memory[0x0100 + sp] = 0x00
    mpu.memory[0x0100 + sp - 1] = 0x00
    mpu.sp = sp - 2
    mpu.pc = addr
    return step_until_rts_or_rti(mpu, max_cycles, target_sp=sp)


# ==============================================================================
# TEST 1: Display List (dlist_game) Structure and DLI Triggers
# ==============================================================================
def test_dlist_game_structure_and_dli_flags():
    mem, labels = load_xex_and_symbols()
    dl_addr = labels["DLIST_GAME"]
    assert dl_addr == 0x3F60, f"DLIST_GAME must be at $3F60, got ${dl_addr:04X}"

    # Top blank margin: 3x DL_BLANK8 ($70)
    assert list(mem[dl_addr : dl_addr + 3]) == [0x70, 0x70, 0x70]

    # Line 0: DL_MODE_D | DL_LMS ($4D) pointing to GAME_VRAM
    assert mem[dl_addr + 3] == 0x4D
    lms_target = mem[dl_addr + 4] | (mem[dl_addr + 5] << 8)
    assert lms_target == labels["GAME_VRAM"]

    # Remaining 91 scene lines of Mode D (lines 1..91):
    # DL_DLI ($80) MUST be set on lines 6, 22, 38, 54, 70, 86 (1 line before each platform pas)
    expected_dli_lines = {6, 22, 38, 54, 70, 86}
    dli_found = set()

    for line_idx in range(1, 92):
        byte_val = mem[dl_addr + 6 + (line_idx - 1)]
        is_dli = bool(byte_val & 0x80)
        mode = byte_val & 0x0F
        assert mode == 0x0D, f"Line {line_idx} must be ANTIC Mode D ($0D), got ${byte_val:02X}"
        if is_dli:
            dli_found.add(line_idx)

    assert dli_found == expected_dli_lines, f"DLI flags must be exactly on lines {expected_dli_lines}, found {dli_found}"

    # Margin before HUD (8 blank scanlines + DLI):
    assert mem[dl_addr + 97] == 0xF0  # DL_BLANK8 | DL_DLI
    # HUD Line 0: Mode D with LMS to HUD_VRAM
    assert mem[dl_addr + 98] == 0x4D  # DL_MODE_D | DL_LMS
    hud_target = mem[dl_addr + 99] | (mem[dl_addr + 100] << 8)
    assert hud_target == labels["HUD_VRAM"]
    # Remaining 7 lines of HUD Mode D
    for i in range(7):
        assert mem[dl_addr + 101 + i] == 0x0D
    # Margin after HUD (8 blank scanlines + DLI):
    assert mem[dl_addr + 108] == 0xF0  # DL_BLANK8 | DL_DLI

    # JVB ($41) jump back to dlist_game
    assert mem[dl_addr + 109] == 0x41
    jvb_target = mem[dl_addr + 110] | (mem[dl_addr + 111] << 8)
    assert jvb_target == dl_addr


# ==============================================================================
# TEST 2: Memory Segment Bounds and Zero Page Allocations
# ==============================================================================
def test_dli_memory_bounds_and_zeropage_allocations():
    xex_path = Path("call_of_the_wintermon.xex")
    segments = parse_xex_segments(xex_path.read_bytes())

    # Locate DLI segment at $6100
    dli_seg = next((s for s in segments if s[0] == 0x6100), None)
    assert dli_seg is not None, "DLI segment starting at $6100 not found"
    start, end, size = dli_seg
    assert start == 0x6100
    assert end < 0x6800, f"DLI segment ($6100-${end:04X}) must end strictly below PMG at $6800"

    # Verify segment at $6800 exists and starts strictly after DLI segment
    seg_6800 = next((s for s in segments if s[0] == 0x6800), None)
    assert seg_6800 is not None, "Segment starting at $6800 not found"
    assert seg_6800[0] > end, "Segment at $6800 must not overlap DLI segment"

    # Verify the active PMG area (runtime BSS, not stored in the XEX) is not overlapped by any segment
    mem, labels = load_xex_and_symbols()
    pmg_start = labels["PMG_MISSILES"]
    pmg_end = pmg_start + labels["PMG_ACTIVE_SIZE"] - 1
    for seg_start, seg_end, _ in segments:
        assert seg_end < pmg_start or seg_start > pmg_end, (
            f"Segment ${seg_start:04X}-${seg_end:04X} overlaps active PMG ${pmg_start:04X}-${pmg_end:04X}"
        )

    # Verify Zero Page variables
    for var in ["DLI_SAVE_A", "DLI_SAVE_X", "DLI_SAVE_Y", "DLI_PAS_IDX", "DLI_ACTIVE_OFFSET", "DLI_PENDING_OFFSET", "DLI_SWAP_REQUESTED"]:
        addr = labels[var]
        assert 0x80 <= addr <= 0xFF, f"Zero page variable {var} (${addr:02X}) must be in $80-$FF"


# ==============================================================================
# TEST 3: dli_init Hardware Setup and PMG Pre-fill
# ==============================================================================
# Platform pas scanlines in PMG memory: 6 blocks of 8 rows (32 scanlines apart).
PAS_SCANLINE_STARTS = [48, 80, 112, 144, 176, 208]


def expected_scene_patterns(scene_index: int) -> list[int]:
    """Compiled PMG platform patterns (P1,P2,P3 per pas) of the scene at that index.

    Taken from the compiler (Rule 05): the engine must load exactly what the compiler
    produced, so the expectation follows scenes/*.json instead of hardcoded bytes.
    """
    enemies, secrets = load_catalogues(Path("scenes/definitions.json"), Path("scenes/definitions.json"))
    scene_data = parse_scene_json(Path("scenes") / scene_files()[scene_index], enemies, secrets)
    dli = scene_data.dli_data
    assert dli is not None and dli.pmg_patterns is not None, (
        f"{scene_files()[scene_index]} must compile DLI PMG patterns"
    )
    return list(dli.pmg_patterns.patterns)


def guard_scanlines() -> list[int]:
    """Scanlines between the platform pas blocks - they must stay blank."""
    lines: list[int] = []
    for start in PAS_SCANLINE_STARTS:
        lines.extend([start - 1, start + 8])
    return lines


def assert_pmg_patterns(mem, labels, patterns: list[int], scene_index: int) -> None:
    """PMG players must hold the scene's compiled platform patterns for all 6 pas."""
    pmg_players = [labels["PMG_PLAYER1"], labels["PMG_PLAYER2"], labels["PMG_PLAYER3"]]
    pmg_m = labels["PMG_MISSILES"]
    for pas_idx, start in enumerate(PAS_SCANLINE_STARTS):
        expected = patterns[pas_idx * 3: pas_idx * 3 + 3]
        for sl in range(8):
            row = start + sl
            for ch, base in enumerate(pmg_players):
                assert mem[base + row] == expected[ch], (
                    f"Scene {scene_index} Player {ch + 1} pas {pas_idx} row {row} must be "
                    f"${expected[ch]:02X}, got ${mem[base + row]:02X}"
                )
            assert mem[pmg_m + row] == 0xFF, f"Missiles pas {pas_idx} row {row} must be $FF"


def assert_pmg_guard_lines(mem, labels) -> None:
    """The scanlines between the pas blocks must remain $00."""
    for guard in guard_scanlines():
        assert mem[labels["PMG_PLAYER1"] + guard] == 0x00, f"Guard line {guard} in Player 1 must be $00"
        assert mem[labels["PMG_MISSILES"] + guard] == 0x00, f"Guard line {guard} in Missiles must be $00"


def scene_pair_with_different_patterns() -> tuple[int, int]:
    """Two scenes whose compiled PMG platform patterns differ.

    Picked by content (Rule 05): the first scene that compiles any pattern and the first other
    scene whose pattern set differs, so adding or reordering scenes in scenes/scenes.json cannot
    break the pattern tests (a manifest where several scenes share a layout still works).
    """
    indices = list(range(len(scene_files())))
    first = next((i for i in indices if any(expected_scene_patterns(i))), indices[0])
    first_patterns = expected_scene_patterns(first)
    other = next(
        (i for i in indices if i != first and expected_scene_patterns(i) != first_patterns),
        None,
    )
    if other is None:
        raise AssertionError(
            "no two scenes in scenes/scenes.json compile different PMG platform pattern sets"
        )
    return first, other


def test_dli_init_execution():
    mem, labels = load_xex_and_symbols()
    mpu = MPU(memory=mem)
    mpu.sp = 0xFD
    mem[0x01FE] = 0x1F
    mem[0x01FF] = 0x00

    run_subroutine(mpu, labels["DLI_INIT"])

    # 1. Vector VDSLST ($0200) points to dli_handler
    vdslst = mem[labels["VDSLST"]] | (mem[labels["VDSLST"] + 1] << 8)
    assert vdslst == labels["DLI_HANDLER"], f"VDSLST (${vdslst:04X}) must point to DLI_HANDLER (${labels['DLI_HANDLER']:04X})"

    # 2. NMIEN ($D40E) has DLI ($80) and VBI ($40) enabled = $C0
    assert mem[labels["NMIEN"]] == 0xC0

    # 3. State variables reset to 0
    assert mem[labels["DLI_ACTIVE_OFFSET"]] == 0
    assert mem[labels["DLI_PENDING_OFFSET"]] == 0
    assert mem[labels["DLI_SWAP_REQUESTED"]] == 0
    assert mem[labels["DLI_PAS_IDX"]] == 0

    # 4. PMG platform rows pre-filled from Scene 0's compiled patterns (Rule 05: the
    #    expectation follows scenes/*.json through the compiler, not hardcoded bytes).
    # 6 pas at scanlines: 48..55, 80..87, 112..119, 144..151, 176..183, 208..215
    assert_pmg_patterns(mem, labels, expected_scene_patterns(0), scene_index=0)

    # Guard lines (e.g. scanline 47, 56, 79, 88, etc.) must remain 0
    assert_pmg_guard_lines(mem, labels)


def test_dli_init_scene1_patterns():
    """Verify that dli_init dynamically loads the active scene's patterns."""
    scene_a, scene_b = scene_pair_with_different_patterns()

    mem, labels = load_xex_and_symbols()
    mpu = MPU(memory=mem)
    mpu.sp = 0xFD
    mem[0x01FE] = 0x1F
    mem[0x01FF] = 0x00

    mem[labels["ACTIVE_SCENE_ID"]] = scene_b
    run_subroutine(mpu, labels["DLI_INIT"])

    # The patterns come from that scene's JSON through the compiler (Rule 05).
    patterns = expected_scene_patterns(scene_b)
    assert patterns != expected_scene_patterns(scene_a), (
        f"scene {scene_b} ({scene_files()[scene_b]}) must load its own pattern set"
    )
    assert_pmg_patterns(mem, labels, patterns, scene_index=scene_b)
    assert_pmg_guard_lines(mem, labels)


# ==============================================================================
# TEST 4: dli_stage_scene and Double Buffer Isolation
# ==============================================================================
def test_dli_stage_scene_double_buffer_isolation():
    mem, labels = load_xex_and_symbols()
    mpu = MPU(memory=mem)
    mpu.sp = 0xFD
    mem[0x01FE] = 0x1F
    mem[0x01FF] = 0x00

    # Initialize DLI
    run_subroutine(mpu, labels["DLI_INIT"])
    assert mem[labels["DLI_ACTIVE_OFFSET"]] == 0

    # Stage the fixture scene into the inactive buffer (offset 8)
    mpu.a = scene_with_sprite_platform_on_pas1_row()
    run_subroutine(mpu, labels["DLI_STAGE_SCENE"])

    # Active buffer remains 0
    assert mem[labels["DLI_ACTIVE_OFFSET"]] == 0
    # Pending buffer is 8
    assert mem[labels["DLI_PENDING_OFFSET"]] == 8
    # Swap requested mailbox flag is set to 1
    assert mem[labels["DLI_SWAP_REQUESTED"]] == 1

    # Active buffer (offset 0) is still 0
    assert mem[labels["DLI_HPOS_P1"] + 0] == 0

    # Inactive buffer (offset 8) has received staged scene 0 data
    # (Scene 0 pas 1 carries whatever platform row y=24 defines in the scene JSON, so the
    # expected HPOS is data-driven - see test_scene_dli_data_matches_json.)
    staged_hpos_p1 = mem[labels["DLI_HPOS_P1"] + 8 + 1]  # pas index 1 in buffer 1
    assert staged_hpos_p1 > 0, "Staged buffer at offset 8 must contain platform data"


# ==============================================================================
# TEST 5: dli_vblank_update Atomic Commit and Zone 0 Setup
# ==============================================================================
def test_dli_vblank_update_and_zone0():
    mem, labels = load_xex_and_symbols()
    mpu = MPU(memory=mem)
    mpu.sp = 0xFD
    mem[0x01FE] = 0x1F
    mem[0x01FF] = 0x00

    # Stage the second game scene (its background colours come from the scene JSON)
    run_subroutine(mpu, labels["DLI_INIT"])

    mpu.a = DLI_TEST_SCENE_INDEX
    run_subroutine(mpu, labels["DLI_STAGE_SCENE"])
    assert mem[labels["DLI_SWAP_REQUESTED"]] == 1

    # Execute VBLANK update
    run_subroutine(mpu, labels["DLI_VBLANK_UPDATE"])

    # 1. Swap committed: active buffer is now 8, swap requested cleared
    assert mem[labels["DLI_ACTIVE_OFFSET"]] == 8
    assert mem[labels["DLI_SWAP_REQUESTED"]] == 0
    assert mem[labels["DLI_PAS_IDX"]] == 8

    # 2. Upper palette applied to hardware and shadows
    upper = scene_background_palette(DLI_TEST_SCENE_INDEX)["upper"]
    assert mem[labels["COLPF0"]] == upper[0]
    assert mem[labels["COLOR0"]] == upper[0]
    assert mem[labels["COLPF1"]] == upper[1]
    assert mem[labels["COLOR1"]] == upper[1]
    assert mem[labels["COLPF2"]] == upper[2]
    assert mem[labels["COLOR2"]] == upper[2]

    # 3. COLBK and COLOR4 are strictly black ($00)
    assert mem[labels["COLBK"]] == 0x00
    assert mem[labels["COLOR4"]] == 0x00

    # 4. Sizes: players x1 for Zone 0, missiles x1 ($00) for zone secret
    assert mem[labels["SIZEP1"]] == 0
    assert mem[labels["SIZEP2"]] == 0
    assert mem[labels["SIZEP3"]] == 0
    assert mem[labels["SIZEM"]]  == 0


def invoke_dli(mpu: MPU, dli_addr: int) -> int:
    """Simulate hardware NMI pushing PC and P to stack before jumping to DLI handler."""
    sp = mpu.sp
    mpu.memory[0x0100 + sp] = 0x00      # PC high
    mpu.memory[0x0100 + sp - 1] = 0x00  # PC low
    mpu.memory[0x0100 + sp - 2] = 0x30  # P status
    mpu.sp = sp - 3
    mpu.pc = dli_addr
    return step_until_rts_or_rti(mpu, target_sp=sp)


# ==============================================================================
# TEST 6: dli_handler Full 6-Pas Cycle Execution and Palette Swapping
# ==============================================================================
def test_dli_handler_full_execution_and_palette_transition():
    mem, labels = load_xex_and_symbols()
    mpu = MPU(memory=mem)
    mpu.sp = 0xFD
    mem[0x01FE] = 0x1F
    mem[0x01FF] = 0x00

    # Setup the second game scene (its background colours come from the scene JSON)
    run_subroutine(mpu, labels["DLI_INIT"])

    mpu.a = DLI_TEST_SCENE_INDEX
    run_subroutine(mpu, labels["DLI_STAGE_SCENE"])

    run_subroutine(mpu, labels["DLI_VBLANK_UPDATE"])
    assert mem[labels["DLI_PAS_IDX"]] == 8

    upper = scene_background_palette(DLI_TEST_SCENE_INDEX)["upper"]
    lower = scene_background_palette(DLI_TEST_SCENE_INDEX)["lower"]

    # Set Hero P0 registers to distinct values to ensure DLI never touches them
    HERO_HPOS = 0x77
    HERO_SIZE = 0x01
    HERO_COL  = 0x48
    mem[labels["HPOSP0"]] = HERO_HPOS
    mem[labels["SIZEP0"]] = HERO_SIZE
    mem[labels["COLPM0"]] = HERO_COL

    initial_sp = mpu.sp
    expected_x = 0x5A
    mpu.x = expected_x

    # --- DLI 1 (Pas 0, line 8) ---
    invoke_dli(mpu, labels["DLI_HANDLER"])
    assert mem[labels["DLI_PAS_IDX"]] == 9
    assert mem[labels["COLPF0"]] == upper[0], f"Pas 0 must keep upper palette (${upper[0]:02X})"
    assert mem[labels["COLBK"]] == 0x00
    assert mem[labels["HPOSP0"]] == HERO_HPOS
    assert mem[labels["SIZEP0"]] == HERO_SIZE
    assert mem[labels["COLPM0"]] == HERO_COL

    # --- DLI 2 (Pas 1, line 24) ---
    invoke_dli(mpu, labels["DLI_HANDLER"])
    assert mem[labels["DLI_PAS_IDX"]] == 10
    assert mem[labels["COLPF0"]] == upper[0], f"Pas 1 must keep upper palette (${upper[0]:02X})"

    # --- DLI 3 (Pas 2, line 40) -> SWAPS TO LOWER PALETTE AT LINE 44 ---
    invoke_dli(mpu, labels["DLI_HANDLER"])
    assert mem[labels["DLI_PAS_IDX"]] == 11
    # Lower zone palette is swapped in here
    assert mem[labels["COLPF0"]] == lower[0], f"Pas 2 must swap background palette to lower (${lower[0]:02X}) at line 44"
    assert mem[labels["COLPF1"]] == lower[1]
    assert mem[labels["COLPF2"]] == lower[2]

    # --- DLI 4 (Pas 3, line 56) ---
    invoke_dli(mpu, labels["DLI_HANDLER"])
    assert mem[labels["DLI_PAS_IDX"]] == 12
    assert mem[labels["COLPF0"]] == lower[0], f"Pas 3 must keep lower palette (${lower[0]:02X})"

    # --- DLI 5 (Pas 4, line 72) ---
    invoke_dli(mpu, labels["DLI_HANDLER"])
    assert mem[labels["DLI_PAS_IDX"]] == 13
    assert mem[labels["COLPF0"]] == lower[0], f"Pas 4 must keep lower palette (${lower[0]:02X})"

    # --- DLI 6 (Pas 5, line 88) -> the lower palette owns the whole bottom of the screen ---
    invoke_dli(mpu, labels["DLI_HANDLER"])
    assert mem[labels["DLI_PAS_IDX"]] == 14
    assert mem[labels["COLPF0"]] == lower[0], f"Pas 5 must keep the lower palette (${lower[0]:02X})"
    assert mem[labels["COLPF1"]] == lower[1]
    assert mem[labels["COLPF2"]] == lower[2]

    # Verify VDSLST was hooked to DLI_STATUS_LINE on DLI 6
    vdslst_dli7 = mem[labels["VDSLST"]] | (mem[labels["VDSLST"] + 1] << 8)
    assert vdslst_dli7 == labels["DLI_STATUS_LINE"], "DLI 6 must hook VDSLST to DLI_STATUS_LINE"

    # --- DLI 7 (HUD separator: narrow playfield, HUD palette, clear PMG, chain to DLI 8) ---
    invoke_dli(mpu, vdslst_dli7)
    assert mem[labels["DMACTL"]] == 0x21, "DLI 7 must switch DMACTL to narrow playfield ($21)"
    assert mem[labels["COLBK"]] == labels.get("HUD_COLOR_BK", 0x00), "HUD background must match HUD_COLOR_BK"
    assert mem[labels["COLPF0"]] == labels.get("HUD_COLOR_HEART", 0x28), "HUD COLPF0 must match HUD_COLOR_HEART"
    assert mem[labels["COLPF1"]] == labels.get("HUD_COLOR_TEXT", 0x0E), "HUD COLPF1 must match HUD_COLOR_TEXT"
    assert mem[labels["COLPF2"]] == labels.get("HUD_COLOR_DISC", 0x18), "HUD COLPF2 must match HUD_COLOR_DISC"
    assert mem[labels["HPOSP0"]] == 0, "HPOSP0 must be 0 on HUD to hide Hero"
    assert mem[labels["HPOSP1"]] == 0
    assert mem[labels["HPOSP2"]] == 0
    assert mem[labels["HPOSP3"]] == 0
    assert mem[labels["HPOSM0"]] == 0
    assert mem[labels["HPOSM1"]] == 0
    assert mem[labels["HPOSM2"]] == 0
    assert mem[labels["HPOSM3"]] == 0

    # Verify VDSLST was chained to DLI_HUD_RESTORE
    vdslst_dli8 = mem[labels["VDSLST"]] | (mem[labels["VDSLST"] + 1] << 8)
    assert vdslst_dli8 == labels["DLI_HUD_RESTORE"], "DLI 7 must hook VDSLST to DLI_HUD_RESTORE"

    # --- DLI 8 (Bottom margin: restore normal playfield width & point VDSLST to DLI_HANDLER) ---
    invoke_dli(mpu, vdslst_dli8)
    assert mem[labels["DMACTL"]] == 0x3E, "DLI 8 must restore DMACTL to normal playfield ($3E)"
    vdslst_next = mem[labels["VDSLST"]] | (mem[labels["VDSLST"] + 1] << 8)
    assert vdslst_next == labels["DLI_HANDLER"], "DLI_HUD_RESTORE must restore VDSLST to DLI_HANDLER"

    # Invariants verification:
    # 1. Hero P0 color was NEVER touched by any DLI
    assert mem[labels["COLPM0"]] == HERO_COL
    # 2. COLBK is strictly black
    assert mem[labels["COLBK"]] == 0x00
    # 3. Stack was not touched during DLI (SP remained intact)
    assert mpu.sp == 0xFD
    # 4. X register is preserved across all DLI handlers
    assert mpu.x == expected_x, "X register must remain intact across DLI invocations"

    # 5. On next frame VBLANK update, HPOSP0 is restored for the active playfield
    mem[labels["PLAYER_X"]] = 50
    run_subroutine(mpu, labels["DLI_VBLANK_UPDATE"])
    assert mem[labels["HPOSP0"]] == 48 + 50


# ==============================================================================
# TEST 7: PMG Patterns Are Applied On Scene Change
# ==============================================================================
def test_pmg_patterns_are_applied_on_scene_change():
    """Staging a scene must swap the PMG platform rows to that scene's patterns.

    Which scanline/player carries which pattern comes from the scene JSON through the
    compiler (Rule 05); this test only checks that the engine applies the right set.
    """
    mem, labels = load_xex_and_symbols()
    mpu = MPU(memory=mem)
    mpu.sp = 0xFD
    mem[0x01FE] = 0x1F
    mem[0x01FF] = 0x00

    scene_a, scene_b = scene_pair_with_different_patterns()
    scene0_patterns = expected_scene_patterns(scene_a)
    scene1_patterns = expected_scene_patterns(scene_b)
    assert scene0_patterns != scene1_patterns, (
        f"scenes {scene_a} and {scene_b} must use different pattern sets"
    )

    # 1. Initialize with the first scene
    mem[labels["ACTIVE_SCENE_ID"]] = scene_a
    run_subroutine(mpu, labels["DLI_INIT"])
    assert_pmg_patterns(mem, labels, scene0_patterns, scene_index=scene_a)

    # 2. Stage the second scene; the buffer swap is committed in VBLANK
    mpu.a = scene_b
    run_subroutine(mpu, labels["DLI_STAGE_SCENE"])
    run_subroutine(mpu, labels["DLI_VBLANK_UPDATE"])
    assert_pmg_patterns(mem, labels, scene1_patterns, scene_index=scene_b)

    # 3. Stage the first scene back: the original patterns must return
    mpu.a = scene_a
    run_subroutine(mpu, labels["DLI_STAGE_SCENE"])
    run_subroutine(mpu, labels["DLI_VBLANK_UPDATE"])
    assert_pmg_patterns(mem, labels, scene0_patterns, scene_index=scene_a)


# ==============================================================================
# TEST 8: Faza A Cycle Budget (<= 60 cycles) and 2x WSYNC Pre-Pas Synchronization
# ==============================================================================
def test_dli_faza_a_cycle_budget_and_faza_b_iter0():
    mem, labels = load_xex_and_symbols()
    mpu = MPU(memory=mem)
    mpu.sp = 0xFD
    mem[0x01FE] = 0x1F
    mem[0x01FF] = 0x00

    # Initialize Scene 0
    run_subroutine(mpu, labels["DLI_INIT"])
    run_subroutine(mpu, labels["DLI_VBLANK_UPDATE"])

    # Simulate interrupt trigger to DLI_HANDLER
    dli_addr = labels["DLI_HANDLER"]
    wsync_addr = labels["WSYNC"]

    sp = mpu.sp
    mpu.memory[0x0100 + sp] = 0x00
    mpu.memory[0x0100 + sp - 1] = 0x00
    mpu.memory[0x0100 + sp - 2] = 0x30
    mpu.sp = sp - 3
    mpu.pc = dli_addr
    mpu.x = 0x42  # Distinct value to ensure X preservation

    # --- Faza A (entry only) ---------------------------------------------------
    faza_a_start = mpu.processorCycles
    while not (mem[mpu.pc] == 0x8D and (mem[mpu.pc + 1] | (mem[mpu.pc + 2] << 8)) == wsync_addr):
        mpu.step()
    faza_a_cycles = mpu.processorCycles - faza_a_start

    assert faza_a_cycles <= MODE_D_DMA_CYCLE_BUDGET, (
        f"Faza A took {faza_a_cycles} cycles; it must fit the ~{MODE_D_DMA_CYCLE_BUDGET} cycle "
        f"Mode D DMA budget to prevent a one-scanline kernel slip"
    )

    # Step over 1st STA WSYNC (end of line 2L-2 scanline 1)
    mpu.step()

    # 2nd STA WSYNC must follow immediately (end of line 2L-1 scanline 0)
    pc_before = mpu.pc
    opcode = mem[pc_before]
    assert opcode == 0x8D and (mem[pc_before + 1] | (mem[pc_before + 2] << 8)) == wsync_addr, "2nd WSYNC required"
    mpu.step()

    # --- Faza A2: platform PMG state, last scanline of the pre-pas line --------------
    # Committed here (not on the trigger line) so it becomes active exactly on scanline 2L:
    # a sprite standing on the platform keeps its own HPOSP/SIZEP on the rows above it.
    a2_start = mpu.processorCycles
    while not (mem[mpu.pc] == 0x8D and (mem[mpu.pc + 1] | (mem[mpu.pc + 2] << 8)) == wsync_addr):
        mpu.step()
    a2_cycles = mpu.processorCycles - a2_start
    assert a2_cycles <= MODE_D_REPEAT_SCANLINE_BUDGET, (
        f"Faza A2 took {a2_cycles} cycles; it must fit the ~{MODE_D_REPEAT_SCANLINE_BUDGET} cycle repeat-scanline budget"
    )

    # Step over 3rd STA WSYNC (end of line 2L-1 scanline 1 -> enters scanline 2L)
    mpu.step()

    # We are now in Faza B Iteration 0 (scanline 2L)
    # Step through until the next STA WSYNC (end of scanline 0 of the pas)
    iter0_start = mpu.processorCycles
    while not (mem[mpu.pc] == 0x8D and (mem[mpu.pc + 1] | (mem[mpu.pc + 2] << 8)) == wsync_addr):
        mpu.step()
    iter0_cycles = mpu.processorCycles - iter0_start

    # Step over STA WSYNC of scanline 0
    mpu.step()

    # Iteration 0 must commit every register inside the single scanline it owns
    assert iter0_cycles <= MODE_D_DMA_CYCLE_BUDGET, (
        f"Iteration 0 took {iter0_cycles} cycles; it must fit the "
        f"~{MODE_D_DMA_CYCLE_BUDGET} cycle Mode D DMA budget of one scanline"
    )

    # SIZEM matches Scene 0 Pas 0 compiled dli_sizem entry
    assert mem[labels["SIZEM"]] == mem[labels["DLI_SIZEM"]]

    # Step through the rest of DLI 1 to RTI
    step_until_rts_or_rti(mpu, target_sp=sp)
    assert mem[labels["DLI_PAS_IDX"]] == 1

    # Execute remaining 5 DLIs (Pas 1..5)
    for _ in range(5):
        invoke_dli(mpu, labels["DLI_HANDLER"])

    # All 6 DLIs completed (Pas 0..5), DLI_PAS_IDX is now 6
    assert mem[labels["DLI_PAS_IDX"]] == 6

    # Verify X register was never modified
    assert mpu.x == 0x42, f"X register must be preserved across Faza A and B, got ${mpu.x:02X}"


# ==============================================================================
# TEST 10: Row Colour Profile Reaches Both Colour Channels (Player & Missile)
# ==============================================================================
def test_dli_missile_platform_first_scanline_color():
    """Scanline 0 of every pas must commit the row colour to COLPM1..3 AND COLPF3.

    Player platforms are coloured by COLPM1..3, while missile platforms are the GTIA
    5th player coloured by COLPF3. Faza C of the previous pas leaves COLPF3 holding
    the *zone secret* colour, so without an explicit commit on scanline 2L the first
    scanline of a missile platform renders that foreign colour - and it pulses
    whenever that secret carries the blink flag (row colour profiles were only
    honoured from scanline 1 onwards).
    """
    missile_rows: set[tuple[int, int]] = set()

    # Two different scenes that both realise a platform as missiles (5th player)
    first_missile_scene = scene_index_with_missile_platform()
    second_missile_scene = scene_index_with_missile_platform(exclude=(first_missile_scene,))
    missile_scene_ids = (first_missile_scene, second_missile_scene)

    for scene_id in missile_scene_ids:
        mem, labels = load_xex_and_symbols()
        events: list[tuple[str, int, int]] = []

        observed = ObservableMemory(subject=mem)
        mpu = MPU(memory=observed)
        mpu.sp = 0xFD
        mem[0x01FE] = 0x1F
        mem[0x01FF] = 0x00

        def recorder(name: str):
            def callback(address: int, value: int) -> None:
                events.append((name, value, mpu.processorCycles))

            return callback

        watched = [
            "COLPF3", "COLPM1", "COLPM2", "COLPM3",
            "HPOSM0", "HPOSM1", "HPOSM2", "HPOSM3", "WSYNC",
        ]
        for name in watched:
            observed.subscribe_to_write([labels[name]], recorder(name))

        run_subroutine(mpu, labels["DLI_INIT"])
        mem[labels["ACTIVE_SCENE_ID"]] = scene_id
        mpu.a = scene_id
        run_subroutine(mpu, labels["DLI_STAGE_SCENE"])
        run_subroutine(mpu, labels["DLI_VBLANK_UPDATE"])

        offset = mem[labels["DLI_ACTIVE_OFFSET"]]
        assert mem[labels["DLI_PAS_IDX"]] == offset

        for pas in range(6):
            idx = offset + pas
            row_colors = [mem[labels[f"DLI_PAS_COLOR_SL{sl}"] + idx] for sl in range(8)]
            zone_secret_col = mem[labels["DLI_ZONE_SECRET_COL"] + idx]

            events.clear()
            invoke_dli(mpu, labels["DLI_HANDLER"])

            # 1. COLPF3 (5th player / missile platform) must receive the complete row
            #    profile starting at scanline 0, followed by the zone-secret colour in
            #    Faza C. Previously the sequence started at scanline 1 (sl1), leaving
            #    scanline 0 with the stale blinking zone-secret colour.
            colpf3_commits = [value for name, value, _ in events if name == "COLPF3"]
            assert colpf3_commits == row_colors + [zone_secret_col], (
                f"Scene {scene_id} pas {pas}: COLPF3 commits "
                f"{[f'${v:02X}' for v in colpf3_commits]} must equal the full row profile "
                f"{[f'${v:02X}' for v in row_colors]} + zone secret ${zone_secret_col:02X}"
            )

            wsync_cycles = [cycle for name, _, cycle in events if name == "WSYNC"]
            assert len(wsync_cycles) == 11, "Faza A must perform 3 WSYNCs and Faza B 8 (11 total)"

            # 2. The four colour channels must be committed FIRST and complete within
            #    COLOR_COMMIT_CYCLES of scanline 2L (which starts right after the 3rd
            #    WSYNC), i.e. before any missile position write.
            scanline2L = wsync_cycles[2]
            colour_names = ("COLPF3", "COLPM1", "COLPM2", "COLPM3")
            first_commits: dict[str, tuple[int, int]] = {}
            for name, value, cycle in events:
                if name in colour_names and name not in first_commits:
                    first_commits[name] = (value, cycle - scanline2L)

            assert list(first_commits) == list(colour_names), (
                f"Scene {scene_id} pas {pas}: scanline 2L colour commit order "
                f"{list(first_commits)} must be {list(colour_names)}"
            )
            for name, (value, completion) in first_commits.items():
                assert value == row_colors[0], (
                    f"Scene {scene_id} pas {pas}: {name} scanline 0 colour "
                    f"${value:02X} must equal the row profile entry ${row_colors[0]:02X}"
                )
                assert completion <= COLOR_COMMIT_CYCLES, (
                    f"Scene {scene_id} pas {pas}: {name} committed at cycle {completion} of "
                    f"scanline 2L; must be <= {COLOR_COMMIT_CYCLES}"
                )

            # 3. Missile platform positions M0..M3 must be committed in Faza A2 (on the blank
            #    pre-pas scanline 2L-1 scanline 1, between the 2nd and 3rd WSYNC), BEFORE
            #    scanline 2L starts. Committing them inside scanline 2L (after COLPF3/COLPM1..3)
            #    was too late for the left/middle of the screen: on scanline 2L, GRAFM=$FF and
            #    SIZEM (quad width) were already active while HPOSM0..3 still held the secret's
            #    positions, drawing a wide platform-coloured streak under secrets and dropping
            #    scanline 0 of missile platforms.
            for channel in range(4):
                name = f"HPOSM{channel}"
                commits = [(value, cycle) for ev_name, value, cycle in events if ev_name == name]
                assert len(commits) == 2, (
                    f"{name} must be committed for the platform and for the zone secret"
                )
                platform_value, platform_cycle = commits[0]
                assert platform_value == mem[labels[f"DLI_HPOS_M{channel}"] + idx]
                assert wsync_cycles[1] < platform_cycle < wsync_cycles[2], (
                    f"Scene {scene_id} pas {pas}: {name} platform position must be committed "
                    f"in Faza A2 (before scanline 2L starts)"
                )
                assert commits[1][1] > wsync_cycles[10], (
                    f"{name} zone-secret position belongs to Faza C"
                )

            if mem[labels["DLI_SIZEM"] + idx] != 0:
                missile_rows.add((scene_id, pas))

    # The test must not be vacuous: every tested scene must realise at least one
    # platform as missiles (5th player), which is exactly the reported case.
    assert {scene for scene, _ in missile_rows} == set(missile_scene_ids), (
        f"Expected missile platforms in both scenes, found {sorted(missile_rows)}"
    )
