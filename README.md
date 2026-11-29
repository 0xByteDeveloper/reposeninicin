# reposeninicin — DeepScan Kalıcı Hafıza Deposu

Bu depo, chat.z.ai ajan turlarının (MAXWORK DEEPSCAN) kalıcı hafızasıdır.
Sandbox sıfırlansa bile her şey buradan geri yüklenir.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `Rapor.md` | 0xByteDeveloper GitHub portföyünün (28 repo) tam derin tarama raporu |
| `Yontemler.md` | chat 40ecabba sohbetinden çıkarılan TÜM tersine mühendislik yöntemleri (Y1-Y45): araç envanteri (rea/reu/Ghidra/x64dbg/CE — hangisi çalıştı hangisi yetmedi), mutasyon devirt, VM emülasyon+oracle, statik unpack, known-plaintext, ders katalogu |
| `Analiz_Raporu.md` | DerlenenSonuclar.rar + test641.vmp.rar tam tersine mühendislik raporu: ORJ 3.9.4 MUTASYON 42/42, VIRT/ULTRA 7/7+14/14 oracle birebir, PACK .text %100 + OEP 32/32, ALL %96,5 + KEY 0x8083A827 + 36.753 string, 40MB V341 ALL çözüldü |
| `araclar/` | Bu turla yazılan 8 analiz aracı (Python: capstone+unicorn+pefile) |
| `kanit/` | Çözülen bölüm görüntüleri + emülasyon/teşhis rapor JSON'ları |

## Sonraki tur buradan başlar

Açık kalemler: Analiz_Raporu.md §8 (VEH değeri, .pdata koşu-anı şifresi, ULTRA etiketleme
test641'e uygulama, debugger_usermode akış analizi, improtprotection .f+! import envanteri).

## 2026-11-30 Güncellemesi — Hata Otopsisi + Yöntem Kumbaresi

- **Hatalar.md** — 7 günlük sohbetin (151 mesaj, V301-V346) tam hata otopsisi:
  15 çöken tur, 7x tekrarlanan mesaj, 6 öfke noktası, MyRepo silinmesi, vm_count
  12MB→6MB→3MB downgrade zinciri, teslimat-indirilemedi spiralı — her biri mesaj
  numarası + alıntı + kök neden + önlem kuralıyla.
- **Yontemler.md** — 46 turda KANITLANMIŞ tüm tersine mühendislik yöntemleri:
  teşhis, LZMA/İMPORT/OEP unpack, mutation/virtualization devirt, oracle,
  anti-analiz, differential motor analizi (V341-V346), ortam/derleme, kurtarma,
  API madenciliği + "yeni DLL verildiğinde" hızlı başvuru sırası.
- **sohbet_arşivi/** — kaynağın ham hali (151 mesajın tam transkripti + kullanıcı mesaj indeksi).
