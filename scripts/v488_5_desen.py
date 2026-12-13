#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 5 — S-KUTUSU ÇÖZÜMÜ: desen eşleştirme ile.
Model: cipher[i] = S(plain[i]) ⊕ CYCLE[i%8]  (faz 0, tablo içi sürekli)
1) tüm tablo stringlerini S-değer dizisine çevir (faz 0/7 dene)
2) .rdata sözlüğüyle TEKRAR-DESENİ eşleştir (uzun + tekrarlı kelimeler)
3) çelişkisiz kabul → S büyür → daha fazla eşleşme (sabit nokta)
"""
import struct, json, re
from collections import defaultdict

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]

def va2raw(va): return DATA_RAW + (va - DATA_VA)

# --- tabloları yeniden çıkar (dikkatli, üst üste binmeyi önle) ---
tablo_aday = []
i = 0
dd = data[DATA_RAW:DATA_RAW+0x600000]
def u16(o): return struct.unpack_from('<H', dd, o)[0]
while i < len(dd) - 8:
    # başlık imzası: 01 XX 00 (XX >= 0x80) + artan ofsetler
    if dd[i] == 0x01 and dd[i+2] == 0x00 and 0x40 <= dd[i+1]:
        j = i + 3
        offs = []
        ok = True
        while True:
            if j+2 > len(dd): ok = False; break
            v = u16(j)
            if v == 0: break
            if offs and not (offs[-1] < v < 0x800): ok = False; break
            if not (0 < v < 0x800): ok = False; break
            offs.append(v); j += 2
            if len(offs) > 100: ok = False; break
        if ok and len(offs) >= 2:
            pool_off = j + 2
            tablo_aday.append((i, offs, pool_off))
            i = pool_off + offs[-1]
            continue
    i += 1
print(f"tablo (01XX00 başlıklı): {len(tablo_aday)}")

# --- stringler: S-değer dizileri (faz 0) ---
strs = []
for (off, offs, pool_off) in tablo_aday:
    sinir = [0] + offs
    for k in range(len(sinir)):
        bas = pool_off + sinir[k]
        son = pool_off + (sinir[k+1] if k+1 < len(sinir) else sinir[-1]+8)
        b = dd[bas:son]
        if not b: continue
        svals = [b[t] ^ CYCLE[t % 8] for t in range(len(b))]
        strs.append({'va': DATA_VA+bas, 'tablo': DATA_VA+off, 'idx': k,
                     'cipher': b.hex(), 'svals': svals, 'len': len(b)})
print(f"string: {len(strs)}")

# --- .rdata sözlüğü ---
rdata = data[0xa02c00:0xa02c00+0xab200]
KOD = lambda w: ('?' in w) or (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('CC CC' in w)
SOZ = sorted({w for w in (m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{4,}', rdata)) if not KOD(w)})
SOZ_LEN = defaultdict(list)
for w in SOZ: SOZ_LEN[len(w)].append(w)
print(f"sözlük: {len(SOZ)}")

def desen(seq):
    """tekrar deseni imzası: aynı değer → aynı harf"""
    gorulen, out = {}, []
    for x in seq:
        if x not in gorulen: gorulen[x] = len(gorulen)
        out.append(gorulen[x])
    return tuple(out)

# --- desen eşleştirme: her string için sözlükteki aynı desenli kelimeler ---
S, Sr = {}, {}   # char -> sval, sval -> char
def uyumlu_ekle(w, svals):
    """w ile svals F-tutarlı mı (mevcut S ile); tutarlıysa ekle"""
    for c, s in zip(w, svals):
        ci = ord(c)
        if ci in S and S[ci] != s: return False
        if s in Sr and Sr[s] != ci: return False
    for c, s in zip(w, svals):
        S[ord(c)] = s; Sr[s] = c
    return True

tur = 0
while True:
    tur += 1
    eklendi = 0
    # adaylar: (güven, string_idx, kelime) — güven = kelime uzunluğu + tekrar sayısı
    adaylar = []
    for si, st in enumerate(strs):
        d = desen(st['svals'])
        tekrar = len(st['svals']) - len(set(st['svals']))
        for w in SOZ_LEN.get(st['len'], []):
            if desen(w) != d: continue
            # mevcut S ile tutarlı mı (kısmi)
            bilinen = sum(1 for c in w if ord(c) in S)
            if bilinen == len(set(w)) and all(S.get(ord(c)) == s for c, s in zip(w, st['svals']) if ord(c) in S):
                continue  # hiç yeni bilgi yok
            guven = st['len'] + 2*tekrar
            adaylar.append((guven, si, w))
    adaylar.sort(key=lambda a: -a[0])
    for guven, si, w in adaylar[:2000]:
        st = strs[si]
        if uyumlu_ekle(w, st['svals']):
            eklendi += 1
    print(f"tur {tur}: aday={len(adaylar)} kabul={eklendi} S={len(S)}")
    if eklendi == 0 or tur >= 12: break

print(f"\n=== S TABLOSU ({len(S)} giriş) ===")
for c in sorted(S):
    print(f"  {c!r} → {S[c]:02x}")

# --- çözülmüş string örnekleri ---
print("\n=== ÇÖZÜMLER (ilk 40) ===")
def cozstr(st):
    out = []
    for s in st['svals']:
        if s == 0: out.append('·')
        elif s in Sr: out.append(chr(Sr[s]))
        else: out.append('□')
    return ''.join(out)
for st in strs[:40]:
    print(f"  {hex(st['va'])} t{hex(st['tablo'])}[{st['idx']}]: {cozstr(st)!r}")

json.dump({'S': {chr(k): v for k, v in S.items()},
           'strs': [{'va': hex(s['va']), 'tablo': hex(s['tablo']), 'idx': s['idx'],
                     'coz': cozstr(s), 'cipher': s['cipher']} for s in strs]},
          open('/home/z/my-project/scripts/v488_S_cozum.json', 'w'), ensure_ascii=False, indent=1)
print("\nkaydedildi: v488_S_cozum.json")
