"""Ortak yardımcılar: ffmpeg/ffprobe çağrıları ve JSON yazımı."""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def require(binary):
    if shutil.which(binary) is None:
        sys.exit(f"HATA: '{binary}' bulunamadı. Kurulum gerekli.")


def run(cmd, check=True):
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def ffprobe_json(path):
    require("ffprobe")
    out = run(["ffprobe", "-v", "error", "-print_format", "json",
               "-show_format", "-show_streams", path]).stdout
    return json.loads(out)


def parse_rate(rate):
    if not rate or rate == "0/0":
        return None
    n, _, d = rate.partition("/")
    return float(n) / float(d or 1)


def video_info(path):
    info = ffprobe_json(path)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    if v is None:
        sys.exit("HATA: video akışı yok")
    fps = parse_rate(v.get("avg_frame_rate")) or parse_rate(v.get("r_frame_rate"))
    dur = float(v.get("duration") or info["format"].get("duration") or 0)
    return {"width": int(v["width"]), "height": int(v["height"]), "fps": fps, "duration_s": dur}


def read_gray_frames(path, width=160, fps=None):
    """Videoyu küçük gri tonlu numpy karelerine çözer (analiz için)."""
    import numpy as np
    require("ffmpeg")
    vi = video_info(path)
    h = int(round(vi["height"] * width / vi["width"] / 2) * 2)
    vf = f"scale={width}:{h}" + (f",fps={fps}" if fps else "")
    proc = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", vf,
                           "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                          capture_output=True, check=True)
    arr = np.frombuffer(proc.stdout, dtype=np.uint8)
    return arr.reshape(-1, h, width), vi


def write_json(path, data):
    path = os.path.join(ROOT, path) if not os.path.isabs(path) else path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"yazıldı: {os.path.relpath(path, ROOT)}")


def cut_scores(frames):
    """Kare başına kesim skoru: 0.5*normalize mutlak fark + 0.5*histogram L1."""
    import numpy as np
    f = frames.astype(np.float32)
    diff = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2)) / 255.0
    h = np.stack([np.histogram(x, bins=32, range=(0, 255))[0] for x in frames]).astype(np.float32)
    h /= h.sum(axis=1, keepdims=True)
    hdiff = 0.5 * np.abs(np.diff(h, axis=0)).sum(axis=1)
    return 0.5 * diff / (diff.max() + 1e-9) + 0.5 * hdiff


def detect_cuts(score, k=8.0, floor=0.12, local_ratio=3.0, min_shot=6):
    """Uyarlanabilir eşik (medyan + k*MAD, mutlak taban) + yerel kontrast koşulu."""
    import numpy as np
    med = np.median(score); mad = np.median(np.abs(score - med)) + 1e-9
    thr = max(med + k * mad, floor)
    cuts = []
    for i, s in enumerate(score):
        nb = np.concatenate([score[max(0, i - 12):i], score[i + 1:i + 13]])
        local = nb.mean() if len(nb) else 0.0
        if s > thr and s >= score[max(0, i - 2):i + 3].max() and s > local_ratio * local:
            frame = i + 1
            if not cuts or frame - cuts[-1] >= min_shot:
                cuts.append(frame)
    return cuts, float(thr)
