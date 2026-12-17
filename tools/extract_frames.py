#!/usr/bin/env python3
"""Kareleri çıkarır.
  analysis/frames/all/       tüm kareler (veya --every N ile seyreltilmiş)
  analysis/frames/keyframes/ sahne değişim kareleri + her sahnenin orta karesi
  analysis/frames/contact_sheet.jpg  genel bakış
"""
import argparse, json, os, subprocess
from _common import require, video_info, ROOT

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--every", type=int, default=1, help="her N karede bir (varsayılan 1 = hepsi)")
ap.add_argument("--max-width", type=int, default=960)
ap.add_argument("--scene-threshold", type=float, default=0.3)
a = ap.parse_args()
require("ffmpeg")

base = os.path.join(ROOT, "analysis/frames")
alld, keyd = os.path.join(base, "all"), os.path.join(base, "keyframes")
os.makedirs(alld, exist_ok=True); os.makedirs(keyd, exist_ok=True)
vi = video_info(a.video)
scale = f"scale='min({a.max_width},iw)':-2"

sel = f"select='not(mod(n\\,{a.every}))'," if a.every > 1 else ""
# frame_pts ile dosya adı = gerçek kare numarası
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vf", sel + scale,
                "-vsync", "0", "-frame_pts", "1", os.path.join(alld, "f_%06d.png")], check=True)

subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vf",
                f"select='eq(n\\,0)+gt(scene\\,{a.scene_threshold})',{scale}",
                "-vsync", "0", "-frame_pts", "1", os.path.join(keyd, "k_%06d.png")], check=True)

# shots.json varsa her sahnenin orta karesini de ekle
shots_p = os.path.join(ROOT, "analysis/shots.json")
if os.path.exists(shots_p):
    shots = json.load(open(shots_p)).get("shots", [])
    for s in shots:
        mid = (s["start_frame"] + s["end_frame"]) // 2
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vf",
                        f"select='eq(n\\,{mid})',{scale}", "-vsync", "0", "-frames:v", "1",
                        os.path.join(keyd, f"mid_{s['id']}_{mid:06d}.png")], check=True)

n = max(1, int(vi["duration_s"] * vi["fps"] / 36))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vf",
                f"select='not(mod(n\\,{n}))',scale=320:-2,tile=6x6", "-frames:v", "1",
                os.path.join(base, "contact_sheet.jpg")], check=True)
print(f"kareler: {len(os.listdir(alld))} | keyframes: {len(os.listdir(keyd))} | contact_sheet.jpg (her {n} karede bir)")
