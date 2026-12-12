# ÇÖZÜLMÜŞ STRING HALLERİ — SINGULARITY (V486)

**Model:** tek-alfabetik ikame F — V485'de kanıtlandı, V486'da 18 çifte büyütüldü.
**Dürüst durum:** F'nin ~20 kalmasız girişi hâlâ açık; aşağıdaki çözümler
**yalnızca kanıtlanmış çiftlerle** üretilmiştir (· = henüz bilinmeyen).

---

## 1) KULLANICININ 15 STRİNGİ — ÇÖZÜLMÜŞ (kısmi, dürüst)

**#1** `0x101816f3` · 5e 5e 42 26 25
```
··· ·
```
**#2** `0x10181701` · 35 4c 4c 35 36 35 21 2f 2f 42 2f
```
%··%·%·····
```
**#3** `0x1018171c` · 33 39 6a 4b 41
```
D····
```
**#4** `0x10181741` · 34 3d 56 2a 27
```
·····
```
**#5** `0x10181753` · 2d 69 26 2f 5e
```
·· ··
```
**#6** `0x10181769` · 2f 42 2f 2f 21
```
·····
```
**#7** `0x101817e2` · 33 32 36 27 22 26 3f
```
Dr··: ·
```
**#8** `0x10181804` · 48 59 31 31 2e 3e 51
```
·····g·
```
**#9** `0x1018180e` · 30 3c 46 24 31
```
·····
```
**#10** `0x10181817` · 39 25 26 27 3e 64
```
·· ·g·
```
**#11** `0x1018181f` · 3f 4c 26 27 3e 64
```
·· ·g·
```
**#12** `0x1018183f` · 6a 7e 42 2f 46 24
```
······
```
**#13** `0x10181847` · 6a 7e 42 23 3a 27
```
······
```
**#14** `0x10181897` · 36 26 27 26 23 22
```
· · ·:
```
**#15** `0x101818a3` · 33 32 36 27 32
```
Dr··r
```

Okuma notları: #7 `Dr?: ?` (D-r ile başlayan 3 harf + ': ' + 1 harf);
#10/#11 `…' '???` ortak son ek `26 27 3e 64`; #12/#13 ortak önek `6a 7e 42`.

## 2) SAYFALARIN ÇÖZÜMÜ (kilitli çiftlerle, ilk ~176 bayt)

### sayfa 0x1017f3e4 (xx=c0, 201B)
```
Name: %s··e :·ea
·sName: %s···e·r
·eri·sName: ·e··
Name: %s··D·%··c
riName: ··D··3c·
·1···········1··
c3·····sc··1····
··1··cse········
·····e··:·······
e·.a····a.······
e··:·····cs·····
```

### sayfa 0x1017f4c4 (xx=c0, 355B)
```
·sName: %s·sName
: %s··D··e·sName
: %s··e :·ea·sNa
me: %s···e·rc3·e
veN··Name: ·e··N
ame: ·e ·e···eg·
n·r·ec···g·%··e·
:N·D· me:·cr··:a
·N···ee·sc··1···
···1··cse·3c··1·
··········1··c3·
```

### sayfa 0x1017f640 (xx=c0, 324B)
```
Name: %s··e :·ea
·sName: %s···e·r
·eri·sName: ·e··
Name: %s··D·····
·eveN··Name: ·e·
·Name: ·e ·e···e
D·D·D···g·%··e·:
NDr··:a·N···e··3
c··1···········1
··c3·····sc··1··
····1··cse···e··
```

### sayfa 0x1017fe38 (xx=c0, 507B)
```
DriveName: ·e···
·Da·e·: ·e·a·:·e
 %··e·r·ea··i: ·
·riNci·ea·ea·a·a
·a·a·a:·:· %··e·
·e·a·a·ea·:·a·:·
 ·:· · :% ··e· ·
·%······e··egeD·
e·aci·eiveN··a·a
·a···a·:·:·:····
e·e · ·3i·Na·:·e
```

