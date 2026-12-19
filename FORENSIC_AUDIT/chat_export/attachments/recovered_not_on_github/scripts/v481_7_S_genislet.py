#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V481 · İş-1 — S genişletme turu: SSD model listesiyle sözlük-crib, tüm konumlar"""
import struct, json, re
from collections import Counter

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])
DVA, DRAW = 0x1017a000, 0xaade00
dd = data[DRAW:DRAW+0x400000]
SOZLUK = [s.decode() for s in re.findall(rb'[ -~]{4,}', data[0xaa4e00:0xaa6200])]

# mevcut S (v481_6 çıktısı)
S = {'1':0x22,'2':0x17,'3':0x21,'H':0x11,'I':0x25,'K':0x01,'M':0x2d,
     'N':0x32,'P':0x20,'S':0x33,'X':0x00,'Y':0x31}
Sp = {v:k for k,v in S.items()}

# sayfalar
sayfalar = []
i = 0
while i < len(dd) - 24:
    if 0x1017a000 <= DVA+i < 0x10187000 and dd[i] == 0x01 and dd[i+2] == 0x00 and dd[i+1] >= 0x80:
        j = i + 3
        v0 = struct.unpack_from('<H', dd, j)[0]
        if 0 < v0 < 0x800:
            offs = [v0]
            while True:
                v = struct.unpack_from('<H', dd, j + 2*len(offs))[0]
                if v == 0: break
                if offs[-1] < v < 0x800 and len(offs) < 60: offs.append(v)
                else: break
            if len(offs) >= 3:
                pool_off = j + 2*len(offs) + 2
                while pool_off < len(dd) and dd[pool_off] == 0x00: pool_off += 1
                k = pool_off; son = pool_off + offs[-1]
                while k < pool_off + offs[-1] + 512:
                    if dd[k] == 0x00 or dd[k] >= 0x80:
                        r = k
                        while r < len(dd) and (dd[r] == 0x00 or dd[r] >= 0x80): r += 1
                        if r - k >= 4: son = k; break
                        k = r
                    else: k += 1
                else: son = pool_off + offs[-1]
                if len(dd[pool_off:son]) >= 16:
                    sayfalar.append(dict(va=DVA+i, xx=dd[i+1], offs=offs,
                                         pool_va=DVA+pool_off, pool=dd[pool_off:son]))
                i = max(son, i+1); continue
    i += 1

for s in sayfalar:
    eniyi = (-1, 0)
    for f in range(8):
        dec = bytes(b ^ CYCLE[(p+f)%8] for p, b in enumerate(s['pool']))
        skor = 0; run = 0
        for b in dec:
            if b == 0: run += 1; skor += run
            else: run = 0
        if skor > eniyi[0]: eniyi = (skor, f)
    s['skor'], s['faz'] = eniyi
    s['l2'] = bytes(b ^ CYCLE[(p+s['faz'])%8] for p, b in enumerate(s['pool']))

# --- tur: her sayfanın l2'sinde her sözlük stringini her konumda dene ---
# kısıt: bilinen S ile çelişmemeli; yeni harfler eklemeli; skor = eşleşen bayt
def uyumlu_kelime(seg):
    """seg l2 parçası: bilinen S ile kelime bul (tam uzunluk) — değilse None"""
    aday = None
    for w in SOZLUK:
        if len(w) != len(seg): continue
        ok = True; yeni = 0
        for pc, lc in zip(w, seg):
            pcv = ord(pc)
            if pcv in S:
                if S[pcv] != lc: ok = False; break
            elif lc in Sp:
                ok = False; break
            else: yeni += 1
        if ok and (aday is None or yeni > aday[1]):
            aday = (w, yeni)
    return aday

degisti = True; tur = 0
while degisti and tur < 12:
    degisti = False; tur += 1
    for s in sayfalar:
        l2 = s['l2']
        # l2'yi 00-koşularından böl (padding ayırıcı)
        parcalar = [p for p in re.split(b'\x00{2,}', l2) if len(p) >= 4]
        for parca in parcalar:
            a = uyumlu_kelime(parca)
            if a and a[1] > 0:
                w = a[0]
                for pc, lc in zip(w, parca):
                    if ord(pc) not in S and lc not in Sp:
                        S[pc] = lc; Sp[lc] = pc; degisti = True
                print(f"tur{tur} sayfa@{hex(s['va'])}: {w!r} ↔ {parca.hex()} (yeni harf: {a[1]})")
print(f"\nS: {len(S)} giriş")
for k in sorted(S): print(f"  {k!r} -> {hex(S[k])}")

# --- tüm sayfaların l2'sini S⁻¹ ile çöz, ilk 12 sayfa ---
print("\n--- TÜM SAYFALAR ÇÖZÜLMÜŞ (l2 + S⁻¹) ---")
for s in sayfalar[:14]:
    l2 = s['l2']
    coz = ''.join(Sp.get(b, '?') if b in Sp else ('·' if b == 0 else '□') for b in l2)
    print(f"sayfa@{hex(s['va'])} xx={hex(s['xx'])} faz={s['faz']} skor={s['skor']}:")
    print(f"  l2: {l2[:96].hex()}")
    print(f"  coz: {coz[:96]}")

# --- kullanıcı 15 stringi ---
print("\n--- KULLANICI 15 STRING ---")
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))
for k in kull:
    va = k['va']
    hit_s = None
    for s in sayfalar:
        if s['pool_va'] <= va < s['pool_va'] + len(s['pool']) + 8:
            hit_s = s; break
    if not hit_s:
        print(f"VA={hex(va)} DIŞ"); continue
    rel = va - hit_s['pool_va']
    l2 = hit_s['l2']
    if rel < len(l2):
        seg = l2[rel:rel+k['uzunluk']]
        coz = ''.join(Sp.get(b, '?') if b in Sp else '□' for b in seg)
        print(f"VA={hex(va)} sayfa@{hex(hit_s['va'])} +{rel}: l2={seg.hex()} → {coz!r}")
json.dump(S, open('/home/z/my-project/scripts/v481_S.json','w'), indent=1)
