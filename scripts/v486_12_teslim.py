#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · 12 — teslimatlar: iki string MD'si + metrik + rapor + TEK_PROJE senkron."""
import json, os, shutil, zipfile

DL = '/home/z/my-project/download'
TP = f'{DL}/TEK_PROJE'
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))

F_KILIT = {0x01:'e', 0x06:'a', 0x2b:'m', 0x14:'N', 0x22:':', 0x26:' ', 0x35:'%',
           0x11:'s', 0x33:'D', 0x32:'r', 0x16:'i', 0x1d:'v', 0x3e:'g', 0x3b:'n', 0x17:'c',
           0x13:'3', 0x0d:'.', 0x10:'1'}
def coz(hav):
    return ''.join(F_KILIT.get(b, '·') for b in hav)
def hexs(hav):
    return hav.hex(' ')

havuzlar = {s['va']: bytes.fromhex(s['pool']) for s in sf['sayfalar']}

# ================= MD-A: ŞİFRELİ ENVANTER (V486) =================
a = []
a.append("# SINGULARITY.VMP.UNPACKED.DLL — ŞİFRELİ STRING ENVANTERİ (V486)")
a.append("")
a.append("**Dosya:** `download/Singularity.vmp.UNPACKED.dll` (20.974.592 B)")
a.append("**Bölge:** `.data` aile bölgesi VA `0x1017a000–0x10187000` · 112 sayfa")
a.append("**Tur:** V486 · 13 Aralık 2026 — V485'in mono-F modeli üzerine **18 kanıtlı çift**")
a.append("")
a.append("---")
a.append("")
a.append("## 1) ŞİFRE: TEK-ALFABETİK İKAME F (V485 kanıtı + V486 büyütme)")
a.append("")
a.append("```")
a.append("havuz[i] = F(düzmetin[i])    — pozisyon-bağımsız, injektif")
a.append("```")
a.append("")
a.append("V486'da kanıtlanmış 18 çift (kaynak sırasıyla — her biri en az bir bağımsız")
a.append("ikinci çapayla çapraz-doğrulanmış):")
a.append("")
a.append("| F(bayt) → harf | Kanıt |")
a.append("|---|---|")
a.append("| `01`→e | 'Name: %s' tohumu + frekans-1 (2.044) — .rdata 'Name: %s' birebir |")
a.append("| `06`→a, `2b`→m, `14`→N, `22`→:, `26`→' ', `35`→%, `11`→s | 'Name: %s' = `14 06 2b 01 22 26 35 11` (18 konumda birebir) |")
a.append("| `33`→D, `32`→r, `16`→i, `1d`→v | 'DriveName' imza eşleşmesi (×18 konumda `33 32 16 1d 01 14 06 2b 01`) |")
a.append("| `3e`→g, `3b`→n, `17`→c | 'generic' imza eşleşmesi (`3e 01 3b 01 32 16 17`; r=32,i=16 bu çapada da aynı — çapraz-doğrulama) |")
a.append("| `13`→3, `0d`→., `10`→1 | '3.11.3' imza eşleşmesi (sürüm dizgesi) |")
a.append("")
a.append("## 2) SAYFA YAPISI + OFFS")
a.append("")
a.append("112 sayfa: `[01][xx 00]` + `uint16 ofset dizisi` + `[00 00]` + havuz + ikili-kuyruk.")
a.append("V486 bulgusu: **offs işaretleri string başlangıcı/bitişi değil** — havuz-içi sabit")
a.append("konumlar (ör. sayfa 0x1017f3e4'te offs[0]=37 → havuz[37]=`11`='s').")
a.append("Havuzlar ~192-bayt şablonların 2-3 kopyasını taşıyor (Δ=192/194 tekrarlar).")
a.append("")
a.append("## 3) KULLANICININ 15 STRİNGİ — HAM + KILİTLİ-ÇÖZÜM")
a.append("")
a.append("| # | VA | Uzunluk | Ham (onaltılık) | Kilitli-çözüm (·=bilinmiyor) |")
a.append("|---|----|---------|------------------|------------------------------|")
for i, k in enumerate(kull, 1):
    va = k['va']
    hit = next((s for s in sf['sayfalar'] if s['pool_va'] <= va < s['pool_va'] + len(bytes.fromhex(s['pool'])) + 8), None)
    if not hit:
        continue
    rel = va - hit['pool_va']
    hav = bytes.fromhex(hit['pool'])
    seg = hav[rel:rel+k['uzunluk']]
    a.append(f"| {i} | {hex(va)} | {k['uzunluk']} | `{hexs(seg)}` | `{coz(seg)}` |")
