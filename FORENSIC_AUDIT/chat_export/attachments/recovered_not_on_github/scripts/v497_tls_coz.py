#!/usr/bin/env python3
"""v497m — TLS dizini + callback + LoadConfig çözümü (unpacked loader)."""
import struct
UNP = '/home/z/my-project/out/9177cf61e20d5b4476dd7139ce14c32312a13331b6df37673eb913c91e18f475/unpacked.exe'
data = open(UNP, 'rb').read()
BASE = 0x400000

def rva2off(rva):
    e = struct.unpack_from('<I', data, 0x3c)[0]
    nsec = struct.unpack_from('<H', data, e+6)[0]
    oh = struct.unpack_from('<H', data, e+20)[0]
    so = e + 24 + oh
    for i in range(nsec):
        o = so + 40*i
        vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
        if va <= rva < va + max(vs, rs):
            return rp + (rva - va) if rs else None
    return None

tls = struct.unpack_from('<6I', data, rva2off(0x834368))
adlar = ['StartRawData', 'EndRawData', 'AddrIndex', 'AddrCallBacks',
         'SizeOfZeroFill', 'Characteristics']
for ad, n in zip(tls, adlar):
    print(f'{n:<16} VA=0x{ad:08x}  RVA=0x{ad-BASE:08x}')
cb = tls[3]
if cb:
    co = rva2off(cb - BASE)
    print('Callback dizisi (VA):')
    for i in range(10):
        fn = struct.unpack_from('<I', data, co+4*i)[0]
        if fn == 0:
            print('  (son)')
            break
        fo = rva2off(fn - BASE)
        ilk = data[fo:fo+12].hex() if fo is not None else 'dosyada yok'
        print(f'  callback[{i}] = 0x{fn:08x} (RVA 0x{fn-BASE:08x})  ilk baytlar: {ilk}')

print()
lc = struct.unpack_from('<8I', data, rva2off(0x8a40d0))
print('LoadConfig ilk 8 dword:', [hex(x) for x in lc])
# SecurityCookie LC'de +44 (IMAGE_LOAD_CONFIG_DIRECTORY32.SecurityCookie)
sc = struct.unpack_from('<I', data, rva2off(0x8a40d0)+44)[0]
print(f'SecurityCookie VA = 0x{sc:08x} (RVA 0x{sc-BASE:08x}) → .data?')
