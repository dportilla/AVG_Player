# AVG Player — Terminal ASCII Video Player

> 🌐 [Leer en español](README_ES.md)

A lightweight Python player that renders pre-compiled `.ascii` animations in TrueColor (24-bit) directly in your terminal, dynamically adapting to window size changes.

## Included Demo Asset

This repository includes a pre-compiled `animation.ascii` file featuring **Rem** from the anime **_Re:Zero − Starting Life in Another World_**, ready to run out of the box with no extra setup.

![Captura de pantalla](./image.png)

## Features

- **Dynamic terminal resizing:** Scales and re-encodes ANSI character/color grids to fit the current terminal size without line wrapping or scrolling, backed by a bounded LRU cache keyed by `(cols, lines, frame_idx)`.
- **Live interactive controls (POSIX TTY):** Pause/resume (`p` or `Space`), adjust playback FPS on the fly (`+`/`-`), or quit (`q`), alongside clean `SIGINT`/`SIGTERM` terminal restoration.
- **Flexible playback modes:** Supports infinite looping, single-pass playback (`--once`), bidirectional loops (`--ping-pong`), custom FPS overrides (`--fps`), centering (`--no-center`), alternate screen toggling (`--no-alt-screen`), transparent backgrounds (`--transparent-bg`), and vertical scaling adjustments (`--scale-aspect`).
- **Asset validation & safe path resolution:** Validates decompression, JSON schema, and ANSI color tokens before rendering, searching for `.ascii` assets in the current working directory and alongside `play.py`.

## Requirements

- **Python 3.11+**
- **`numpy`** (`>= 1.26`)
- **`pytest`** (`>= 8.0`, optional for running the test suite)
- A terminal emulator with **TrueColor (24-bit)** support (e.g., GNOME Terminal, Kitty, Alacritty, WezTerm, iTerm2, Windows Terminal).

## Quick Start

1. Clone or download this repository, create a virtual environment, and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```

2. Run the included Rem animation:

   ```bash
   python play.py
   ```

   _(Or specify the asset explicitly: `python play.py animation.ascii`)_

3. Press **`q`** or **`Ctrl+C`** at any time to stop playback and cleanly restore your terminal.

## CLI Options

| Argument / Flag | Default | Description |
| :--- | :--- | :--- |
| `asset` | `animation.ascii` | Path or filename of the `.ascii` animation file. |
| `--once` | `False` | Play the animation once instead of looping infinitely. |
| `--ping-pong` | `False` | Play forward and then backward for smoother loops. |
| `--fps` | _(asset default)_ | Override the original playback frame rate. |
| `--no-center` | `False` | Align the animation to the top-left instead of centering. |
| `--no-alt-screen` | `False` | Render in the main terminal buffer instead of alternate screen. |
| `--transparent-bg` | `False` | Keep the terminal's existing background instead of black. |
| `--scale-aspect` | `1.0` | Vertical aspect factor applied when shrinking grids. |

## Interactive Controls

When running inside an interactive POSIX terminal:

| Key | Action |
| :--- | :--- |
| `p` / `Space` | Pause or resume playback. |
| `+` / `=` | Increase playback FPS (+1). |
| `-` / `_` | Decrease playback FPS (-1). |
| `q` / `Q` | Quit playback cleanly. |

## Examples

```bash
# Play the included Rem animation in an infinite loop
python play.py animation.ascii

# Play once with ping-pong looping and transparent background
python play.py animation.ascii --once --ping-pong --transparent-bg

# Override playback speed to 24 FPS
python play.py animation.ascii --fps 24

# Render directly in the main buffer aligned top-left
python play.py animation.ascii --no-alt-screen --no-center

# Fine-tune vertical aspect ratio when shrinking on narrow terminals
python play.py animation.ascii --scale-aspect 0.85
```

## Running Tests

```bash
pytest -v
```

## Display Tips

- Resize your terminal window or zoom (`Ctrl + -` / `Ctrl + +`) at any time during playback; the player scales the grid and reuses cached frames across recently visited window sizes.
- If a window resize takes extra time to re-encode frames, playback skips overdue frames to stay locked to real time.