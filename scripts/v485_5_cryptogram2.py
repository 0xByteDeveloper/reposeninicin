#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V485 · İş-1b-2 — cryptogram v2: SADECE havuz baytları; H1 tohumu
F('Name') = 14 06 2b 01 (101 tekrar); yinelemeli kelime-oturtma;
sabit nokta → F tam tablosu → tam çözüm.
"""
import re, json
from collections import defaultdict, Counter

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
havuzlar = [bytes.fromhex(s['pool']) for s in sf['sayfalar']]
havuz_va = [s['pool_va'] for s in sf['sayfalar']]
TOPLAM = b''.join(havuzlar)          # havuzlar ardışık değil ama desen araması için tek dizi yeterli
# konum → (hangi havuz, havuz-içi ofset) eşlemesi (kullanıcı stringleri için ayrı havuz araması yapacağız)

SOZ_HAM = [s.decode() for s in re.findall(rb'[ -~]{4,}', data[0xaa4e00:0xaa6200])]
SOZ = sorted(set(SOZ_HAM))

def imza(seq):
    g, s = {}, []
    for x in seq:
        if x not in g: g[x] = len(g)
        s.append(g[x])
    return tuple(s)

def desen_tara_havuz(w, sig=None):
    sig = sig or imza(w)
    L = len(w)
    yerler = []
    for pi, hav in enumerate(havuzlar):
        for i in range(len(hav) - L + 1):
            g = {}
            ok = True
            for j in range(L):
                b = hav[i+j]
                if b in g:
                    if g[b] != sig[j]: ok = False; break
                else:
                    g[b] = sig[j]
            if ok:
                # ters bijeksiyon kontrolü (farklı harf → farklı bayt)
                ters = {}
                for j in range(L):
                    b = hav[i+j]
                    if b in ters:
                        if ters[b] != w[j]: ok = False; break
                    else:
                        ters[b] = w[j]
                if ok: yerler.append((pi, i))
    return yerler

# --- 0) H1 doğrulaması: 14 06 2b 01 havuzlarda kaç kez? ---
h1 = bytes.fromhex('14062b01')
top = sum(h.count(h1) for h in havuzlar)
print(f"[0] H1 deseni 14 06 2b 01 havuzlarda: {top} kez")

F = {}   # bayt -> harf  (F tersi: şifre baytının düzmetin karşılığı)
Fr = {}  # harf -> bayt
def F_ekle(b, c):
    if b in F and F[b] != c: return False
    if c in Fr and Fr[c] != b: return False
    F[b] = c; Fr[c] = b; return True

# --- 1) desen-imza taraması (yalnız havuz) — tekrar-zengin kelimeler ---
aday = defaultdict(Counter)
rapor = []
for w in SOZ:
    tekrar = len(w) - len(set(w))
    if not (tekrar >= 4 or (tekrar >= 2 and len(w) >= 10) or len(w) >= 24):
        continue
    yerler = desen_tara_havuz(w)
    if yerler:
        rapor.append((len(yerler), tekrar, w, yerler))
        for pi, i in yerler:
            hav = havuzlar[pi]
            for j, c in enumerate(w):
                aday[hav[i+j]][c] += 1
rapor.sort(reverse=True)
print(f"\n[1] desen-imza eşleşmeli kelimeler: {len(rapor)}")
for n, tk, w, yerler in rapor[:20]:
    print(f"    {n:3d} kez  tekrar={tk}  {w!r}  örn: {[(hex(havuz_va[p]), i) for p, i in yerler[:3]]}")

print(f"\n[2] aday bayt sayısı: {len(aday)} — konsensüs:")
for b, sc in sorted(aday.items(), key=lambda kv: -sum(kv[1].values())):
    (c, oy), = sc.most_common(1)[:1]
    toplam = sum(sc.values())
    print(f"    {b:02x} → {c!r}  ({oy}/{toplam})")

json.dump({'aday': {f'{b:02x}': dict(s) for b, s in aday.items()},
           'rapor': [(n, tk, w, [(p, i) for p, i in yr]) for n, tk, w, yr in rapor]},
          open('/home/z/my-project/scripts/v485_5_aday.json', 'w'), indent=1)
print("kaydedildi: v485_5_aday.json")
