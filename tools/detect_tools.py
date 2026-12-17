#!/usr/bin/env python3
"""Mevcut üretim araçlarını ve render motorlarını tespit eder → reconstruction/available_tools.json
Reconstruction agent YALNIZCA burada available:true olan araçları kullanabilir."""
import importlib.util, shutil
from _common import run, write_json

bins = {"ffmpeg": ["-version"], "ffprobe": ["-version"], "blender": ["--version"], "node": ["--version"],
        "npx": ["--version"], "python3": ["--version"], "inkscape": ["--version"], "magick": ["-version"],
        "convert": ["-version"], "manim": ["--version"], "sox": ["--version"], "chromium": ["--version"]}
pymods = ["numpy", "PIL", "cv2", "cairo", "skia", "moviepy", "manim", "pygame", "matplotlib", "scipy", "bpy", "jsonschema"]
out = {"binaries": {}, "python_modules": {}}
for b, args in bins.items():
    p = shutil.which(b)
    ver = None
    if p:
        try:
            r = run([p] + args, check=False)
            ver = (r.stdout or r.stderr).strip().splitlines()[0][:120]
        except Exception as e:
            ver = f"çalıştırılamadı: {e}"
    out["binaries"][b] = {"available": bool(p), "path": p, "version": ver}
for m in pymods:
    out["python_modules"][m] = {"available": importlib.util.find_spec(m) is not None}
try:
    import json, os
    from _common import ROOT
    pj = os.path.join(ROOT, "package.json")
    out["remotion_project"] = os.path.exists(pj) and "remotion" in open(pj).read()
except Exception:
    out["remotion_project"] = False
write_json("reconstruction/available_tools.json", out)
for k, v in {**out["binaries"], **out["python_modules"]}.items():
    print(f"  {'✓' if v['available'] else '·'} {k}")
