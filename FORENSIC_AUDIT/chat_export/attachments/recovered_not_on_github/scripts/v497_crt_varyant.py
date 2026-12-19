#!/usr/bin/env python3
"""v497j — CRT girişinin gevşek varyant taraması (KB imzası birebir tutmadı)."""
import struct
from capstone import *

UNP = '/home/z/my-project/out/9177cf61e20d5b4476dd7139ce14c32312a13331b6df37673eb913c91e18f475/unpacked.exe'
data = open(UNP, 'rb').read()
e = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, e+6)[0]
opthdrsz = struct.unpack_from('<H', data, e+20)[0]
sec_off = e + 24 + opthdrsz
secs = []
for i in range(nsec):
    o = sec_off + 40*i
    name = data[o:o+8].rstrip(b'\x00').decode('latin1')
    vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
    secs.append((name, va, vs, rp, rs))
tva, trp, trs = [s for s in secs if s[0]=='.text'][0][1], [s for s in secs if s[0]=='.text'][0][3], [s for s in secs if s[0]=='.text'][0][4]
blob = data[trp:trp+trs]
BASE = 0x400000

md = Cs(CS_ARCH_X86, CS_MODE_32)

# varyant A: e8 rel32 e9 rel32 (geri-geri çağrı+zıplama)
print('### varyant A: call rel32 + jmp rel32 bitişik')
for i in range(len(blob)-10):
    if blob[i] == 0xe8 and blob[i+5] == 0xe9:
        c_rel = struct.unpack('<i', blob[i+1:i+5])[0]
        j_rel = struct.unpack('<i', blob[i+6:i+10])[0]
        ca = tva + i + 5 + c_rel
        ja = tva + i + 10 + j_rel
        print(f'  RVA 0x{tva+i:06x}: call 0x{ca:06x}; jmp 0x{ja:06x}  sonraki-baytlar: {blob[i+10:i+13].hex()}')

# varyant B: e9 rel32 cc (thunk + dolgu) — mainCRTStartup thunk'ı
print('### varyant B: jmp rel32 + int3 dolgusu (EP thunk)')
n = 0
for i in range(len(blob)-6):
    if blob[i] == 0xe9 and blob[i+5] in (0xcc, 0x90):
        rel = struct.unpack('<i', blob[i+1:i+5])[0]
        ja = tva + i + 5 + rel
        # hedefin ilk baytları
        jo = ja - tva
        if 0 <= jo < len(blob)-32:
            ilk = blob[jo:jo+16]
            n += 1
            print(f'  RVA 0x{tva+i:06x} → jmp 0x{ja:06x}   hedef ilk 16B: {ilk.hex()}')
print(f'  (toplam {n})')

# varyant C: __scrt_common_main_seh gövdesi: 'mov eax, fs:[0]' yerine
# klasik VS2015+: 'A1 00 00 00 00 64'... tam tersi: 64 A1 00 00 00 00
# + _initterm çağrı deseni: fonksiyon başında 6A FF 68 (push -1; push handler)
print('### varyant C: push -1; push imm32; mov eax,fs:[0] prologuna sahip ilk 60 fonksiyon adasından boyut 0x100-0x600 olanlar')
adalar = []
bas = None
for i in range(len(blob)):
    if blob[i] == 0xcc:
        if bas is not None: adalar.append((bas, i)); bas = None
    else:
        if bas is None: bas = i
if bas is not None: adalar.append((bas, len(blob)))
for b, s in adalar:
    if not (0x100 <= s-b <= 0x700): continue
    if blob[b:b+2] == b'\x6a\xff' and blob[b+2] == 0x68:
        print(f'  RVA 0x{tva+b:06x}  boyut {s-b}')
