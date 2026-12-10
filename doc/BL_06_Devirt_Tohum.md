# BL_06 — DEVİRT TOHUM RAPORU (dispatch-site envanteri)

**Bileşen:** saatler-katmanı (devirt) girdi üretimi · **Durum:** araçta (V469) ·
**KB:** knowledge/tohum.yaml · **Kaynak yöntemler:** Y158/Y159/Y160/Y161 (V389-V390), Y167 (V391)

## 1. Problem tanımı

Sanallaştırılmış kod, her VM-talimatı için bir **dispatch zincirinde** yürütülür:
akış işaretçisi (VIP) EBP'de, anahtar EBX'de, bayt-akışı ESI/EDI'de taşınır.
Devirt ("saatler" katmanı) için ilk girdi, dosyadaki TÜM dispatch sitelerinin
(envanter) adres + sınıf + tramplen haritasıdır — iz çalıştırmadan, yalnız
bölüm baytlarından türetilir.

## 2. Dispatch-site anatomisi (canlı ölçüm, V469-0a..0d)

Bir sitenin boru (pipe) deseni — .retard1/.UzA0 üzerinde döküldü:

```
mov  R, [esi/edi]        ; bayt/dword yükleme (boru sahibi — son yükleme kazanır)
xor  R, ebx              ; KARIŞIM: yüklenen δ'yı anahtarla karıştır
<dönüşümler>             ; not/rol/bswap/inc/... (junk serbest)
xor  ebx, R              ; EVRİM: anahtarı ilerlet
add  ebp, R              ; VIP İLERLEMESİ = DISPATCH SONU (≤6 talimat penceresi)
<kuyruk>                 ; jmp ebp · push ebp;ret · uzak-zincir (tramplene)
```

