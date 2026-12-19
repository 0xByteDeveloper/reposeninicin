#!/usr/bin/env python3
"""V498 — dizge referansının fonksiyonunu çözümle + çağıran-zincir tırmanışı.
Yol: .text RVA 0x7e1ab (mov ecx, 0x4ae1f4) → fonksiyon başı → E8 xref'leri →
yukarı tırman → mainCRTStartup adayı (OEP).
"""
import struct
from capstone import *

YOL = '/home/z/my-project/download/metin2-mobware-v3-loader.UNPACKED.exe'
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

tva, tvs, trp, trs = secs['.text']
tblob = data[trp:trp+trs]

def rva2off(rva):
    for n, (va, vs, rp, rs) in secs.items():
        if va <= rva < va + vs and rva - va < rs:
            return rp + (rva - va)
    return None

def fonk_basi(rva, blob, taban_rva):
    """Geriye CC-dolgusu veya prolog arayarak fonksiyon başını tahmin et."""
    i = rva - taban_rva
    j = i
    while j > 0 and i - j < 0x2000:
        if blob[j] == 0xCC and blob[j-1] == 0xCC:
            break
        j -= 1
    return taban_rva + j + 2 if j > 0 else taban_rva

def coz(rva, uzunluk=120, ad=''):
    off = rva2off(rva)
    if off is None: print(f'?? RVA 0x{rva:x} yok'); return
    print(f'--- {ad} RVA 0x{rva:x} ---')
    for insn in md.disasm(data[off:off+uzunluk], BASE + rva):
        print(f'  {insn.address:08x}: {insn.mnemonic:8s} {insn.op_str}')
        if insn.mnemonic in ('ret', 'retn') and insn.address > BASE + rva + 16:
            break

REF = 0x7e1ab  # mov ecx, 0x4ae1f4 konumu
fb = fonk_basi(REF, tblob, tva)
coz(fb, 160, 'dizge referanslı fonksiyon')

# ---- E8 xref taraması: tüm exec bölümlerde hedefe call bul ----
def xrefs(hedef_va):
    sonuc = []
    for n, (va, vs, rp, rs) in secs.items():
        blob = data[rp:rp+rs]
        for i in range(len(blob)-5):
            if blob[i] == 0xE8:
                rel = struct.unpack_from('<i', blob, i+1)[0]
                if va + i + 5 + rel == hedef_va:
                    sonuc.append((n, va + i))
    return sonuc

print('\n=== fonksiyona E8 xref\'leri ===')
for n, r in xrefs(fb):
    print(f'  {n} 0x{r:08x}')
    cfb = fonk_basi(r, tblob, tva) if n == '.text' else r
    if n == '.text':
        coz(cfb, 90, 'çağıran (ilk 90 B)')
