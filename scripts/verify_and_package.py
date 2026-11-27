#!/usr/bin/env python3
"""Validate a note-style Markdown file and build a Yuque-importable ZIP.

Usage:
    python verify_and_package.py "<md file>" "<images dir>" [--zip <zip path>] [--count N]

Checks:
  1. Every ![]() image reference resolves to an existing file
  2. No "## 第 N 页" page-heading remains
  3. `$` delimiters are paired (even count)
  4. ``` code fences are paired (even count)
  5. No bare < or > inside math (Yuque escapes them to &lt;/&gt; and breaks KaTeX;
     use \\lt / \\gt instead)
  6. Optional: expected number of images in the ZIP (--count)

The ZIP places the .md file at the root and all images under <images dir name>/,
which is the layout Yuque needs to import local images correctly.
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path


def validate(md_path, images_dir):
    text = md_path.read_text(encoding="utf-8")
    refs = re.findall(r"!\[.*?\]\((.*?)\)", text)
    base = md_path.parent
    missing = []
    for ref in refs:
        # refs use forward slashes; resolve relative to md directory
        target = base / ref.replace("/", "/")
        if not target.is_file():
            missing.append(ref)
    page_headings = re.findall(r"^##\s*第\s*\d+\s*页", text, re.M)
    dollars = text.count("$")
    fences = text.count("```")
    # Yuque escapes < > into HTML entities even inside $...$, which breaks KaTeX.
    # Detect bare comparison chars inside math bodies; they must be \\lt / \\gt.
    math_bare_angle = []
    for m in re.finditer(r"\$\$?(.*?)\$\$?", text, re.S):
        if "<" in m.group(1) or ">" in m.group(1):
            math_bare_angle.append(m.group(1)[:60].replace("\n", "\\n"))
    return {
        "image_refs": len(refs),
        "missing": missing,
        "page_headings": len(page_headings),
        "dollars": dollars,
        "dollar_pairs_ok": dollars % 2 == 0,
        "fences": fences,
        "fence_pairs_ok": fences % 2 == 0,
        "math_bare_angle": math_bare_angle,
        "math_angle_ok": not math_bare_angle,
    }


def build_zip(md_path, images_dir, zip_path):
    img_files = sorted(p for p in images_dir.rglob("*") if p.is_file())
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(md_path, arcname=md_path.name)
        for f in img_files:
            z.write(f, arcname=f"{images_dir.name}/{f.name}")
    with zipfile.ZipFile(zip_path) as z:
        entries = z.namelist()
    return {
        "zip": str(zip_path),
        "entries": len(entries),
        "size_mb": round(zip_path.stat().st_size / 1024 / 1024, 2),
        "ok": md_path.name in entries and all(
            f"{images_dir.name}/{f.name}" in entries for f in img_files
        ),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("md")
    ap.add_argument("images_dir")
    ap.add_argument("--zip", default=None)
    ap.add_argument("--count", type=int, default=None)
    args = ap.parse_args()

    md_path = Path(args.md).resolve()
    images_dir = Path(args.images_dir).resolve()
    if not md_path.is_file():
        sys.exit(f"MD file not found: {md_path}")
    if not images_dir.is_dir():
        sys.exit(f"Images dir not found: {images_dir}")

    result = validate(md_path, images_dir)
    for k, v in result.items():
        print(f"{k}: {v}")

    ok = (
        not result["missing"]
        and result["page_headings"] == 0
        and result["dollar_pairs_ok"]
        and result["fence_pairs_ok"]
        and result["math_angle_ok"]
    )
    print(f"[validation] {'PASS' if ok else 'FAIL'}")
    if not ok:
        sys.exit(1)

    if args.zip:
        zip_path = Path(args.zip).resolve()
        zr = build_zip(md_path, images_dir, zip_path)
        for k, v in zr.items():
            print(f"{k}: {v}")
        if args.count is not None:
            n_img = len(list(images_dir.rglob("*")))
            print(f"[count check] images={n_img}, expected={args.count}, "
                  f"{'PASS' if n_img == args.count else 'FAIL'}")


if __name__ == "__main__":
    main()
