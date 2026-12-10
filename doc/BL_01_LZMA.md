# BL_01 — LZMA STATİK UNPACK (5-Adım Reçete)

**Bileşen:** 12-bileşen envanteri #2 · **Durum:** araçta (V468) · **KB:** knowledge/lzma.yaml
**Kanıt zinciri:** Y16 (format, kaynak-okuma) → Y22 (taç reçete) → V332-V334 (ALL
üzerinde sıfır bilinmeyen) → V468-0b/0d (MOB+SING canlı doğrulama, 8/8 bayt-özdeş)

## 1. Format bilgisi (motor 3.5.1 kaynağından)

- Packer LZMA seviye=9, dictSize=1<<24, writeEndMark ile sıkıştırır.
- **props `5D 00 00 00 01` AYRI 5 bayt** olarak durur (akışa gömülü değil).
- Akış **başlıksız** (LZMA-ALONE 13-baytlık başlık YOKTUR) ve **boyutsuz**
  (`LzmaDecode(..., -1, ...)`) — son bulma end-marker ile.
- Statik çözüm (Python stdlib):

```python
import lzma
filtre = [{'id': lzma.FILTER_LZMA1, 'dict_size': 1 << 24, 'lc': 3, 'lp': 0, 'pb': 2}]
d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=filtre)
icerik = d.decompress(dosya[kaynak_ham:], max_length=512 * 1024 * 1024)
```

## 2. PACKER_INFO tablosu

- Girdi = 8 bayt: `{uint32 Src; uint32 Dst}`.
- **Src = RVA uzayı** (V468-0b canlı ölçüm — Y16 metnindeki Src tanımı netleştirildi).
- İlk girdi: `{props_RVA, 5}` — Dst=5 props bayt sayısı.
- Sonraki girdiler: `{akış_src_RVA, hedef_bölüm_VA}`.
- Dizi, **src'si ham uzaya eşlenmeyen ilk girdide biter**; sonrası şifreli bölge.
- Keşif deseni: dosyada `<props_RVA><00000005>` 8 baytı ara. Yedek: aynı desen
  props ham-ofset ile (aile-dışı varyasyon sigortası).

## 3. Beş adım (araç sırası)

```
1. Bölüm tablosu: vsz>0 & rsz=0 bölümleri belirle (içerik paketlenmiş)
2. props imzası 5D 00 00 00 01 → dosyada TEK aday olması beklenir (çoklu = uyarı)
3. PACKER_INFO: <props_RVA><00000005> deseni → tablo → {Src,Dst} girdileri
4. LZMA FORMAT_RAW decode: Src(RVA)→ham dönüşümü ile akış kaynağı bul
5. Akışları dst VA'ya yerleştir → BL_02 malzemeleştirme
```

## 4. Canlı ölçümler (V468)

| Dosya | props (ham) | tablo (ham) | akışlar (dst → uzunluk) |
|-------|-------------|-------------|--------------------------|
| MOB | 0x1978c3 | 0x22f86c | 0x1000→1.088.512 · 0x10b000→161.792 · 0x133000→125.440 · 0x154000→4.177.920 |
| SING | 0x202ed9 | 0x255789 | 0x1000→544.768 · 0x86000→862.720 · 0x159000→375.296 · 0x1b6000→3.467.776 |

8/8 akış, altın bölüm içeriğiyle TAM UZUNLUKTA bayt-özdeş (V468-0d).

## 5. Tuzaklar (negatif bilgi — Y37 kataloğundan)

1. **img/ham uzayı karışması (V335):** akışlar HAM ofsette; RVA-uzayı görüntüsünden
   okuma sessizce sıfır döndürür → araç dönüşümü açık yapar, boş decode = hata.
2. **LZMA-ALONE başlık taraması** boşa aramadır (S1-S4 taramalarının eski başarısızlığı).
3. **Bellek:** max_length üst sınırı şart (bozuk akışta RAM patlaması).
4. **Çoklu props adayı:** beklenen 1; >1 ise en düşük ham ofset denenir, kalanı
   raporlanır (kanıt izinde).

## 6. Kabul testleri

- test_altin.py: MOB+SING yeniden-inşa sha256 == altın (BL_02 ile birlikte).
- test_fikstur.py: sentetik mini-PE + gerçek LZMA akışı roundtrip.