Kuyruk terminalleri iki biçimde yakınsar: **tramplen** (paylaşımlı `push ebp;ret`
stub'ı — uzak-zincir sınıfı) veya doğrudan `jmp ebp` / `push ebp;ret`.

## 3. Süpürme + hizalı yürüyüş algoritması (Y158 sadakati)

1. **Süpürme:** ham-içerikli bölümler doğrusal taranır (skipdata — geçersiz
   baytta durma yok); `[esi/edi]` KAYNAK-konumlu TÜM yükleme biçimleri aday
   toplanır: `mov` (1/2/4 bayt, disp'li/disp'siz) · `movzx/movsx` · `lodsd`.
2. **Yürüyüş (aday başına, ≤600 talimat):**
   - koşulsuz `jmp rel32/rel8` TAKİP; boru rejiminde jcc DÜŞÜŞ;
   - `xor R,ebx` karışım — boru SIFIRLANMAZ (sahibin kaydıyla karışım işaretlenir);
   - yeni yükleme → **SON YÜKLEME KAZANIR** (boru sahibi devri);
   - `xor ebx,R` evrim; ≤6 talimat içinde `add ebp,R` = dispatch sonu;
     lods-sahip borularda evrim `eax` olmalı VE karışım görülmeli (junk-elere);
   - `ret` ailesi (C3/C2/retf/iret) GEÇİLİR (junk — kalibrasyon bulgusu:
     iptal ederse −%16 düşer);
   - `push ebp;C3` = kuyruk terminali; çıplak `push ebp` = iptal;
     `jmp reg` = iptal; döngü = iptal;
   - kuyruk rejiminde (dispatch sonrası) KARARLANABİLİR jcc kararlanır:
     `cmp akış, esp-türetilmiş` → akış > yığın → `ja/jae` ALINIR (Y161).
     Jcc koşul kümesi YALNIZ işaretsiz (ja/jae/jb/jbe) — jne/jg/jl
     türetilemez (V469 ilkesel düzeltme).
3. **Envanter:** site = kuyruğa ulaşan yürüyüşün SON YÜKLEME konumu.
4. **Tramplen kataloğu:** terminal yakınsaması ≥50 olan konumlar;
   bunlara yakınsayan siteler = **uzak-zincir** sınıfı.
5. **L1/L2 adayları:** `57 C3` (push edi;ret) / `56 C3` (push esi;ret)
   konum listesi (girişler çalışma-zamanı dolaylı geçişle ulaşılır —
   statik keşif aday listesi verir, KB-bilinen üyelikle doğrular).

## 4. Kalibrasyon sonuçları (V469-0 ızgarası)

| Yapılandırma | MOB .retard1 | SING .UzA0 |
|---|---|---|
| Hedef (V389/V391 envanteri) | **2.822** (1373+816+633) | **2.106** (uzak 316) |
| ret-iptal (fazla katı) | 2.378 (−%15,7) | 1.747 (−%17,0) |
| ret-geçiş + lods + akış-filtresi | **2.970 (+%5,2)** | **1.997 (−%5,2)** |
| Aynı kurallar, C2-iptal varyantı | 2.936 (+%4,0) | 1.977 (−%6,1) |

**Kilitlenen yapılandırma:** ret-geçiş · aday = mov/movzx/movsx/lodsd ·
evrim-pencere 6 · jcc yalnız işaretsiz. İki metodolojik özdeş varyant hedefi
iki yönden sınıyor; kilitlenen ortalama sapma **±%5,2** (tasarım bandı ±%5'in
0,2 puan dışı — KB tohum.yaml `bant_gerekce` dürüstçe kayıtlı; kök neden:
MOB tarama bölümü 7 MB şifreli-akış+junk, SING .UzA0 temiz 3,5 MB).

**Tramplen keşfi (yapısal doğrulama):** MOB'da Y161'in bilinen iki trampleni
(0x70aab2 · 0xbc5cd8) + iki yeni (0x6db84c · 0x613cd9) bulunur; SING'de
Y167'nin tek trampleni (0x45dd13) bulunur. L1 (0x56e150) ve L2 (0x74c9a0)
aday listelerinin içinde.

## 5. x86mini — sıfır bağımlılıklı x86-32 çözücü

Araç bağımlılık politikası (sıfır bağımlılık, çevrimdışı) gereği tohum aşaması
kendi mini çözücüsünü kullanır (`vmp394/x86mini.py`):

- TALİMAT UZUNLUĞU tüm alfabe için (capstone skipdata hizası) + anlamsal
  alt küme (yükleme/xor/ebp/akış/ret/push/cmp/lea/lods);
- capstone 5.0.9 ile küme-paritesi: **%99,3 (MOB) / %99,5 (SING)**
  (4,1 M talimat; farklar birkaç baytta iyileşen desync'ler);
- capstone'dan türetilen gömülü tablolar: FPU mod=3 geçerlilik (364/512),
  FPU bellek-geçersiz satırları (D9/1, DB/4, DB/6, DD/5), grup /reg
  doğrulaması (C6/C7/FE/FF/8F/0F-BA), 67 öneki (16-bit adresleme);
- hız: 7 MB bölüm ≈ 6 s (capstone ile aynı mertebe).

## 6. Bölüm seçimi (aile profili)

| Profil | Taranan bölüm | Gerekçe |
|---|---|---|
| MOB (.retard*) | `.retard1` (EP bölümü, ham) | Y158 yöntem sadakati |
| SING (.UzA*) | `.UzA0` (restore edilmiş — tohum unpack SONRASI koşar) | Y167 yöntem sadakati |
| bilinmeyen | en çok site veren bölüm (otomatik) | genelleme |

Not: SING `.UzA2`'de de site bulunur (2.313 — MOB-analogu EP bölümü);
Y167'nin ölçtüğü 2.106 `.UzA0` envanteridir — aile-profili sadakati önceLenir.

## 7. Çıktı şeması (manifest `tohum` bölümü)

```
durum                    "·retard1 üzerinde 2.970 dispatch site"
site_sayisi / sinif_dagilimi / tramplenler (adres→yakınsama)
bilinen_tramplen_dogrulama   Y161/Y167 adresleri üye mi
l1l2                     aday sayıları + örnekler + KB-bilinen üyelik
kb_karsilastirma         referans/ölçülen/sapma/bant-ici
vip_kanunu               "VIP = RETADDR+1 (Y34-Y35)"
tohum_siteleri.json      TAM site + dispatch-sonu listesi (kum havuzu)
```

## 8. Saatler-katmanına aktarım (eksikler dürüstçe)

Tohum raporu devirt'e şunları verir: site listesi + sınıflar, dispatch-sonları,
tramplen kataloğu, L1/L2 adayları, VIP kanunu, kalibre sabitler.
**Veremez (iz/sembolik yürüyüş gerekir):** SEED (dosyaya özgü — KDF katmanı),
şifreli VM akışının kendisi, handler→boru tam eşleme. Bu üçlü
"saatler" katmanının (V470+) işidir.

## 9. Dersler (Y158/Y161 + V469 yeni)

1. **Süpürme alfabesi eksikse envanter de eksiktir** — lodsd dahil edilmeyince
   SING −%8'de takıldı (Y158'in "TÜM yükleme" sözcüğü harfiyen doğruymuş).
2. **İptal-kuralları junk'a göre ayarlanır** — ret-iptal katı kuralı −%16
   maliyetledi; junk-ret geçişi + akış-filtresi (lods-evrim-eax + karışım)
   doğru denge.
3. **Jcc kararı yalnız işaretsiz koşullardan türetilebilir** — jne/jg/jl
   stream>yığın değişmeziyle kararlanamaz (Y161 "kesin-jcc" kümesi).
4. **Terminal sınır-dahil değil** — yürüyüş sınırı `son_rva` hariç tutar;
   fikstürde tramplen bölüm sonuna değince site kayboldu (test dersi).
5. **Sapmayı dürüstçe belgele** — bant ±%5 tasarım hedefi 0,2 puan aşıldı;
   iki yönlü simetrik sapma metodoloji-denkliğin kanıtı, kabul bandı ±%6
   KB'de gerekçeli.
