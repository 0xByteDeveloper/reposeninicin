#!/usr/bin/env python3
"""v528_ntdll_dosya_yama2 — V2: ntdll.dll tam-kanonik stub görünümü.
GİRİŞ ailesi (1095): slot [0..23) = önek(11)+gövde(12) → tamamı:
    B8 <magic32> BA 00 03 FE 7F FF D2 C2 <n16> (14B) + 9 nop
  - magic32 = önekin '68 <imm32>' değerinden (wine syscall-indeksi kodu)
  - reloc(slot+12) etkisizleştirilir (yeni düzende o ofset = C2/n16 alanı)
B8-id ailesi (247): disp32 → 0x7FFE0300 + reloc(stub+6) etkisizleştir.
Geçit (qemu V528i tarafında): eax<0x1000 → id-yolu (dispatcher);
  eax≥0x1000 (=magic) → [magic][table] it, [table+4] çağır (özgün protokol).
"""
import struct, shutil, sys

YOL = '/home/z/my-project/work/w32root/usr/lib/i386-linux-gnu/wine/i386-windows/ntdll.dll'
KAYNAK = YOL + '.koz-bak'
STUB_AD = 0x7FFE0300

data = bytearray(open(KAYNAK, 'rb').read())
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

# ---- 1) giriş ailesi: slot tespiti ----
gir = []
i = 0
while True:
    i = bytes(data).find(b'\x50\xFF\x50\x04\xC2', i)
    if i < 0:
        break
    if i >= 5 and data[i-5] == 0xB8:
        body = i - 5
        slot = body - 11
        if slot >= 0 and bytes(data[slot:slot+6]) == b'\x8B\xFF\x55\x8B\xEC\x5D':
            magic = struct.unpack_from('<I', data, slot+7)[0]
            n16 = struct.unpack_from('<H', data, body+10)[0]
            gir.append((slot, body, magic, n16))
    i += 1
print(f'giriş ailesi: {len(gir)} slot')
for slot, body, magic, n16 in gir:
    yeni = b'\xB8' + struct.pack('<I', magic) + b'\xBA\x00\x03\xFE\x7F\xFF\xD2\xC2' + struct.pack('<H', n16)
    yeni = yeni + b'\x90' * (23 - len(yeni))
    data[slot:slot+23] = yeni

# ---- 2) B8-id ailesi ----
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
    struct.pack_into('<I', data, off + 6, STUB_AD)

# ---- 3) reloc etkisizleştirme ----
hedef_rva = set()
for slot, body, _m, _n in gir:
    hedef_rva.add(slot + 12)          # özgün e32 reloc'u
for off, _id, _d in b8id:
    hedef_rva.add(off + 6)            # özgün disp32 reloc'u
etk = 0
for name, va, vs, rp, rs in secs:
    if name != '.reloc':
        continue
    off = rp
    while off < rp + rs - 8:
        page_rva, blok = struct.unpack_from('<II', data, off)
        if blok == 0 or blok % 4 or blok > 4096:
            break
        for k in range((blok - 8) // 2):
            eo = off + 8 + 2*k
            ent = struct.unpack_from('<H', data, eo)[0]
            tip, ofs = ent >> 12, ent & 0xfff
            if tip == 3 and (page_rva + ofs) in hedef_rva:
                struct.pack_into('<H', data, eo, ofs)
                etk += 1
        off += blok
print(f'etkisizleştirilen reloc: {etk} (beklenen: {len(hedef_rva)})')

# ---- kaçırılan slot raporu ----
govdeler = set(body for _s, body, _m, _n in gir)
kacirilan = []
i = 0
while True:
    i = bytes(data).find(b'\x50\xFF\x50\x04\xC2', i)
    if i < 0:
        break
    if i >= 5 and data[i-5] == 0xB8 and (i-5) not in govdeler:
        kacirilan.append(i-5)
    i += 1
print(f'kaçırılan gövde: {len(kacirilan)} @ {[hex(x) for x in kacirilan[:4]]}')
ok = 0
for slot, body, magic, n16 in gir[:50]:
    if bytes(data[slot:slot+14]) == b'\xB8' + struct.pack('<I', magic) + b'\xBA\x00\x03\xFE\x7F\xFF\xD2\xC2' + struct.pack('<H', n16):
        ok += 1
print(f'ilk 50 slot doğrulama: {ok}/50')

if '--yaz' in sys.argv:
    shutil.copyfile(YOL, YOL + '.koz-bak2')
    open(YOL, 'wb').write(bytes(data))
    print(f'YAZILDI: {YOL}')
else:
    print('(deneme — --yaz ile uygula)')
