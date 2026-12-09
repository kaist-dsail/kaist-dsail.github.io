#!/usr/bin/env python3
"""Shrink activity photos in place for the website.

Both /photo and the gallery pages show photos in a two-column grid with no
full-size view, so every photo (cover and detail) only needs ~1600px.

    python3 scripts/resize.py images/activity/cikm2611.jpg images/activity/cikm2611/*

.jpg/.jpeg files are overwritten; .png files are saved as .jpg and the .png removed.
"""
from pathlib import Path
from PIL import Image, ImageOps
import argparse
import os
import sys
import tempfile

def resize_in_place(path: Path, max_side: int, quality: int, backup: bool) -> None:
    if not path.exists():
        print(f"[skip] not found: {path}", file=sys.stderr)
        return
    suffix = path.suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png"}:
        print(f"[skip] not a jpg/jpeg/png: {path}", file=sys.stderr)
        return
    out = path.with_suffix(".jpg") if suffix == ".png" else path
    if out != path and out.exists():
        print(f"[skip] {out.name} already exists, not overwriting: {path}", file=sys.stderr)
        return

    # Optional backup (only once)
    if backup:
        bak = path.with_suffix(path.suffix + ".bak")
        if not bak.exists():
            bak.write_bytes(path.read_bytes())
            print(f"[bak]  {bak.name}")

    with Image.open(path) as im:
        # Apply the EXIF rotation, since the saved file drops the EXIF tag
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size

        if max(w, h) > max_side:
            scale = max_side / float(max(w, h))
            new_size = (int(w * scale), int(h * scale))
            im = im.resize(new_size, Image.Resampling.LANCZOS)

        # Write to a temp file in the SAME directory, then replace atomically
        tmp_fd, tmp_name = tempfile.mkstemp(prefix=out.stem + "_", suffix=".jpg", dir=str(out.parent))
        os.close(tmp_fd)
        tmp_path = Path(tmp_name)

        try:
            im.save(
                tmp_path,
                format="JPEG",
                quality=quality,
                optimize=True,
                progressive=True,
            )
            tmp_path.chmod(0o644)
            tmp_path.replace(out)  # atomic replace on same filesystem
        finally:
            # If something failed before replace, clean up tmp
            if tmp_path.exists() and tmp_path != out:
                try:
                    tmp_path.unlink()
                except OSError:
                    pass

    if out != path:
        path.unlink()
        print(f"[ok] {path.name} -> {out.name}: {w}x{h} -> {im.size[0]}x{im.size[1]}")
    else:
        print(f"[ok] {path.name}: {w}x{h} -> {im.size[0]}x{im.size[1]} (overwritten)")

def main():
    ap = argparse.ArgumentParser(description="Resize/compress activity photos in place (PNG -> JPG).")
    ap.add_argument("images", nargs="+", help="Input image files (e.g., a.jpg b.png)")
    ap.add_argument("--max-side", type=int, default=1600, help="Max pixels for the longest side")
    ap.add_argument("--quality", type=int, default=75, help="JPEG quality (1-95)")
    ap.add_argument("--backup", action="store_true", help="Create a .bak backup next to each image")
    args = ap.parse_args()

    for img in args.images:
        resize_in_place(Path(img), args.max_side, args.quality, args.backup)

if __name__ == "__main__":
    main()
