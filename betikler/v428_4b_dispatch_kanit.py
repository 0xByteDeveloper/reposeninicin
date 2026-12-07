#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V428-4b: HESAPLANMIŞ DISPATCH KANITI — tüm v427u2 geçişlerinde.
Kuram (statik çözümlemeden):
  ECX = dword[EBP]; EBP+=4 → ^EBX → not → +0x4fea55aa → (neg/dec varyantları)
  EBX ^= ECX            (dword yuvarlanan anahtar)
  EDI += ECX            (göreli hesaplanmış atlama)
  push edi; ret         (dispatch 0x1053b70b)
Ampirik testler (dispatch satırı = push edi anı — yazmaçlar talimat öncesi):
  T1) ECX_t == (EDI_t - EDI_{t-1}) & M32   → göreli offset kanıtı
  T2) EBX_t == (EBX_{t-1} ^ ECX_t) & M32   → anahtar yuvarlanma kanıtı
  T3) EBP tüketimi dispatch başına (dağılım)
  T4) hedef = 0x10000000..0x11000000 imaj bandında mı
Çıktı: work/v393/v428_4b_dispatch_kanit.json
"""
import gzip
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()
DISPATCH = 0x1053b70b
M32 = 0xFFFFFFFF

satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            # insn, eip, EBX, ECX, EDI, EBP
            satirlar.append((int(p[0]), int(p[1], 16), int(p[3], 16),
                             int(p[4], 16), int(p[7], 16), int(p[9], 16)))
print(f'iz: {len(satirlar):,} satır ({time.time()-t0:.0f} sn)')

disp = [(i, s) for i, s in enumerate(satirlar) if s[1] == DISPATCH]
print(f'dispatch: {len(disp)}')

t1_ok = t2_ok = 0
ebp_delta = Counter()
ofset_ist = Counter()
hedef_band = Counter()
t1_istisna = []
for k in range(1, len(disp)):
    _, onceki = disp[k - 1]
    _, simdi = disp[k]
    insn_o, eip_o, ebx_o, ecx_o, edi_o, ebp_o = onceki
    insn_s, eip_s, ebx_s, ecx_s, edi_s, ebp_s = simdi
    bekleyen_t1 = (edi_s - edi_o) & M32
    if ecx_s == bekleyen_t1:
        t1_ok += 1
    elif len(t1_istisna) < 12:
        t1_istisna.append({'insn': insn_s, 'ecx': f'0x{ecx_s:08x}',
                           'edi_fark': f'0x{bekleyen_t1:08x}',
                           'edi_onceki': f'0x{edi_o:08x}', 'edi_simdi': f'0x{edi_s:08x}'})
    if ebx_s == ((ebx_o ^ ecx_s) & M32):
        t2_ok += 1
    ebp_delta[(ebp_s - ebp_o) & M32] += 1
    ofset_ist[ecx_s >> 30] += 1
    hedef_band['imaj' if 0x10000000 <= edi_s < 0x11000000 else 'dışı'] += 1

top = len(disp) - 1
SONUC = {
    'toplam_gecis': top,
    'T1_goreli_offset': {'uyum': t1_ok, 'oransal': round(100.0 * t1_ok / top, 2),
                          'istisnalar': t1_istisna},
    'T2_ebx_yuvarlanma': {'uyum': t2_ok, 'oransal': round(100.0 * t2_ok / top, 2)},
    'T3_ebp_delta_dagilim': {str(k): v for k, v in ebp_delta.most_common(8)},
    'T4_hedef_band': dict(hedef_band),
}
print(json.dumps(SONUC, indent=1, ensure_ascii=False))
json.dump(SONUC, open(f'{W}/v428_4b_dispatch_kanit.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'kaydedildi ({time.time()-t0:.0f} sn)')
