# DURUM RAPORU — V451 (2026-12-09) — İKAME MİMARİSİ TURU

## Turun Kanıtlanmış Başlıkları

### char[t] = YIĞIN-TABLOSU ARAMASI: SABİT İNDEKS + TUR-DEĞİŞKEN TABLO (V451-1) — turun ana bulgusu
Karakteri üreten asıl round çözüldü (runtime döküm + iz penceresi):
- **tur-1+ yolu**: `movzx eax, byte [edi]` (image baytı — EDI imleç +1) →
  `xor al,bl` → `ror al,1` → `xor al,0xee` → `inc al` → `xor al,0xb8` →
  `neg al` → `rol al,1` → `add dx,0x5ff` → **`mov edx, [esp+eax]`
  @ 0x1061a460** → **EDX = char[t]** → `mov [ebp],edx` @ 0x1056cd87 sahneleme;
- **tur-0 yolu** ('F'): `mov eax, [esp+ecx]` @ 0x105567dd / 0x105e8a68 →
  EAX = char[0] → `mov [esi],eax` @ 0x105e8a73.

**t-kanalı TABLO İÇERİĞİNDEN akıyor**: indeks = f(image baytı, EBX anahtar
durumu) — turlar arası SABİT; tablo hücreleri **0x2f7080 + 0x2f708c** (V449-2b:
126'şar tekil tur-sonu değer) veri-düzlemi yazımlarıyla her tur yeniden
dolduruluyor. İmleç 0x2f7f00+t, doldurma round'larında `sbb edx,ecx`
@ 0x105e464e ile duruma karışıyor (V450) → per-tur tablo → sabit indeksle
seçim → karakter.

### V448 İKİ-DÜZLEM MODELİNİN İŞLEVSEL ROLÜ KAPANDI
- **Anahtar düzlemi** (EBX/ESI/EDI/EBP sabit yörüngeler) = İNDEKS ÜRETİMİ:
  image baytları (.retard1 — çalışma-zamanı deşifre bölge, EBP/EDI imleçleri)
  + EBX çizelgesi → arama indeksi;
- **Veri düzlemi** (ECX/EAX/EDX sayaç-bağımlı) = TABLO BESLEMESİ: imleç
  değeri karışan durum → yığın tablosu hücreleri → tur başına içerik.

### HESAPLANMIŞ DİSPATCH'İN ROLÜ (V451-2)
`add edi,edx → jmp edi` — sonraki kod adresi veriden türetiliyor; tur0↔tur1
EIP farkı %16,4 (3.439 konum — V448-1b). Yürütülen YOL turdan tura kayıyor
ama üretim anının semantiği değişmiyor: index → tablo → sahneleme.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING 98,0→**98,5** (+0,5 — ikame mimarisi çözümü)
· GENEL 98,9→**%99,0** · çatlak yok.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65 ·
üretim yolları 84/84 (83 EDX + 1 EAX).

## Canlı
Kampanya SING shard-0: ckpt 387 (birim 388 uzun sürüyor), hit 0. İndirme
28. tur (429 deseni).

## Arşiv
… → 53b037c (V450-8) → V451 push'u (bu teslimat): rapor + JSON'lar +
v451_1 analiz çıktısı + betikler + Y441.

## V452 Önerisi
- Tablo-doldurma round envanteri (hangi hücreye hangi değerler — 84 tur);
- İndeks sabitlik denetimi (ALU zincirinin tüm turlarda aynı indeksi
  verdiğinin iz-denetimi);
- Sembolik yeniden-oynatma uygulaması — 84 turda char[t] üretimi, sapma 0;
- SING shard-0 izleme + shard-1 hazırlığı.
