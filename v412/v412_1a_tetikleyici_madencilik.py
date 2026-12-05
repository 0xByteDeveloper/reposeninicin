#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1a: FILE-CORRUPTED TETİKLEYİCİSİ — mevcut v411k1 verisinden madencilik.
Halka izi [128.02M, 128.18M) tam mevcut. Hedefler:
  (a) LoadLibraryA (#128,097,875) argümanı: [0x2F5EE4] modül adı (snap/olay'dan)
  (b) M3 sonucu [0x2f7104] / M2 sonucu [0x2f70f8] OKUNDUĞU yerler (karşılaştırma)
  (c) MessageBoxW'ye giden dallanma zinciri: halkadaki son koşullu zıplamalar
  (d) GetUserObjectInformationW yanıtı ve sonrası
Çıktı: work/v393/v412_1a_tetikleyici.json + konsol özeti
"""
import json, re, sys

W = '/home/z/my-project/work/v393'
RING = f'{W}/v411k1_olay_ring.txt'
OUT = {}

# ---- (a) halkayı parse et --------------------------------------------------
satirlar = []
with open(RING) as f:
    for ln in f:
        if ln.startswith('# OLAY') or ln.startswith('# regs'):
            continue
        m = re.match(r'^#(\d+)\s+(0x[0-9a-f]+):\s+(.*)$', ln.strip())
        if m:
            satirlar.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))
print(f'halka: {len(satirlar)} talimat [{satirlar[0][0]:,} .. {satirlar[-1][0]:,}]')

# LoadLibraryA / MessageBoxW / GetUserObjectInformationW insn numaraları
LLA, MBW, GUOI, GPWS, GMFN2 = 128_097_875, 128_141_565, 128_042_713, 128_029_202, 127_477_355

# ---- (b) sonuc yuvalarının okunması: halkada [0x2f7104]/[0x2f70f8] okuyan talimatlar
hedef_adresler = ['0x2f7104', '0x2f70f8', '0x2f7a80', '0x2f7b58', '0x2f711c', '0x2f792c']
print('\n== SONUÇ YUVALARININ OKUNMASI (halka içinde) ==')
slot_okuma = []
for insn, eip, txt in satirlar:
    for h in hedef_adresler:
        if h in txt and ('dword ptr [' + h in txt or f'[{h}' in txt):
            okuma = txt.startswith('mov') and ', dword ptr [' in txt or 'cmp' in txt[:3]
            slot_okuma.append((insn, eip, txt.strip(), h, okuma))
for insn, eip, txt, h, okuma in slot_okuma[:60]:
    print(f'  #{insn:,} 0x{eip:08x}: {txt}   [{h}] {"OKU" if okuma else "?"}')
OUT['slot_erisim'] = [(i, hex(e), t, h) for i, e, t, h, _ in slot_okuma[:120]]

# ---- (c) LoadLibraryA çağrısına giden yol: #128,097,8xx civarı iz
print('\n== LoadLibraryA ÇAĞRISI ÇEVRESİ (#128,097,850-#128,097,880) ==')
cev = [(i, e, t) for i, e, t in satirlar if 128_097_840 <= i <= 128_097_890]
for i, e, t in cev:
    print(f'  #{i:,} 0x{e:08x}: {t}')
OUT['loadlibrary_cevre'] = [(i, hex(e), t) for i, e, t in cev]

# ---- (d) MessageBoxW öncesi SON dallanma zinciri (geriye doğru 120 talimat)
print('\n== MessageBoxW ÖNCESİ SON 90 TALİMAT ==')
idx_mbw = max(k for k, (i, e, t) in enumerate(satirlar) if i <= MBW)
for i, e, t in satirlar[idx_mbw-90:idx_mbw+3]:
    print(f'  #{i:,} 0x{e:08x}: {t}')
OUT['mbw_oncesi'] = [(i, hex(e), t) for i, e, t in satirlar[idx_mbw-90:idx_mbw+3]]

# ---- (e) M2 sonucu (#128,120,7xx) sonrası ilk karşılaştırma dalı
# M2 yazımı 0x10700585 mov [esi],edx; sonuç [0x2f70f8]
print('\n== M2 SONUCU YAZIMI ÇEVRESİ (halkada 0x10700585) ==')
m2_yaz = [(i, e, t) for i, e, t in satirlar if e == 0x10700585 or (128_120_700 <= i <= 128_120_760)]
for i, e, t in m2_yaz[:50]:
    print(f'  #{i:,} 0x{e:08x}: {t}')
OUT['m2_cevre'] = [(i, hex(e), t) for i, e, t in m2_yaz[:50]]

# ---- (f) koşullu zıplama yoğunluğu: M2-sonu → MessageBoxW arası jcc'ler
print('\n== M2-SONU → MessageBoxW ARASI KOŞULLU ZIPLAMALAR ==')
aralik = [(i, e, t) for i, e, t in satirlar if 128_120_720 <= i <= MBW]
jcc = [(i, e, t) for i, e, t in aralik if re.match(r'^(j|set|cmov)', t)]
print(f'  toplam talimat={len(aralik)}, koşullu={len(jcc)}')
for i, e, t in jcc[-45:]:
    print(f'  #{i:,} 0x{e:08x}: {t}')
OUT['m2_mbw_jcc'] = [(i, hex(e), t) for i, e, t in jcc]

# ---- (g) LoadLibraryA → M2 arası (modül kullanımı?)
print('\n== LoadLibraryA → M2-BAŞI ARASI ÖZET (#128,097,876-#128,120,690) ==')
ara2 = [(i, e, t) for i, e, t in satirlar if 128_097_876 <= i <= 128_120_690]
print(f'  toplam {len(ara2):,} talimat')
# okuma adresleri modül bölgesinde mi (0x77a00000 sahte modül)?
mod_erisim = [(i, e, t) for i, e, t in ara2 if '0x77a' in t or '0x779' in t or '0x77b' in t]
print(f'  sahte-modül bölgesi erişimi: {len(mod_erisim)}')
for i, e, t in mod_erisim[:25]:
    print(f'  #{i:,} 0x{e:08x}: {t}')
OUT['lla_m2_modul_erisim'] = [(i, hex(e), t) for i, e, t in mod_erisim[:60]]
OUT['lla_m2_toplam'] = len(ara2)

with open(f'{W}/v412_1a_tetikleyici.json', 'w') as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1)
print('\n yazıldı: v412_1a_tetikleyici.json')
