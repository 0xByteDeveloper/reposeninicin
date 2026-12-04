#!/usr/bin/env python3
"""V402-2: ÖN-ÇÖZME ZİNCİRİ TAM TABLOSU — 7 iterasyon × xor/okuma yapısı.
A1-A7 ateşlemeleri (EIPS) arasındaki her iterasyon: xor sayıları, slot okumaları,
dispatch hedefleri, tüketilen akış aralığı → zincirin tam karakterizasyonu.
+ .UzA0-ekvalenti okuma kontrolü (Δk giriş noktası adayı).
"""
import json, re
from collections import Counter

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
BAS = 0x10000000

R = []
def P(s):
    print(s, flush=True)
    R.append(s)

# veriler
kl = json.load(open(f'{WORK}/v378/v401e_keylog.json'))
img2 = json.load(open(f'{WORK}/v378/v401e_img2_okuma.json'))
eips = json.load(open(f'{WORK}/v378/v401e_eips_log.json'))
ates = [r for r in eips if r[1] == 0x106abd42 and r[0] >= 128050000]
img = open(f'{WORK}/v378/v401a_imgfull_500000.bin', 'rb').read()

iz = []
for line in open(f'{WORK}/v378/v399b_olay_ring.txt'):
    m = re.match(r'^#(\d+) 0x([0-9a-f]+): (.*)$', line.strip())
    if m:
        iz.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))
iz_dict = {t[0]: (t[1], t[2]) for t in iz}

P("== ÖN-ÇÖME ZİNCİRİ: 7 İTERASYON TABLOSU ==")
P(f"{'iter':>4} {'pencere [talimat]':>26} {'uzunluk':>7} {'xor':>4} {'bayt-xor':>8} "
  f"{'dword-disp':>10} {'akış aralığı':>24}")
toplam = {'xor': 0, 'bayt': 0, 'disp': 0}
iter_tablo = []
for i in range(len(ates)):
    lo = ates[i][0]
    hi = ates[i + 1][0] if i + 1 < len(ates) else 128066654
    klw = [r for r in kl if lo < r[0] <= hi]
    # xor sınıflandırma (ring disasm'ına bakmadan tip: bayt-xor = üst 3 bayt 0 olmayan değişim küçük)
    nx = len(klw)
    nb = sum(1 for k in range(1, len(klw)) if (klw[k][2] ^ klw[k - 1][2]) >> 8 == 0
             and klw[k][0] != klw[k - 1][0])
    # dword dispatch: img2'de penceredeki dword okumaları
    dw = [r for r in img2 if lo < r[0] <= hi and r[2] == 4]
    # akış aralığı: penceredeki zincir-bölgesi okumaları
    zinc = [r for r in img2 if lo < r[0] <= hi and 0x10615b00 <= int(r[1], 16) < 0x10616000]
    zc = sorted(set(int(r[1], 16) for r in zinc))
    aralik = f"[0x{zc[0]:x},0x{zc[-1]+1:x})" if zc else "-"
    P(f"A{i+1:>3} [#{lo:,}→#{hi:,}] {hi-lo:>7,} {nx:>4} {nb:>8} {len(dw):>10} {aralik:>24}")
    toplam['xor'] += nx
    toplam['bayt'] += nb
    toplam['disp'] += len(dw)
    iter_tablo.append({'iter': i + 1, 'lo': lo, 'hi': hi, 'xor': nx, 'bayt_xor': nb,
                       'dword_okuma': len(dw), 'akis': aralik})
P(f"TOPLAM: xor={toplam['xor']} bayt-xor={toplam['bayt']} dword-okuma={toplam['disp']}")

# zincirin tükettiği TAM akış aralığı
zc = sorted(set(int(r[1], 16) for r in img2
                if 128056397 <= r[0] <= 128066659 and 0x10615b00 <= int(r[1], 16) < 0x10616000))
P(f"\nzincir akışı (tüm okumalar): [0x{zc[0]:x}, 0x{zc[-1]+1:x}) = {zc[-1]+1-zc[0]} bayt")
full = set(range(zc[0], zc[-1] + 1))
eksik = full - set(zc)
P(f"sürekli mi: {not eksik} | eksik bayt: {len(eksik)}")

# ---- MOB'ta .UzA0-ekvalenti okuma kontrolü (Δk giriş adayı) ----
P("\n== MOB BÖLÜM LİSTESİ + .UzA0-EKVALENTİ OKUMALARI ==")
import pefile
pe = pefile.PE(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll')
uz = None
for s in pe.sections:
    ad = s.Name.decode().strip('\x00')
    P(f"  {ad:10s} VA [0x{BAS+s.VirtualAddress:08x}, 0x{BAS+s.VirtualAddress+s.Misc_VirtualSize:08x})")
    if ad.startswith('.UzA0'):
        uz = (BAS + s.VirtualAddress, BAS + s.VirtualAddress + s.Misc_VirtualSize)
if uz:
    lo, hi = uz
    okuma = [r for r in img2 if lo <= int(r[1], 16) < hi]
    P(f".UzA0 [{hex(lo)},{hex(hi)}) — v401e img2 halkasında {len(okuma)} okuma")
    for r in okuma[:10]:
        P(f"  #{r[0]:,} [{r[1]}] sz={r[2]} okuyucu {r[4]}")
else:
    P("MOB'ta .UzA0 bölümü YOK")

json.dump(iter_tablo, open(f'{WORK}/v380/v402_zincir_7iter.json', 'w'), indent=1)
open(f'{WORK}/v380/v402_zincir_7iter_rapor.txt', 'w').write("\n".join(R))
P("\n→ work/v380/v402_zincir_7iter.json")
