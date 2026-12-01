"""Play compressed ASCII animations in the terminal with dynamic resizing."""

import argparse
import json
from pathlib import Path
import re
import shutil
import sys
import time
import zlib

import numpy as np

ANSI_TOKEN_RE = re.compile(r"\x1b\[[0-9;]*m|.")


def resolve_asset(asset_arg: str) -> Path | None:
    """Resolve an asset path from the provided argument or nearby locations."""
    candidate = Path(asset_arg)
    search_paths = [
        candidate,
        Path.cwd() / candidate,
        Path(__file__).resolve().parent / candidate,
    ]
    for path in search_paths:
        if path.exists() and path.is_file():
            return path
    return None


def parse_ansi_frames(
    frames: list[str], rows: int, cols: int
) -> tuple[np.ndarray, np.ndarray]:
    """Parse ANSI TrueColor strings into (N, rows, cols) glyph and color grids."""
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
                        cur_r = int(codes[2])
                        cur_g = int(codes[3])
                        cur_b = int(codes[4])
                else:
                    if c >= cols:
                        break
                    chars[f_idx, r, c] = ord(token)
                    colors[f_idx, r, c] = (cur_r, cur_g, cur_b)
                    c += 1

    return chars, colors


def fit_grid(
    chars: np.ndarray, colors: np.ndarray, columns: int, lines: int
) -> tuple[np.ndarray, np.ndarray]:
    """Scale the character/color grid down proportionally so it fits without wrapping."""
    rows, width = chars.shape
    max_cols = max(1, columns - 1)
    max_rows = max(1, lines - 1)
    scale = min(1.0, max_cols / width, max_rows / rows)
    if scale >= 1.0:
        return chars, colors

    out_h = max(1, int(rows * scale))
    out_w = max(1, int(width * scale))
    y = ((np.arange(out_h) + 0.5) * rows / out_h).astype(int)
    x = ((np.arange(out_w) + 0.5) * width / out_w).astype(int)
    sel = np.ix_(y, x)
    return chars[sel], colors[sel]


def encode_ansi_frame(chars: np.ndarray, colors: np.ndarray) -> str:
    """Encode a 2D character and RGB grid back into minimal ANSI sequences."""
    parts: list[str] = []
    prev_rgb = None
    for row_idx, (row_chars, row_colors) in enumerate(
        zip(chars.tolist(), colors.tolist())
    ):
        if row_idx:
            parts.append("\x1b[0m\x1b[E")
            prev_rgb = None
        for ch_code, rgb in zip(row_chars, row_colors):
            if ch_code != 32 and rgb != prev_rgb:
                parts.append(f"\x1b[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m")
                prev_rgb = rgb
            parts.append(chr(ch_code))
    parts.append("\x1b[0m")
    return "".join(parts)


def play_asset(
    asset_arg: str,
    loop: bool = True,
    override_fps: int | None = None,
    center: bool = True,
) -> None:
    """Load and play an ASCII animation asset with dynamic terminal resizing."""
    asset_path = resolve_asset(asset_arg)
    if asset_path is None:
        print(
            f"No se encontró el archivo '{asset_arg}' en la carpeta actual ni junto a play.py."
        )
        return

    data = json.loads(zlib.decompress(asset_path.read_bytes()).decode("utf-8"))

    raw_frames: list[str] = data["frames"]
    fps: int = max(
        1, override_fps if override_fps and override_fps > 0 else data["fps"]
    )
    cols: int = data["cols"]
    rows: int = data["rows"]

    if not raw_frames:
        print("El archivo no contiene frames.")
        return

    chars_all, colors_all = parse_ansi_frames(raw_frames, rows, cols)

    sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[48;2;0;0;0m\x1b[2J")
    sys.stdout.flush()

    prev_size = None
    cached_size = None
    encoded_cache: list[str | None] = [None] * len(raw_frames)

    try:
        while True:
            start_time = time.perf_counter()
            i = 0
            n_frames = len(raw_frames)
            while i < n_frames:
                term = shutil.get_terminal_size((80, 24))
                size = (term.columns, term.lines)

                if size != prev_size:
                    sys.stdout.write("\x1b[48;2;0;0;0m\x1b[2J")
                    prev_size = size
                    if size != cached_size:
                        encoded_cache = [None] * n_frames
                        cached_size = size

                frame_str = encoded_cache[i]
                if frame_str is None:
                    vis_chars, vis_colors = fit_grid(
                        chars_all[i], colors_all[i], term.columns, term.lines
                    )
                    frame_str = encode_ansi_frame(vis_chars, vis_colors)
                    if center:
                        vis_h, vis_w = vis_chars.shape
                        pad_top = max(0, (term.lines - vis_h) // 2)
                        pad_left = max(0, (term.columns - vis_w) // 2)
                        if pad_left > 0:
                            prefix = " " * pad_left
                            frame_str = prefix + frame_str.replace(
                                "\x1b[E", "\x1b[E" + prefix
                            )
                        frame_str = f"\x1b[{pad_top + 1};1H" + frame_str
                    else:
                        frame_str = "\x1b[1;1H" + frame_str
                    encoded_cache[i] = frame_str

                sys.stdout.write(frame_str)
                sys.stdout.flush()

                elapsed = time.perf_counter() - start_time
                # Salta frames atrasados si un redimensionamiento tomó más tiempo, manteniendo el ritmo real.
                i = max(i + 1, int(elapsed * fps))
                delay = min(i / fps, n_frames / fps) - elapsed
                if delay > 0:
                    time.sleep(delay)

            if not loop:
                break
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Reproduce un archivo .ascii en la terminal en loop."
    )
    parser.add_argument(
        "asset",
        nargs="?",
        default="animation.ascii",
        help="Ruta o nombre del archivo .ascii",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Reproduce una sola vez en lugar de loop",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=None,
        help="Sobrescribe los FPS originales",
    )
    parser.add_argument(
        "--no-center",
        action="store_true",
        help="Alinea arriba a la izquierda en lugar de centrar en la terminal",
    )
    args = parser.parse_args()

    play_asset(
        args.asset,
        loop=not args.once,
        override_fps=args.fps,
        center=not args.no_center,
    )
