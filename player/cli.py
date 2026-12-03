"""Command-line interface and error reporting for the ASCII player."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from player.loader import AssetLoadError, load_asset, resolve_asset_path
from player.player import PlaybackConfig, play_asset


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for the ASCII animation player."""
    parser = argparse.ArgumentParser(
        description="Play a compressed .ascii animation in the terminal."
    )
    parser.add_argument(
        "asset",
        nargs="?",
        default="animation.ascii",
        help="Path or filename of the .ascii asset (default: animation.ascii).",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Play once instead of looping.",
    )
    parser.add_argument(
        "--ping-pong",
        action="store_true",
        help="Play forward and then backward for smoother loops.",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=None,
        help="Override playback frames per second.",
    )
    parser.add_argument(
        "--no-center",
        action="store_true",
        help="Align output to top-left instead of centering.",
    )
    parser.add_argument(
        "--no-alt-screen",
        action="store_true",
        help="Render in the main terminal buffer instead of alternate screen.",
    )
    parser.add_argument(
        "--transparent-bg",
        action="store_true",
        help="Preserve the terminal's existing background instead of black.",
    )
    parser.add_argument(
        "--scale-aspect",
        type=float,
        default=1.0,
        help="Vertical aspect factor when shrinking grids (default: 1.0).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Run the ASCII player CLI and exit cleanly on handled errors."""
    args = parse_args(argv)
    entrypoint_dir = Path(__file__).resolve().parent.parent
    asset_path = resolve_asset_path(args.asset, base_dir=entrypoint_dir)

    if asset_path is None:
        print(
            f"Error: asset '{args.asset}' not found in current directory or project root.",
            file=sys.stderr,
        )
        sys.exit(1)

    if args.fps is not None and args.fps <= 0:
        print("Error: --fps must be greater than zero.", file=sys.stderr)
        sys.exit(1)

    if args.scale_aspect <= 0:
        print("Error: --scale-aspect must be greater than zero.", file=sys.stderr)
        sys.exit(1)

    try:
        asset = load_asset(asset_path)
    except AssetLoadError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    config = PlaybackConfig(
        loop=not args.once,
        ping_pong=args.ping_pong,
        override_fps=args.fps,
        center=not args.no_center,
        alt_screen=not args.no_alt_screen,
        transparent_bg=args.transparent_bg,
        scale_aspect=args.scale_aspect,
    )
    play_asset(asset, config)
