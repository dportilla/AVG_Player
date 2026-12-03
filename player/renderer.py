"""Grid scaling, ANSI encoding, centering, and bounded frame caching."""

from __future__ import annotations

from collections import OrderedDict

import numpy as np


def fit_grid(
    chars: np.ndarray,
    colors: np.ndarray,
    columns: int,
    lines: int,
    scale_aspect: float = 1.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Scale a single 2D character and color grid to fit within terminal bounds.

    Args:
        chars: 2D array of Unicode code points with shape ``(rows, width)``.
        colors: 3D RGB array with shape ``(rows, width, 3)``.
        columns: Available terminal width in columns.
        lines: Available terminal height in lines.
        scale_aspect: Optional vertical scaling multiplier when shrinking grids.

    Returns:
        A tuple ``(fitted_chars, fitted_colors)`` fitting within the terminal.
    """
    rows, width = chars.shape
    max_cols = max(1, columns - 1)
    max_rows = max(1, lines - 1)
    safe_aspect = max(0.1, float(scale_aspect))

    scale_x = max_cols / max(1, width)
    scale_y = (max_rows * safe_aspect) / max(1, rows)
    scale = min(1.0, scale_x, scale_y)

    if scale >= 1.0 and rows <= max_rows and width <= max_cols:
        return chars, colors

    out_h = min(rows, max_rows, max(1, int(rows * scale)))
    out_w = min(width, max_cols, max(1, int(width * scale)))

    y_idx = np.minimum(
        rows - 1,
        ((np.arange(out_h, dtype=np.float64) + 0.5) * rows / out_h).astype(np.int64),
    )
    x_idx = np.minimum(
        width - 1,
        ((np.arange(out_w, dtype=np.float64) + 0.5) * width / out_w).astype(np.int64),
    )
    sel = np.ix_(y_idx, x_idx)
    return chars[sel], colors[sel]


def encode_ansi_frame(
    chars: np.ndarray,
    colors: np.ndarray,
    transparent_bg: bool = False,
) -> str:
    """Encode a 2D character and RGB grid into compact ANSI TrueColor escapes.

    Args:
        chars: 2D array of code points with shape ``(rows, cols)``.
        colors: 3D RGB array with shape ``(rows, cols, 3)``.
        transparent_bg: If False, explicitly clears background per row using
            ``\x1b[49m``; if True, leaves background untouched.

    Returns:
        Encoded ANSI escape string for the frame.
    """
    parts: list[str] = []
    bg_prefix = "" if transparent_bg else "\x1b[49m"

    for row_idx, (row_chars, row_colors) in enumerate(
        zip(chars.tolist(), colors.tolist())
    ):
        if row_idx:
            parts.append("\x1b[0m\x1b[E")
        if bg_prefix:
            parts.append(bg_prefix)
        prev_rgb = None
        for ch_code, rgb in zip(row_chars, row_colors):
            if ch_code != 32 and rgb != prev_rgb:
                parts.append(f"\x1b[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m")
                prev_rgb = rgb
            parts.append(chr(ch_code))

    parts.append("\x1b[0m")
    return "".join(parts)


def compose_frame(
    chars: np.ndarray,
    colors: np.ndarray,
    term_cols: int,
    term_lines: int,
    center: bool = True,
    scale_aspect: float = 1.0,
    transparent_bg: bool = False,
) -> str:
    """Fit, encode, and optionally center a frame for the current terminal size."""
    safe_cols = max(1, term_cols)
    safe_lines = max(1, term_lines)
    vis_chars, vis_colors = fit_grid(
        chars,
        colors,
        columns=safe_cols,
        lines=safe_lines,
        scale_aspect=scale_aspect,
    )
    encoded = encode_ansi_frame(
        vis_chars,
        vis_colors,
        transparent_bg=transparent_bg,
    )

    if not center:
        return f"\x1b[1;1H{encoded}"

    vis_h, vis_w = vis_chars.shape
    pad_top = max(0, (safe_lines - vis_h) // 2)
    pad_left = max(0, (safe_cols - vis_w) // 2)
    if pad_left > 0:
        prefix = " " * pad_left
        encoded = prefix + encoded.replace("\x1b[E", "\x1b[E" + prefix)
    return f"\x1b[{pad_top + 1};1H{encoded}"


class BoundedFrameCache:
    """LRU cache mapping ``(term_cols, term_lines, frame_idx)`` to rendered strings."""

    def __init__(self, max_entries: int = 1024) -> None:
        self._max_entries = max(1, max_entries)
        self._store: OrderedDict[tuple[int, int, int], str] = OrderedDict()

    def get(self, key: tuple[int, int, int]) -> str | None:
        """Return cached frame string if present and mark key as most recently used."""
        value = self._store.get(key)
        if value is not None:
            self._store.move_to_end(key)
        return value

    def put(self, key: tuple[int, int, int], value: str) -> None:
        """Insert or update a cached frame string, evicting oldest entries if full."""
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = value
        while len(self._store) > self._max_entries:
            self._store.popitem(last=False)

    def clear(self) -> None:
        """Remove all cached entries."""
        self._store.clear()
