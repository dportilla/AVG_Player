"""Terminal state management, signal safety, and non-blocking key input."""

from __future__ import annotations

from contextlib import contextmanager
import os
import select
import shutil
import signal
import sys
from typing import Iterator

try:
    import termios
    import tty

    _HAS_POSIX_TTY = True
except ImportError:  # pragma: no cover - non-POSIX fallback
    termios = None  # type: ignore[assignment]
    tty = None  # type: ignore[assignment]
    _HAS_POSIX_TTY = False


class StopPlaybackRequested(Exception):
    """Raised when a termination signal (SIGINT/SIGTERM) arrives during playback."""


def get_terminal_size() -> tuple[int, int]:
    """Return ``(columns, lines)`` with safe positive minimums."""
    size = shutil.get_terminal_size((80, 24))
    return max(1, size.columns), max(1, size.lines)


def restore_terminal_state(use_alt_screen: bool = True) -> None:
    """Restore cursor visibility, ANSI attributes, and optionally exit alt-screen."""
    seq = "\x1b[0m\x1b[?25h"
    if use_alt_screen:
        seq += "\x1b[?1049l"
    try:
        sys.stdout.write(seq)
        sys.stdout.flush()
    except OSError:
        pass


@contextmanager
def terminal_session(
    use_alt_screen: bool = True,
    transparent_bg: bool = False,
) -> Iterator[None]:
    """Manage alt-screen, cursor visibility, raw input mode, and signal cleanup.

    Args:
        use_alt_screen: Whether to enter alternate screen buffer on start.
        transparent_bg: Whether to avoid forcing a black terminal background.
    """
    stdin_fd: int | None = None
    old_termios = None

    def _signal_handler(_signum: int, _frame: object) -> None:
        raise StopPlaybackRequested()

    prev_sigint = signal.signal(signal.SIGINT, _signal_handler)
    prev_sigterm = signal.signal(signal.SIGTERM, _signal_handler)

    try:
        if _HAS_POSIX_TTY and sys.stdin.isatty():
            try:
                stdin_fd = sys.stdin.fileno()
                old_termios = termios.tcgetattr(stdin_fd)
                tty.setcbreak(stdin_fd)
            except (OSError, termios.error):
                stdin_fd = None
                old_termios = None

        enter_seq = "\x1b[?25l"
        if use_alt_screen:
            enter_seq = "\x1b[?1049h" + enter_seq
        if not transparent_bg:
            enter_seq += "\x1b[48;2;0;0;0m"
        enter_seq += "\x1b[2J"

        sys.stdout.write(enter_seq)
        sys.stdout.flush()
        yield
    finally:
        if stdin_fd is not None and old_termios is not None:
            try:
                termios.tcsetattr(stdin_fd, termios.TCSADRAIN, old_termios)
            except (OSError, termios.error):
                pass
        restore_terminal_state(use_alt_screen=use_alt_screen)
        signal.signal(signal.SIGINT, prev_sigint)
        signal.signal(signal.SIGTERM, prev_sigterm)


def poll_key(timeout: float = 0.0) -> str | None:
    """Read a single key press without blocking longer than ``timeout`` seconds.

    Args:
        timeout: Maximum seconds to wait for input on stdin.

    Returns:
        Single character read from stdin, or None if no input is available.
    """
    if not _HAS_POSIX_TTY or not sys.stdin.isatty():
        return None

    try:
        fd = sys.stdin.fileno()
        ready, _, _ = select.select([fd], [], [], max(0.0, timeout))
        if not ready:
            return None
        data = os.read(fd, 1)
        if not data:
            return None
        return data.decode("utf-8", errors="ignore")
    except (OSError, select.error):
        return None
