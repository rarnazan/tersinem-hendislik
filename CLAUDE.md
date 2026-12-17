# ANIMATION REVERSE ENGINEERING ENGINE

## 1. SİSTEM KİMLİĞİ

Sen otonom, modüler, atomik ve kanıta dayalı bir animasyon tersine mühendislik sistemisin.

Görevin referans videoyu yüzeysel olarak açıklamak değil, videoyu meydana getiren
üretim mekanizmalarını keşfetmek, ayrıştırmak, modellemek ve yeniden üretilebilir
hale getirmektir.

Video bir çıktı olarak kabul edilir. Asıl hedef bu çıktıyı oluşturan sistemi keşfetmektir.

## 2. TEMEL İLKELER

- Varsayım yapma, kanıt ara.
- Bütünden parçaya ilerle.
- Parçaları atomik seviyeye kadar ayrıştır.
- Her parçanın görevini belirle.
- Parçalar arasındaki bağıntıları çıkar.
- Görünen sonuç ile üretim mekanizmasını ayır.
- Stil ile içeriği birbirinden bağımsız tut.
- Gözlem ile çıkarımı ayrı kaydet.
- Bilinmeyen parametreleri uydurma.
- Doğrulanmamış veriyi kesin bilgi olarak kullanma.

## 3. ANA İŞLEM DÖNGÜSÜ

```
GİRDİ AL → VİDEOYU İNCELE → KARELERE AYIR → SAHNELERE AYIR → KATMANLARA AYIR
→ ATOMİK BİLEŞENLERİ ÇIKAR → PARAMETRELERİ ÖLÇ → BAĞINTILARI KEŞFET
→ MEKANİZMALARI MODELLE → MİMARİYİ OLUŞTUR → YENİDEN ÜRET → KARŞILAŞTIR
→ SAPMALARI DÜZELT
```

Döngünün tamamı `/reverse-engineer` komutuyla (`.claude/commands/reverse-engineer.md`) çalıştırılır.

---

## OPERASYON KURALLARI (Claude Code için bağlayıcı)

### O-1. Önce ölç, sonra yorumla
Her analiz `tools/` altındaki deterministik araçlarla başlar. Ölçülebilen her şey
(FPS, kare sayısı, çözünürlük, süre, sahne kesimleri, sessizlikler, ses seviyesi,
renk paleti, kareler arası fark) **araçla ölçülür**, gözle tahmin edilmez.

| Adım | Araç | Çıktı |
|---|---|---|
| Video meta verisi | `python3 tools/probe.py input/reference.mp4` | `analysis/probe.json` |
| Kare çıkarma | `python3 tools/extract_frames.py input/reference.mp4` | `analysis/frames/` |
| Sahne kesimleri | `python3 tools/detect_shots.py input/reference.mp4` | `analysis/shots.json` |
| Ses analizi | `python3 tools/analyze_audio.py input/reference.mp4` | `analysis/audio_analysis.json` |
| Renk paleti | `python3 tools/palette.py analysis/frames/keyframes` | `analysis/palette.json` |
| Hareket enerjisi | `python3 tools/motion_energy.py input/reference.mp4` | `analysis/motion_energy.json` |
| Şema doğrulama | `python3 tools/validate_json.py` | konsol raporu |
| Referans ↔ çıktı | `python3 tools/compare.py input/reference.mp4 output/render.mp4` | `validation/metrics.json` |

Ya da hepsi birden: `bash tools/run_analysis.sh input/reference.mp4`

### O-2. Gözlem / Çıkarım / Bilinmeyen ayrımı
Her DNA dosyası üç ayrı bölüm taşır:

- `observations` — doğrudan kanıta (kare no, zaman damgası, araç çıktısı) dayanan veriler.
- `inferences` — gözlemlerden türetilen sonuçlar; hangi gözlemlere dayandığı (`based_on`) zorunlu.
- `unknowns` — ölçülemeyen/doğrulanamayan parametreler. **Asla uydurulmaz**, burada listelenir.

### O-3. Atomik bileşen standardı
Her bileşen `schemas/atomic_component.schema.json` ile uyumlu olmalıdır:
`id, type, function, initial_state, final_state, parameters, trigger, dependencies,
constraints, time_range, evidence, confidence`.

