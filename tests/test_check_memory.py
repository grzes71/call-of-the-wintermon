"""Tests for scripts/check_memory.py: BSS protection and display list rules."""
from __future__ import annotations

from pathlib import Path

import pytest

from scripts.check_memory import check_memory, parse_xex_segments
from scripts.memory_layout import bss_regions, default_lab_path, load_labels

LAB_HEADER = "mads 2.1.7\nLabel table:\n"
DL_SYMBOLS = ("DLIST_INTRO", "DLIST_GAME", "DLIST_SCENE_TITLE", "DLIST_TITLE", "DLIST_GAMEOVER_FAILURE")


def _segment(start: int, payload: bytes) -> bytes:
    end = start + len(payload) - 1
    return bytes([start & 0xFF, start >> 8, end & 0xFF, end >> 8]) + payload


def _write_fixture(tmp_path: Path, segments: list[tuple[int, bytes]], labels: dict[str, int]) -> Path:
    xex = tmp_path / "game_pl.xex"
    xex.write_bytes(b"\xff\xff" + b"".join(_segment(s, p) for s, p in segments))
    lines = [f"00\t{value:04X}\t{name}" for name, value in labels.items()]
    (tmp_path / "gen").mkdir()
    (tmp_path / "gen" / "main.lab").write_text(LAB_HEADER + "\n".join(lines) + "\n")
    return xex


def _labels(dl_addr: int = 0x2A00) -> dict[str, int]:
    labels = {
        "GAME_VRAM": 0x3000,
        "GAME_VRAM_SIZE": 0x0F60,
        "PMG_MISSILES": 0x6B00,
        "PMG_ACTIVE_SIZE": 0x0500,
    }
    labels.update({sym: dl_addr for sym in DL_SYMBOLS})
    return labels


# JVB-terminated display list: 1 line of mode 2 at $2800
SIMPLE_DL = bytes([0x70, 0x42, 0x00, 0x28, 0x41, 0x00, 0x2A])


def test_clean_layout_passes(tmp_path: Path) -> None:
    xex = _write_fixture(tmp_path, [(0x2000, b"\xea" * 16), (0x2A00, SIMPLE_DL)], _labels())
    assert check_memory(xex) == 0


def test_segment_inside_bss_buffer_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    xex = _write_fixture(
        tmp_path, [(0x2A00, SIMPLE_DL), (0x6C00, b"\x00" * 8)], _labels()
    )
    assert check_memory(xex) == 1
    assert "overlaps runtime buffer $6B00-$6FFF" in capsys.readouterr().err


def test_segment_inside_vram_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    xex = _write_fixture(tmp_path, [(0x2A00, SIMPLE_DL), (0x3F00, b"\x00" * 0x80)], _labels())
    assert check_memory(xex) == 1
    assert "overlaps runtime buffer $3000-$3F5F" in capsys.readouterr().err


def test_display_list_crossing_1k_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    dl_addr = 0x2BFD
    dl = bytes([0x70, 0x42, 0x00, 0x28, 0x41, dl_addr & 0xFF, dl_addr >> 8])
    xex = _write_fixture(tmp_path, [(dl_addr, dl)], _labels(dl_addr))
    assert check_memory(xex) == 1
    assert "crosses a 1 KB boundary" in capsys.readouterr().err


def test_lms_run_crossing_4k_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # LMS at $2FF0 followed by one more mode 2 line: fetches $2FF0-$303F
    dl = bytes([0x42, 0xF0, 0x2F, 0x02, 0x41, 0x00, 0x2A])
    xex = _write_fixture(tmp_path, [(0x2A00, dl)], _labels())
    assert check_memory(xex) == 1
    assert "crosses a 4 KB boundary" in capsys.readouterr().err


def test_overlapping_segments_fail(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    xex = _write_fixture(
        tmp_path, [(0x2A00, SIMPLE_DL), (0x2000, b"\x00" * 16), (0x2008, b"\x00" * 4)], _labels()
    )
    assert check_memory(xex) == 1
    assert "overlaps the previous segment" in capsys.readouterr().err


def test_parse_xex_segments_keeps_file_layout(tmp_path: Path) -> None:
    xex = _write_fixture(tmp_path, [(0x3F60, b"\x00" * 4), (0x7000, b"\x00" * 2)], _labels())
    assert parse_xex_segments(xex.read_bytes()) == [(0x3F60, 0x3F63, 4), (0x7000, 0x7001, 2)]


def test_default_lab_path_per_language() -> None:
    assert default_lab_path(Path("call_of_the_wintermon_pl.xex")) == Path("gen/main.lab")
    assert default_lab_path(Path("call_of_the_wintermon_en.xex")) == Path("gen/main_en.lab")


@pytest.mark.parametrize("xex_name", ["call_of_the_wintermon_pl.xex", "call_of_the_wintermon_en.xex"])
def test_built_binaries_pass(xex_name: str) -> None:
    xex = Path(xex_name)
    if not xex.is_file() or not default_lab_path(xex).is_file():
        pytest.skip(f"{xex_name} not built")
    assert check_memory(xex) == 0
    regions = bss_regions(load_labels(default_lab_path(xex)))
    assert {r.name.split(" ")[0] for r in regions} == {"Gameplay", "Active"}
