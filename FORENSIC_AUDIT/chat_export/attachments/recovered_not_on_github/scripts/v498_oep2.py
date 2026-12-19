#!/usr/bin/env python3
"""V498b — OEP avı II: CRT initializer tabloları (__xi/__xc) üzerinden
__tmainCRTStartup'ı bul. Yol: .rdata'da .text işaretçi dizileri (tablo+0
sonlu) bul → o tablo sınırlarını push eden .text kodunu ara → CRT başlangıcı.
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
subsys = struct.unpack_from('<H', data, e+24+68)[0]
print(f'Alt sistem: {subsys} ({subsys}) — {"WinMainCRTStartup" if subsys==2 else "mainCRTStartup"} hedefli')
sec_off = e + 24 + opthdrsz
secs = []
for i in range(nsec):
    o = sec_off + 40*i
    name = data[o:o+8].rstrip(b'\x00').decode('latin1')
    vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
    secs.append((name, va, vs, rp, rs))

def hangi(rva):
    for n, va, vs, rp, rs in secs:
        if va <= rva < va+vs:
            return n
    return '?'

def rva2off(rva):
    for n, va, vs, rp, rs in secs:
        if va <= rva < va+vs and rva-va < rs:
            return rp + (rva-va)
    return None

rd = [s for s in secs if s[0]=='.rdata'][0]
txt = [s for s in secs if s[0]=='.text'][0]
t_lo, t_hi = BASE+txt[1], BASE+txt[1]+txt[2]

# .rdata içinde .text işaretçisi dizileri tara
rblob = data[rd[3]:rd[3]+rd[4]]
tablo_adaylari = []
i = 0
while i < len(rblob)-4:
    v0 = struct.unpack_from('<I', rblob, i)[0]
    if t_lo <= v0 < t_hi:
        # ardışık .text işaretçileri
        j, n = i, 0
        while j+4 <= len(rblob):
            v = struct.unpack_from('<I', rblob, j)[0]
            if t_lo <= v < t_hi:
                n += 1; j += 4
            else:
                break
        if v == 0 and n >= 2:   # tablo 0 ile bitmeli
            tablo_adaylari.append((rd[1]+i, n, i))
        i = j + 4 if j > i else i+4
    else:
        i += 4
print(f'.rdata tablo adayları (.text ptr dizisi, 0 sonlu): {len(tablo_adaylari)}')

tblob = data[txt[3]:txt[3]+txt[4]]
# tablo sınırlarını push/mov eden .text kodu ara
xref_adaylari = {}
for t_rva, n, _ in tablo_adaylari[:80]:
    b_va, s_va = BASE+t_rva, BASE+t_rva+4*n
    pat1 = struct.pack('<I', b_va)
    pat2 = struct.pack('<I', s_va)
    konumlar = []
    for pat in (pat1, pat2):
        i = tblob.find(pat)
        while i >= 0:
            konumlar.append((txt[1]+i, tblob[max(0,i-2)]))
            i = tblob.find(pat, i+1)
    if len(konumlar) >= 2:
        print(f'  tablo RVA 0x{t_rva:x} ({n} giriş) — ref: {[(hex(k), hex(o)) for k,o in konumlar[:4]]}')
        for k, op in konumlar:
            xref_adaylari.setdefault(k, []).append(t_rva)

# fonksiyon başı bul (geriye 55 8B EC veya CC)
def fonk_basi(rva):
    i = rva - txt[1]
    j = i
    while j > i - 0x1000:
        if tblob[j-1] == 0xCC and tblob[j] != 0xCC:
            return txt[1] + j
        if tblob[j-3:j] == b'\x55\x8b\xec':
            return txt[1] + j - 3
        j -= 1
    return txt[1] + max(0, i-0x400)

for k in sorted(xref_adaylari)[:12]:
    fb = fonk_basi(k)
    off = rva2off(fb)
    ilk = ''
    try:
        ins = next(iter(md.disasm(data[off:off+16], BASE+fb)))
        ilk = f'{ins.mnemonic} {ins.op_str}'
    except Exception:
        ilk = '??'
    print(f'xref 0x{k:x} → fonk 0x{fb:x} ({hangi(fb)}) ilk: {ilk}')
