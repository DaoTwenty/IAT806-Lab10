"""Packs the rendered frames into the files the sketch loads.

  python pack.py FRAMES PROPS BACKGROUNDS ASSETS
"""
import glob
import os
import sys

from PIL import Image

frames, props, bgs, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
for kind in ("brave", "timid", "fiber", "unicorn"):
    fs = [f"{frames}/{kind}-{ex}-{i:02d}.png" for ex in ("calm", "strain", "panic") for i in range(16)]
    if not all(map(os.path.exists, fs)):
        print("not ready:", kind)
        continue
    s = Image.open(fs[0]).width
    sheet = Image.new("RGBA", (s * 16, s * 3))
    for n, f in enumerate(fs):
        sheet.paste(Image.open(f).convert("RGBA"), (n % 16 * s, n // 16 * s))
    sheet.save(f"{out}/{kind}.webp", quality=86, method=6)
for f in glob.glob(props + "/*.png"):
    Image.open(f).save(f"{out}/{os.path.basename(f)[:-4]}.webp", quality=90, method=6)
for f in glob.glob(bgs + "/*.png"):
    Image.open(f).convert("RGB").save(f"{out}/{os.path.basename(f)[:-4]}.jpg", quality=86, optimize=True, progressive=True)