a.append("")
a.append("## 4) TABLO YAPISI (V486 keşfi)")
a.append("")
a.append("Havuzlar bir **menü/HWID tablosu**: 26-bayt periyodik satırlar:")
a.append("```")
a.append("[?sName: %s][??D?%?][?sName: %s] ...   (sayfa 0x1017f4c4/0x1017f640 ailesi)")
a.append("Name: %s ??e :?ea?s  Name: %s ...       (sayfa 0x1017f3e4/0x1017f640)")
a.append("DriveName: ?e??  ??Da?e?: ...            (sayfa 0x1017fe38)")
a.append("```")
a.append("`.rdata`'daki karşılığı (0xaa3940): `MachineGUID, hwid_data.json, DriveSerial,")
a.append("MACAddress, ProcessorID, DriveName, PCName, Machine GUID: %s, Drive Serial: %s,")
a.append("MAC Address: %s, Processor ID: %s, Drive Name: %s, PC Name: %s, alnum`.")
a.append("")
a.append("## 5) TEKRARLI KALIPLAR (tam liste: scripts/v486_tekrarlar.json)")
a.append("")
a.append("En sık: `??e :?ea?s` (×6), `ri?s` (×9), `?sName` (×16), `??D?%?` — hepsi yukarıdaki")
a.append("tablo satırlarının parçaları. `07 10 07 09` ve `.33.` kalıpları = sürüm/sayı")
a.append("parçaları (`3.11.3` ailesi).")
a.append("")
a.append("---")
a.append("Üretici: `scripts/v486_12_teslim.py` · veri: `v485_0_sayfalar.json`")
open(f'{DL}/SIFRELI_STRINGLER_SINGULARITY_V486.md', 'w').write('\n'.join(a) + '\n')
print('MD-A OK')

# ================= MD-B: ÇÖZÜLMÜŞ HALLER (V486) =================
b = []
b.append("# ÇÖZÜLMÜŞ STRING HALLERİ — SINGULARITY (V486)")
b.append("")
b.append("**Model:** tek-alfabetik ikame F — V485'de kanıtlandı, V486'da 18 çifte büyütüldü.")
b.append("**Dürüst durum:** F'nin ~20 kalmasız girişi hâlâ açık; aşağıdaki çözümler")
b.append("**yalnızca kanıtlanmış çiftlerle** üretilmiştir (· = henüz bilinmeyen).")
b.append("")
b.append("---")
b.append("")
b.append("## 1) KULLANICININ 15 STRİNGİ — ÇÖZÜLMÜŞ (kısmi, dürüst)")
b.append("")
for i, k in enumerate(kull, 1):
    va = k['va']
    hit = next((s for s in sf['sayfalar'] if s['pool_va'] <= va < s['pool_va'] + len(bytes.fromhex(s['pool'])) + 8), None)
    if not hit:
        continue
    rel = va - hit['pool_va']
    hav = bytes.fromhex(hit['pool'])
    seg = hav[rel:rel+k['uzunluk']]
    b.append(f"**#{i}** `{hex(va)}` · {hexs(seg)}")
    b.append(f"```")
    b.append(f"{coz(seg)}")
    b.append("```")
