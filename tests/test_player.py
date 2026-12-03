"""Unit tests for frame sequencing and playback loop execution."""

from __future__ import annotations

from io import StringIO

import numpy as np
import pytest

from player.loader import AssetData
from player.player import PlaybackConfig, build_frame_sequence, play_asset


def test_build_frame_sequence_ping_pong() -> None:
    """Verify frame index generation for normal and ping-pong playback."""
    assert build_frame_sequence(4, ping_pong=False) == [0, 1, 2, 3]
    assert build_frame_sequence(4, ping_pong=True) == [0, 1, 2, 3, 2, 1]
    assert build_frame_sequence(2, ping_pong=True) == [0, 1]


def test_play_asset_once_writes_output(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify that single-pass playback renders frames and restores cursor."""
    chars = np.full((2, 2, 3), ord("*"), dtype=np.int32)
    colors = np.full((2, 2, 3, 3), 180, dtype=np.uint8)
    asset = AssetData(fps=60, cols=3, rows=2, chars=chars, colors=colors)

    fake_stdout = StringIO()
    monkeypatch.setattr("sys.stdout", fake_stdout)
    monkeypatch.setattr("player.player.get_terminal_size", lambda: (80, 24))
    monkeypatch.setattr("player.player.poll_key", lambda _timeout=0.0: None)

    play_asset(asset, PlaybackConfig(loop=False, alt_screen=False))
    output = fake_stdout.getvalue()
    assert "*" in output
    assert "\x1b[?25h" in output
