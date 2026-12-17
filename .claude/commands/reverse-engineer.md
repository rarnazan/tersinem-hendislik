---
description: Referans videoyu uçtan uca tersine mühendislik yapar (FAZ 0–6 + iteratif düzeltme)
argument-hint: "[video yolu, varsayılan input/reference.mp4] [--max-iter N]"
---

# ANA İŞLEM DÖNGÜSÜ

Girdi: `$ARGUMENTS` (boşsa `input/reference.mp4`, iterasyon limiti 5).

`CLAUDE.md` içindeki ilkeler ve O-1…O-8 operasyon kuralları bağlayıcıdır.
Her fazın sonunda kısa bir durum satırı yaz (faz, üretilen dosyalar, açık bilinmeyen sayısı).

## FAZ 0 — Ölçüm (GİRDİ AL → VİDEOYU İNCELE → KARELERE AYIR → SAHNELERE AYIR)
1. `pip install -r requirements.txt` (eksikse).
2. `bash tools/run_analysis.sh <video>` — 30 sn'den uzun videolarda `--every 2` ekle.
3. `analysis/frames/contact_sheet.jpg` ve keyframe'leri `Read` ile incele.
4. `analysis/observations.json`'a genel gözlemleri yaz (her biri kanıt referanslı).

## FAZ 1 — Bağımsız katmanlar (KATMANLARA AYIR) — PARALEL
Tek mesajda Task/Agent aracıyla şu alt-agent'ları paralel başlat:
`style-agent`, `timing-agent`, `camera-agent`, `environment-agent`, `lighting-agent`, `audio-agent`, `editing-agent`.

## FAZ 2 — Aktörler ve hareket (ATOMİK BİLEŞENLERİ ÇIKAR → PARAMETRELERİ ÖLÇ) — PARALEL
`character-agent`, `motion-agent`, `event-agent`.

## FAZ 3 — Süreç, fizik, anlatı — PARALEL
`process-agent`, `physics-agent`, `narrative-agent`.

Faz geçişinden önce `python3 tools/validate_json.py` çalıştır; hata varsa ilgili agent'ı düzeltme için yeniden çağır.

## FAZ 4 — Zekâ katmanı (BAĞINTILARI KEŞFET → MEKANİZMALARI MODELLE) — SIRALI
1. `relation-engine` → `intelligence/dependency_graph.json` ; ardından `python3 tools/graph_check.py`
2. `mechanism-engine` → `intelligence/mechanism_library.json`
3. `adaptation-agent` → `intelligence/adaptation_matrix.json`

## FAZ 5 — Yeniden üretim (MİMARİYİ OLUŞTUR → YENİDEN ÜRET)
`reconstruction-agent` — önce `tools/detect_tools.py`; yalnızca mevcut araçlar. Çıktı `output/render.mp4`.

## FAZ 6 — Doğrulama ve düzeltme (KARŞILAŞTIR → SAPMALARI DÜZELT)
1. `validation-agent` → `validation/metrics.json`, `validation_report.json`, `deviations.json`.
2. Açık sapma varsa her biri için:
   - `python3 tools/graph_check.py --affected <bileşen_id>` ile etki alanını bul.
   - YALNIZCA `affected_module` agent'ını ve etkilenen bileşenlerin sahibi olan agent'ları düzeltme talimatıyla yeniden çağır.
   - Sonra FAZ 5 → FAZ 6.
3. Durma koşulu: tüm sapmalar `fixed/wont_fix`, VEYA iki iterasyon üst üste iyileşme < %1,
   VEYA iterasyon limiti doldu.

## Kapanış raporu
- Üretim mantığının 10 satırlık özeti (mekanizma düzeyinde, içerik değil).
- Ölçülen metrikler tablosu (yalnızca `validation/metrics.json`'dan).
- Açık bilinmeyenler ve `hypothesis` olarak kalan mekanizmalar.
- Başarı kriterleri (CLAUDE.md §13) — her biri için karşılandı/karşılanmadı + kanıt.