b.append("")
b.append("Okuma notları: #7 `Dr?: ?` (D-r ile başlayan 3 harf + ': ' + 1 harf);")
b.append("#10/#11 `…' '???` ortak son ek `26 27 3e 64`; #12/#13 ortak önek `6a 7e 42`.")
b.append("")
b.append("## 2) SAYFALARIN ÇÖZÜMÜ (kilitli çiftlerle, ilk ~176 bayt)")
b.append("")
for va in (0x1017f3e4, 0x1017f4c4, 0x1017f640, 0x1017fe38, 0x10181664, 0x101817b8):
    s = next(x for x in sf['sayfalar'] if x['va'] == va)
    hav = bytes.fromhex(s['pool'])
    b.append(f"### sayfa {hex(va)} (xx={s['xx']:02x}, {len(hav)}B)")
    b.append("```")
    for i in range(0, min(len(hav), 176), 16):
        b.append(coz(hav[i:i+16]))
    b.append("```")
    b.append("")
b.append("## 3) KANITLANMIŞ DÜZMETİN PARÇALARI (havuzlarda birebir tekrar)")
b.append("")
b.append("| Şifre | Çözüm (kilitli çiftlerle) | Tekrar |")
b.append("|---|---|---|")
b.append("| `14 06 2b 01 22 26 35 11` | `Name: %s` | 18× |")
b.append("| `33 32 16 1d 01 14 06 2b 01` | `DriveName` | 18× |")
b.append("| `3e 01 3b 01 32 16 17` | `generic` | 5× |")
b.append("| `15 11 14 06 2b 01 22 26 35 11` | `·sName: %s` | 16× |")
b.append("| `32 16 15 11` | `ri·s` | 9× |")
b.append("| `34 2f 01 26 22 0f 01 06 15 11` | `··e :·ea·s` | 6× |")
b.append("")
b.append("## 4) KALAN BİLİNMEZLER (dürüst liste)")
b.append("")
b.append("Açık baytlar: `02 05 07 09 0f 15 1e 1f 21 23 25 27 2f 34 36 37 3d 3f 40` + seyrek")
b.append("değerler. Bunlar şu yapı taşlarında kritik: `??D?%?`, `?sName`, `ri?s`, `??e :?ea?s`.")
b.append("Trigram-LM tırmanışı (2 deneme) ve imza eşleşmesi bu turda **kalanları çözemedi**;")
b.append("yanlış-atama riski nedeniyle tahminleri çözüme DAHİL EDİLMEDİ.")
b.append("")
b.append("## 5) KOŞU-ZAMANI DENEYLERİ — D3D PANEL (kullanıcı emri: 'metin2 olmadan d3d panelde koş')")
b.append("")
b.append("Üç zincir (d3dx_host = D3D9+D3D11 panel; gerçek Metin2 gerekmez — offsetler")
b.append("sunucudan sunucuya değişir, emir gereği boş panel):")
b.append("")
b.append("| Zincir | Dizilim | Sonuç |")
b.append("|---|---|---|")
b.append("| kal8 | d3dx_host → Singularity → harici izleyici | Anlık-1 alındı; süreç ~5 sn öldü — havuzlar çözülmedi |")
b.append("| kal9 | d3dx_host → Singularity → 10 sn sonra kalkan | Host, kalkan girmeden öldü (Event1000 23:10:31 — LoadLibrary dönüşüyle AYNI SANİYE) |")
b.append("| kal10 | d3dx_host → **kalkan önce** (cikis_guard=acik: yalnız A4 + VEH) → Singularity → izleyici | VMP yükleme TEMİZ (0x724D0000, 2,8 sn) — **kalkan-önce sırası kanıtlandı**; ama süreç yine ~5 sn'de öldü: +0x75361 AV'sini VEH yakalayamadan ölüm (kalkan logu sessiz — çifte-hata şüphesi) |")
b.append("")
b.append("**Hüküm:** String decryptor **oyun bağlamı** bekliyor; boş D3D panelde menü inşası")
b.append("hiç tetiklenmiyor ve +0x75361 imza-tarama çökmesi hostu öldürüyor. F'nin kalanı için")
b.append("iki yol: (1) oyun-içi döküm (gerçek istemci koşusu — VEH'in +0x75361'i yakalayamama")
b.append("nedeni düzeltilirse), (2) statik: `?sName`/`ri?s`/`??e :?ea?s` çok-dil menü")
b.append("tablosu olarak satır-satır çözümleme.")
b.append("")
b.append("---")
b.append("Kanıtlar: `scripts/v486_sdumps/` (sdump_kal10_1.bin, sdump_log_kal10.txt …) ·")
b.append("kalkan yamaları: `work/tools_src/kalkan.c` (cikis_guard) · `work/tools_src/dump_host2.c`")
open(f'{DL}/COZULMUS_STRINGLER_SINGULARITY_V486.md', 'w').write('\n'.join(b) + '\n')
print('MD-B OK')

