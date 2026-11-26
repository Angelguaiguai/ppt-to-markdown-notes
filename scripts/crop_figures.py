#!/usr/bin/env python3
"""Crop figure regions from rendered slides and build a preview sheet.

Usage:
    python crop_figures.py "<slides dir>" "<images out dir>" <crops.json> [--preview <path>]

crops.json format (boxes are in RENDERED image pixels, e.g. 1920x1080):
    {
      "fig01.png": {"page": 7, "box": [340, 380, 1520, 930]},
      "fig02.png": {"page": 11, "box": [320, 440, 1300, 960]}
    }

`page` is 1-based (slide_07.png -> page 7). `box` is [left, top, right, bottom].
Outputs the cropped PNGs to <images out dir> and a preview contact sheet
(default <images out dir>/preview.png). Requires Pillow.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def build_preview(image_dir, files, preview_path, cols=2, cell_w=460, cell_h=300):
    if not files:
        return
    rows = (len(files) + cols - 1) // cols
    cell = cell_h + 34
    sheet = Image.new("RGB", (cols * cell_w, rows * cell), "white")
    draw = ImageDraw.Draw(sheet)
    for k, name in enumerate(files):
        with Image.open(image_dir / name) as im:
            im = im.convert("RGB")
            im.thumbnail((cell_w - 12, cell_h - 12))
            x = (k % cols) * cell_w + 6
            y = (k // cols) * cell + 28
            sheet.paste(im, (x, y))
            draw.text((x, y - 18), name, fill="red")
    sheet.save(preview_path)


def main():
    args = sys.argv[1:]
    preview = None
    if "--preview" in args:
        idx = args.index("--preview")
        preview = Path(args[idx + 1]).resolve()
        del args[idx:idx + 2]
    if len(args) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)

    slides_dir = Path(args[0]).resolve()
    out_dir = Path(args[1]).resolve()
    config_path = Path(args[2]).resolve()
    if not slides_dir.is_dir():
        sys.exit(f"Slides dir not found: {slides_dir}")
    if not config_path.is_file():
        sys.exit(f"Crops config not found: {config_path}")

    crops = json.loads(config_path.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, spec in crops.items():
        page = int(spec["page"])
        box = [int(v) for v in spec["box"]]
        if len(box) != 4:
            sys.exit(f"Bad box for {name}: {box}")
        src = slides_dir / f"slide_{page:02d}.png"
        if not src.is_file():
            print(f"[warn] missing slide: {src}", file=sys.stderr)
            continue
        with Image.open(src) as im:
            crop = im.convert("RGB").crop(tuple(box))
        crop.save(out_dir / name)
        written.append(name)
        print(f"[crop] {name} <- p{page:02d} box={box} size={crop.size}")

    preview = preview or (out_dir / "preview.png")
    build_preview(out_dir, written, preview)
    print(f"[preview] {preview}")
    print(f"[done] {len(written)} images written to {out_dir}")


if __name__ == "__main__":
    main()
