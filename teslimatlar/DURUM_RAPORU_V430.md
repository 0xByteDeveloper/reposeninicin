# DURUM RAPORU — V430 (2026-12-07)

## Turun Kanıtlanmış Başlıkları

### b120 ÜÇ EKSEN KESİN #4 (V430-1 / Y381)
v430u1 (bütçe 101,85M, iz #101,0M'den — 850.000 satır Δ≠1=0):
- commit @#101.765.521 — denklem farkı **+0 TAM**
- crc 0x13668c46 — **sıfır fark** → **YASA 120/120 · DENKLEM 40/40**
- **ZİNCİR +0 TAM** (101.042.230 + 39.494 = 101.081.724) — **5/5 boşluk**
- DÖRDÜNCÜ ikili-katman çapa: 4 olay çapası + ham-iz **150.000/150.000
  satır birebir** ([101,0M-101,15M] bandı) — dört ardışık koşu özdeş
- gövde **16.0000 talimat/bayt** (683.792/42.737)

### b121 KEŞFİ (zincir 6. boşluk — V431 testi)
@#101.805.015 · taban **0x105c69c5** · **24.359 bayt** · statik crc
**0x7e61bb61** · commit @#102.194.764 — denklem ve **zincir öngörüsü
de +0** (101.765.521 + 39.494 = 101.805.015).

### ÜRETİCİ G(crc)→taban YAPISAL AYRIŞIMI (V430-2 / Y382)
- **GEÇERLİLİK SEÇİCİSİ**: üretici baytkod konumu 0x106f141c DÖRT doğal
  GAP'te SABİT — crc konum üretmez, **SEÇER** (slot crc == bölge
  yeniden-hesap crc'si → gerçek baytkod; yanlış → 0x106f1367 decoy →
  akış dizin-288'de sapar → taban malzumeleşmez). Anti-tamper mekanizması
  çözüldü.
- **BAĞLI-LİSTE RED**: taban[n+1] bölge[n]'de gömülü değil (36 arama
  negatif).
- **RVA KELLEBEĞİ 4/4**: `RVA = ECX_pre ^ EAX_final` (tohum 0xfffaec0a ·
  VM-indeks 0x34 · ofset 30.558 izomorfik) — ara adımlar NOT-xor zinciri.
- **EAX ölü girdi**: f1↔f4 yazma dizisi insn+adres+değer TAM özdeş.
- ECX_pre/EAX_mid kaynakları: crc-durum/bölge-gömülü DEĞİL → 0x106f141c
  baytkodunun çok-adımlı hesabı (V431).

### SING İÇ-ÇEVRİM TAM SEMANTİK + MODEL v2 (V430-3 / Y383)
- **Envanter**: 679 gövde · **132 özgün imza** · basit/işçi sınıfları.
- **41-talimat basit gövde TAM ÇÖZÜM** (talimat-seviyesi):
  bayt borusu `AL = ((raw^BL − 1) ^ 0x48) − 1` · dword borusu
  `ECX_final = 0x4fea55aa − f` (A1 — statik diziyle birebir) ·
  EBX-rulo · `[ESP+AL]` malzemeleştirici · `add edi,ecx; push edi; ret`.
- **Model v2**: SingIcCevrimHandler — öz-doğrulama **5/5 ✓** + X2 ✓.
- EBX-rulo ölçekli kanıt: **680/680** (gerçek yöntemle).

### Y384 — DÜRÜST DÜZELTME (katalog dersi)
V429-3a'nın 'çapraz değişmezi' **totoloji** çıktı (yanlış sütun:
r[6]=ESP; add anında ESP ve EBX değişmez → EBX^0==EBX). İddia doğruydu,
kanıt hatalıydı — gerçek kanıtla 680/680 yeniden kuruldu. Ders:
sütun eşlemesi engine kaynağından doğrulanmalı + %100 uyumda totoloji
testi. İkincil: V429-3a 'ESI' dağılımları EDI'ydü.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB 94,0→**95,0** · SING 82,0→**83,5** · GENEL 89,2→**%90.4** ·
çatlak yok. (Katman 1 değişmedi: ~%99,999 / ~%99,3.)

## Canlı
Kampanya SING shard-0: 211/1303 · hit 0 · beklenti ~3 · indirme
16. tur arka planda (15. tur 9/9 HTTP 429).
