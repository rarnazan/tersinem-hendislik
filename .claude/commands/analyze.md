---
description: Sadece FAZ 0 ölçüm hattını çalıştırır ve ölçüm özetini verir
argument-hint: "[video yolu]"
---
`bash tools/run_analysis.sh ${ARGUMENTS:-input/reference.mp4}` çalıştır. Ardından `analysis/probe.json`,
`analysis/shots.json` (stats), `analysis/motion_energy.json` (animation_on, holds, peaks),
`analysis/audio_analysis.json` (silences, onsets) ve `analysis/palette.json` (global_palette)
özetini tablo halinde sun. Hiçbir değeri yorumla süsleme; yalnızca ölçülenleri raporla.