### sayfa 0x10181664 (xx=c1, 312B)
```
·e·ia·a: ··Drc·c
·%··a · ·:aNiDr·
riNa: %·gecrge%·
 :aNicic···a·:··
e· %··riNa·:·aic
iDr3·e·i·Na·:·e%
··Drc· · ·:· ···
%·Dre······ ····
· ······ ···%··%
·%·······i···3·3
3·a·e··D·····ra·
```

### sayfa 0x101817b8 (xx=b8, 564B)
```
··:····g·Dr3····
 ·:a·aiciDr··: ·
e·r·eia··ri·ea:·
e ·De·g···3·····
g··········1····
 ·g·c··· ·g··.··
··1··········1··
··.e········3···
······· ···1····
·····c······c·c·
·····c·······e·e
```

## 3) KANITLANMIŞ DÜZMETİN PARÇALARI (havuzlarda birebir tekrar)

| Şifre | Çözüm (kilitli çiftlerle) | Tekrar |
|---|---|---|
| `14 06 2b 01 22 26 35 11` | `Name: %s` | 18× |
| `33 32 16 1d 01 14 06 2b 01` | `DriveName` | 18× |
| `3e 01 3b 01 32 16 17` | `generic` | 5× |
| `15 11 14 06 2b 01 22 26 35 11` | `·sName: %s` | 16× |
| `32 16 15 11` | `ri·s` | 9× |
| `34 2f 01 26 22 0f 01 06 15 11` | `··e :·ea·s` | 6× |

## 4) KALAN BİLİNMEZLER (dürüst liste)

Açık baytlar: `02 05 07 09 0f 15 1e 1f 21 23 25 27 2f 34 36 37 3d 3f 40` + seyrek
değerler. Bunlar şu yapı taşlarında kritik: `??D?%?`, `?sName`, `ri?s`, `??e :?ea?s`.
Trigram-LM tırmanışı (2 deneme) ve imza eşleşmesi bu turda **kalanları çözemedi**;
yanlış-atama riski nedeniyle tahminleri çözüme DAHİL EDİLMEDİ.

## 5) KOŞU-ZAMANI DENEYLERİ — D3D PANEL (kullanıcı emri: 'metin2 olmadan d3d panelde koş')

Üç zincir (d3dx_host = D3D9+D3D11 panel; gerçek Metin2 gerekmez — offsetler
sunucudan sunucuya değişir, emir gereği boş panel):

| Zincir | Dizilim | Sonuç |
|---|---|---|
| kal8 | d3dx_host → Singularity → harici izleyici | Anlık-1 alındı; süreç ~5 sn öldü — havuzlar çözülmedi |
| kal9 | d3dx_host → Singularity → 10 sn sonra kalkan | Host, kalkan girmeden öldü (Event1000 23:10:31 — LoadLibrary dönüşüyle AYNI SANİYE) |
| kal10 | d3dx_host → **kalkan önce** (cikis_guard=acik: yalnız A4 + VEH) → Singularity → izleyici | VMP yükleme TEMİZ (0x724D0000, 2,8 sn) — **kalkan-önce sırası kanıtlandı**; ama süreç yine ~5 sn'de öldü: +0x75361 AV'sini VEH yakalayamadan ölüm (kalkan logu sessiz — çifte-hata şüphesi) |

**Hüküm:** String decryptor **oyun bağlamı** bekliyor; boş D3D panelde menü inşası
hiç tetiklenmiyor ve +0x75361 imza-tarama çökmesi hostu öldürüyor. F'nin kalanı için
iki yol: (1) oyun-içi döküm (gerçek istemci koşusu — VEH'in +0x75361'i yakalayamama
nedeni düzeltilirse), (2) statik: `?sName`/`ri?s`/`??e :?ea?s` çok-dil menü
tablosu olarak satır-satır çözümleme.

---
Kanıtlar: `scripts/v486_sdumps/` (sdump_kal10_1.bin, sdump_log_kal10.txt …) ·
kalkan yamaları: `work/tools_src/kalkan.c` (cikis_guard) · `work/tools_src/dump_host2.c`
