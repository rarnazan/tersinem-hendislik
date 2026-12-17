#!/usr/bin/env python3
"""Video meta verisini ölçer → analysis/probe.json (tümü 'measured')."""
import argparse
from _common import ffprobe_json, parse_rate, write_json, run

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("-o", "--out", default="analysis/probe.json")
a = ap.parse_args()

info = ffprobe_json(a.video)
v = next(s for s in info["streams"] if s["codec_type"] == "video")
aud = [s for s in info["streams"] if s["codec_type"] == "audio"]
fps = parse_rate(v.get("avg_frame_rate")) or parse_rate(v.get("r_frame_rate"))
dur = float(v.get("duration") or info["format"].get("duration") or 0)

# Kesin kare sayısı (çözerek sayar)
nb = run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
          "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", a.video]).stdout.strip()

write_json(a.out, {
    "source": a.video,
    "confidence": "measured",
    "video": {
        "codec": v.get("codec_name"), "width": v["width"], "height": v["height"],
        "aspect_ratio": round(v["width"] / v["height"], 4),
        "fps": fps, "fps_raw": v.get("avg_frame_rate"),
        "frame_count": int(nb) if nb.isdigit() else None,
        "duration_s": dur, "pix_fmt": v.get("pix_fmt"),
        "color_space": v.get("color_space"), "bit_rate": v.get("bit_rate"),
    },
    "audio": [{"codec": s.get("codec_name"), "sample_rate": s.get("sample_rate"),
               "channels": s.get("channels"), "duration_s": float(s.get("duration") or 0)} for s in aud],
    "has_audio": bool(aud),
    "container": info["format"].get("format_name"),
})
