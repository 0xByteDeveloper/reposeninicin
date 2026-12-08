#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-2e: ÜRETİCİ ZİNCİRİ TAM ARKEOLOJİSİ — gerçek komutlarla.
v431_2d bulguları: NOT1 aslında 0x106a0e6a 'not ecx' · ECX_pre=[EBP]
(yığın 0x2f7b54) · EAX=[EBP+4]=0x34 · tohum = ror1(not(inc(rol1(x))))
· add ecx,0x43cb2bf6 ANLIK.
Bu betik:
  A) 0x105d63b7 (ror sonrası jmp hedefi) çözümle — +0x513f5 adımı
  B) 0x105ed509-0x105ed51a bölgesi — zincir kuyruğu
  C) yığın 0x2f7b54'e yazmalar (yazma dökümü) — ECX_pre'in yığıta
     hangi değeri yazdığı ve ne zaman
  D) 0x106db7ca/0x106db7cc (NOT2) çözümle — EAX_mid yığıt kaynağı
  E) düzeltilmiş tam zincir raporu
Çıktı: v431_2e_zincir_arkeoloji.json
"""
import json
import struct

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(DLL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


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


md = Cs(CS_ARCH_X86, CS_MODE_32)
SONUC = {}


def coz(adres, geri, ileri, etiket):
    print(f'--- {etiket} @ {hex(adres)}:')
    kod = oku(adres - geri, geri + ileri)
    satirlar = []
    for insn in md.disasm(kod, adres - geri):
        isaret = '>>>' if insn.address == adres else '   '
        print(f'  {isaret} {insn.address:#010x}: {insn.mnemonic:8s} '
              f'{insn.op_str}')
        satirlar.append({'adres': hex(insn.address), 'komut': insn.mnemonic,
                         'operand': insn.op_str})
    return satirlar


SONUC['A_105d63b7'] = coz(0x105d63b7, 8, 48, 'A) ror sonrası jmp hedefi')
SONUC['B_105ed509'] = coz(0x105ed509, 32, 32, 'B) zincir kuyruğu')
SONUC['D_106db7ca'] = coz(0x106db7ca, 16, 32, 'D) NOT2 bölgesi')
SONUC['E_106a0e5e'] = coz(0x106a0e5e, 16, 32, 'E) NOT1 bölgesi (tam)')

# ---- C) yığın 0x2f7b54 yazmaları ----
yazma = json.load(open(f'{W}/v431u1_son_yazma.json'))
HEDEF = 0x2f7b54
bulunan = []
for y in yazma:
    try:
        insn, addr = y[0], int(y[1], 16) if isinstance(y[1], str) else y[1]
        deger = int(y[3], 16) if isinstance(y[3], str) else y[3]
        eip = y[4]
    except (ValueError, IndexError):
        continue
    if addr == HEDEF:
        bulunan.append((insn, deger, eip))
print(f'\nC) yığın {hex(HEDEF)} yazmaları: {len(bulunan)}')
for insn, deger, eip in bulunan[-15:]:
    print(f'   @#{insn:,} = {hex(deger)} (EIP {eip})')
SONUC['C_yigin_2f7b54_yazma'] = [
    {'insn': i, 'deger': hex(d), 'eip': e} for i, d, e in bulunan[-30:]]


def ayikla_str(y):
    return (y[0], int(y[1], 16) if isinstance(y[1], str) else y[1],
            int(y[3], 16) if isinstance(y[3], str) else y[3], y[4])


# ---- C1) NOT1 öncesi son yazma: ECX_pre = 0xf9ff69d5 yazıldı mı? ----
print('\nC1) #101,796,069 ÖNCESİ son yazmalar (0x2f7b54):')
onceki = [(i, d, e) for i, d, e in bulunan if i < 101_796_069]
for i, d, e in onceki[-8:]:
    print(f'   @#{i:,} = {hex(d)} (EIP {e})'
          f' {"← ECX_pre!" if d == 0xf9ff69d5 else ""}')
print('C1b) [EBP+4]=0x2f7b58 son yazmalar:')
hedef58 = []
for y in yazma:
    try:
        insn, addr, deger, eip = ayikla_str(y)
    except (ValueError, IndexError):
        continue
    if addr == 0x2f7b58 and insn < 101_796_069:
        hedef58.append((insn, deger, eip))
for i, d, e in hedef58[-5:]:
    print(f'   @#{i:,} = {hex(d)} (EIP {e})'
          f' {"← VM-indeks 0x34!" if d == 0x34 else ""}')


# yakın yığın hücreleri (0x2f7b48-0x2f7b5c) son yazmaları
print('\nC2) yakın yığın hücrelerinin son yazmaları:')
yakin = {}
for y in yazma:
    try:
        insn, addr, deger, eip = ayikla_str(y)
    except (ValueError, IndexError):
        continue
    if 0x2f7b40 <= addr <= 0x2f7b60:
        yakin.setdefault(addr, []).append((insn, deger, eip))
for addr in sorted(yakin):
    son3 = yakin[addr][-3:]
    print(f'   [{hex(addr)}]: {len(yakin[addr])} yazma · son: '
          + ' · '.join(f'@#{i:,}={hex(d)}' for i, d, _ in son3))
SONUC['C2_yakin_yigin'] = {hex(a): [{'insn': i, 'deger': hex(d), 'eip': e}
                                    for i, d, e in v[-6:]]
                           for a, v in yakin.items()}

json.dump(SONUC, open(f'{W}/v431_2e_zincir_arkeoloji.json', 'w'), indent=1)
print('\n→ v431_2e_zincir_arkeoloji.json')
