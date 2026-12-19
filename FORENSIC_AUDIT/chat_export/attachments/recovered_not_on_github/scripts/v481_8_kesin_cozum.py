#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V481 · İş-1 — KESİN JOINT ÇÖZÜCÜ (int anahtarlar, faz×S ortak)
pool = S(P) ⊕ CYCLE[(pos+φ)%8]
Strateji:
  1) 'Name' sayfası (0x1017f3e4, faz0) tohum S: N→26 a→10 m→3f e→07
  2) Her sayfa 8 fazda denenir; S-uyumlu faz seçilir (bilinen-harf örtüşmesi)
  3) Yeni kelimeler sözlükten eklenir; çelişki → faz değiştirilir
  4) Kullanıcının sayfası dahil tüm sayfalar çözülür
"""
import struct, json, re
from collections import Counter

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])
DVA, DRAW = 0x1017a000, 0xaade00
dd = data[DRAW:DRAW+0x400000]
SOZLUK = [s.decode() for s in re.findall(rb'[ -~]{4,}', data[0xaa4e00:0xaa6200])]

# --- sayfalar ---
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

def l2faz(pool, f):
    return bytes(b ^ CYCLE[(p+f)%8] for p, b in enumerate(pool))

def padskor(dec):
    skor = 0; run = 0
    for b in dec:
        if b == 0: run += 1; skor += run
        else: run = 0
    return skor

for s in sayfalar:
    eniyi = (-1, 0)
    for f in range(8):
        sk = padskor(l2faz(s['pool'], f))
        if sk > eniyi[0]: eniyi = (sk, f)
    s['skor'], s['faz'] = eniyi

# S: int(ord) -> int; Sp: int -> chr
S = {}; Sp = {}
def S_ekle(pchr, lcv):
    S[ord(pchr)] = lcv; Sp[lcv] = pchr

# --- tohum: Name sayfası ---
TOHUM_L2 = bytes.fromhex('26103f07')
for pc, lc in zip('Name', TOHUM_L2): S_ekle(pc, lc)
print(f"tohum S: Name → {[hex(S[ord(c)]) for c in 'Name']}")

def kelime_bul(seg, min_yeni=1):
    """bilinen S ile uyumlu, en çok YENİ harf ekleyen sözlük kelimesi"""
    eniyi = None
    for w in SOZLUK:
        if len(w) != len(seg): continue
        ok = True; yeni = 0
        for pc, lc in zip(w, seg):
            pi, li = ord(pc), lc
            if pi in S:
                if S[pi] != li: ok = False; break
            elif li in Sp:
                ok = False; break
            else: yeni += 1
        if ok and yeni >= min_yeni and (eniyi is None or yeni > eniyi[1]):
            eniyi = (w, yeni)
    return eniyi

def parcalar(l2):
    return [p for p in re.split(b'\x00{2,}', l2) if len(p) >= 3]

# --- faz çözümü + S büyütme (ortak) ---
for tur in range(6):
    degisim = False
    for s in sayfalar:
        # bu sayfa için en iyi faz: bilinen S ile en çok harf eşleşen
        eniyi_faz = (0, s['faz'])
        for f in range(8):
            l2 = l2faz(s['pool'], f)
            bilinen = sum(1 for b in l2 if b in Sp)
            if bilinen > eniyi_faz[0]: eniyi_faz = (bilinen, f)
        if eniyi_faz[1] != s['faz']:
            s['faz'] = eniyi_faz[1]; degisim = True
        l2 = l2faz(s['pool'], s['faz']); s['l2'] = l2
        for parc in parcalar(l2):
            a = kelime_bul(parc)
            if a:
                w, yeni = a
                for pc, lc in zip(w, parc):
                    if ord(pc) not in S: S_ekle(pc, lc); degisim = True
                print(f"  tur{tur} @{hex(s['va'])} faz={s['faz']}: {w!r} ↔ {parc.hex()}")
    if not degisim: break

print(f"\nS: {len(S)} giriş")
for k in sorted(S): print(f"  {chr(k)!r} → {hex(S[k])}")

# --- tam çözüm dökümü ---
print("\n--- TÜM SAYFALAR (çözülmüş) ---")
sonuc = {}
for s in sayfalar:
    l2 = l2faz(s['pool'], s['faz']); s['l2'] = l2
    coz = ''.join(Sp.get(b, '?') if b in Sp else ('␀' if b == 0 else '□') for b in l2)
    sonuc[hex(s['va'])] = dict(faz=s['faz'], xx=s['xx'], offs=s['offs'],
                               pool_va=s['pool_va'], l2=l2.hex(), coz=coz)
    print(f"@{hex(s['va'])} faz={s['faz']}: {coz[:100]}")

# --- kullanıcı 15 ---
print("\n--- KULLANICI 15 STRING ---")
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))
for k in kull:
    va = k['va']; hit = None
    for s in sayfalar:
        if s['pool_va'] <= va < s['pool_va'] + len(s['pool']) + 8: hit = s; break
    if not hit: print(f"VA={hex(va)} DIŞ"); continue
    rel = va - hit['pool_va']; l2 = hit['l2']
    seg = l2[rel:rel+k['uzunluk']] if rel < len(l2) else b''
    coz = ''.join(Sp.get(b, '?') if b in Sp else '□' for b in seg)
    print(f"VA={hex(va)} +{rel}: {seg.hex()} → {coz!r}")

json.dump(sonuc, open('/home/z/my-project/scripts/v481_cozum_sayfalar.json','w'), indent=1)
json.dump({chr(k): v for k, v in S.items()},
          open('/home/z/my-project/scripts/v481_S_final.json','w'), indent=1)
print("kaydedildi: v481_cozum_sayfalar.json, v481_S_final.json")
