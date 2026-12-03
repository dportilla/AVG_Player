"""Shared pytest fixtures for ASCII animation player tests."""

from __future__ import annotations

import json
from pathlib import Path
import zlib

import numpy as np
import pytest


def pack_asset_bytes(
    fps: int = 12,
    cols: int = 4,
    rows: int = 2,
    frames: list[str] | None = None,
) -> bytes:
    """Serialize and zlib-compress a sample ``.ascii`` payload."""
    if frames is None:
        frames = [
            "\x1b[38;2;255;0;0mAB\x1b[38;2;0;255;0mCD\x1b[0m\n\x1b[38;2;0;0;255mEFGH\x1b[0m",
            "\x1b[38;2;255;255;0m1234\x1b[0m\n\x1b[38;2;255;0;255m5678\x1b[0m",
        ]
    payload = {
        "fps": fps,
        "cols": cols,
        "rows": rows,
        "frames": frames,
    }
    return zlib.compress(json.dumps(payload).encode("utf-8"), level=6)


@pytest.fixture
def sample_asset_file(tmp_path: Path) -> Path:
    """Create a valid temporary ``.ascii`` file and return its path."""
    path = tmp_path / "sample.ascii"
    path.write_bytes(pack_asset_bytes())
    return path


@pytest.fixture
def sample_grid() -> tuple[np.ndarray, np.ndarray]:
    """Return a deterministic 4x6 character and RGB color grid."""
    chars = np.full((4, 6), ord("#"), dtype=np.int32)
    colors = np.zeros((4, 6, 3), dtype=np.uint8)
    colors[:, :3, 0] = 220
    colors[:, 3:, 2] = 240
    return chars, colors
