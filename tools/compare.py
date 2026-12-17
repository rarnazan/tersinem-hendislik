#!/usr/bin/env python3
"""Referans ↔ yeniden üretim karşılaştırması → validation/metrics.json
Yalnızca ölçülen metrikler (O-7):
  - süre / FPS / çözünürlük farkı
  - SSIM ve PSNR (ffmpeg, çıktı referans boyutuna ölçeklenir), sahne bazında da
  - kesim zamanı eşleşmesi (±tolerans kare)
  - hareket enerjisi korelasyonu (zamanlama/ritim benzerliği)
  - global palet mesafesi (eşleştirilmiş ortalama ΔRGB)
Önceki çalıştırma varsa history'e eklenir ve iyileşme hesaplanır.
"""
import argparse, json, os, re, subprocess
import numpy as np
from _common import video_info, read_gray_frames, write_json, require, ROOT, cut_scores, detect_cuts

ap = argparse.ArgumentParser()
ap.add_argument("reference")
ap.add_argument("output")
ap.add_argument("--cut-tolerance", type=int, default=2)
ap.add_argument("-o", "--out", default="validation/metrics.json")
a = ap.parse_args()
require("ffmpeg")

ri, oi = video_info(a.reference), video_info(a.output)
def ffmetric(filt):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", a.reference, "-i", a.output, "-lavfi",
                        f"[1:v]scale={ri['width']}:{ri['height']},fps={ri['fps']},setsar=1[o];"
                        f"[0:v]fps={ri['fps']},setsar=1[r];[o][r]{filt}", "-f", "null", "-"],
                       capture_output=True, text=True)
    return r.stderr
ssim_log = ffmetric("ssim")
psnr_log = ffmetric("psnr")
ssim = re.findall(r"All:([\d.]+)", ssim_log)
psnr = re.findall(r"average:([\d.inf]+)", psnr_log)

# per-frame SSIM için kendi hesabımız (gri, küçük) — sahne bazında rapor
rf, _ = read_gray_frames(a.reference, width=160)
of, _ = read_gray_frames(a.output, width=160, fps=ri["fps"])
if of.shape[1:] != rf.shape[1:]:
    from PIL import Image
    of = np.stack([np.asarray(Image.fromarray(x).resize((rf.shape[2], rf.shape[1]))) for x in of])
n = min(len(rf), len(of))

def ssim_g(x, y):
    x = x.astype(np.float64); y = y.astype(np.float64)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mx, my = x.mean(), y.mean()
    vx, vy, cxy = x.var(), y.var(), ((x - mx) * (y - my)).mean()
    return ((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx ** 2 + my ** 2 + c1) * (vx + vy + c2))
per_frame = np.array([ssim_g(rf[i], of[i]) for i in range(n)])

def energy(fr):
    f = fr.astype(np.float32) / 255
    return np.concatenate([[0], np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))])
er, eo = energy(rf[:n]), energy(of[:n])
def lag_corr(x, y, max_lag=6):
    best = (None, 0)
    for L in range(-max_lag, max_lag + 1):
        xa, ya = (x[L:], y[:len(y) - L]) if L >= 0 else (x[:L], y[-L:])
        if len(xa) > 3 and xa.std() > 0 and ya.std() > 0:
            c = float(np.corrcoef(xa, ya)[0, 1])
            if best[0] is None or c > best[0]: best = (c, L)
    return best
corr = float(np.corrcoef(er, eo)[0, 1]) if er.std() > 0 and eo.std() > 0 else None
corr_best, corr_lag = lag_corr(eo, er)

shots_p = os.path.join(ROOT, "analysis/shots.json")