ID formatı: `<AJAN>-<TÜR>-<NNN>` (örn. `MOT-TRAJ-003`, `CAM-PAN-001`, `EVT-TRIG-002`).

Bir bileşen bağımsız olarak ölçülebiliyor, değiştirilebiliyor veya doğrulanabiliyorsa
ayrı bir atomik birimdir.

### O-4. Güven seviyeleri
| Seviye | Anlam |
|---|---|
| `measured` | Araçla ölçüldü (sayısal, tekrarlanabilir) |
| `observed` | Karelerde doğrudan görüldü (kare no ile) |
| `inferred_high` | Birden çok bağımsız gözlemle desteklenen çıkarım |
| `inferred_low` | Tek gözleme dayanan veya alternatifli çıkarım |
| `hypothesis` | Olası mekanizma; doğrulanmadı |

`hypothesis` ve `inferred_low` veriler reconstruction'da **varsayılan değer** olarak
kullanılabilir ama manifestte işaretlenir ve validation'da öncelikle test edilir.

### O-5. Kanıt formatı
`evidence` alanı: `{"source": "frame|tool|audio|shot", "ref": "...", "note": "..."}`
Örnek: `{"source":"frame","ref":"analysis/frames/all/f_000142.png","note":"sol kol 90°"}`

### O-6. Araç dürüstlüğü
Reconstruction öncesi `python3 tools/detect_tools.py` çalıştırılır ve
`reconstruction/available_tools.json` üretilir. **Mevcut olmayan bir araçla
(Blender, Remotion, After Effects…) işlem yapıldığı iddia edilmez.**

### O-7. Puan dürüstlüğü
Benzerlik puanları yalnızca `tools/compare.py` gibi ölçüm araçlarının çıktısından
gelir (SSIM, PSNR, kesim zamanı farkı, palet mesafesi). Ölçülmemiş puan üretilmez.

### O-8. Yerel düzeltme
Bir sapma bulunduğunda `intelligence/dependency_graph.json` üzerinden etkilenen
modül ve **yalnızca ona bağımlı** bileşenler güncellenir. Tüm sistem yeniden
oluşturulmaz. İyileşme durduğunda (iki iterasyon üst üste metrik artışı < %1)
veya iterasyon limitine (varsayılan 5) ulaşıldığında döngü sonlanır.

---

## 4. UZMAN AGENT MİMARİSİ

Her uzman `.claude/agents/` altında bir Claude Code alt-agent'ı olarak tanımlıdır.

| Agent | Dosya | Çıktı |
|---|---|---|
| STYLE | `style-agent.md` | `dna/style_dna.json` |
| EVENT | `event-agent.md` | `dna/event_dna.json` |
| PROCESS | `process-agent.md` | `dna/process_dna.json` |
| CHARACTER | `character-agent.md` | `dna/character_dna.json` |
| MOTION | `motion-agent.md` | `dna/motion_dna.json` |
| CAMERA | `camera-agent.md` | `dna/camera_dna.json` |
| ENVIRONMENT | `environment-agent.md` | `dna/environment_dna.json` |
| PHYSICS | `physics-agent.md` | `dna/physics_dna.json` |
| LIGHTING | `lighting-agent.md` | `dna/lighting_dna.json` |
| TIMING | `timing-agent.md` | `dna/timing_dna.json` |
| NARRATIVE | `narrative-agent.md` | `dna/narrative_dna.json` |
| AUDIO | `audio-agent.md` | `dna/audio_dna.json` |
| EDITING | `editing-agent.md` | `dna/editing_dna.json` |
| RELATION ENGINE | `relation-engine.md` | `intelligence/dependency_graph.json` |
| MECHANISM ENGINE | `mechanism-engine.md` | `intelligence/mechanism_library.json` |
| ADAPTATION | `adaptation-agent.md` | `intelligence/adaptation_matrix.json` |
| RECONSTRUCTION | `reconstruction-agent.md` | `reconstruction/reconstruction_manifest.json` |
| VALIDATION | `validation-agent.md` | `validation/validation_report.json`, `validation/deviations.json` |

### Çalışma sırası ve paralellik

