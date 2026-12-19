#!/usr/bin/env python3
# Tam otomatik crib-dragging: düzmetin adayları × şifreli stringler (tüm hizalamalar)
import json, re
from collections import defaultdict

strings = [(va, bytes.fromhex(h)) for va, h in json.load(open('/home/z/my-project/scripts/temiz_strings.json'))]
data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
blob = data[0xaa4e00:0xaa6000]
plain = []
for m in re.finditer(rb'[\x20-\x7e]{3,}', blob):
    s = m.group().decode()
    if re.search(r'[A-Za-z]{3}', s) and '%' not in s and '\\' not in s and '?' not in s:
        plain.append(s)
plain = list(dict.fromkeys(plain))

# Her hizalama için: tekrar tutarlılığı (aynı cipher bayt ↔ aynı harf, farklı bayt ↔ farklı harf)
oy = defaultdict(lambda: defaultdict(int))  # cipher_bayt → harf → oy
eslesen = []
for va, cs in strings:
    for ps in plain:
        pb = ps.encode()
        if len(pb) < 5 or len(pb) > len(cs):
            continue
        for off in range(len(cs) - len(pb) + 1):
            window = cs[off:off+len(pb)]
            m = {}
            ok = True
            for c, p in zip(window, pb):
                if c in m:
                    if m[c] != p: ok = False; break
                else:
                    m[c] = p
            # ters yönde de: aynı harf iki farklı bayta gitmemeli
            if ok:
                rm = {}
                for c, p in zip(window, pb):
                    if p in rm and rm[p] != c: ok = False; break
                    rm[p] = c
            if ok:
                eslesen.append((va, off, ps, dict(m)))
                for c, p in m.items():
                    oy[c][chr(p)] += 1

print(f"tutarlı hizalama: {len(eslesen)}")
# güçlü ipuçları: yalnız >=4 harfli, >=6 tekrar-deseni olan eşleşmeler (güvenli cripler)
guclu = [(va, off, ps, m) for (va, off, ps, m) in eslesen
         if len(set(ps)) <= len(ps) - 2]  # en az 2 tekrar
print(f"tekrarlı (güçlü) hizalama: {len(guclu)}")
for va, off, ps, m in guclu[:40]:
    print(f"  {hex(va)}+{off} ↔ \"{ps}\"  {m}")

# oy tablosu: çelişkisiz baskın harfler
print("\nbaskın oylar:")
for c in sorted(oy, key=lambda c: -max(oy[c].values())):
    top = sorted(oy[c].items(), key=lambda kv: -kv[1])
    if top[0][1] >= 3:
        print(f"  {c:02x} → {top[:3]}")
