#!/usr/bin/env python3
"""v497f — loader import dizininin tam çözümü (blob'daki orijinal ID) + IAT slot kontrolü."""
import struct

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

def rva2off(rva):
    for name, va, vs, rp, rs in secs:
        if va <= rva < va + max(vs, rs):
            return rp + (rva - va) if rs else None
    return None

def cstr(off):
    end = data.find(b'\x00', off)
    return data[off:end].decode('latin1', 'replace')

dd_off = e + 24 + 96
imp_rva = struct.unpack_from('<I', data, dd_off+8)[0]
print(f'ImportDir RVA: 0x{imp_rva:x} (dosya 0x{rva2off(imp_rva):x})')
o = rva2off(imp_rva)
top_slot = 0
toplam = 0
iatslots = []
while True:
    oft, td, fwd, nmrva, ft = struct.unpack_from('<IIIII', data, o)
    if (oft, td, fwd, nmrva, ft) == (0,)*5: break
    dll = cstr(rva2off(nmrva))
    # IAT girişlerini FT dizisinden oku
    fo = rva2off(ft)
    n = 0
    while True:
        val = struct.unpack_from('<I', data, fo + 4*n)[0]
        if val == 0: break
        n += 1
    print(f'  {dll:<38} FirstThunk RVA 0x{ft:06x}  {n} giriş')
    toplam += n
    iatslots.append((dll, ft, n))
    top_slot = max(top_slot, ft + 4*n)
    o += 20
print(f'toplam import: {toplam}  IAT bölgesi: ~0x{top_slot:06x} RVA sonuna kadar')

# .rdata FF15 hedef slotlarının gerçekten bu IAT bölgesinde mi olduğunu doğrula
# (0x48f000 sayfası = RVA 0x8f000)
print('\n.rdata içindeki FF15 hedef slot sayısı (0x48f000..0x490000): 107 → üstteki FirstThunk dizileriyle örtüşme:')
for dll, ft, n in iatslots[:6]:
    print(f'   {dll}: FT 0x{ft:06x}+{n}*4 → 0x{ft+4*n:06x}')