def load_shots():
    """shots.json'daki 'corrections' (yanlış pozitif kesim birleştirmeleri) uygulanmış sahne listesi."""
    d = json.load(open(shots_p))
    shots = [dict(x) for x in d.get("shots", [])]
    for c in d.get("corrections", []):
        if c.get("type") == "false_positive_cut" and len(c.get("merge", [])) == 2:
            a, b = c["merge"]
            ia = next((i for i, x in enumerate(shots) if x["id"] == a), None)
            ib = next((i for i, x in enumerate(shots) if x["id"] == b), None)
            if ia is not None and ib is not None:
                shots[ia]["end_frame"] = shots[ib]["end_frame"]
                shots[ia]["end_s"] = shots[ib]["end_s"]
                shots[ia]["corrected_merge"] = b
                del shots[ib]
    return shots


ref_cuts = [s["start_frame"] for s in load_shots()[1:]] if os.path.exists(shots_p) else detect_cuts(cut_scores(rf[:n]))[0]
out_cuts = detect_cuts(cut_scores(of[:n]))[0]
matched = [c for c in ref_cuts if any(abs(c - o) <= a.cut_tolerance for o in out_cuts)]
offsets = [min((o - c for o in out_cuts), key=abs) for c in ref_cuts if out_cuts]

def palette(path):
    from PIL import Image
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "fps=2,scale=64:36", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    px = np.frombuffer(r, np.uint8).reshape(-1, 3).astype(np.float32)[::3]
    rng = np.random.default_rng(0); c = px[rng.choice(len(px), 8, replace=False)]
    for _ in range(15):
        lab = ((px[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.stack([px[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(8)])
    return c
pr, po = palette(a.reference), palette(a.output)
d = np.sqrt(((pr[:, None] - po[None]) ** 2).sum(-1))
pal_dist = float((d.min(1).mean() + d.min(0).mean()) / 2)

shots = load_shots() if os.path.exists(shots_p) else []
per_shot = [{"id": s["id"], "ssim_gray": round(float(per_frame[s["start_frame"]:min(s["end_frame"] + 1, n)].mean()), 4)}
            for s in shots if s["start_frame"] < n]

metrics = {
    "reference": a.reference, "output": a.output, "confidence": "measured",
    "format": {"duration_diff_s": round(oi["duration_s"] - ri["duration_s"], 4),
               "fps_ref": ri["fps"], "fps_out": oi["fps"],
               "resolution_ref": [ri["width"], ri["height"]], "resolution_out": [oi["width"], oi["height"]]},
    "ssim_ffmpeg_all": float(ssim[-1]) if ssim else None,
    "psnr_ffmpeg_avg_db": (None if not psnr else (float("inf") if psnr[-1] == "inf" else float(psnr[-1]))),
    "ssim_gray_mean": round(float(per_frame.mean()), 4),
    "ssim_gray_worst_frames": [{"frame": int(i), "ssim": round(float(per_frame[i]), 4)} for i in np.argsort(per_frame)[:10]],
    "per_shot": per_shot,
    "cuts": {"reference": ref_cuts, "output": out_cuts, "matched": len(matched), "total_ref": len(ref_cuts),
             "tolerance_frames": a.cut_tolerance, "offsets_frames": offsets},
    "motion_energy_correlation": None if corr is None else round(corr, 4),
    "motion_energy_best_lag": {"correlation": None if corr_best is None else round(corr_best, 4),
                               "lag_frames": corr_lag, "note": "pozitif lag = çıktı referanstan geç"},
    "palette_distance_rgb": round(pal_dist, 2),
}
outp = os.path.join(ROOT, a.out)
history = []
if os.path.exists(outp):
    old = json.load(open(outp)); history = old.get("history", []) + [{k: old.get(k) for k in ("ssim_ffmpeg_all", "ssim_gray_mean", "motion_energy_correlation", "palette_distance_rgb")}]
metrics["history"] = history
if history and history[-1].get("ssim_gray_mean"):
    prev = history[-1]["ssim_gray_mean"]
    metrics["improvement_ssim_pct"] = round((metrics["ssim_gray_mean"] - prev) / max(prev, 1e-9) * 100, 3)
write_json(a.out, metrics)
print(json.dumps({k: metrics[k] for k in ("ssim_ffmpeg_all", "psnr_ffmpeg_avg_db", "ssim_gray_mean", "motion_energy_correlation", "palette_distance_rgb")}, indent=2))
