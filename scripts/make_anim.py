# Copyright (c) 2026 Pouya Shaeri. All rights reserved. See LICENSE.
"""Assemble recorded PNG frames into one looping animated WebP.  usage: make_anim.py <framesDir> <out.webp> [width] [fps]"""
import sys, glob
from PIL import Image

frames_dir, out = sys.argv[1], sys.argv[2]
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
fps = int(sys.argv[4]) if len(sys.argv) > 4 else 12
files = sorted(glob.glob(f"{frames_dir}/f*.png"))
if not files:
    sys.exit("no frames found")
imgs = []
for f in files:
    im = Image.open(f).convert("RGB")
    imgs.append(im.resize((width, round(im.height * width / im.width)), Image.LANCZOS))
import os
LIMIT = 4.6 * 1024 * 1024      # GitHub's image proxy gives up near 5 MB: step the quality down until the file fits
for q in (88, 84, 80, 76, 72, 68, 64):
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=int(1000 / fps), loop=0, quality=q, method=4)
    if os.path.getsize(out) <= LIMIT:
        break
print(f"{out}: {len(imgs)} frames, quality {q}, {round(os.path.getsize(out) / 1024)} KB")
