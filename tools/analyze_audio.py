#!/usr/bin/env python3
"""Ses analizi → analysis/audio_analysis.json
- sessizlikler (ffmpeg silencedetect)
- RMS seviye zarfı (kare hızında) ve onset (ani yükselme) noktaları
- genel loudness (ebur128)
"""
import argparse, re, subprocess
import numpy as np
from _common import ffprobe_json, video_info, write_json, require

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--noise", default="-35dB")
ap.add_argument("--min-silence", type=float, default=0.3)
ap.add_argument("-o", "--out", default="analysis/audio_analysis.json")
a = ap.parse_args()
require("ffmpeg")

if not any(s["codec_type"] == "audio" for s in ffprobe_json(a.video)["streams"]):
    write_json(a.out, {"status": "measured", "has_audio": False, "note": "Videoda ses akışı yok."})
    raise SystemExit

vi = video_info(a.video)
err = subprocess.run(["ffmpeg", "-v", "info", "-i", a.video, "-vn", "-af",
                      f"silencedetect=noise={a.noise}:d={a.min_silence},ebur128", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
ends = [(float(e), float(d)) for e, d in re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", err)]
silences = [{"start_s": s, "end_s": e, "duration_s": d} for s, (e, d) in zip(starts, ends)]
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
LRA = re.findall(r"LRA:\s+([\d.]+) LU", err)

sr = 16000
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vn", "-ac", "1", "-ar", str(sr),
                      "-f", "s16le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
hop = int(sr / vi["fps"])
n = len(x) // hop
rms = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)
db = 20 * np.log10(rms + 1e-9)
flux = np.maximum(np.diff(db, prepend=db[0]), 0)
thr = flux.mean() + 2.5 * flux.std()
onsets = [int(i) for i in np.where(flux > thr)[0] if db[i] > -45]
# yakın onset'leri birleştir (3 kare)
merged = [o for k, o in enumerate(onsets) if k == 0 or o - onsets[k - 1] > 3]

write_json(a.out, {
    "status": "measured", "has_audio": True, "source": a.video,
    "integrated_loudness_lufs": float(I[-1]) if I else None,
    "loudness_range_lu": float(LRA[-1]) if LRA else None,
    "silence_params": {"noise": a.noise, "min_duration_s": a.min_silence},
    "silences": silences,
    "silence_ratio": round(sum(s["duration_s"] for s in silences) / max(vi["duration_s"], 1e-9), 4),
    "onsets": [{"frame": o, "time_s": round(o / vi["fps"], 4), "db": round(float(db[o]), 2)} for o in merged],
    "envelope_db_per_frame": [round(float(v), 2) for v in db],
})