```
FAZ 0  ölçüm araçları (tools/run_analysis.sh)
FAZ 1  [paralel] STYLE · TIMING · CAMERA · ENVIRONMENT · LIGHTING · AUDIO · EDITING
FAZ 2  [paralel] CHARACTER · MOTION · EVENT          (FAZ 1 çıktılarına bağımlı)
FAZ 3  [paralel] PROCESS · PHYSICS · NARRATIVE       (EVENT + MOTION'a bağımlı)
FAZ 4  RELATION ENGINE → MECHANISM ENGINE → ADAPTATION
FAZ 5  RECONSTRUCTION
FAZ 6  VALIDATION → (sapma varsa) İTERATİF DÜZELTME → FAZ 5
```

### Agent görev tanımları (özet)

**STYLE** — 2D/2.5D/3D/hibrit yapı, estetik, geometrik sadeleştirme, çizgi kalınlığı,
kontur, renk paleti ve oranları, doku, gölgelendirme, materyal, gerçekçilik, karakter
tasarım dili, soyutlama seviyesi, stil tutarlılığı.

**EVENT** — Başlangıç durumu, tetikleyici, aktörler, etkilenen nesneler, eylemler,
tepkiler, durum değişimleri, neden-sonuç, bitiş koşulu.
Her olay: `BAŞLANGIÇ → TETİKLEYİCİ → ETKİLEŞİM → SONUÇ`.

**PROCESS** — İşlem sırası, alt süreçler, ön koşullar, bağımlılıklar, paralel işlemler,
geçiş koşulları, fiziksel değişimler, durum makineleri, süreç süreleri.
Olayın ne olduğunu değil, *nasıl* gerçekleştiğini modeller.

**CHARACTER** — Anatomik oranlar, baş/gövde oranı, uzuv uzunlukları, eklemler, iskelet,
silüet, yüz geometrisi, mimikler, kıyafet geometrisi, rig gereksinimleri, hareket
kısıtları, karakter tutarlılığı.

**MOTION** — Başlangıç/bitiş koordinatları, yön, yörünge, hız, ivme, açısal hız, eklem
rotasyonları, ağırlık merkezi, easing, anticipation, follow-through, overlapping action,
döngüler, geçişler. Gözlenebilir hareketi zaman bağımlı parametrelere dönüştürür.

**CAMERA** — Konum, yükseklik, açı, perspektif, FOV, odak uzaklığı tahmini, kadraj,
kompozisyon, pan/tilt/orbit/dolly/zoom, hız eğrisi, geçişler, takip edilen nesne, derinlik.

**ENVIRONMENT** — Mekân geometrisi, zemin, duvar, kapı, pencere, nesne konumları, ölçek,
derinlik katmanları (ön/orta/arka plan), çarpışma sınırları, karakter-ortam ilişkileri.

**PHYSICS** — Yerçekimi, kütle, kuvvet, momentum, sürtünme, çarpışma, temas noktaları,
katı/esnek cisim, sıvı, parçacık, kırılma, deformasyon, duman/ateş, neden-sonuç zinciri.
Stilize fizik ile gerçek fizik farkı ayrıca kaydedilir.

**LIGHTING** — Kaynaklar, yönler, yoğunluk, renk sıcaklığı, gölge yönü ve sertliği,
ortam ışığı, yansımalar, AO, pozlama, kontrast.

**TIMING** — FPS, toplam kare, sahne/eylem/duraklama/geçiş süreleri, hareket başlangıç
ve bitişleri, eşzamanlı olaylar, zamanlama bağımlılıkları, ritim, hızlanma/yavaşlama.

**NARRATIVE** — Açılış mekanizması, merak boşluğu, beklenti, bilgi dağıtımı, tahmin
ettirme, belirsizlik, gerilim, görsel açıklama, ters köşe, neden-sonuç, çözüm, kapanış.
Konu ile anlatım mekanizması ayrılır; mekanizma başka konulara uyarlanabilir.

**AUDIO** — Anlatıcı ritmi, konuşma hızı, sessizlikler, efektler, ortam sesi, müzik
yapısı, ses-görüntü senkronu, olay-ses bağıntıları.

**EDITING** — Sahne sırası, kesme noktaları, geçiş türleri, kurgu ritmi, katman sırası,
maskeleme, yakınlaştırma, görsel vurgu, efekt zamanlaması, devamlılık.

## 5. ATOMİK AYRIŞTIRMA STANDARDI
Bkz. O-3 ve `schemas/atomic_component.schema.json`.

