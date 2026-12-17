#!/usr/bin/env python3
"""Sahne kesimlerini ölçer → analysis/shots.json
Yöntem: küçültülmüş gri karelerde ardışık mutlak fark + histogram farkı;
eşik = medyan + k * MAD (uyarlanabilir). Dissolve adayları ayrıca işaretlenir.
"""
import argparse
import numpy as np
from _common import read_gray_frames, write_json, cut_scores, detect_cuts

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("-k", type=float, default=8.0, help="MAD çarpanı (yüksek = daha az kesim)")
ap.add_argument("--floor", type=float, default=0.12, help="mutlak minimum kesim skoru")
ap.add_argument("--local-ratio", type=float, default=3.0, help="skor / yerel ortalama (±12 kare) minimumu")
ap.add_argument("--min-shot", type=int, default=6, help="min sahne uzunluğu (kare)")
ap.add_argument("-o", "--out", default="analysis/shots.json")
a = ap.parse_args()

frames, vi = read_gray_frames(a.video)
fps = vi["fps"]
score = cut_scores(frames)
cuts, thr = detect_cuts(score, a.k, a.floor, a.local_ratio, a.min_shot)

# dissolve adayı: 6+ kare boyunca eşiğin yarısı üstünde, tek tepe yok
dissolves, run_start = [], None
for i, s in enumerate(score):
    if thr * 0.35 < s <= thr:
        run_start = i if run_start is None else run_start
    else:
        if run_start is not None and i - run_start >= 6:
            dissolves.append({"start_frame": run_start + 1, "end_frame": i, "confidence": "inferred_low"})
        run_start = None

n = len(frames)
bounds = [0] + cuts + [n]
shots = []
for idx in range(len(bounds) - 1):
    s, e = bounds[idx], bounds[idx + 1] - 1
    shots.append({"id": f"SHOT-{idx + 1:03d}", "start_frame": s, "end_frame": e,
                  "start_s": round(s / fps, 4), "end_s": round((e + 1) / fps, 4),
                  "duration_frames": e - s + 1, "duration_s": round((e - s + 1) / fps, 4),
                  "cut_score": None if idx == 0 else round(float(score[s - 1]), 4)})
durs = np.array([x["duration_s"] for x in shots])
write_json(a.out, {
    "status": "measured", "source": a.video, "fps": fps, "frame_count": n,
    "method": {"metric": "0.5*norm_absdiff + 0.5*hist_L1", "threshold": round(float(thr), 4), "k": a.k,
               "floor": a.floor, "local_ratio": a.local_ratio},
    "stats": {"shot_count": len(shots), "mean_s": round(float(durs.mean()), 3),
              "median_s": round(float(np.median(durs)), 3), "std_s": round(float(durs.std()), 3),
              "cuts_per_minute": round(len(cuts) / (n / fps / 60), 2) if n else 0},
    "shots": shots, "dissolve_candidates": dissolves,
    "per_frame_score": [round(float(x), 4) for x in score],
})
