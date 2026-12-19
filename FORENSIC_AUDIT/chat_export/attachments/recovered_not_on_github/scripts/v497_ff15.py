#!/usr/bin/env python3
"""v497e — FF15 (call [imm32]) hedef dağılımı: gerçek IAT bölgesini bul."""
import struct
from collections import Counter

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

hedefler = []
for name, va, vs, rp, rs in secs:
    if rs == 0 or name == '.rsrc': continue
    blob = data[rp:rp+rs]
    for i in range(len(blob)-6):
        if blob[i:i+2] == b'\xff\x15':
            tgt = struct.unpack_from('<I', blob, i+2)[0]
            hedefler.append(tgt)
c = Counter(hedefler)
print(f'toplam FF15: {len(hedefler)}  tekil hedef: {len(c)}')
# hedeflerin bölüm dağılımı
def hangi_bolum(va):
    for name, sva, vs, rp, rs in secs:
        if sva <= va - 0x400000 < sva + max(vs, rs):
            return name
    return 'bölge-dışı'
bol = Counter(hangi_bolum(t) for t in hedefler)
print('hedef bölüm dağılımı:', dict(bol))
# En yoğun hedef bölgeleri (4K sayfa bazında)
sayfa = Counter((t >> 12) for t in hedefler)
for p, n in sayfa.most_common(12):
    print(f'  sayfa 0x{p:05x} ({n} çağrı) — VA aralığı 0x{p<<12:08x}..')
# _initterm slot VA'ları FF25 (jmp [imm]) ile mi?
for va, ad in [(0x4bc421,'_initterm'), (0x6391cc,'_initterm_e'), (0x509cb6,'_configure_narrow_argv')]:
    pat = b'\xff\x25' + struct.pack('<I', va)
    pat2 = b'\xa1' + struct.pack('<I', va)  # mov eax,[va]
    n1 = data.count(pat); n2 = data.count(pat2)
    print(f'{ad}: FF25={n1} A1={n2}')
