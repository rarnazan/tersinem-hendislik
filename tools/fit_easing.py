#!/usr/bin/env python3
"""Konum örneklerinden easing eğrisi uydurur.
Girdi: JSON dosyası veya stdin, [{"frame":..,"value":..}, ...]  (value = x, y veya açı)
Çıktı: normalize ilerleme, en iyi uyan cubic-bezier, hazır eğrilerle hata karşılaştırması.
"""
import json, sys
import numpy as np

data = json.load(open(sys.argv[1]) if len(sys.argv) > 1 else sys.stdin)
fr = np.array([d["frame"] for d in data], dtype=float)
v = np.array([d["value"] for d in data], dtype=float)
if len(fr) < 3 or v[-1] == v[0]:
    sys.exit("HATA: en az 3 örnek ve net yer değiştirme gerekli")
t = (fr - fr[0]) / (fr[-1] - fr[0])
p = (v - v[0]) / (v[-1] - v[0])


def bezier(x1, y1, x2, y2, ts):
    s = np.linspace(0, 1, 400)
    bx = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s ** 2 * x2 + s ** 3
    by = 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s ** 2 * y2 + s ** 3
    return np.interp(ts, bx, by)

presets = {"linear": (0, 0, 1, 1), "ease": (.25, .1, .25, 1), "ease-in": (.42, 0, 1, 1),
           "ease-out": (0, 0, .58, 1), "ease-in-out": (.42, 0, .58, 1)}
errs = {k: float(np.sqrt(((bezier(*c, t) - p) ** 2).mean())) for k, c in presets.items()}
best, best_e = None, 1e9
grid = np.linspace(0, 1, 11)
for x1 in grid:
    for x2 in grid:
        for y1 in np.linspace(-0.3, 1.3, 9):
            for y2 in np.linspace(-0.3, 1.3, 9):
                e = np.sqrt(((bezier(x1, y1, x2, y2, t) - p) ** 2).mean())
                if e < best_e: best, best_e = (x1, y1, x2, y2), e
overshoot = bool(p.max() > 1.02 or p.min() < -0.02)
print(json.dumps({
    "duration_frames": int(fr[-1] - fr[0]),
    "best_fit": {"cubic_bezier": [round(float(c), 3) for c in best], "rmse": round(float(best_e), 4)},
    "preset_rmse": {k: round(e, 4) for k, e in sorted(errs.items(), key=lambda x: x[1])},
    "overshoot": overshoot,
    "confidence": "measured" if best_e < 0.03 else "inferred_low",
}, indent=2))
