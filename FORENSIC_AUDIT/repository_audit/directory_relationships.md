# Dizin İlişkileri — reposeninicin Deposu Adli Haritası

**İnceleme tarihi:** 18.12.2026 · **Klon:** tam geçmişli (204 commit) · **Default branch:** `main` (tek branch, tag yok)

## 1. Üst Düzey Yapı (çalışma ağacı, ham_veri hariç sayıldı — envanterde kayıtlı)

| Dizin | Dosya | Rol | Durum |
|---|---|---|---|
| `ham_veri/` | 1232 | Ham indirme deneme logları (v421-v442), ham dökümler, .gz arşivleri — **4.6 GB** | Yerel incelemede silindi (envanter CSV'de tam listesi; .git'ten geri getirilebilir) |
| `DEEPSCAN/` | 1103 | DEEPSCAN çalışma alanı: V373 raporu + analiz çıktıları | Paralel çalışma alanı #1 |
| `betikler/` | 446 | v4xx tur betikleri (indirme döngüleri vb.) | Paralel betik deposu #1 |
| `(KÖK)/` | 272 | 46 adet DURUM_RAPORU_V3xx-V4xx + Yontemler.md + Hatalar.md + özet dosyaları | Rapor çöplüğü |
| `scripts/` | 213 | Sandbox script kopyaları | Paralel betik deposu #2 |
| `TEK_PROJE/` | 184 | **10.12.2026'da doğan "tek proje"** (Project.py + vmp394/ + tests + knowledge) | **10.12 23:08'den sonra HİÇ güncellenmedi** |
| `teslimatlar/` | 114 | Teslimat kopyaları | Paralel teslimat #1 |
| `v393_ciktilar/` | 105 | V393 çıktıları | Sürüm anlık görüntüsü |
| `download/` | 90 | Teslimat klasörü | Paralel teslimat #2 |
| `v404…v417/` (14 klasör) | ~480 | Her V-sürümü için ayrı anlık görüntü klasörü | **Sürüm parçalanmasının ana kanıtı** |
| `log/`, `v365_kanit/`, `kampanya/`, `vmp394/`, `araclar/`, `ongoru/`, `dogrulama/`, `tests/`, `out/`, `knowledge/`, `doc/`, `kanit/`, `PARTIAL_REVERSED/`, `analiz/`, `v374_veri/`, `sohbet_arşivi/`, `upload/`, `orijinal/`, `emulator/`, `ag/` | ~100 | Çeşitli ara çıktılar | Dağınık |

## 2. Sürüm Klasörlerinin Kronolojik Anlamı

- `v404` ilk kez **04.12** commit'lerinde, `v417` **09.12**'de ortaya çıkar. Yani 5 gün içinde 14 ayrı "sürüm klasörü" oluşturulmuş; hiçbiri birbirinin devamı değil, her biri o turun anlık görüntüsü.
- `TEK_PROJE` tam olarak **10.12 20:53'te (V478)** doğar: "tek klasör, tek giriş (Project.py): teşhis→LZMA→bölüm→import→OEP→tohum→devirt→OKV".
- TEK_PROJE'nin son commit'i **10.12 23:08 (V480, v0.8.0)**. Sohbette bundan sonra **19 rapor sürümü daha (V481-V499) + V500-V529** üretilmiştir; **hiçbiri TEK_PROJE'ye entegre edilmedi.**
- V500-V529 raporları GitHub'a **hiç push edilmedi** — yalnızca sandbox'ta bulundu (bu denetimde kurtarıldı: `chat_export/attachments/recovered_not_on_github/`).

## 3. Git Geçmişi Özeti

- **204 commit**, 29.11.2026 13:34 → 14.12.2026 01:42 (repo'daki son commit = V495 teslimatı `4570d69`).
- Sohbet 16.12'ye kadar sürdü; **son 2 günün çalışması (V496-V529) repoya hiç girmedi.**
- Commit yoğunluğu zirvesi: 07-09.12 (29+34+39 = 102 commit / 3 gün).
- Tek yazar, tek branch; tag yok; sürüm takibi commit mesajlarındaki `[Vxxx]` etiketleriyle dolaylı.

## 4. Dizinler Arası Kopya İlişkileri (kanıt: `duplicate_source_analysis.md`)

- `vmp394/` motoru **iki yerde birebir kopya**: kök `vmp394/` ↔ `TEK_PROJE/vmp394/` (18 modül dosyasının tamamı aynı sha256).
- `vmp394_tespitci.py` **3 kopya**: kök, `teslimatlar/`, `TEK_PROJE/download/`.
- `v373_diff.py` **7 kopya** (v40x klasörleri arasında).
- `Yontemler.md` en az 4 kopya (kök, `download/`, `teslimatlar/`, `TEK_PROJE/download/`).

## 5. Sonuç

Depo "tek kaynak ağacı" değil, **her turun ayrı anlık görüntüsünün üst üste yığıldığı bir arşivdir**. TEK_PROJE iddiası 10.12'de doğru yönde atılmış bir adımdı; ancak 2 saat 15 dakika sonra terk edildi ve sonraki 6 günün tüm üretimi (V481-V529: kalkan DLL'leri, KozVM/KozCRC/KozDbg portları, qemu yamaları, mwh host'ları) yalnızca sandbox `scripts/` klasöründeki gevşek betikler olarak kaldı.