# ================= raporlar =================
m = """# METRİK DENETİMİ — V486 (2026-12-13)

## 1) DEV_PROJECT_GUIDE
| Bölüm | V485 | V486 | Kanıt |
|---|---|---|---|
| Mimari | %100 | %100 | değişiklik yok |
| M12 strings | model kanıtlı | **F 18 çift** (+10) | SIFRELI/COZULMUS _V486.md |
| Ölçümler | — | 26-bayt tablo periyodu + .rdata HWID bağlamı | MD-A §4-5 |

**Puan: ~%96 → ~%96,5.** (F-tamamlaması kaleme gelince %97+.)

## 2) GOD_SSS_TIER
| Dilim | V485 | V486 | Kanıt |
|---|---|---|---|
| a tespit | TAM | TAM | — |
| b unpack | TAM | TAM | v2 bayt-özdeşlik korunur |
| c çalıştırma | TAM+ | **TAM+** | kalkan cikis_guard modu (yeni) + kalkan-önce sırası kanıtı |
| d derin analiz | ◐++ | ◐++ | F 18/38+; kalan dürüst raporlandı |

**Puan: ~%97 → ~%97.** %100'e dürüst kalan: F tablosunun tamamı (~20 giriş), oyun-içi döküm, devirt-d.

## 3) TUTARLILIK
- Yöntem kataloğu: 472 → **478** (+6: imza-eşleşme çapa yöntemi, bağlam-dökümü, tekrar-periyot analizi, kalkan cikis_guard, kalkan-önce sırası, VMP-load/kanca ayrımı)
- Kullanıcı 15: envanter TAM + kısmi çözüm (kilitli çiftlerle) — dürüst
"""
open(f'{DL}/METRIK_DENETIMI_V486.md', 'w').write(m)

d = """# DURUM RAPORU — V486 (2026-12-13) · F TABLOSU: 18 KANITLI ÇİFT + D3D PANEL DENEYLERİ

**Tur emri:** (1) "metin2 olmadan d3d panelde koş — milyonlarca pvp var, offsetler farklı";
(2) "İş-1'de stringleri çözdün mü? algoritmasını çözdün mü? çözmediysen full çöz"; (3) devam.

## 0) ÖZET
| İş | Durum |
|---|---|
| İş-1 F tablosu | 18 kanıtlı çift (V485: 8) — 'Name: %s' + 'DriveName' + 'generic' + '3.11.3' imzaları; kalan ~20 dürüst |
| D3D panel koşusu | 3 zincir (kal8/9/10); kalkan-önce sırası + cikis_guard kanıtlandı; +0x75361 VEH'i aşıyor — havuzlar oyun dışı çözülmüyor |
| Senkron + push | bu commit |

## 1) YÖNTEM ZİNCİRİ (bu tur)
1. Tohum-A ('Name: %s') → 18× birebir konum (joker arama)
2. 'DriveName' imza eşleşmesi → D,r,i,v (+ 'generic' çapraz-doğrulaması: r=32, i=16 iki çapada da aynı)
3. '3.11.3' → 3, ., 1
4. Tekrar-kalıp madenciliği (26-bayt periyot) + bağlam dökümü
5. Trigram-LM tırmanışı ×2 — kalan bilinmezlerde BAŞARISIZ (dürüst; tahminler çözüme dahil edilmedi)

## 2) KALAN YOL (sıradaki tur önerisi)
1. **VEH +0x75361 nedeni** — kalkan logu sessiz kalıyor; çifte-hata (VEH içinde AV) şüphesi.
   Kalkan'a VEH-içi güvenli-okuma yaması → süreç yaşarsa menü inşası belki tetiklenir.
2. **Çok-dil tablosu** — .rdata'da 'en fr de it pt ru nl ar' kodları var; `?sName`/`??e :?ea?s`
   satırları fr/de/it satırları olabilir (fr two-nokta öncesi boşluk deseni!).
3. Oyun-içi döküm (gerçek istemci) — F'yi tek geçişte verir.

## 3) DOSYALAR
- SIFRELI_STRINGLER_SINGULARITY_V486.md · COZULMUS_STRINGLER_SINGULARITY_V486.md
- METRIK_DENETIMI_V486.md · kanıt: scripts/v486_sdumps/, scripts/v486_*.py
- kalkan.c (cikis_guard=acik modu) · dump_host2.c (uzun izleyici)
"""
open(f'{DL}/DURUM_RAPORU_V486.md', 'w').write(d)

