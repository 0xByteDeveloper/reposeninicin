#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-2d: BÖLGE YÜKLEYİCİ — taban/boyut nereden geliyor?
v426u1 izinde b113 commit (#97.414.260) → b114 yürüyüş-başı (#97.453.754)
geçiş segmenti (~39,5K talimat). Soru: b114'ün EAX (taban 0x106c8c73) ve
EDX (boyut 42.469) değerlerini SON yazan talimatlar hangileri?
  1. Geriye doğru EAX/EDX değişim noktaları (son 5'er değişim).
  2. Bu talimatların disassembly'si + kaynak okumaları (okuma günlüğü).
  3. ffbc (0x105df782) ve 0x2f6de8 tarzı dispatch slotları geçişte.
Çıktı: v426_2d_bolge_yukleyici.json
"""
import json
import struct
import time
from collections import Counter

import capstone

W = '/home/z/my-project/work/v393'
D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
M32 = 0xFFFFFFFF
t0 = time.time()
COMMIT_B113 = 97_414_260
YURUYUS_B114 = 97_453_754
DONGU_A = 0x10721d6d

pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


def disasm(va, n=1):
    out = []
    for i in md.disasm(oku(va, 24), va):
        out.append(f'{i.mnemonic} {i.op_str}'.strip())
        if len(out) >= n:
            break
    return out


# ---- geçiş segmentini topla ----
satirlar = []          # (insn, eip, eax, ebx, ecx, edx, esi, edi, esp, ebp)
with open(f'{W}/v426u1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        insn = int(p[0])
        if insn <= COMMIT_B113:
            continue
        if insn > YURUYUS_B114:
            break
        satirlar.append((insn, int(p[1], 16)) + tuple(int(x, 16) for x in p[2:10]))
print(f'geçiş segmenti: {len(satirlar):,} satır '
      f'(#{satirlar[0][0]:,}-#{satirlar[-1][0]:,})')

SONUC = {'segment': len(satirlar)}

# ---- 1) EAX/EDX son değişim noktaları ----
# yürüyüş-başı satırı: EAX=taban, EDX=boyut (b114: 0x106c8c73, 42.469)
hedef = satirlar[-1]          # #97.453.754 satırı (DONGU_A)
print(f"yürüyüş-başı: #{hedef[0]:,} EAX={hedef[2]:#x} EDX={hedef[5]:#x}")
for ad, idx in (('EAX', 2), ('EDX', 5)):
    degisimler = []
    onceki = satirlar[0][idx]
    for s in satirlar[1:]:
        if s[idx] != onceki:
            degisimler.append((s[0], s[1], onceki, s[idx]))
            onceki = s[idx]
    son5 = degisimler[-5:]
    print(f"\n{ad} son 5 değişim:")
    for insn, eip, eski, yeni in son5:
        kod = disasm(eip, 1)[0] if eip else '?'
        print(f'  #{insn:,} {eip:#x}: {kod}   ({eski:#x} → {yeni:#x})')
    SONUC[f'{ad}_degisim'] = [{'insn': i, 'eip': hex(e), 'kod': disasm(e, 1)[0],
                               'eski': hex(a), 'yeni': hex(b)}
                              for i, e, a, b in son5]

# ---- 2) geçişteki stack yazmalarına genel bakış (dispatch slotları) ----
yy = json.load(open(f'{W}/v426u1_son_yazma.json'))
bolge_yaz = [e for e in yy if COMMIT_B113 < e[0] <= YURUYUS_B114]
adres_sayac = Counter(e[1] for e in bolge_yaz)
print(f"\ngeçişte stack yazması: {len(bolge_yaz)} · "
      f"en çok adres: {adres_sayac.most_common(6)}")
SONUC['gecis_yazma'] = {'toplam': len(bolge_yaz),
                        'adresler': adres_sayac.most_common(8)}

# taban/boyut değeri geçişte HANGİ adrese yazıldı? (0x106c8c73 / 42469)
taban_yaz = [e for e in bolge_yaz if int(e[3], 16) == 0x106c8c73]
boyut_yaz = [e for e in bolge_yaz if int(e[3], 16) == 42469]
print(f"taban değeri (0x106c8c73) yazmaları: {[(e[0], e[1], e[4]) for e in taban_yaz]}")
print(f"boyut değeri (42469) yazmaları: {[(e[0], e[1], e[4]) for e in boyut_yaz]}")
SONUC['taban_yazma'] = [{'insn': e[0], 'adres': e[1], 'yazan': e[4]}
                        for e in taban_yaz]
SONUC['boyut_yazma'] = [{'insn': e[0], 'adres': e[1], 'yazan': e[4]}
                        for e in boyut_yaz]

# ---- 3) taban/boyut geçişte OKUNDU mu? (okuma günlüğü) ----
oo = json.load(open(f'{W}/v426u1_son_okuma.json'))
taban_oku = [e for e in oo if COMMIT_B113 < e[0] <= YURUYUS_B114
             and int(e[2], 16) == 0x106c8c73]
print(f"taban değeri okumaları: {[(e[0], e[1], e[3]) for e in taban_oku[:6]]}")
SONUC['taban_okuma'] = [{'insn': e[0], 'adres': e[1], 'okuyan': e[3]}
                        for e in taban_oku[:8]]

json.dump(SONUC, open(f'{W}/v426_2d_bolge_yukleyici.json', 'w'), indent=1)
print(f'\n→ v426_2d_bolge_yukleyici.json ({time.time()-t0:.0f} sn)')
