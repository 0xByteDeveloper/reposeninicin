#!/usr/bin/env python3
# Afin kaba kuvvet + S-box pencere taraması
import json, math
from collections import Counter

strings = [(va, bytes.fromhex(h)) for va, h in json.load(open('/home/z/my-project/scripts/temiz_strings.json'))]
allb = b''.join(bs for _, bs in strings)

# İngilizce harf frekansları
ENG = {'e':12.7,'t':9.1,'a':8.2,'o':7.5,'i':7.0,'n':6.7,'s':6.3,'h':6.1,'r':6.0,'d':4.3,
       'l':4.0,'c':2.8,'u':2.8,'m':2.4,'w':2.4,'f':2.2,'g':2.0,'y':2.0,'p':1.9,'b':1.5,
       'v':1.0,'k':0.8,'j':0.15,'x':0.15,'q':0.10,'z':0.07,' ':17.0}

def eng_skor(bs):
    """yazdırılabilirlik + harf-frekans uyumu skoru"""
    s = 0.0
    for b in bs:
        ch = chr(b) if 32 <= b < 127 else None
        if ch is None:
            s -= 3.0
        elif ch.lower() in ENG:
            s += ENG[ch.lower()] / 10.0
        elif ch in '0123456789.-_%/()+':
            s += 0.3
        else:
            s -= 0.5
    return s

# 1) Afin: plain = (a*cipher + b) & 0xff
print("== Afin taraması ==")
en_iyi = []
for a in range(1, 256, 2):  # a tek
    for b in range(256):
        dec = bytes(((a * c + b) & 0xff) for c in allb)
        en_iyi.append((eng_skor(dec) / len(dec), a, b))
for sc, a, b in sorted(en_iyi, reverse=True)[:6]:
    dec = bytes(((a * c + b) & 0xff) for c in allb[:90])
    print(f"  a={a:02x} b={b:02x} skor={sc:.3f}: {dec[:70]}")

# 2) XOR-sonra-afin ve afin-sonra-XOR
print("== XOR+afin bileşimi ==")
en_iyi = []
for k in range(256):
    pre = bytes(c ^ k for c in allb)
    for a in (1, 3, 5, 7, 9, 11, 13, 15, 0x1f, 0x3f, 0x7f, 0xff, 0x55, 0x99, 0x71, 0x8d):
        for b in range(0, 256, 1):
            dec = bytes(((a * c + b) & 0xff) for c in pre)
            en_iyi.append((eng_skor(dec) / len(dec), k, a, b))
for sc, k, a, b in sorted(en_iyi, reverse=True)[:6]:
    dec = bytes(((a * (c ^ k) + b) & 0xff) for c in allb[:90])
    print(f"  k={k:02x} a={a:02x} b={b:02x} skor={sc:.3f}: {dec[:70]}")

# 3) S-box pencere taraması: .data/.rdata içinde 256-bayt tablo ara
print("\n== S-box pencere taraması ==")
DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
import struct as st
e = st.unpack_from('<I', data, 0x3c)[0]
n = st.unpack_from('<H', data, e+6)[0]; osz = st.unpack_from('<H', data, e+20)[0]
ib = st.unpack_from('<I', data, e+24+28)[0]
secs = []; o = e+24+osz
for i in range(n):
    nm = data[o:o+8].rstrip(b'\0').decode(errors='replace')
    vs, va, rs, raw = st.unpack_from('<IIII', data, o+8)
    secs.append((nm, ib+va, vs, raw, rs)); o += 40
sym = sorted(set(allb))
buls = []
for nm, sva, vs, raw, rs in secs:
    if nm not in ('.data', '.rdata') or rs == 0: continue
    blob = data[raw:raw+rs]
    for off in range(0, len(blob) - 256):
        tab = blob[off:off+256]
        # şifreli alfabe → tab ile çöz
        try:
            dec = bytes(tab[c] for c in allb)
        except Exception:
            continue
        sc = eng_skor(dec) / len(dec)
        buls.append((sc, nm, sva + off))
for sc, nm, va in sorted(buls, reverse=True)[:10]:
    off_raw = [s for s in secs if s[0]==nm][0]
    tab = data[off_raw[3] + (va - off_raw[1]): off_raw[3] + (va - off_raw[1]) + 256]
    dec = bytes(tab[c] for c in allb[:90])
    print(f"  {nm}+{hex(va)} skor={sc:.3f}: {dec[:70]}")
