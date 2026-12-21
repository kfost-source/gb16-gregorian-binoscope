"""crop_views.py -- trim the white border (and FreeCAD's navigation cube) from the pictures in cad/out/views."""
import os
import sys

import numpy as np
from PIL import Image

d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "views")
for f in sorted(os.listdir(d)):
    if not f.lower().endswith(".png"):
        continue
    p = os.path.join(d, f)
    im = Image.open(p).convert("RGB")
    a = np.asarray(im).copy()
    h, w, _ = a.shape
    a[: int(h * 0.14), int(w * 0.90):] = 255                      # navigation cube, top right
    ink = (a < 245).any(axis=2)
    ys, xs = np.where(ink)
    if len(xs) == 0:
        continue
    pad = 24
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, w), min(ys.max() + pad, h))
    Image.fromarray(a).crop(box).save(p)
    print(f, "->", box[2] - box[0], "x", box[3] - box[1])
