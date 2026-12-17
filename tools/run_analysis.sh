#!/usr/bin/env bash
# FAZ 0: deterministik ölçüm hattı. Kullanım: bash tools/run_analysis.sh input/reference.mp4 [--every N]
set -euo pipefail
cd "$(dirname "$0")/.."
VIDEO="${1:-input/reference.mp4}"; shift || true
[ -f "$VIDEO" ] || { echo "HATA: $VIDEO yok. Referans videoyu input/reference.mp4 olarak koy."; exit 1; }
T=tools
python3 $T/probe.py "$VIDEO"
python3 $T/detect_shots.py "$VIDEO"
python3 $T/extract_frames.py "$VIDEO" "$@"
python3 $T/motion_energy.py "$VIDEO"
python3 $T/analyze_audio.py "$VIDEO"
python3 $T/palette.py analysis/frames/keyframes --luma
python3 $T/detect_tools.py
echo; echo "FAZ 0 tamam. Sonraki: /reverse-engineer komutu ile FAZ 1'i başlat."
