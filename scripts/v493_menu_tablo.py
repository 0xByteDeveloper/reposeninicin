# -*- coding: utf-8 -*-
# V493-d: Menü tanım tablosu (0x10150000 civarı) tam dekod
import struct
d = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll','rb').read()

lf = struct.unpack_from('<I', d, 0x3C)[0]
nsec = struct.unpack_from('<H', d, lf+6)[0]
optsz = struct.unpack_from('<H', d, lf+20)[0]
so = lf+24+optsz
secs = []
for n in range(nsec):
    nm = d[so:so+8].rstrip(b'\x00').decode('latin1'); vsz,va,rsz,ro = struct.unpack_from('<IIII', d, so+8); so+=40
    secs.append((nm, va, vsz, ro, rsz))

def rva2off(rva):
    for nm, va, vsz, ro, rsz in secs:
        if va <= rva < va+max(vsz,rsz): return ro + (rva-va)
    return None
def oku_dword(rva):
    o = rva2off(rva)
    return struct.unpack_from('<I', d, o)[0] if o is not None else None
def str_al(va):
    if va is None: return None
    rva = va - 0x10000000
    o = rva2off(rva)
    if o is None: return None
    e = d.find(b'\0', o, o+64)
    if e < 0: return None
    s = d[o:e]
    if len(s) < 2 or not all(32 <= b < 127 for b in s): return None
    return s.decode('latin1')

BAS, SON = 0x10150000, 0x10150200
print("=== MENÜ TABLOSU: 0x10150000..0x10150200 ===")
rva = BAS - 0x10000000
while rva < SON - 0x10000000:
    va = 0x10000000 + rva
    dw = oku_dword(rva)
    if dw is None:
        print("0x%08X  <bolum disi>" % va); rva += 4; continue
    aciklama = ''
    s = str_al(dw)
    f = struct.unpack('<f', struct.pack('<I', dw))[0]
    if s is not None and len(s) >= 2:
        # string mi kontrol: RVA .rdata icinde mi
        if 0x10B000 <= (dw - 0x10000000) < 0x132642:
            aciklama = 'STR → %r' % s
        else:
            aciklama = '?? %r' % s
    elif dw == 0:
        aciklama = '0'
    elif 0x10000000 <= dw < 0x10C03000:
        aciklama = 'RVA %08X' % dw
    elif 1 <= dw <= 200:
        aciklama = 'int %d' % dw
    else:
        aciklama = 'float %.3f' % f
    print("0x%08X  0x%08X  %s" % (va, dw, aciklama))
    rva += 4
