#!/usr/bin/env python3
"""
Manu - LIVE pixel-by-pixel drawing animation (pure Python / Tkinter).

Run on Windows (keep recreate_pixel.py in the same folder):
    python live_animation.py
    python live_animation.py --full          # full wide photo, row by row
    python live_animation.py --seconds 20    # slower drawing
    python live_animation.py --cols 64       # chunkier pixels

Controls:
    Space  pause / resume      R  restart
    + / -  faster / slower     Esc  quit
    Buttons and the speed slider work too.

No package needed: Tkinter ships with Python on Windows.
"""
import argparse
import os
import sys
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recreate_pixel as rp  # pixel data + decoder from the first script

CROP = (737, 0, 1168, 915)   # portrait crop around the subject
BG = "#161616"
FG = "#f5f5f5"
ACCENT = "#2ee6a8"


def pixel_art_cells(source, cols=120, crop=CROP, quantize=16):
    """Average each block of the crop into one pixel-art cell colour."""
    left, top, right, bottom = crop
    crop_w, crop_h = right - left, bottom - top
    rows = max(1, round(cols * crop_h / crop_w))
    cells = []
    for cy in range(rows):
        y0 = top + cy * crop_h // rows
        y1 = max(y0 + 1, top + (cy + 1) * crop_h // rows)
        for cx in range(cols):
            x0 = left + cx * crop_w // cols
            x1 = max(x0 + 1, left + (cx + 1) * crop_w // cols)
            r = g = b = n = 0
            for y in range(y0, y1):
                base = (y * rp.WIDTH + x0) * 4
                for x in range(x0, x1):
                    s = base + (x - x0) * 4
                    r += source[s]; g += source[s + 1]; b += source[s + 2]; n += 1
            snap = lambda v: min(255, round((v // n) / quantize) * quantize)
            cells.append("#%02x%02x%02x" % (snap(r), snap(g), snap(b)))
    return cols, rows, cells


def full_photo_rows(source, step=2):
    """Real photo pixels, sampled every `step` px so it fits the screen."""
    rows = []
    for y in range(0, rp.HEIGHT, step):
        row = []
        base = y * rp.WIDTH * 4
        for x in range(0, rp.WIDTH, step):
            s = base + x * 4
            row.append("#%02x%02x%02x" % (source[s], source[s + 1], source[s + 2]))
        rows.append(row)
    return len(rows[0]), len(rows), rows


class LivePixelApp:
    def __init__(self, root, source, mode="pixel", cols=120, seconds=14.0):
        self.root = root
        self.source = source
        self.mode = mode
        self.cols = cols
        self.seconds = max(2.0, seconds)
        self.speed = 1.0
        self.paused = False
        self.index = 0          # cells (pixel mode) or rows (full mode) drawn
        self.total = 0
        self.after_id = None
        root.title("Manu - Live Pixel Drawing")
        root.configure(bg=BG)
        root.bind("<space>", lambda e: self.toggle_pause())
        root.bind("r", lambda e: self.restart())
        root.bind("R", lambda e: self.restart())
        root.bind("<Escape>", lambda e: root.destroy())
        root.bind("+", lambda e: self.set_speed(self.speed * 1.5))
        root.bind("-", lambda e: self.set_speed(self.speed / 1.5))
        self.build()

    # ---------- layout ----------
    def build(self):
        for w in self.root.winfo_children():
            w.destroy()
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.index = 0
        self.paused = False

        if self.mode == "pixel":
            self.grid_w, self.grid_h, self.cells = pixel_art_cells(
                self.source, cols=self.cols)
            screen_h = self.root.winfo_screenheight()
            self.scale = max(1, min(4, (screen_h - 240) // self.grid_h))
            self.total = self.grid_w * self.grid_h
            title = "Drawing pixel by pixel..."
        else:
            self.grid_w, self.grid_h, self.photo_rows = full_photo_rows(self.source)
            self.scale = 1
            self.total = self.grid_h
            title = "Drawing the full photo, row by row..."

        img_w, img_h = self.grid_w * self.scale, self.grid_h * self.scale

        self.title_label = tk.Label(self.root, text=title, bg=BG, fg=FG,
                                    font=("Segoe UI", 14, "bold"))
        self.title_label.pack(pady=(12, 2))
        self.status = tk.Label(self.root, text="", bg=BG, fg=ACCENT,
                               font=("Segoe UI", 11))
        self.status.pack(pady=(0, 8))

        self.canvas = tk.Canvas(self.root, width=img_w, height=img_h,
                                bg="#202020", highlightthickness=2,
                                highlightbackground="#333333")
        self.canvas.pack(padx=16)
        self.photo = tk.PhotoImage(width=img_w, height=img_h)
        # blank dark canvas first, pixels appear on top of it
        self.photo.put("#202020", to=(0, 0, img_w, img_h))
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo)
        self.cursor = self.canvas.create_rectangle(
            0, 0, self.scale, self.scale, outline=ACCENT, width=2)

        self.progress = ttk.Progressbar(self.root, length=img_w, maximum=100)
        self.progress.pack(pady=10)

        bar = tk.Frame(self.root, bg=BG)
        bar.pack(pady=(0, 14))
        self.pause_btn = tk.Button(bar, text="Pause (Space)", width=14,
                                   command=self.toggle_pause)
        self.pause_btn.pack(side="left", padx=4)
        tk.Button(bar, text="Restart (R)", width=12,
                  command=self.restart).pack(side="left", padx=4)
        other = "Full Photo" if self.mode == "pixel" else "Pixel Art"
        tk.Button(bar, text=other, width=12,
                  command=self.toggle_mode).pack(side="left", padx=4)
        tk.Label(bar, text="Speed", bg=BG, fg=FG).pack(side="left", padx=(10, 2))
        self.speed_scale = tk.Scale(bar, from_=0.25, to=4.0, resolution=0.25,
                                    orient="horizontal", length=110, bg=BG,
                                    fg=FG, highlightthickness=0,
                                    command=lambda v: self.set_speed(float(v),
                                                                     from_slider=True))
        self.speed_scale.set(1.0)
        self.speed_scale.pack(side="left")

        self.root.update_idletasks()
        self.tick()

    # ---------- drawing ----------
    def batch_size(self):
        # ~30 fps; finish in roughly self.seconds at 1x speed
        base = self.total / (self.seconds * 30)
        return max(1, round(base * self.speed))

    def draw_pixel_batch(self, count):
        end = min(self.total, self.index + count)
        i = self.index
        while i < end:
            cy, cx = divmod(i, self.grid_w)
            row_end = min(end, (cy + 1) * self.grid_w)
            segment = self.cells[i:row_end]
            # expand each cell to scale x scale output pixels
            expanded = []
            for colour in segment:
                expanded.extend([colour] * self.scale)
            row_text = "{" + " ".join(expanded) + "}"
            for dy in range(self.scale):
                self.photo.put(row_text, to=(cx * self.scale,
                                             cy * self.scale + dy))
            i = row_end
        self.index = end
        if self.index < self.total:
            cy, cx = divmod(self.index, self.grid_w)
            x, y = cx * self.scale, cy * self.scale
            self.canvas.coords(self.cursor, x - 1, y - 1,
                               x + self.scale + 1, y + self.scale + 1)
            self.canvas.tag_raise(self.cursor)

    def draw_photo_batch(self, count):
        end = min(self.total, self.index + count)
        for y in range(self.index, end):
            self.photo.put("{" + " ".join(self.photo_rows[y]) + "}", to=(0, y))
        self.index = end
        if self.index < self.total:
            self.canvas.coords(self.cursor, 0, self.index,
                               self.grid_w, self.index + 2)
            self.canvas.tag_raise(self.cursor)

    def tick(self):
        if not self.paused and self.index < self.total:
            if self.mode == "pixel":
                self.draw_pixel_batch(self.batch_size())
            else:
                self.draw_photo_batch(self.batch_size())
            pct = self.index * 100 // self.total
            unit = "pixels" if self.mode == "pixel" else "rows"
            self.status.config(
                text=f"{self.index:,} / {self.total:,} {unit}  -  {pct}%")
            self.progress["value"] = pct
            if self.index >= self.total:
                self.canvas.delete(self.cursor)
                self.title_label.config(text="Done - full image drawn live")
                self.status.config(text=f"{self.total:,} {unit} drawn  -  100%")
                self.progress["value"] = 100
        self.after_id = self.root.after(33, self.tick)

    # ---------- controls ----------
    def toggle_pause(self):
        self.paused = not self.paused
        self.pause_btn.config(text="Resume (Space)" if self.paused
                              else "Pause (Space)")

    def restart(self):
        self.build()

    def toggle_mode(self):
        self.mode = "full" if self.mode == "pixel" else "pixel"
        self.build()

    def set_speed(self, value, from_slider=False):
        self.speed = max(0.25, min(4.0, value))
        if not from_slider and hasattr(self, "speed_scale"):
            self.speed_scale.set(self.speed)


def self_test():
    source = rp.decode_pixels()
    cols, rows, cells = pixel_art_cells(source, cols=120)
    assert (cols, rows, len(cells)) == (120, 255, 30600), (cols, rows, len(cells))
    assert all(c.startswith("#") and len(c) == 7 for c in cells[:500])
    w, h, photo_rows = full_photo_rows(source)
    assert (w, h) == (959, 458), (w, h)
    print(f"self-test OK: pixel-art {cols}x{rows}={len(cells):,} cells, "
          f"full photo {w}x{h} rows ready")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Live pixel-by-pixel drawing")
    ap.add_argument("--full", action="store_true",
                    help="start with the full wide photo instead of pixel art")
    ap.add_argument("--cols", type=int, default=120)
    ap.add_argument("--seconds", type=float, default=14.0,
                    help="approx drawing time at 1x speed (default 14)")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--auto-close", type=int, default=0,
                    help="close the window after N ms (for testing)")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    source = rp.decode_pixels()
    root = tk.Tk()
    LivePixelApp(root, source, mode="full" if args.full else "pixel",
                 cols=args.cols, seconds=args.seconds)
    if args.auto_close:
        root.after(args.auto_close, root.destroy)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
