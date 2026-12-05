#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-1h: ÇÖZÜM KURALININ TÜRETİLMESİ — v412k2 IZP izlerinden.
İz format: [insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp] (talimat-öncesi).
Akış okuyucusu 0x106db49a (mov ecx,[edi]) + 0x1070008f (okuyucu).
Amaç: fetch → xor EBX → değer zincirinin KESİN kuralı:
  dec = raw ^ EBX mü? EBX ^= dec mi raw mı? dword/bayt sırası?
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))

def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None

def oku(va, n=4):
    off = va2off(va)
    return int.from_bytes(D[off:off+n], 'little') if off is not None else None

md = Cs(CS_ARCH_X86, CS_MODE_32)
iz = json.load(open(f'{W}/v412k2_izp_iz.json'))
print(f'IZP iz: {len(iz):,} kayıt')

def R(x):
    return int(x, 16) if isinstance(x, str) else x

# iz kayıtlarını talimat dizisine çevir; akış-okuyucu EIP'lerini bul
OKUYUCU = {0x106db49a, 0x1070008f}
kayitlar = [(R(r[0]), R(r[1]), R(r[2]), R(r[3]), R(r[4]), R(r[5]), R(r[6]), R(r[7]), R(r[8]), R(r[9]))
            for r in iz]
print('örnek kayıt:', kayitlar[0])

bulunan = 0
for i in range(len(kayitlar) - 1):
    insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp = kayitlar[i]
    if eip not in OKUYUCU:
        continue
    # okunan adres: mov ecx,[edi] → [edi]
    hedef_reg = {'eax': eax, 'ebx': ebx, 'ecx': ecx, 'edx': edx,
                 'esi': esi, 'edi': edi, 'ebp': ebp, 'esp': esp}
    off = va2off(eip)
    tal = next(md.disasm(D[off:off+16], eip))
    # operand: dword ptr [reg]
    op = tal.op_str.replace('dword ptr ', '').replace(' ', '')
    kaynak = op.split('[')[1].rstrip(']')
    adres = hedef_reg.get(kaynak.replace('e', 'e'))
    if adres is None:
        continue
    raw = oku(adres, 4)
    if raw is None:
        continue
    bulunan += 1
    if bulunan <= 12:
        sonraki = kayitlar[i+1]
        print(f'\n#{insn:,} 0x{eip:08x}: {tal.mnemonic} {tal.op_str}')
        print(f'  [0x{adres:08x}] raw=0x{raw:08x}  EBX=0x{ebx:08x} EDI=0x{edi:08x} ESI=0x{esi:08x}')
        print(f'  sonraki talimat: 0x{sonraki[1]:08x}  EBX\'=0x{sonraki[3]:08x} ECX\'=0x{sonraki[4]:08x}')
        print(f'  raw^EBX = 0x{raw ^ ebx:08x} · EBX^EBX\' = 0x{ebx ^ sonraki[3]:08x}')
print(f'\n toplam okuyucu-an: {bulunan}')
