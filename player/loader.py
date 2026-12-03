"""Asset resolution, decompression, schema validation, and ANSI frame parsing."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
import zlib

import numpy as np

ANSI_TOKEN_RE = re.compile(r"\x1b\[[0-9;-]*m|.")


class AssetLoadError(Exception):
    """Raised when an ASCII animation asset cannot be read, decoded, or validated."""


@dataclass(frozen=True)
class AssetData:
    """Validated metadata and parsed glyph/color arrays for an ASCII animation.

    Attributes:
        fps: Target frames per second from the asset metadata.
        cols: Nominal character width of each frame grid.
        rows: Nominal character height of each frame grid.
        chars: Integer Unicode code-point array of shape (N, rows, cols).
        colors: RGB color array of shape (N, rows, cols, 3) with uint8 values.
    """

    fps: int
    cols: int
    rows: int
    chars: np.ndarray
    colors: np.ndarray

    @property
    def frame_count(self) -> int:
        """Return the total number of frames in the animation."""
        return int(self.chars.shape[0])


def resolve_asset_path(asset_arg: str, base_dir: Path | None = None) -> Path | None:
    """Resolve an asset path from the given argument, CWD, or reference directory.

    Args:
        asset_arg: File path or filename passed via CLI.
        base_dir: Optional fallback directory (such as the entrypoint directory).

    Returns:
        The first existing file path found, or None if not found.
    """
    candidate = Path(asset_arg)
    search_paths: list[Path] = [candidate]
    if not candidate.is_absolute():
        search_paths.append(Path.cwd() / candidate)
        if base_dir is not None:
            search_paths.append(base_dir / candidate)

    for path in search_paths:
        try:
            if path.exists() and path.is_file():
                return path
        except OSError:
            continue
    return None


def _clamp_rgb(value: str) -> int:
    """Parse an RGB channel string and clamp it to the valid [0, 255] range."""
    try:
        parsed = int(value)
    except ValueError:
        return 255
    return max(0, min(255, parsed))


def parse_ansi_frames(
    frames: list[str],
    rows: int,
    cols: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Parse ANSI TrueColor frame strings into character and RGB NumPy grids.

    Args:
        frames: List of newline-delimited ANSI strings, one per animation frame.
        rows: Target grid height in rows.
        cols: Target grid width in columns.

    Returns:
        A tuple ``(chars, colors)`` where ``chars`` has shape ``(N, rows, cols)``
        (int32) and ``colors`` has shape ``(N, rows, cols, 3)`` (uint8).
    """
    n_frames = len(frames)
    chars = np.full((n_frames, rows, cols), ord(" "), dtype=np.int32)
    colors = np.zeros((n_frames, rows, cols, 3), dtype=np.uint8)

    for f_idx, frame_str in enumerate(frames):
        lines = frame_str.split("\n")
        for r in range(min(rows, len(lines))):
            cur_r, cur_g, cur_b = 255, 255, 255
            c = 0
            for token in ANSI_TOKEN_RE.findall(lines[r]):
                if token.startswith("\x1b["):
                    codes = token[2:-1].split(";")
                    if codes == ["0"] or codes == [""]:
                        cur_r, cur_g, cur_b = 255, 255, 255
                    elif len(codes) >= 5 and codes[0] == "38" and codes[1] == "2":
                        cur_r = _clamp_rgb(codes[2])
                        cur_g = _clamp_rgb(codes[3])
                        cur_b = _clamp_rgb(codes[4])
                else:
                    if c >= cols:
                        break
                    code_point = ord(token)
                    # Replace non-printable control characters with a space.
                    if code_point < 32:
                        chars[f_idx, r, c] = ord(" ")
                    else:
                        chars[f_idx, r, c] = code_point
                    colors[f_idx, r, c] = (cur_r, cur_g, cur_b)
                    c += 1

    return chars, colors


def _validate_payload(payload: object) -> tuple[int, int, int, list[str]]:
    """Validate decompressed JSON payload structure and field types."""
    if not isinstance(payload, dict):
        raise AssetLoadError("Asset root JSON must be an object.")

    for required_key in ("fps", "cols", "rows", "frames"):
        if required_key not in payload:
            raise AssetLoadError(f"Missing required field '{required_key}' in asset.")

    fps_raw = payload["fps"]
    cols_raw = payload["cols"]
    rows_raw = payload["rows"]
    frames_raw = payload["frames"]

    if isinstance(fps_raw, bool) or not isinstance(fps_raw, (int, float)):
        raise AssetLoadError("Field 'fps' must be a positive number.")
    fps = int(round(fps_raw))
    if fps <= 0:
        raise AssetLoadError("Field 'fps' must be greater than zero.")

    if isinstance(cols_raw, bool) or not isinstance(cols_raw, int) or cols_raw <= 0:
        raise AssetLoadError("Field 'cols' must be a positive integer.")

    if isinstance(rows_raw, bool) or not isinstance(rows_raw, int) or rows_raw <= 0:
        raise AssetLoadError("Field 'rows' must be a positive integer.")

    if not isinstance(frames_raw, list) or len(frames_raw) == 0:
        raise AssetLoadError("Field 'frames' must be a non-empty list.")

    if not all(isinstance(item, str) for item in frames_raw):
        raise AssetLoadError("All entries in 'frames' must be strings.")

    return fps, cols_raw, rows_raw, frames_raw


def load_asset(asset_path: Path) -> AssetData:
    """Read, decompress, validate, and parse a ``.ascii`` animation file.

    Args:
        asset_path: Path to the compressed ``.ascii`` file.

    Returns:
        A validated :class:`AssetData` instance.

    Raises:
        AssetLoadError: If reading, decompression, JSON parsing, or schema
            validation fails.
    """
    try:
        compressed = asset_path.read_bytes()
    except OSError as exc:
        raise AssetLoadError(f"Unable to read asset '{asset_path}': {exc}") from exc

    try:
        decompressed = zlib.decompress(compressed)
    except zlib.error as exc:
        raise AssetLoadError(
            f"Corrupted zlib stream in '{asset_path}': {exc}"
        ) from exc

    try:
        decoded_text = decompressed.decode("utf-8")
        payload = json.loads(decoded_text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AssetLoadError(
            f"Invalid UTF-8/JSON payload in '{asset_path}': {exc}"
        ) from exc

    fps, cols, rows, frames = _validate_payload(payload)
    chars, colors = parse_ansi_frames(frames, rows=rows, cols=cols)
    return AssetData(fps=fps, cols=cols, rows=rows, chars=chars, colors=colors)