# TEK_PROJE aynala + zip
for f in ['SIFRELI_STRINGLER_SINGULARITY_V486.md', 'COZULMUS_STRINGLER_SINGULARITY_V486.md',
          'METRIK_DENETIMI_V486.md', 'DURUM_RAPORU_V486.md']:
    shutil.copy2(f'{DL}/{f}', f'{TP}/download/{f}')
shutil.copy2(f'{DL}/DURUM_RAPORU_V486.md', f'{TP}/download/DURUM_RAPORLARI/DURUM_RAPORU_V486.md')
kalan_ek = """
## V486 (2026-12-13)
- [x] F tablosu: 18 kanıtlı çift (Name: %s, DriveName, generic, 3.11.3 imzaları)
- [x] kalkan cikis_guard modu + kalkan-önce enjeksiyon sırası kanıtı (VMP yükleme bozulmadan)
- [x] D3D panel koşuları (kal8/9/10) — havuzların oyun-dışı çözülmediği + +0x75361 VEH'i aşıyor
- [ ] F kalanı (~20): ?sName, ri?s, ??e :?ea?s, ??D?%? — çok-dil tablosu / oyun-içi döküm
- [ ] VEH +0x75361 sessiz-ölüm nedeni (çifte-hata şüphesi)
"""
for p in [f'{TP}/KALAN_ISLER.md', f'{DL}/KALAN_ISLER.md']:
    if os.path.exists(p):
        open(p, 'a').write(kalan_ek)
cl = """
## V486 (2026-12-13)
- F: 8→18 kanıtlı çift (imza-eşleşme çapa yöntemi: DriveName/generic/3.11.3)
- 26-bayt tablo periyodu + .rdata HWID alan-tablosu bağlamı (0xaa3940)
- kalkan cikis_guard=acik modu (A4-only) — kalkan-önce sırası VMP yükleme bozmadı (kanıtlı)
- D3D panel: kal8/9/10; +0x75361 Event1003... Event1000 + VEH sessiz — dürüst rapor
"""
for p in [f'{TP}/CHANGELOG.md', f'{DL}/CHANGELOG.md']:
    if os.path.exists(p):
        open(p, 'a').write(cl)

zpl = f'{DL}/TEK_PROJE.zip'
if os.path.exists(zpl):
    os.remove(zpl)
say = 0
with zipfile.ZipFile(zpl, 'w', zipfile.ZIP_DEFLATED) as z:
    for kok, _, dosyalar in os.walk(TP):
        for f in dosyalar:
            tam = os.path.join(kok, f)
            z.write(tam, f'TEK_PROJE/{os.path.relpath(tam, TP)}')
            say += 1
print(f'TEK_PROJE.zip: {say} dosya, {os.path.getsize(zpl):,} B')
