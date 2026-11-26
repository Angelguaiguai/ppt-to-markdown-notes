#!/usr/bin/env python3
"""Extract slide text with slidep, render every slide, and build a contact sheet.

Usage:
    python extract_ppt.py "<ppt path>" "<temp workdir, e.g. md/temp/ch9>"

What it does:
  1. Runs `slidep inspect <ppt> --out <workdir>/inspect` to get slides.md
  2. Detects page count and the inspect coordinate basis from slides.md header
  3. Renders all pages with `slidep screenshot` to <workdir>/slides/slide_NN.png
  4. Detects the actual render size with PIL and computes the scale factor
  5. Generates <workdir>/contact.png (5-column thumbnail overview)

Prints a JSON summary at the end. Requires `slidep` on PATH and Pillow.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def run(cmd):
    print("[run]", " ".join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], check=False)


def detect_page_count(slides_md):
    text = slides_md.read_text(encoding="utf-8", errors="replace")
    pages = [int(m) for m in re.findall(r"^##\s*第\s*(\d+)\s*页", text, re.M)]
    return max(pages) if pages else 0


def detect_basis(slides_md):
    """Parse the coordinate basis from the header, e.g. '页面右下为 960,720'."""
    text = slides_md.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"页面右下为\s*(\d+)\s*[,，]\s*(\d+)", text)
    if m:
        return [int(m.group(1)), int(m.group(2))]
    return None


def make_contact(slide_dir, out_path, cols=5, thumb_w=300):
    files = sorted(Path(slide_dir).glob("slide_*.png"))
    if not files:
        return None
    with Image.open(files[0]) as im:
        w, h = im.size
    th = max(1, round(thumb_w * h / w))
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb_w, rows * th), "white")
    draw = ImageDraw.Draw(sheet)
    for k, f in enumerate(files):
        with Image.open(f) as im:
            im = im.convert("RGB")
            im.thumbnail((thumb_w - 6, th - 20))
            x = (k % cols) * thumb_w + 3
            y = (k // cols) * th + 18
            sheet.paste(im, (x, y))
            draw.text((x, y - 15), f"p{k + 1}", fill="red")
    sheet.save(out_path)
    return out_path


def main():
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    ppt = Path(sys.argv[1]).resolve()
    workdir = Path(sys.argv[2]).resolve()
    if not ppt.is_file():
        sys.exit(f"PPT not found: {ppt}")
    inspect_dir = workdir / "inspect"
    slides_dir = workdir / "slides"
    inspect_dir.mkdir(parents=True, exist_ok=True)
    slides_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: inspect
    ret = run(["slidep", "inspect", ppt, "--out", inspect_dir])
    if ret.returncode != 0:
        sys.exit(f"slidep inspect failed with code {ret.returncode}")
    slides_md = inspect_dir / "slides.md"
    if not slides_md.is_file():
        sys.exit(f"slides.md not produced: {slides_md}")

    pages = detect_page_count(slides_md)
    basis = detect_basis(slides_md)
    if pages <= 0:
        sys.exit("Could not detect page count from slides.md")
    print(f"[info] pages={pages}, inspect_basis={basis}")

    # Step 2: render all pages
    for i in range(pages):
        out = slides_dir / f"slide_{i + 1:02d}.png"
        if out.is_file():
            continue
        ret = run(["slidep", "screenshot", ppt, "--page-index", str(i), "--out", out])
        if ret.returncode != 0:
            print(f"[warn] render failed for page {i + 1}", file=sys.stderr)

    rendered = len(list(slides_dir.glob("slide_*.png")))
    render_size = None
    scale = None
    first = slides_dir / "slide_01.png"
    if first.is_file():
        with Image.open(first) as im:
            render_size = list(im.size)
        if basis:
            scale = [round(render_size[0] / basis[0], 4), round(render_size[1] / basis[1], 4)]

    # Step 3: contact sheet
    contact = make_contact(slides_dir, workdir / "contact.png")

    summary = {
        "ppt": str(ppt),
        "pages": pages,
        "inspect_basis": basis,
        "render_size": render_size,
        "scale": scale,
        "rendered": rendered,
        "contact": str(contact) if contact else None,
    }
    print("[SUMMARY] " + json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
