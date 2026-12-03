"""Playback loop orchestration, frame pacing, ping-pong mode, and live controls."""

from __future__ import annotations

from dataclasses import dataclass
import sys
import time

from player.loader import AssetData
from player.renderer import BoundedFrameCache, compose_frame
from player.terminal import (
    StopPlaybackRequested,
    get_terminal_size,
    poll_key,
    terminal_session,
)


@dataclass(frozen=True)
class PlaybackConfig:
    """Configuration options controlling animation playback behavior.

    Attributes:
        loop: Whether to repeat the sequence indefinitely until stopped.
        ping_pong: Whether to bounce forward and backward across frames.
        override_fps: Optional FPS override; if None, uses the asset's FPS.
        center: Whether to center the animation inside the terminal viewport.
        alt_screen: Whether to use the alternate terminal screen buffer.
        transparent_bg: Whether to keep the terminal's existing background.
        scale_aspect: Vertical scale factor applied when shrinking grids.
    """

    loop: bool = True
    ping_pong: bool = False
    override_fps: int | None = None
    center: bool = True
    alt_screen: bool = True
    transparent_bg: bool = False
    scale_aspect: float = 1.0


def build_frame_sequence(frame_count: int, ping_pong: bool = False) -> list[int]:
    """Build ordered frame indices for one full cycle of an animation.

    Args:
        frame_count: Total number of frames (must be >= 1).
        ping_pong: If True and ``frame_count > 2``, append reversed interior
            frames ``[N-2, ..., 1]`` for a smooth bidirectional loop.

    Returns:
        List of frame indices to visit in order.
    """
    forward = list(range(frame_count))
    if not ping_pong or frame_count <= 2:
        return forward
    backward = list(range(frame_count - 2, 0, -1))
    return forward + backward


def _sleep_with_input(duration: float, paused: bool) -> str | None:
    """Sleep up to ``duration`` seconds while polling for interactive keys."""
    if duration <= 0.0:
        return poll_key(0.0)

    deadline = time.perf_counter() + duration
    while True:
        remaining = deadline - time.perf_counter()
        if remaining <= 0.0:
            return None
        key = poll_key(min(0.05, remaining))
        if key is not None:
            return key
        if paused:
            # Yield briefly while paused so key presses remain responsive.
            time.sleep(min(0.02, remaining))


def play_asset(asset: AssetData, config: PlaybackConfig) -> None:
    """Play a loaded :class:`AssetData` animation in the terminal.

    Interactive controls when running in a POSIX TTY:
    - ``q`` or ``Q``: quit playback cleanly.
    - ``p``, ``P``, or space: pause or resume playback.
    - ``+`` or ``=``: increase FPS by 1 (up to 120).
    - ``-`` or ``_``: decrease FPS by 1 (down to 1).

    Args:
        asset: Loaded and validated animation asset.
        config: Playback configuration flags.
    """
    sequence = build_frame_sequence(asset.frame_count, ping_pong=config.ping_pong)
    seq_len = len(sequence)
    fps = max(
        1,
        config.override_fps
        if config.override_fps is not None and config.override_fps > 0
        else asset.fps,
    )

    cache = BoundedFrameCache(max_entries=1024)
    prev_size: tuple[int, int] | None = None
    paused = False

    with terminal_session(
        use_alt_screen=config.alt_screen,
        transparent_bg=config.transparent_bg,
    ):
        try:
            while True:
                cycle_start = time.perf_counter()
                paused_accum = 0.0
                idx = 0

                while idx < seq_len:
                    if paused:
                        key = poll_key(0.05)
                        if key in ("p", "P", " "):
                            pause_started = time.perf_counter()
                            paused = False
                            paused_accum += time.perf_counter() - pause_started
                        elif key in ("q", "Q"):
                            return
                        elif key in ("+", "="):
                            fps = min(120, fps + 1)
                        elif key in ("-", "_"):
                            fps = max(1, fps - 1)
                        continue

                    cols, lines = get_terminal_size()
                    size = (cols, lines)
                    if size != prev_size:
                        if not config.transparent_bg:
                            sys.stdout.write("\x1b[48;2;0;0;0m\x1b[2J")
                        else:
                            sys.stdout.write("\x1b[2J")
                        prev_size = size

                    frame_idx = sequence[idx]
                    cache_key = (cols, lines, frame_idx)
                    rendered = cache.get(cache_key)
                    if rendered is None:
                        rendered = compose_frame(
                            chars=asset.chars[frame_idx],
                            colors=asset.colors[frame_idx],
                            term_cols=cols,
                            term_lines=lines,
                            center=config.center,
                            scale_aspect=config.scale_aspect,
                            transparent_bg=config.transparent_bg,
                        )
                        cache.put(cache_key, rendered)

                    sys.stdout.write(rendered)
                    sys.stdout.flush()

                    now = time.perf_counter()
                    elapsed = max(0.0, (now - cycle_start) - paused_accum)
                    idx = max(idx + 1, int(elapsed * fps))
                    target_time = min(idx / fps, seq_len / fps)
                    delay = target_time - elapsed

                    if delay > 0.0:
                        key = _sleep_with_input(delay, paused=False)
                        if key in ("q", "Q"):
                            return
                        if key in ("p", "P", " "):
                            paused = True
                        elif key in ("+", "="):
                            fps = min(120, fps + 1)
                        elif key in ("-", "_"):
                            fps = max(1, fps - 1)

                if not config.loop:
                    break
        except StopPlaybackRequested:
            pass
