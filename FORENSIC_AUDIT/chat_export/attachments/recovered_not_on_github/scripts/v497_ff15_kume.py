#!/usr/bin/env python3
"""v497h — .rdata-IAT FF15 çağrı kümeleri: en çok slot çağıran .text fonksiyonları sırala."""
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
tname, tva, tvs, trp, trs = [s for s in secs if s[0]=='.text'][0]
blob = data[trp:trp+trs]
md = Cs(CS_ARCH_X86, CS_MODE_32)

RD0, RD1 = 0x48f000, 0x4b8000
# 1) her .rdata-IAT FF15 çağrısının konumunu topla
ffler = []
for i in range(len(blob)-6):
    if blob[i:i+2] == b'\xff\x15':
        tgt = struct.unpack_from('<I', blob, i+2)[0]
        if RD0 <= tgt < RD1:
            ffler.append((i, tgt))
print(f'.text içinde .rdata-IAT FF15: {len(ffler)}')

# 2) ada sınırları (cc-dolgu) ile fonksiyona ata
adalar = []
bas = None
for i in range(len(blob)):
    if blob[i] == 0xcc:
        if bas is not None: adalar.append((bas, i)); bas = None
    else:
        if bas is None: bas = i
if bas is not None: adalar.append((bas, len(blob)))
import bisect
baslangiclar = [a[0] for a in adalar]
kume = {}
for pos, tgt in ffler:
    k = bisect.bisect_right(baslangiclar, pos) - 1
    if k >= 0:
        kume[k] = kume.get(k, 0) + 1
sirali = sorted(kume.items(), key=lambda kv: -kv[1])[:12]
print('en çok .rdata-IAT çağıran .text fonksiyonları:')
for k, n in sirali:
    b, snc = adalar[k]
    va = 0x400000 + tva + b
    print(f'  VA 0x{va:08x}  boyut {snc-b}  {n} FF15-IAT çağrısı')
    # ilk 26 talimatı göster
    for ins in md.disasm(blob[b:min(b+0xa0, snc)], va):
        print(f"     0x{ins.address:08x}: {ins.mnemonic} {ins.op_str}")
    print()
