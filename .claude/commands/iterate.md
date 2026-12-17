---
description: Tek bir düzeltme iterasyonu çalıştırır (yalnızca hatalı modül ve bağımlıları)
argument-hint: "[DEV-ID veya boş = tüm açık sapmalar]"
---

1. `validation/deviations.json`'dan hedef sapmaları al (`$ARGUMENTS` veya tüm `open`).
2. Her sapma için kök nedeni doğrula; `python3 tools/graph_check.py --affected <id>` ile etki alanını çıkar.
3. Yalnızca etkilenen agent'ları düzeltme talimatıyla çağır (tüm sistemi yeniden oluşturma).
4. `reconstruction-agent` → yeniden render; `validation-agent` → yeniden ölç.
5. Sapma durumlarını güncelle (`fixed` / `regressed`), metrik değişimini raporla.
