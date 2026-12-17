---
description: Çıkarılmış mekanizmayı yeni bir konu/karakter/mekâna uyarlar, invariant'ları doğrular
argument-hint: "<değişiklikler, örn. 'karakter=kedi, mekân=mutfak, süre=30s'>"
---

Değişiklik talebi: `$ARGUMENTS`

1. `intelligence/adaptation_matrix.json`'u oku. İstenen her değişikliği bir `variable` ile eşleştir;
   eşleşmeyen değişiklik bir invariant'ı ihlal ediyorsa DUR ve kullanıcıya hangi kuralın bozulacağını söyle.
2. Değişen her variable için `revalidate` listesindeki invariant'ları belirle.
3. Yeni bir varyant klasörü oluştur: `reconstruction/variants/<kısa_ad>/params.json` — yalnızca
   değişen parametreler (geri kalanı DNA'dan miras).
4. Süre değiştiyse `duration_scaling` kurallarını uygula (oransal vs sabit kare süreler).
5. `reconstruction-agent`'ı varyant için çağır → `output/<kısa_ad>.mp4`.
6. Her invariant için `check` testini çalıştır; sonucu `reconstruction/variants/<kısa_ad>/invariant_check.json`'a yaz.
7. Rapor: korunan invariant'lar, bozulanlar, nedenleri.
