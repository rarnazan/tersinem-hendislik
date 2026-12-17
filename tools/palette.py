#!/usr/bin/env python3
"""Renk paleti ve luma istatistikleri → analysis/palette.json
k-means (numpy) ile baskın renkler ve alan oranları; kare başına ve global.
"""
import argparse, glob, os
import numpy as np
from PIL import Image
from _common import write_json

ap = argparse.ArgumentParser()
ap.add_argument("frames_dir", nargs="?", default="analysis/frames/keyframes")
ap.add_argument("-k", type=int, default=8)
ap.add_argument("--luma", action="store_true", help="luma histogramlarını da yaz")
ap.add_argument("-o", "--out", default="analysis/palette.json")
a = ap.parse_args()


def kmeans(px, k, iters=20, seed=0):
    rng = np.random.default_rng(seed)
    c = px[rng.choice(len(px), k, replace=False)].astype(np.float32)
    for _ in range(iters):
        d = ((px[:, None, :] - c[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            m = px[lab == j]
            if len(m):
                c[j] = m.mean(0)
    return c, np.bincount(lab, minlength=k) / len(lab)


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c)


files = sorted(glob.glob(os.path.join(a.frames_dir, "*.png")) + glob.glob(os.path.join(a.frames_dir, "*.jpg")))
if not files:
    raise SystemExit(f"HATA: {a.frames_dir} içinde kare yok")
per_frame, pool = [], []
for f in files:
    im = np.asarray(Image.open(f).convert("RGB").resize((96, 54)), dtype=np.float32).reshape(-1, 3)
    pool.append(im[::4])
    c, w = kmeans(im, min(a.k, 6))
    luma = 0.2126 * im[:, 0] + 0.7152 * im[:, 1] + 0.0722 * im[:, 2]
    entry = {"frame": os.path.basename(f),
             "colors": [{"hex": hexc(cc), "ratio": round(float(ww), 4)} for cc, ww in sorted(zip(c, w), key=lambda t: -t[1])],
             "luma_mean": round(float(luma.mean()), 2), "luma_std": round(float(luma.std()), 2),
             "saturation_mean": round(float((im.max(1) - im.min(1)).mean() / 255), 4)}
    if a.luma:
        entry["luma_hist16"] = np.histogram(luma, bins=16, range=(0, 255))[0].tolist()
    per_frame.append(entry)

allpx = np.concatenate(pool)
c, w = kmeans(allpx, a.k)
write_json(a.out, {
    "status": "measured", "frames_dir": a.frames_dir, "frame_count": len(files),
    "global_palette": [{"hex": hexc(cc), "rgb": [int(v) for v in cc], "ratio": round(float(ww), 4)}
                       for cc, ww in sorted(zip(c, w), key=lambda t: -t[1])],
    "per_frame": per_frame,
})
