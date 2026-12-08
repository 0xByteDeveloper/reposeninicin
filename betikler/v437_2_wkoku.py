#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V437-2: w KÖKÜNÜN ÜRETİMİ — son 32-bit bilinmeyenin soy ağacı.
w_k değerleri (2d'den kanıtlandı): b147 w=0xb6f237c6 (v435u1 @106,745,513
shld kaynağı). Bu betik:
  1) v435u1/v436u1 olay-günlüklerinde w değerlerinin TÜM yazmalarını bulur;
  2) ilk yazanın penceresini izden çeker (üretici komut zinciri);
  3) w = RVA-site (0x10556666: not(ecx)^eax deseni) ürünü mü sınar.
Çıktı: v437_2_w_koku.json
"""
import gzip
import json
import struct
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)
md = Cs(CS_ARCH_X86, CS_MODE_32)


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


def coz(a):
    o = va2off(a)
    if o is None:
        return '(imge-dışı)'
    i = next(md.disasm(D[o:o + 15], a), None)
    return f'{i.mnemonic} {i.op_str}' if i else '(çözülemedi)'


W_MAP = {
    141: 0x09768d7a, 142: 0x33e4faf0, 143: 0xc663ecda, 144: 0xb4e8f8ec,
    145: 0xdde4a0f3, 146: 0x32d48777, 147: 0xb6f237c6, 148: 0xdba12ffe,
    149: 0x220785ca, 150: 0xc8a525a5,
}

# ---- 1) w yazmaları ----
print('w değerlerinin yazma olayları:')
SONUC = []
for blok, w in W_MAP.items():
    et = 'v435u1' if blok <= 148 else 'v436u1'
    y = json.load(open(f'{W}/{et}_olay_yazma.json'))
    hedef = f'0x{w:08x}'
    yazlar = [r for r in y if r[3] == hedef]
    ozet = []
    for r in yazlar[:4]:
        ozet.append(f'@{r[0]:,} → {r[1]} eip {r[4]}')
    print(f'  b{blok} w={hedef}: {len(yazlar)} yazma · ' + ' · '.join(ozet))
    SONUC.append({'blok': blok, 'w': hedef, 'et': et, 'yazmalar': yazlar[:6]})

# ---- 2) b147 w'sinin İLK yazanı pencereyle incele ----
b147 = next(s for s in SONUC if s['blok'] == 147)
if b147['yazmalar']:
    ilk = b147['yazmalar'][0]
    n_yaz, eip_yaz = ilk[0], ilk[4]
    print(f"\nb147 w ilk yazım: @{n_yaz:,} eip {eip_yaz} → hedef {ilk[1]}")
    print('üretim penceresi (yazım −40..+2):')
    LO, HI = n_yaz - 40, n_yaz + 2
    satirlar = []
    with open(f'{W}/v435u1_tamiz.txt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > HI:
                break
            if n >= LO:
                satirlar.append((n, int(p[1], 16), int(p[2], 16),
                                 int(p[3], 16), int(p[4], 16), int(p[5], 16)))
    w = int(b147['w'], 16)
    for s in satirlar:
        n, eip, eax, ebx, ecx, edx = s
        komut = coz(eip)
        isaret = ''
        if w in (eax, ebx, ecx, edx):
            isaret = '  ◆w'
        print(f'  @{n:,} {eip:#010x} eax={eax:#010x} ebx={ebx:#010x} '
              f'ecx={ecx:#010x} edx={edx:#010x}  {komut}{isaret}')

json.dump({'w_haritasi': {str(k): hex(v) for k, v in W_MAP.items()},
           'yazma_ozeti': [{'blok': s['blok'], 'w': s['w'],
                            'ilk_yazma': s['yazmalar'][0] if s['yazmalar'] else None}
                           for s in SONUC]},
          open(f'{W}/v437_2_w_koku.json', 'w'), indent=1)
print(f'→ v437_2_w_koku.json ({time.time()-t0:.0f} sn)')
