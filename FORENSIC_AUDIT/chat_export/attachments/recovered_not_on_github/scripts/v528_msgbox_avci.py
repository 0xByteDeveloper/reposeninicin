#!/usr/bin/env python3
"""v528_msgbox_avci — UNPACKED loader'da kanca-hata MessageBox'ını bul.
Hedef: 'Error at hooking API' hata yolunu baypas edecek yama noktası.
Yol: import IAT (MessageBoxA/W) → FF15 xref'leri → çağıran bağlam.
"""
import struct
from capstone import *

YOL = '/home/z/my-project/work/w32prefix3/dosdevices/c:/mobware/metin2-mobware-v3-loader.UNPACKED.exe'
data = open(YOL, 'rb').read()
BASE = 0x400000
md = Cs(CS_ARCH_X86, CS_MODE_32)

e = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, e+6)[0]
opthdrsz = struct.unpack_from('<H', data, e+20)[0]
sec_off = e + 24 + opthdrsz
secs = {}
for i in range(nsec):
    o = sec_off + 40*i
    name = data[o:o+8].rstrip(b'\x00').decode('latin1')
    vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
    secs[name] = (va, vs, rp, rs)

def rva2off(rva):
    for n, (va, vs, rp, rs) in secs.items():
        if va <= rva < va + vs and rva - va < rs:
            return rp + (rva - va)
    return None

# 1) import dizini
idata_rva = struct.unpack_from('<I', data, e + 24 + 96 + 1*8)[0]  # IMPORT tanım (2. data dizini)
print(f'IMPORT RVA: 0x{idata_rva:x}')
off = rva2off(idata_rva)
iat_ad = None
msg_iat = None
msg_adi = None
i = 0
while True:
    desc = data[off + 20*i: off + 20*i + 20]
    if desc == b'\x00'*20:
        break
    oft, zaman, ileri, isim_rva, iat = struct.unpack('<IIIII', desc)
    dll = data[rva2off(isim_rva):rva2off(isin_rva) if False else rva2off(isim_rva)+32].split(b'\x00')[0].decode('latin1')
    # IAT slotlarını tara
    j = 0
    ioft = rva2off(oft) if oft else rva2off(iat)
    while True:
        th = struct.unpack_from('<I', data, ioft + 4*j)[0]
        if th == 0:
            break
        if th & 0x80000000:
            ad = f'ord{th & 0xffff}'
        else:
            no = rva2off(th)
            ad = data[no:no+64].split(b'\x00')[0].decode('latin1')
        if 'MessageBox' in ad:
            iat_ad = iat + 4*j
            msg_iat = iat + 4*j
            msg_adi = ad
            print(f'  {dll}!{ad} IAT-slot VA = 0x{BASE + iat_ad:08x}')
        j += 1
    i += 1

if msg_iat is None:
    print('!! MessageBox importu bulunamadı — başka ad olabilir')
    # user32 importlarını listele
    sys.exit(0)

# 2) .text'te FF 15 <slot> xref taraması
tva, tvs, trp, trs = secs.get('.text', (0, 0, 0, 0))
tblob = data[trp:trp+trs]
hedef = b'\xFF\x15' + struct.pack('<I', BASE + msg_iat)
hits = []
k = 0
while True:
    k = tblob.find(hedef, k)
    if k < 0:
        break
    hits.append(tva + k)
    k += 1
print(f'FF15 xref sayısı: {len(hits)} → {[hex(h) for h in hits]}')

# 3) her xref çevresini çözümle
for h in hits:
    print(f'\n=== çağıran @ 0x{h:08x} (RVA 0x{h-BASE:x}) ===')
    bas = h - 60
    for insn in md.disasm(data[rva2off(bas):rva2off(bas) + 140], BASE + bas):
        marker = ' <<<' if insn.address == BASE + h else ''
        print(f'  {insn.address:08x}: {insn.mnemonic:8s} {insn.op_str}{marker}')
