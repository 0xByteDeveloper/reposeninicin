#!/usr/bin/env python3
# S-box pencere taraması — .data/.rdata/.fyb0 içinde 256-baytlık çözüm tablosu ara
import json, struct as st

strings = [(va, bytes.fromhex(h)) for va, h in json.load(open('/home/z/my-project/scripts/temiz_strings.json'))]
allb = b''.join(bs for _, bs in strings)
sym = sorted(set(allb))

ENG = {'e':12.7,'t':9.1,'a':8.2,'o':7.5,'i':7.0,'n':6.7,'s':6.3,'h':6.1,'r':6.0,'d':4.3,
       'l':4.0,'c':2.8,'u':2.8,'m':2.4,'w':2.4,'f':2.2,'g':2.0,'y':2.0,'p':1.9,'b':1.5,
       'v':1.0,'k':0.8,' ':17.0,'m':2.4}
def skor(bs):
    s = 0.0
    for b in bs:
        ch = chr(b) if 32 <= b < 127 else None
        if ch is None: s -= 3.0
        elif ch.lower() in ENG: s += ENG[ch.lower()] / 8.0
        elif ch in '0123456789.-_%/()+': s += 0.4
        else: s -= 0.6
    return s / len(bs)

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
e = st.unpack_from('<I', data, 0x3c)[0]
n = st.unpack_from('<H', data, e+6)[0]; osz = st.unpack_from('<H', data, e+20)[0]
ib = st.unpack_from('<I', data, e+24+28)[0]
secs = []; o = e+24+osz
for i in range(n):
    nm = data[o:o+8].rstrip(b'\0').decode(errors='replace')
    vs, va, rs, raw = st.unpack_from('<IIII', data, o+8)
    secs.append((nm, ib+va, vs, raw, rs)); o += 40

bul = []
for nm, sva, vs, raw, rs in secs:
    if rs == 0: continue
    blob = data[raw:raw+rs]
    L = len(blob)
    for off in range(0, L - 256):
        # hızlı önden test: ilk 8 sembol tablodan yazdırılabilir mi?
        t0 = blob[off:off+256]
        ok = all(32 <= t0[c] < 127 for c in sym[:10])
        if not ok: continue
        dec = bytes(t0[c] for c in allb)
        bul.append((skor(dec), nm, sva + off))
print("aday pencere:", len(bul))
for sc, nm, va in sorted(bul, reverse=True)[:12]:
    s = [x for x in secs if x[0] == nm][0]
    tab = data[s[3] + (va - s[1]): s[3] + (va - s[1]) + 256]
    dec = bytes(tab[c] for c in allb[:110])
    print(f"  {nm} {hex(va)} skor={sc:.3f}: {dec}")
