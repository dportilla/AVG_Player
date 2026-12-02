# AVG Player — Terminal ASCII Video Player

> 🌐 [Leer en español](README_ES.md)

A lightweight Python player that renders pre-compiled `.ascii` animations in TrueColor (24-bit) directly in your terminal, dynamically adapting to window size changes.

## Included Demo Asset

This repository includes a pre-compiled `animation.ascii` file featuring **Rem** from the anime **_Re:Zero − Starting Life in Another World_**, ready to run out of the box with no extra setup.

![Captura de pantalla](./image.png)

## Features

- **Dynamic terminal resizing:** Scales and re-encodes ANSI character/color grids to fit the current terminal size without line wrapping or scrolling, caching rendered frames per window size.
- **Centered playback by default:** Automatically centers the animation inside the terminal viewport, with an option to align top-left (`--no-center`).
- **24-bit TrueColor ANSI rendering:** Smooth color playback with alternate screen buffer isolation and automatic cursor restoration on exit.
- **Infinite loop by default:** Plays continuously until stopped with `Ctrl+C`, with optional single-pass playback.
- **Flexible path resolution:** Searches for `.ascii` assets in both your current working directory and alongside `play.py`.

## Requirements

- **Python 3.10+**
- **`numpy`** (`pip install -r requirements.txt`)
- A terminal emulator with **TrueColor (24-bit)** support (e.g., GNOME Terminal, Kitty, Alacritty, WezTerm, iTerm2, Windows Terminal).

## Quick Start

1. Clone or download this repository, create a virtual environment, and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Run the included Rem animation:

   ```bash
   python play.py
   ```

   _(Or specify the asset explicitly: `python play.py animation.ascii`)_

3. Press **`Ctrl+C`** at any time to stop playback and cleanly restore your terminal.

## CLI Options

| Argument / Flag | Default           | Description                                               |
| --------------- | ----------------- | --------------------------------------------------------- |
| `asset`         | `animation.ascii` | Path or filename of the `.ascii` animation file.          |
| `--once`        | `False`           | Play the animation once instead of looping infinitely.    |
| `--fps`         | _(asset default)_ | Override the original playback frame rate.                |
| `--no-center`   | `False`           | Align the animation to the top-left instead of centering. |

### Examples

```bash
# Play the included Rem animation in an infinite loop
python play.py animation.ascii

# Play once and exit
python play.py animation.ascii --once

# Override playback speed to 24 FPS
python play.py animation.ascii --fps 24

# Align output to the top-left corner instead of centering
python play.py animation.ascii --no-center
```

## Display Tips

- Resize your terminal window or zoom (`Ctrl + -` / `Ctrl + +`) at any time during playback; `play.py` automatically scales the grid and refreshes the cache for the new dimensions.
- If a window resize takes extra time to re-encode frames, playback skips overdue frames to stay locked to real time.
