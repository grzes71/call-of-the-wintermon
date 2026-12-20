"""Release XEX asset names: versioned files must still map to the PL / EN / default builds."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "portal"))

from export_releases import classify_xex_asset  # noqa: E402


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("call_of_the_wintermon_pl-0.5.3.xex", "pl"),
        ("call_of_the_wintermon_en-0.5.3.xex", "en"),
        ("call_of_the_wintermon-0.5.3.xex", "default"),
        # releases up to v0.5.x
        ("call_of_the_wintermon_pl.xex", "pl"),
        ("call_of_the_wintermon_en.xex", "en"),
        ("call_of_the_wintermon.xex", "default"),
        ("memory_map.pdf", None),
    ],
)
def test_classify_xex_asset(name: str, kind: str | None) -> None:
    assert classify_xex_asset(name) == kind


def test_release_workflow_uploads_versioned_files() -> None:
    workflow = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "release.yml").read_text(
        encoding="utf-8"
    )
    for lang in ("_pl", "_en", ""):
        assert f"call_of_the_wintermon{lang}-${{{{ steps.semver.outputs.version }}}}.xex" in workflow
