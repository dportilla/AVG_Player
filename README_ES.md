# AVG Player — Reproductor de Animaciones ASCII en Terminal

> 🌐 [Read in English](README.md)

Reproductor ligero en Python que renderiza animaciones `.ascii` precompiladas en TrueColor (24-bit) directamente en tu terminal, adaptándose de forma dinámica al tamaño de la ventana.

## Animación incluida de ejemplo

Este repositorio incluye el archivo precompilado `animation.ascii` con una animación de **Rem** del anime **_Re:Zero − Starting Life in Another World_**, lista para ejecutarse de inmediato sin configuración adicional.

![Captura de pantalla](./image.png)

## Características

- **Redimensionamiento dinámico en terminal:** Escala y re-codifica las grillas ANSI de caracteres y color para ajustarse al tamaño actual de la terminal sin saltos de línea ni _scroll_, con caché LRU acotada por `(cols, lines, frame_idx)`.
- **Controles interactivos en vivo (TTY POSIX):** Pausa/reanuda (`p` o `Space`), ajusta los FPS al vuelo (`+`/`-`) o sal (`q`), con restauración segura de la terminal ante `SIGINT` y `SIGTERM`.
- **Modos de reproducción flexibles:** Soporta bucle continuo, reproducción única (`--once`), ida y vuelta (`--ping-pong`), sobrescritura de FPS (`--fps`), desactivación de centrado (`--no-center`), salida sin pantalla alterna (`--no-alt-screen`), fondo transparente (`--transparent-bg`) y ajuste de aspecto al reducir (`--scale-aspect`).
- **Validación de assets y búsqueda de rutas:** Valida descompresión, esquema JSON y secuencias ANSI antes de reproducir, buscando archivos `.ascii` en el directorio actual y junto a `play.py`.

## Requisitos

- **Python 3.11+**
- **`numpy`** (`>= 1.26`)
- **`pytest`** (`>= 8.0`, opcional para ejecutar las pruebas)
- Un emulador de terminal con soporte **TrueColor (24-bit)** (por ejemplo: GNOME Terminal, Kitty, Alacritty, WezTerm, iTerm2, Windows Terminal).

## Inicio rápido

1. Clona o descarga este repositorio, crea un entorno virtual e instala las dependencias:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```

2. Ejecuta la animación incluida de Rem:

   ```bash
   python play.py
   ```

   _(O indica el archivo explícitamente: `python play.py animation.ascii`)_

3. Presiona **`q`** o **`Ctrl+C`** en cualquier momento para detener la reproducción y restaurar tu terminal limpiamente.

## Opciones CLI

| Argumento / Flag | Por defecto | Descripción |
| :--- | :--- | :--- |
| `asset` | `animation.ascii` | Ruta o nombre del archivo de animación `.ascii`. |
| `--once` | `False` | Reproduce la animación una sola vez en lugar de en bucle infinito. |
| `--ping-pong` | `False` | Reproduce hacia adelante y luego hacia atrás para bucles más suaves. |
| `--fps` | _(FPS del archivo)_ | Sobrescribe la velocidad de fotogramas por segundo original. |
| `--no-center` | `False` | Alinea la animación arriba a la izquierda en lugar de centrarla. |
| `--no-alt-screen` | `False` | Renderiza en el buffer principal en lugar de la pantalla alterna. |
| `--transparent-bg` | `False` | Conserva el fondo actual de la terminal en lugar de forzar negro. |
| `--scale-aspect` | `1.0` | Factor de aspecto vertical aplicado al reducir el tamaño de la grilla. |

## Controles interactivos

Al ejecutar en una terminal POSIX interactiva:

| Tecla | Acción |
| :--- | :--- |
| `p` / `Space` | Pausar o reanudar reproducción. |
| `+` / `=` | Subir velocidad (+1 FPS). |
| `-` / `_` | Bajar velocidad (-1 FPS). |
| `q` / `Q` | Salir limpiamente. |

## Ejemplos

```bash
# Reproducir la animación incluida de Rem en bucle infinito
python play.py animation.ascii

# Reproducir una sola vez en modo ping-pong y con fondo transparente
python play.py animation.ascii --once --ping-pong --transparent-bg

# Cambiar la velocidad de reproducción a 24 FPS
python play.py animation.ascii --fps 24

# Renderizar en el buffer principal alineado arriba a la izquierda
python play.py animation.ascii --no-alt-screen --no-center

# Ajustar el factor de aspecto vertical al achicar en terminales estrechas
python play.py animation.ascii --scale-aspect 0.85
```

## Ejecutar pruebas

```bash
pytest -v
```

## Consejos de visualización

- Redimensiona la ventana de la terminal o cambia el zoom (`Ctrl + -` / `Ctrl + +`) en cualquier momento durante la reproducción; el reproductor ajusta la grilla y reutiliza los frames en caché para tamaños ya visitados.
- Si al redimensionar la ventana algún frame tarda más en re-codificarse, el reproductor salta los frames atrasados para mantener el tiempo real.