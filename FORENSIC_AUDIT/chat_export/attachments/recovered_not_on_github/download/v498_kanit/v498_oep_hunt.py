#!/usr/bin/env python3
"""V498c — GERÇEK OEP avı: __initterm çağrı deseni.
__tmainCRTStartup içinde: push __xc_a; push __xc_z; call __initterm
(veya ters sırada). .text'te 'push imm32; push imm32; call rel32' desenlerini
tarar; imm'ler .rdata'da .text-işaretçi dizisi sınırlarıysa adaydır.
Aynı call hedefine giren çiftler = __initterm çağrıları; içeren fonksiyon =
__tmainCRTStartup → OEP.
"""
import struct
from capstone import *

YOL = '/home/z/my-project/work/unp/loader.UNPACKED.exe'
data = open(YOL, 'rb').read()
BASE = 0x400000
md = Cs(CS_ARCH_X86, CS_MODE_32)

e = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, e+6)[0]
opthdrsz = struct.unpack_from('<H', data, e+20)[0]
so = e + 24 + opthdrsz
secs = []
for i in range(nsec):
    o = so + 40*i
    nm = data[o:o+8].rstrip(b'\x00').decode('latin1')
    vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
    secs.append((nm, va, vs, rp, rs))
TXT = [s for s in secs if s[0]=='.text'][0]
RD  = [s for s in secs if s[0]=='.rdata'][0]
t_lo, t_hi = BASE+TXT[1], BASE+TXT[1]+TXT[2]
r_lo, r_hi = BASE+RD[1],  BASE+RD[1]+RD[2]
tblob = data[TXT[3]:TXT[3]+TXT[4]]
rblob = data[RD[3]:RD[3]+RD[4]]

def rva2off(rva):
    for n, va, vs, rp, rs in secs:
        if va <= rva < va+vs and rva-va < rs:
            return rp + (rva-va)
    return None

def dizi_mi(rva, boyut):   # .rdata'da .text ptr dizisi mi?
    o = rva - RD[1]
    if o < 0 or o+boyut*4 > len(rblob): return False
    for i in range(boyut):
        v = struct.unpack_from('<I', rblob, o+4*i)[0]
        if not (t_lo <= v < t_hi): return False
    return True

print('=== push imm; push imm; call rel desenleri ===')
adaylar = []
for i in range(len(tblob)-15):
    if tblob[i] == 0x68 and tblob[i+5] == 0x68 and tblob[i+10] == 0xE8:
        a1 = struct.unpack_from('<I', tblob, i+1)[0]
        a2 = struct.unpack_from('<I', tblob, i+6)[0]
        rel = struct.unpack_from('<i', tblob, i+11)[0]
        hedef = BASE+TXT[1]+i+15+rel
        if r_lo <= a1 < r_hi and r_lo <= a2 < r_hi and t_lo <= hedef < t_hi:
            lo, hi = (a1, a2) if a1 < a2 else (a2, a1)
            n = (hi - lo)//4
            if 0 < n <= 16 and dizi_mi(lo - BASE, n):
                adaylar.append((TXT[1]+i, a1, a2, hedef, n))
                print(f'  @RVA 0x{TXT[1]+i:x}: push 0x{a1:x}; push 0x{a2:x}; call 0x{hedef:x}  (tablo {n} giriş)')

# __initterm = en çok tekrar eden call hedefi
sayim = {}
for _, _, _, h, _ in adaylar:
    sayim[h] = sayim.get(h, 0) + 1
print('\ncall hedefi sayımı:', {hex(h): c for h, c in sorted(sayim.items(), key=lambda x:-x[1])})

# hedefi en çok olanı __initterm kabul et, çağıran fonksiyonları bul
if sayim:
    initterm = max(sayim, key=sayim.get)
    print(f'\n__initterm adayı: 0x{initterm:08x}')
    # __initterm gövdesi
    o = rva2off(initterm - BASE)
    print('--- __initterm ilk 48B ---')
    for insn in md.disasm(data[o:o+48], initterm):
        print(f'  {insn.address:08x}: {insn.mnemonic:8s} {insn.op_str}')
    # çağıran konumlar → fonksiyon başları
    print('\n--- çağıran fonksiyonlar ---')
    for rva, a1, a2, h, n in adaylar:
        if h != initterm: continue
        # geriye yürü: CC CC dolgusu veya 55 8B EC
        i = rva - TXT[1]
        j = i
        while j > i - 0x3000:
            if tblob[j-2:j] == b'\xcc\xcc' and tblob[j] != 0xcc:
                break
            if tblob[j-3:j] == b'\x55\x8b\xec' and j < i:
                j -= 3; break
            j -= 1
        fb = TXT[1] + j
        print(f'  çağrı @0x{BASE+rva:x} → fonk başı 0x{BASE+fb:x} (RVA 0x{fb:x}), tablolar {hex(a1)}/{hex(a2)}')
        o2 = rva2off(fb)
        print('  ilk 64B:')
        for insn in md.disasm(data[o2:o2+64], BASE+fb):
            print(f'    {insn.address:08x}: {insn.mnemonic:8s} {insn.op_str}')
        break   # ilk (en düşük RVA) = __tmainCRTStartup
