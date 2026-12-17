#!/usr/bin/env python3
"""Kare başına hareket enerjisi → analysis/motion_energy.json
- energy: ardışık kare ortalama mutlak farkı
- holds: enerjinin ~0 olduğu aralıklar (duraklama)
- animation_on: benzersiz kare oranı → 'on ones / twos / threes' tespiti
- global_shift: faz korelasyonu ile tüm kare kayması (kamera pan/tilt göstergesi)
"""
import argparse
import numpy as np
from _common import read_gray_frames, write_json

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--hold-eps", type=float, default=0.002)
ap.add_argument("-o", "--out", default="analysis/motion_energy.json")
a = ap.parse_args()

frames, vi = read_gray_frames(a.video, width=192)
fps = vi["fps"]
f = frames.astype(np.float32) / 255.0
energy = np.concatenate([[0.0], np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))])


def phase_shift(a_, b_):
    A, B = np.fft.fft2(a_), np.fft.fft2(b_)
    R = A * np.conj(B); R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(r.argmax(), r.shape)
    h, w = r.shape
    if y > h // 2: y -= h
    if x > w // 2: x -= w
    return int(x), int(y)

win = np.outer(np.hanning(f.shape[1]), np.hanning(f.shape[2]))
shifts = [(0, 0)] + [phase_shift(f[i] * win, f[i - 1] * win) for i in range(1, len(f))]

static = energy < a.hold_eps
holds, s = [], None
for i, st in enumerate(static):
    if st and s is None: s = i
    if (not st or i == len(static) - 1) and s is not None:
        e = i if st else i - 1
        if e - s + 1 >= 3:
            holds.append({"start_frame": s, "end_frame": e, "duration_s": round((e - s + 1) / fps, 3)})
        s = None

moving = (~static[1:]).sum()
unique_ratio = float(moving) / max(len(static) - 1, 1)
on = "ones" if unique_ratio > 0.8 else "twos" if unique_ratio > 0.4 else "threes_or_more"

# hareket tepe noktaları
thr = energy.mean() + 1.5 * energy.std()
peaks = [i for i in range(1, len(energy) - 1) if energy[i] > thr and energy[i] >= energy[i - 1] and energy[i] >= energy[i + 1]]

write_json(a.out, {
    "status": "measured", "source": a.video, "fps": fps, "analysis_width": f.shape[2],
    "unique_frame_ratio": round(unique_ratio, 4), "animation_on": on,
    "effective_animation_fps": round(fps * unique_ratio, 2),
    "holds": holds,
    "peaks": [{"frame": p, "time_s": round(p / fps, 4), "energy": round(float(energy[p]), 5)} for p in peaks],
    "energy": [round(float(e), 5) for e in energy],
    "global_shift_px": [list(s_) for s_ in shifts],
    "global_shift_note": "analysis_width uzayında piksel; sürekli aynı yönde kayma = pan/tilt adayı",
})
