"""Unit tests for asset loading, validation, and ANSI parsing."""

from __future__ import annotations

import json
from pathlib import Path
import zlib

import pytest

from player.loader import AssetLoadError, load_asset, parse_ansi_frames, resolve_asset_path
from tests.conftest import pack_asset_bytes


def test_load_valid_asset(sample_asset_file: Path) -> None:
    """Verify that a valid compressed asset is loaded and parsed accurately."""
    asset = load_asset(sample_asset_file)
    assert asset.fps == 12
    assert asset.cols == 4
    assert asset.rows == 2
    assert asset.frame_count == 2
    assert asset.chars.shape == (2, 2, 4)
    assert asset.colors.shape == (2, 2, 4, 3)
    assert tuple(asset.colors[0, 0, 0]) == (255, 0, 0)
    assert tuple(asset.colors[0, 0, 2]) == (0, 255, 0)


def test_parse_ansi_resets_color_and_clamps_rgb() -> None:
    """Verify ANSI reset codes and out-of-range RGB value clamping."""
    frame = "\x1b[38;2;300;-10;128mX\x1b[0mY\nZ"
    chars, colors = parse_ansi_frames([frame], rows=2, cols=3)
    assert chars[0, 0, 0] == ord("X")
    assert tuple(colors[0, 0, 0]) == (255, 0, 128)
    assert chars[0, 0, 1] == ord("Y")
    assert tuple(colors[0, 0, 1]) == (255, 255, 255)
    assert chars[0, 1, 0] == ord("Z")


def test_load_corrupt_zlib_raises(tmp_path: Path) -> None:
    """Verify that invalid zlib data raises AssetLoadError."""
    bad_file = tmp_path / "corrupt.ascii"
    bad_file.write_bytes(b"not-valid-zlib-data")
    with pytest.raises(AssetLoadError, match="Corrupted zlib"):
        load_asset(bad_file)


@pytest.mark.parametrize(
    "bad_payload",
    [
        [],
        {"fps": 10, "cols": 4, "rows": 2},
        {"fps": 0, "cols": 4, "rows": 2, "frames": ["a"]},
        {"fps": 10, "cols": 0, "rows": 2, "frames": ["a"]},
        {"fps": 10, "cols": 4, "rows": 2, "frames": []},
        {"fps": 10, "cols": 4, "rows": 2, "frames": [123]},
    ],
)
def test_load_invalid_schema_raises(tmp_path: Path, bad_payload: object) -> None:
    """Verify that malformed JSON payloads fail schema validation."""
    path = tmp_path / "invalid.ascii"
    compressed = zlib.compress(json.dumps(bad_payload).encode("utf-8"))
    path.write_bytes(compressed)
    with pytest.raises(AssetLoadError):
        load_asset(path)


def test_resolve_asset_path_fallback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify fallback asset lookup in base_dir when absent from CWD."""
    asset = tmp_path / "clip.ascii"
    asset.write_bytes(pack_asset_bytes())
    other_cwd = tmp_path / "empty_cwd"
    other_cwd.mkdir()
    monkeypatch.chdir(other_cwd)

    resolved = resolve_asset_path("clip.ascii", base_dir=tmp_path)
    assert resolved == asset


def test_missing_file_raises(tmp_path: Path) -> None:
    """Verify that reading a non-existent asset file raises AssetLoadError."""
    with pytest.raises(AssetLoadError, match="Unable to read asset"):
        load_asset(tmp_path / "does_not_exist.ascii")
