# Python Live Pixel Drawing

Recreate an image pixel by pixel in pure Python — then watch it draw
itself live, one pixel at a time, in a Tkinter window.

![Live pixel drawing animation](live_pixel_animation.gif)

No third-party packages. Everything runs on the Python standard library
(`tkinter`, `zlib`, `struct`, `base64`), so it works on a plain Windows
Python install with nothing to `pip install`.

## Quick start

Live animation (pixels draw in front of your eyes):

```bat
python live_animation.py
```

Or double-click `run_windows_live.bat`. Keep `recreate_pixel.py` in the
same folder — it holds the pixel data.

Recreate the still images:

```bat
python recreate_pixel.py
```

## What you get

| File | What it is |
| --- | --- |
| `live_animation.py` | Live Tkinter animation: 30,600 pixel-art pixels drawn one by one with a cursor, counter and progress bar |
| `recreate_pixel.py` | Draws the full 1918x915 image one pixel at a time (1,754,970 pixels) and writes the PNG with only the stdlib |
| `recreated.png` | Full-size recreation, pixel-identical to the original (SHA-256 verified) |
| `pixel_art.png` | Portrait pixel art, 120x255 cells (720x1530) |
| `pixel_art_64.png` / `pixel_art_192.png` | Chunkier / finer pixel-art versions |
| `pixel_art_full.png` | Pixel art of the whole wide frame |
| `live_pixel_animation.mp4` / `.gif` | Recorded preview of the live animation (720x1280, 11s) |
| `live_preview_contact.png` | Animation frames at 11% / 38% / 72% / 100% |

![Animation progress](live_preview_contact.png)

## Live animation controls

- **Space** — pause / resume
- **R** — restart
- **+ / -** and the speed slider — 0.25x to 4x
- **Full Photo** button — the whole wide photo draws row by row with
  real photo pixels instead of pixel art
- **Esc** — quit

Options:

```bat
python live_animation.py --full          :: start in full-photo mode
python live_animation.py --seconds 20    :: slower drawing
python live_animation.py --cols 64       :: chunkier pixels
python live_animation.py --self-test     :: verify pixel data, no window
```

Pixel-art options:

```bat
python recreate_pixel.py --pixel-art-only --cols 64 --scale 10
python recreate_pixel.py --pixel-art-only --full-pixel-art --cols 240 --scale 6
```

## How it works

1. The original image's RGBA pixel bytes are stored inside
   `recreate_pixel.py` as zlib-compressed base85 text.
2. `recreate_pixel.py` decodes them, copies every pixel (R, G, B, A)
   one by one into a new canvas, verifies the SHA-256 of the pixel
   bytes (`f845e13a...c28be`), and writes a PNG using only `zlib` and
   `struct` — no image library.
3. For pixel art, each cell colour is the average of its source block,
   snapped to a 16-step palette, then drawn as a square block.
4. `live_animation.py` reuses the same pixel data and paints the cells
   into a Tkinter `PhotoImage` in small batches (~30 fps), so the
   portrait appears pixel by pixel with a highlighted cursor on the
   current pixel. Full-photo mode paints real photo rows the same way.

## Verification

- Recreated image is pixel-identical to the original:
  SHA-256 of RGBA bytes
  `f845e13a4a5632a1419601adf1b22c910f99484b75ec21cfdb95757a1dcc28be`
- `python live_animation.py --self-test` — pixel-art grid 120x255 =
  30,600 cells, full-photo rows 959x458 ready
- Live window smoke-tested in both modes (opens, draws, closes cleanly)
- Fresh-unzip run verified

## License

MIT — see [LICENSE](LICENSE).