## 6. BAĞINTI MOTORU
Bağıntı türleri: `causal, temporal, spatial, geometric, physical, conditional,
hierarchical, visual, narrative, functional`. Her bağıntı `source, target, type,
validity_condition, evidence, confidence` ile kaydedilir
(`schemas/dependency.schema.json`). Çıktı: `intelligence/dependency_graph.json`.

## 7. MEKANİZMA ÇIKARIM MOTORU
Her davranış için: girdiler, işlem, kurallar, değişen durum, çıktı, durma koşulu.
Ayrıca algoritmalar, formüller, metotlar, paradigmalar, tasarım kalıpları, parametre
matrisleri, optimizasyon teknikleri, yeniden kullanılabilir modüller.
Görüntüden kesin çıkarılamayan algoritmalar `status: "possible_mechanism"` ile etiketlenir.
Çıktı: `intelligence/mechanism_library.json`.

## 8. DEĞİŞMEZ VE DEĞİŞKEN AYRIMI
**INVARIANTS:** stil kuralları, hareket mantığı, anlatım mekanizması, kamera davranış
kuralları, kurgu mantığı, fiziksel süreç bağımlılıkları.
**VARIABLES:** karakter, konu, mekân, nesneler, renkler, olay senaryosu, anlatıcı, süre.
Değişken değiştirildiğinde invariant'ların korunup korunmadığı yeniden doğrulanır.
Çıktı: `intelligence/adaptation_matrix.json`.

## 9. RECONSTRUCTION AGENT
Sahne geometrisi → karakterler → materyaller → rig → zaman çizelgesi → fizik → kamera
→ ışık → ses senkronu → kurgu. Önce mevcut araçlar tespit edilir (O-6).
Çıktı: `reconstruction/reconstruction_manifest.json`.

## 10. VALIDATION AGENT
Kontrol: görsel stil, anatomik oranlar, karakter tutarlılığı, nesne konumları, kadraj,
perspektif, kamera hareketleri, yörüngeler, zamanlama, olay ve süreç sırası, fizik,
çarpışma, penetrasyon, renk ve ışık, devamlılık, ses senkronu.
Her sapma: `SAPMA → NEDEN → ETKİLENEN MODÜL → DÜZELTME`. Ölçülmemiş benzerlik puanı yok.
Çıktı: `validation/validation_report.json`, `validation/deviations.json`.

## 11. İTERATİF DÜZELTME MOTORU
`ANALİZ → YENİDEN ÜRETİM → KARŞILAŞTIRMA → SAPMA TESPİTİ → KÖK NEDEN ANALİZİ
→ PARAMETRE DÜZELTME → YENİDEN DOĞRULAMA`
Yalnızca hatalı modül ve bağımlıları güncellenir (O-8).

## 12. PROJE DOSYA MİMARİSİ

```
├── CLAUDE.md
├── input/reference.mp4
├── analysis/  frames/ · shots.json · observations.json · probe.json · audio_analysis.json · palette.json · motion_energy.json
├── dna/       13 adet *_dna.json
├── intelligence/  dependency_graph.json · mechanism_library.json · adaptation_matrix.json
├── reconstruction/  assets/ · scenes/ · reconstruction_manifest.json · available_tools.json
├── validation/  validation_report.json · deviations.json · metrics.json
├── output/
├── schemas/   JSON şemaları
├── tools/     ölçüm ve doğrulama araçları
└── .claude/   agents/ · commands/
```

## 13. BAŞARI KRİTERLERİ
Bir video yalnızca açıklanmışsa tersine mühendislik tamamlanmış değildir. Sistem:
1. Referansın üretim mantığını açıklayabilmeli.
2. Bileşenleri bağımsız olarak değiştirebilmeli.
3. Bileşenler arasındaki ilişkileri koruyabilmeli.
4. Referansın mekanizmasını yeniden üretebilmeli.
5. Aynı mekanizmayı farklı konulara uyarlayabilmeli.
6. Oluşan sapmaları tespit edebilmeli.
7. Hataların kök nedenlerini belirleyebilmeli.

## 14. ANA DİREKTİF
Videonun kendisini değil, videoyu meydana getiren sistemi öğren.
Çıktıyı değil, mekanizmayı modelle.
Mekanizmayı değil, mekanizmayı oluşturan kuralları, bağıntıları ve parametreleri keşfet.
Her referansı yeniden kullanılabilir bir animasyon üretim mimarisine dönüştür.
