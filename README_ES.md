# AVG Player — Reproductor de Animaciones ASCII en Terminal

> 🌐 [Read in English](README.md)

Reproductor ligero en Python que renderiza animaciones `.ascii` precompiladas en TrueColor (24-bit) directamente en tu terminal, adaptándose de forma dinámica al tamaño de la ventana.

## Animación incluida de ejemplo

Este repositorio incluye el archivo precompilado `animation.ascii` con una animación de **Rem** del anime **_Re:Zero − Starting Life in Another World_**, lista para ejecutarse de inmediato sin configuración adicional.

![Captura de pantalla](./image.png)

## Características

- **Redimensionamiento dinámico en terminal:** Escala y re-codifica las grillas ANSI de caracteres y color para ajustarse al tamaño actual de la terminal sin saltos de línea ni _scroll_, guardando en caché los frames renderizados por tamaño de ventana.
- **Centrado por defecto:** Centra automáticamente la animación dentro de la terminal, con opción para alinearla arriba a la izquierda (`--no-center`).
- **Renderizado ANSI TrueColor (24-bit):** Reproducción fluida a color con aislamiento en pantalla alterna (_alternate screen buffer_) y restauración automática del cursor al salir.
- **Bucle infinito por defecto:** Se reproduce de forma continua hasta detenerlo con `Ctrl+C`, con opción de reproducción de una sola pasada.
- **Resolución flexible de rutas:** Busca archivos `.ascii` tanto en tu directorio actual como junto a `play.py`.

## Requisitos

- **Python 3.10+**
- **`numpy`** (`pip install -r requirements.txt`)
- Un emulador de terminal con soporte **TrueColor (24-bit)** (por ejemplo: GNOME Terminal, Kitty, Alacritty, WezTerm, iTerm2, Windows Terminal).

## Inicio rápido

1. Clona o descarga este repositorio, crea un entorno virtual e instala las dependencias:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Ejecuta la animación incluida de Rem:

   ```bash
   python play.py
   ```

   _(O indica el archivo explícitamente: `python play.py animation.ascii`)_

3. Presiona **`Ctrl+C`** en cualquier momento para detener la reproducción y restaurar tu terminal limpiamente.

## Opciones CLI

| Argumento / Flag | Por defecto         | Descripción                                                        |
| ---------------- | ------------------- | ------------------------------------------------------------------ |
| `asset`          | `animation.ascii`   | Ruta o nombre del archivo de animación `.ascii`.                   |
| `--once`         | `False`             | Reproduce la animación una sola vez en lugar de en bucle infinito. |
| `--fps`          | _(FPS del archivo)_ | Sobrescribe la velocidad de fotogramas por segundo original.       |
| `--no-center`    | `False`             | Alinea la animación arriba a la izquierda en lugar de centrarla.   |

### Ejemplos

```bash
# Reproducir la animación incluida de Rem en bucle infinito
python play.py animation.ascii

# Reproducir una sola vez y salir
python play.py animation.ascii --once

# Cambiar la velocidad de reproducción a 24 FPS
python play.py animation.ascii --fps 24

# Alinear arriba a la izquierda en lugar de centrar
python play.py animation.ascii --no-center
```

## Consejos de visualización

- Redimensiona la ventana de la terminal o cambia el zoom (`Ctrl + -` / `Ctrl + +`) en cualquier momento durante la reproducción; `play.py` ajusta la grilla automáticamente y actualiza la caché para el nuevo tamaño.
- Si al redimensionar la ventana algún frame tarda más en re-codificarse, el reproductor salta los frames atrasados para mantener el tiempo real.
