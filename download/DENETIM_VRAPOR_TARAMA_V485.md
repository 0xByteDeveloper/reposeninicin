# V-RAPORLARI TAM EKSİK TARAMASI (V485 · İş-2)

Taranan: **154 rapor** (V372–V484, `download/` + `TEK_PROJE/download/DURUM_RAPORLARI/`).
Kullanıcı talimatı: *yöntem / algoritma / formül / ilerleyiş biçimi / katmanlı ilerleme* —
tarama anahtarları: yöntem, algoritm, formül, katman, Y4xx kodları, deney, kanıt, bulgu.

**Sonuç: 107/154 rapor** en az bir yöntem-algılama anahtarı içeriyor.

Hiçbir anahtar içermeyen raporlar (muhtemel özet/ara raporlar):
- DURUM_RAPORU_V372.md

## Katmanlı ilerleme algılaması — TEK_PROJE'de yaşıyor mu?

**EVET — üç mekanizma:**

1. **Aşama boru hattı:** `BUTUN_ASAMALAR = tespit → lzma → sürüm → bolum → import → oep →
   (devirt/okv/tohum) → idata (V479) → strings (V481)` — `Project.py --stage` tek giriş;
   her aşama katman sırasına göre çalışır, sonraki aşama öncekinin çıktısını yeniden
   algılar (örn. `--stage strings` UNPACKED girdiyi tanır ve salt-okur çalışır — 178 test).
2. **Tespitçi (asama_tespit.py + vmp394_aile.yar):** dosya ailesini ve hangi katmanda
   olduğunu otomatik belirler → `file → teşhis → unpack` tek-komut hattı (V468).
3. **Manifest (manifest.py):** her aşama girdi/çıktı/bütünlük kaydı düşer → ilerleme
   katman-katman izlenebilir ve **sırayla doğrulanabilir**.

## Bu turun V-Raporlarına eklenen yeni yöntemler (aktarım listesi)

| Yöntem | Kaynak koşu | Aktarım hedefi | Durum |
|---|---|---|---|
| Bellek-tarama ile modül tabanı bulma (loader kilidi beklemeden) | V485 kal7 | dump_host.c (`work/tools_src`) | ✅ kodda |
| Guard-page yutucu mini-VEH (0x80000001) | V485 kal6 | dump_host.c | ✅ kodda |
| Harici süreç-izleyici anlık-görüntüleyici (ReadProcessMemory) | V485 kal8 | dump_host2.c | ✅ kodda |
| ASLR yeniden-konumlama tablosu ayrımı (delta=taban>>16) | V485 kal7/kal8 | MD-B §3 | ✅ raporlandı |
| VMP hedeflerinde kalkan-inline-kanca yasağı (stealth=acik) | V485 kal1-3 | MD-B §3 | ✅ raporlandı |
| Tek-alfabetik ikame kanıtı (farklı-hiza tekrar testi) | V485 İş-1 | MD-A §1 | ✅ raporlandı |

Dürüst kalan aktarım eksikleri: F tablosu (açık problem — MD-B §6'daki iki yol);
devirt katmanı (İş-3 sürüyor, hedef RVAlar hazır: +5282D8, +BE0184, +BEE4F9).
