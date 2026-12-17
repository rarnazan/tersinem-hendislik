#!/usr/bin/env python3
"""Konuşmayı kelime düzeyinde zaman damgalı yazıya döker → analysis/transcript.json
faster-whisper gerekir (pip install faster-whisper; model Hugging Face'ten iner).
Not: ASR çıktısı 'measured' değil 'observed' güvenindedir; kelime hataları olabilir.
"""
import argparse
from _common import video_info, write_json

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--model", default="medium")
ap.add_argument("--lang", default="tr")
ap.add_argument("-o", "--out", default="analysis/transcript.json")
a = ap.parse_args()
try:
    from faster_whisper import WhisperModel
except ImportError:
    raise SystemExit("HATA: pip install faster-whisper")

import subprocess
import numpy as np
fps = video_info(a.video)["fps"]
# PyAV'a bağımlı kalmamak için ses ffmpeg ile 16 kHz mono float'a çözülür
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000",
                      "-f", "s16le", "-"], capture_output=True, check=True).stdout
audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
m = WhisperModel(a.model, device="cpu", compute_type="int8")
segs, info = m.transcribe(audio, language=a.lang, word_timestamps=True, vad_filter=False, beam_size=5)
segments, words = [], []
for s in segs:
    segments.append({"start_s": round(s.start, 3), "end_s": round(s.end, 3), "text": s.text.strip()})
    for w in s.words or []:
        words.append({"word": w.word.strip(), "start_s": round(w.start, 3), "end_s": round(w.end, 3),
                      "start_frame": int(round(w.start * fps)), "prob": round(w.probability, 3)})
dur = words[-1]["end_s"] - words[0]["start_s"] if words else 0
write_json(a.out, {
    "status": "observed", "tool": f"faster-whisper/{a.model}", "language": info.language,
    "full_text": " ".join(s["text"] for s in segments),
    "word_count": len(words),
    "words_per_minute": round(len(words) / (dur / 60), 1) if dur else None,
    "segments": segments, "words": words,
})
