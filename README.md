# Animation Reverse Engineering Engine

Referans bir animasyon videosunu açıklamakla kalmayıp, onu üreten **sistemi** —
kuralları, bağıntıları ve parametreleri — çıkaran, yeniden üreten, ölçerek doğrulayan
ve başka konulara uyarlayan Claude Code tabanlı tersine mühendislik motoru.

Sistemin anayasası: [`CLAUDE.md`](CLAUDE.md)

## Hızlı başlangıç

```bash
pip install -r requirements.txt          # numpy, Pillow, jsonschema  (+ ffmpeg sistemde kurulu olmalı)
cp /yol/video.mp4 input/reference.mp4
claude                                   # repo kökünde Claude Code'u başlat
> /reverse-engineer                      # FAZ 0–6 tam döngü
```

| Komut | İş |
|---|---|
| `/analyze [video]` | Sadece deterministik ölçüm (FAZ 0) |
| `/reverse-engineer [video]` | Tam döngü: ölçüm → 13 DNA → bağıntı/mekanizma/uyarlama → yeniden üretim → doğrulama → düzeltme |
| `/iterate [DEV-ID]` | Tek düzeltme iterasyonu, yalnızca etkilenen modüller |
| `/adapt karakter=..., konu=..., süre=...` | Mekanizmayı yeni içeriğe uyarla, invariant'ları doğrula |

## Mimari

```
FAZ 0  tools/run_analysis.sh            ölçüm (ffmpeg + numpy)
FAZ 1  style · timing · camera · environment · lighting · audio · editing   (paralel)
FAZ 2  character · motion · event                                           (paralel)
FAZ 3  process · physics · narrative                                        (paralel)
FAZ 4  relation-engine → mechanism-engine → adaptation-agent
FAZ 5  reconstruction-agent      (yalnızca tespit edilen araçlarla)
FAZ 6  validation-agent ⇄ iteratif düzeltme (dependency graph ile yerel)
```

Her uzman `.claude/agents/` altında bir alt-agent'tır ve tek bir dosyadan sorumludur.

## Ölçüm araçları (`tools/`)

| Araç | Ölçtüğü |
|---|---|
| `probe.py` | çözünürlük, FPS, kesin kare sayısı, süre, ses akışları |
| `extract_frames.py` | tüm kareler (gerçek kare no ile adlandırılmış), keyframe'ler, contact sheet |
| `detect_shots.py` | sahne kesimleri (uyarlanabilir eşik + yerel kontrast), dissolve adayları, kurgu ritmi istatistikleri |
| `motion_energy.py` | kare başına hareket enerjisi, hold'lar, on-ones/twos tespiti, global kayma (pan/tilt göstergesi) |
| `analyze_audio.py` | sessizlikler, loudness (LUFS), kare hızında seviye zarfı, onset'ler |
| `palette.py` | global/kare başına palet ve alan oranları, luma/saturasyon |
| `fit_easing.py` | konum örneklerinden cubic-bezier easing uydurma |
| `graph_check.py` | bağıntı grafında kırık referans/yetim/döngü; `--affected` ile etki alanı |
| `detect_tools.py` | mevcut render araçları → `reconstruction/available_tools.json` |
| `compare.py` | referans ↔ çıktı: SSIM, PSNR, sahne bazlı SSIM, kesim ofsetleri, lag'li hareket korelasyonu, palet mesafesi |
| `validate_json.py` | tüm DNA/graf/sapma dosyalarının şema + mantık doğrulaması |

## Veri sözleşmeleri (`schemas/`)

- `atomic_component.schema.json` — ID, tür, görev, başlangıç/bitiş durumu, parametreler, tetikleyici, bağımlılıklar, kısıtlar, zaman aralığı, kanıt, güven
- `dna.schema.json` — her DNA: `observations` / `inferences` (based_on zorunlu) / `unknowns` / `components`
- `dependency.schema.json` — 10 bağıntı türü, geçerlilik koşulu
- `deviation.schema.json` — SAPMA → NEDEN → ETKİLENEN MODÜL → DÜZELTME

Güven seviyeleri: `measured` > `observed` > `inferred_high` > `inferred_low` > `hypothesis`.

## Klasörler

```
input/            referans video (git'e girmez)
analysis/         araç çıktıları, kareler
dna/              13 DNA dosyası
intelligence/     dependency_graph · mechanism_library · adaptation_matrix
reconstruction/   assets · scenes · manifest · available_tools
validation/       metrics · validation_report · deviations
output/           render çıktıları (git'e girmez)
```
