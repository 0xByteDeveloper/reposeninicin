#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V481 · İş-1 — S çözücü v2: açgözlü + tutarlılık puanlama
pool = S(P) ⊕ CYCLE[(pos+φ_page)%8];  padding sayfaları φ verir (l2'de 00 koşuları)
S kaynakları: yüksek-skorlu (padding'li) sayfaların l2-stringleri ↔ .rdata sözlüğü
"""
import struct, json, re
from collections import Counter

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])
DVA, DRAW = 0x1017a000, 0xaade00
dd = data[DRAW:DRAW+0x400000]
SOZLUK = [s.decode() for s in re.findall(rb'[ -~]{4,}', data[0xaa4e00:0xaa6200])]

# ---- sayfalar ( gerçek aile: 0x1017a000..0x10187000 ) ----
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
print(f"sayfa: {len(sayfalar)}")

# ---- l2 + faz ----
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

kaynak = [s for s in sayfalar if s['skor'] >= 8]
print(f"kaynak sayfa (skor≥8): {len(kaynak)} · fazlar: {Counter(s['faz'] for s in kaynak)}")

def l2strs(s):
    ofs = [0] + s['offs']; out = []
    for a, b in zip(ofs, ofs[1:]):
        if b > a and a < len(s['l2']):
            out.append(s['l2'][a:min(b, len(s['l2']))])
    return out

# ---- çift üret: (l2str, dictword) aynı uzunluk ----
adaylar = sorted({w for w in SOZLUK if 4 <= len(w) <= 40 and w.isprintable() and ' ' not in w}, key=len, reverse=True)
print(f"tek-kelime aday: {len(adaylar)}")

# ---- açgözlü: en çok l2-stringi sözlükle birebir oturtan S ----
def degerlendir(S, Sp):
    """S altında: kaç l2-string tam bir sözlük kelimesine eşleşiyor (bayt ağırlıklı)"""
    toplam = 0; hit = 0
    for s in kaynak:
        for seg in l2strs(s):
            coz = bytearray(); bilinmiyor = False
            for b in seg:
                if b in Sp: coz.append(Sp[b])
                else: bilinmiyor = True; break
            if bilinmiyor: continue
            t = coz.decode('latin1')
            toplam += len(t)
            if t in SOZLUK: hit += len(t)
    return hit, toplam

en_iyi = (0, {}, {})
ciftler = []
for s in kaynak:
    for seg in l2strs(s):
        if len(seg) < 5 or len(seg) > 40: continue
        for w in adaylar:
            if len(w) != len(seg): continue
            S = {}; Sp = {}; ok = True
            for pc, lc in zip(w.encode(), seg):
                pcv, lcv = pc, lc
                if pcv in S:
                    if S[pcv] != lcv: ok = False; break
                elif lcv in Sp:
                    if Sp[lcv] != pcv: ok = False; break
                else: S[pcv] = lcv; Sp[lcv] = pcv
            if ok:
                hit, toplam = degerlendir(S, Sp)
                if hit > en_iyi[0]:
                    en_iyi = (hit, S, Sp)
                    print(f"  aday S (çift {w!r} ↔ {seg.hex()}): hit={hit} toplam={toplam}")

print(f"\nEN İYİ: hit={en_iyi[0]}")
S, Sp = en_iyi[1], en_iyi[2]
if S:
    print("S (bilinen):")
    for k in sorted(S): print(f"  {chr(k)!r} -> {hex(S[k])}")
    # eksikleri ikinci tur: bilinmeyen l2-stringleri yeni sözlük kelimeleriyle genişlet
    degisti = True; tur = 0
    while degisti and tur < 8:
        degisti = False; tur += 1
        for s in kaynak:
            for seg in l2strs(s):
                coz = bytearray(); bilinmiyor = False
                for b in seg:
                    if b in Sp: coz.append(Sp[b])
                    else: bilinmiyor = True; break
                if bilinmiyor: continue
                for w in adaylar:
                    if len(w) != len(seg): continue
                    ok = True; S2 = dict(S); Sp2 = dict(Sp)
                    for pc, lc in zip(w.encode(), seg):
                        if pc in S2:
                            if S2[pc] != lc: ok = False; break
                        elif lc in Sp2:
                            if Sp2[lc] != pc: ok = False; break
                        else: S2[pc] = lc; Sp2[lc] = pc
                    if ok:
                        hit, _ = degerlendir(S2, Sp2)
                        if hit > en_iyi[0]:
                            en_iyi = (hit, S2, Sp2); S, Sp = S2, Sp2; degisti = True
                            print(f"  tur{tur}: +{w!r} → hit={hit}")
    print(f"\nFINAL S: {len(S)} giriş, hit={en_iyi[0]}")
    for k in sorted(S): print(f"  {chr(k)!r} -> {hex(S[k])}")
    json.dump({hex(k): v for k, v in S.items()},
              open('/home/z/my-project/scripts/v481_S.json', 'w'), indent=1)

    # ---- kullanıcının 15 stringi: hangi sayfada, l2 + S⁻¹ ile çöz ----
    print("\n--- KULLANICI 15 STRING ÇÖZÜMÜ ---")
    kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))
    for k in kull:
        va = k['va']; off = va - DVA
        hit_s = None
        for s in sayfalar:
            if s['pool_va'] <= va < s['pool_va'] + len(s['pool']) + 8:
                hit_s = s; break
        if not hit_s:
            print(f"VA={hex(va)} DIŞ hex={k['hex']}")
            continue
        rel = va - hit_s['pool_va']
        # l2'de bu ofsette: faz ile
        l2 = hit_s['l2']
        if rel < len(l2):
            # stringin l2 hali (S(P)): S⁻¹ uygula
            coz = ''.join(chr(Sp.get(b, ord('?'))) if b in Sp else '?' for b in l2[rel:rel+k['uzunluk']])
            print(f"VA={hex(va)} +{rel} l2={l2[rel:rel+k['uzunluk']].hex()} → {coz!r}")
