#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/B: B-ÜRETİCİ KOMUT ZİNCİRİ — 0x1055ec98 ve röle halkaları.
Soyacı (v433_2d) B'nin terminalini buldu: 0x1055ec98 'yazıcıda hesaplandı'.
Bu betik üretim penceresini çözümler:
  - 0x1055ec98 çevresi (B nasıl hesaplanıyor?);
  - röle halkaları: 0x10b66be2 / 0x10bd39ea / 0x10b7442b / 0x1059f9b7 /
    0x1059f944 / 0x1055ec98;
  - A-üretici 0x10561fd2 penceresi (çizelge okuması mov ecx,[edx] @10561fc9).
Çıktı: v435_2ab_buretici.json
"""
import json
import struct
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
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


def coz(a, n=1):
    o = va2off(a)
    if o is None:
        return ['(imge dışı)']
    return [f'{i.mnemonic} {i.op_str}' for i in md.disasm(D[o:o + 15 * n], a)][:n]


SONUC = {}
for ad in (0x1055ec98, 0x10b7442b, 0x1059f9b7, 0x1059f944, 0x10bd39ea,
           0x10b66be2, 0x10b66bdd, 0x10561fd2, 0x10561fc9, 0x10b86f44,
           0x1074b1a1):
    pencere = []
    for k in range(-6, 7):
        a = ad + k * 1  # yalnız adın kendisi + komut başlangıçları varsayımı
        # doğrusal çözümleme: ad'dan geriye doğru hizalı başlangıç bulmak zor;
        # pratik yol: ad'ın bulunduğu 16-bayt öncesi ve sonrasını çöz
    # basit: ad'dan ileri 12 komut, ad-32'den ileri 12 komut
    geriden = []
    for bas in (ad - 48, ad - 32, ad - 16):
        for insn in md.disasm(D[va2off(bas):va2off(bas) + 64], bas):
            if insn.address > ad:
                break
            geriden = []
    # en sağlısı: izdeki satırlardan gerçek akışı almak — burada statik:
    ileri = coz(ad, 12)
    SONUC[hex(ad)] = {'ileri_12': ileri}
    print(f"=== {ad:#x} ===")
    for s in ileri:
        print(f'  {s}')

json.dump(SONUC, open(f'{W}/v435_2ab_buretici.json', 'w'), indent=1)
print(f'→ v435_2ab_buretici.json ({time.time()-t0:.0f} sn)')
