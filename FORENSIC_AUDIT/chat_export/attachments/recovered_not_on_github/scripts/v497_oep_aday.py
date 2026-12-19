#!/usr/bin/env python3
"""v497g — OEP adayı taraması: SEH prologu + >=3 FF15(.rdata IAT) çağrısı içeren
.text fonksiyon adaları; CRT başlangıcı (__scrt_common_main_seh) imzası."""
import struct
from capstone import *

UNP = '/home/z/my-project/out/9177cf61e20d5b4476dd7139ce14c32312a13331b6df37673eb913c91e18f475/unpacked.exe'
data = open(UNP, 'rb').read()
BASE = 0x400000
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
TEXT = [s for s in secs if s[0] == '.text'][0]      # (va, vs, rp, rs)
name, tva, tvs, trp, trs = TEXT
blob = data[trp:trp+trs]

md = Cs(CS_ARCH_X86, CS_MODE_32)

# fonksiyon adaları: int3 (cc) dolgu ile ayrılmış
adalar = []
bas = None
for i in range(0, len(blob)-1, 1):
    if blob[i] == 0xcc:
        if bas is not None:
            adalar.append((bas, i)); bas = None
    else:
        if bas is None: bas = i
if bas is not None: adalar.append((bas, len(blob)))
print(f'.text adaları: {len(adalar)}')

RD_S = (0x48f000, 0x4b8000)   # .rdata IAT slot bölgesi (VA)
adaylar = []
for (b, n) in adalar:
    if n - b < 0x60 or n - b > 0x400:  # CRT başlangıcı orta boyutlu
        continue
    try:
        insns = list(md.disasm(blob[b:n], 0x400000 + tva + b))
    except Exception:
        continue
    if not insns: continue
    ff15 = [i for i in insns if i.mnemonic == 'call' and i.op_str.startswith('dword ptr [')]
    seh = any(i.mnemonic == 'mov' and 'fs:[0]' in i.op_str for i in insns[:14])
    if seh and len(ff15) >= 3:
        hedefler = []
        for i in ff15:
            try:
                v = int(i.op_str.split('[')[1].rstrip(']'), 16)
                hedefler.append(v)
            except Exception: pass
        rdata_ff = [h for h in hedefler if RD_S[0] <= h < RD_S[1]]
        if len(rdata_ff) >= 3:
            adaylar.append((0x400000 + tva + b, len(insns), hedefler))

print(f'OEP adayları (SEH + >=3 .rdata-IAT çağrısı): {len(adaylar)}')
for va, n, h in adaylar:
    print(f'  VA 0x{va:08x}  {n} talimat  slotlar: {[hex(x) for x in h[:8]]}')

# .rdata düzmetinleri (yazarın string tablosu)
r = [s for s in secs if s[0] == '.rdata'][0]
n2, rva2, rvs, rrp, rrs = r
rblob = data[rrp:rrp+rrs]
print('\n### .rdata düzmetinleri (uzunluk>=6, yazdırılabilir):')
gosterildi = 0
i = 0
strs = []
while i < len(rblob):
    j = i
    while j < len(rblob) and 32 <= rblob[j] < 127:
        j += 1
    if j - i >= 6:
        strs.append((rva2 + i, rblob[i:j].decode('latin1')))
    i = j + 1
for va, s in strs[:80]:
    print(f'  RVA 0x{va:06x}: {s[:90]}')
print(f'  ... toplam {len(strs)} düzmetin')
