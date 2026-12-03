"""Unit tests for grid scaling, ANSI encoding, centering, and cache behavior."""

from __future__ import annotations

import numpy as np

from player.renderer import (
    BoundedFrameCache,
    compose_frame,
    encode_ansi_frame,
    fit_grid,
)


def test_fit_grid_shrinks_within_terminal_bounds(
    sample_grid: tuple[np.ndarray, np.ndarray],
) -> None:
    """Verify that fit_grid downscales grids to fit inside terminal dimensions."""
    chars, colors = sample_grid
    fitted_chars, fitted_colors = fit_grid(chars, colors, columns=4, lines=3)
    assert fitted_chars.shape[0] <= 2
    assert fitted_chars.shape[1] <= 3
    assert fitted_colors.shape[:2] == fitted_chars.shape


def test_encode_ansi_emits_color_only_on_change(
    sample_grid: tuple[np.ndarray, np.ndarray],
) -> None:
    """Verify that encode_ansi_frame only emits TrueColor codes on color changes."""
    chars, colors = sample_grid
    encoded = encode_ansi_frame(chars[:1], colors[:1], transparent_bg=True)
    assert encoded.count("\x1b[38;2;220;0;0m") == 1
    assert encoded.count("\x1b[38;2;0;0;240m") == 1
    assert encoded.endswith("\x1b[0m")


def test_compose_frame_centers_output(
    sample_grid: tuple[np.ndarray, np.ndarray],
) -> None:
    """Verify that compose_frame applies top and left padding when centered."""
    chars, colors = sample_grid
    framed = compose_frame(
        chars,
        colors,
        term_cols=20,
        term_lines=12,
        center=True,
        transparent_bg=True,
    )
    # pad_top = (12 - 4) // 2 = 4 -> cursor positioned at row 5
    assert framed.startswith("\x1b[5;1H")
    # pad_left = (20 - 6) // 2 = 7 -> leading spaces before first glyph
    assert "       \x1b[38;2;220;0;0m#" in framed


def test_bounded_frame_cache_evicts_lru() -> None:
    """Verify that BoundedFrameCache evicts the least recently used entry."""
    cache = BoundedFrameCache(max_entries=2)
    cache.put((80, 24, 0), "f0")
    cache.put((80, 24, 1), "f1")
    assert cache.get((80, 24, 0)) == "f0"
    cache.put((80, 24, 2), "f2")
    assert cache.get((80, 24, 1)) is None
    assert cache.get((80, 24, 0)) == "f0"
    assert cache.get((80, 24, 2)) == "f2"
