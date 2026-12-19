#!/usr/bin/env python3
"""v528_ntdll_dosya_yama — ntdll.dll DOSYA-seviyesi kanca-yaması (yarışsız).
Aile 1 (B8-id, 247 stub): B8 <id32> BA <disp32> FF D2 C2 <n16>
    → disp32 = 0x7FFE0300 (Windows kanonik SystemCallStub adresi)
    + bu slotlara isabet eden HIGHLOW reloc'ları etkisizleştir (tip→0)
Aile 2 (giriş-form, 1095 stub): B8 <e32> 50 FF 50 04 C2 <n16>
    → B8 <e32> BA 00 03 FE 7F FF D2 C2 <n16>  (imm32+reloc korunur)
Yedek: ntdll.dll.koz-bak olarak alınır.
"""
import struct, shutil, sys

YOL = '/home/z/my-project/work/w32root/usr/lib/i386-linux-gnu/wine/i386-windows/ntdll.dll'
STUB_AD = 0x7FFE0300

data = bytearray(open(YOL, 'rb').read())
e = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, e+6)[0]
opthdrsz = struct.unpack_from('<H', data, e+20)[0]
sec_off = e + 24 + opthdrsz
secs = []
for i in range(nsec):
    o = sec_off + 40*i
    name = bytes(data[o:o+8]).rstrip(b'\x00').decode('latin1')
    vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
    secs.append((name, va, vs, rp, rs))

# ---------- 1) B8-id ailesi ----------
b8id = []
i = 0
while True:
    i = bytes(data).find(b'\xFF\xD2', i)
    if i < 0:
        break
    if i >= 10 and data[i-10] == 0xB8 and data[i-5] == 0xBA and i+2 < len(data) and data[i+2] == 0xC2:
        id32 = struct.unpack_from('<I', data, i-9)[0]
        disp = struct.unpack_from('<I', data, i-4)[0]
        if id32 < 0x1000 and 0x7BC00000 <= disp < 0x7BD00000:
            b8id.append((i-10, id32, disp))
    i += 1
print(f'B8-id ailesi: {len(b8id)} stub')
for off, _id, _d in b8id:
    struct.pack_into('<I', data, off + 6, STUB_AD)   # disp32 → 0x7FFE0300

# ---------- 2) reloc etkisizleştirme (disp32 slotları) ----------
hedef_rvalar = {off + 6 for off, _, _ in b8id}
etkisiz = 0
for name, va, vs, rp, rs in secs:
    if name != '.reloc':
        continue
    off = rp
    while off < rp + rs - 8:
        page_rva, blok = struct.unpack_from('<II', data, off)
        if blok == 0 or blok % 4 or blok > 4096:
            break
        degisti = False
        for k in range((blok - 8) // 2):
            eo = off + 8 + 2*k
            ent = struct.unpack_from('<H', data, eo)[0]
            tip, ofs = ent >> 12, ent & 0xfff
            if tip == 3 and (page_rva + ofs) in hedef_rvalar:
                struct.pack_into('<H', data, eo, ofs)  # tip=0 (ABSOLUTE/padding)
                etkisiz += 1
                degisti = True
        off += blok
print(f'etkisizleştirilen reloc: {etkisiz}')

# ---------- 3) giriş-form ailesi ----------
gir = []
i = 0
while True:
    i = bytes(data).find(b'\x50\xFF\x50\x04\xC2', i)
    if i < 0:
        break
    if i >= 5 and data[i-5] == 0xB8:
        e32 = struct.unpack_from('<I', data, i-4)[0]
        n16 = struct.unpack_from('<H', data, i+5)[0]
        gir.append((i-5, e32, n16))
    i += 1
print(f'giriş-form ailesi: {len(gir)} stub')
for off, e32, n16 in gir:
    yeni = b'\xB8' + struct.pack('<I', e32) + b'\xBA\x00\x03\xFE\x7F\xFF\xD2\xC2' + struct.pack('<H', n16)
    data[off:off+len(yeni)] = yeni

# ---------- doğrulama ----------
ok1 = ok2 = 0
for off, _, _ in b8id:
    if struct.unpack_from('<I', data, off+6)[0] == STUB_AD:
        ok1 += 1
for off, e32, n16 in gir:
    if bytes(data[off:off+15]) == b'\xB8' + struct.pack('<I', e32) + b'\xBA\x00\x03\xFE\x7F\xFF\xD2\xC2' + struct.pack('<H', n16):
        ok2 += 1
print(f'doğrulama: B8-id {ok1}/{len(b8id)}, giriş {ok2}/{len(gir)}')

if '--yaz' in sys.argv:
    shutil.copyfile(YOL, YOL + '.koz-bak')
    open(YOL, 'wb').write(bytes(data))
    print(f'YAZILDI: {YOL} (yedek: .koz-bak)')
else:
    print('(deneme modu — --yaz ile uygula)')
