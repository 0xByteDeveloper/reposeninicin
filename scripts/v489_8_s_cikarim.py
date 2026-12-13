#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V489 · 8 — S-KUTUSU ÇIKARIMI: havuz_tam (çalışma-zamanı) vs statik dosya.
Model (V488 kanıtı): şifreli[VA] = S(metin) ⊕ CYCLE[VA%8], S(0)=0, CYCLE=32 16 14 06 22 26 34 36.
Yöntem: çalışma-zamanında DEĞİŞMİŞ sayfalarda hizalı (şifreli, çözülmüş) bayt çiftleri →
S(düzmetin) = şifreli ⊕ CYCLE[VA%8]. Tutarlılık + bijeksiyon kanıtı + 9 çift doğrulaması."""
import sys, struct

HAVUZ = '/home/z/my-project/scripts/v489_kanit/havuz_tam_2348.bin'
STATIC = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
PEB = 0x10000000
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]

# havuz dosyasını çözümle
veri = open(HAVUZ, 'rb').read()
rvaBas, rvaSon = struct.unpack_from('<II', veri, 0)
print(f'havuz: RVA {rvaBas:#x}..{rvaSon:#x}, dosya {len(veri)} bayt')
sayfalar = {}
off = 8
while off + 12 <= len(veri):
    rva, uz = struct.unpack_from('<II', veri, off)
    off += 8
    sayfalar[rva] = veri[off:off+uz]
    off += uz
print(f'{len(sayfalar)} sayfa kaydı')

# statik dosya .data erişimi (RVA→dosya ofseti)
import pefile
pe = pefile.PE(STATIC)
def statik_rva(rva):
    try:
        d = pe.get_data(rva, 0x1000)
        if len(d) < 0x1000:
            d = d + b'\x00' * (0x1000 - len(d))
        return d
    except Exception:
        return None

# kanıtlanmış 9 S çifti (V488)
kanitli = {'%':0x16, 's':0x34, ',':0x20, ' ':0x21, '.':0x0A, '0':0x0B, 'f':0x37, 'p':0x24, 'x':0x03}

# S adayları: çalışma-zamanında statikten FARKLI baytlar
Saday = {}     # plain -> set(candidates)
ciftler = []   # (va, plain, cipher)
for rva, rt in sayfalar.items():
    st = statik_rva(rva)
    if st is None: continue
    for i in range(0x1000):
        p = rt[i]
        c = st[i]
        if p == c: continue
        va = PEB + rva + i
        faz = va % 8
        sadgec = c ^ CYCLE[faz]
        if p not in Saday: Saday[p] = {}
        Saday[p].setdefault(sadgec, []).append(va)
        ciftler.append((va, p, c))

print(f'\n{len(ciftler)} değişmiş bayt çifti (çalışma-zamanı ≠ statik)')

# tutarlılık: her düzmetin karakteri için tek aday mı?
S = {}
coklu = 0
for p, adaylar in sorted(Saday.items()):
    if len(adaylar) == 1:
        S[p] = list(adaylar)[0]
    else:
        coklu += 1
print(f'tek-adaylı: {len(S)} karakter, çoklu-adaylı: {coklu}')
print(f'S(0) = {S.get(0)} (beklenen: 0)')

# bijeksiyon kontrolü
vals = list(S.values())
if len(vals) == len(set(vals)):
    print('BIJEKSİYON ✓')
else:
    from collections import Counter
    tekrar = [v for v, n in Counter(vals).items() if n > 1]
    print(f'bijeksiyon HATASI: {tekrar}')

# 9 kanıtlanmış çift doğrulaması
ok = hata = 0
for ch, cip in kanitli.items():
    o = ord(ch)
    if o in S:
        if S[o] == cip: ok += 1
        else:
            hata += 1
            print(f'  UYUMSUZ {ch!r}: S={S[o]:02x}, kanıt={cip:02x}')
    else:
        print(f'  (bulunamadı: {ch!r})')
print(f'V488 9-çift doğrulaması: {ok} OK / {hata} uyumsuz')

# S tablosunu kaydet
import json
open('/home/z/my-project/scripts/v489_S_kutusu.json','w').write(json.dumps({str(k): v for k, v in S.items()}, indent=1))
print(f'\nS-kutusu {len(S)}/256 karaktere çözüldü → scripts/v489_S_kutusu.json')

# örnek çözülmüş stringler (değişmiş sayfalarda ASCII koşuları)
print('\n--- ÇALIŞMA-ZAMANINDA ÇÖZÜLMÜŞ BÖLGELERDEN ÖRNEK STRINGLER ---')
bulunan = []
for rva, rt in sorted(sayfalar.items()):
    st = statik_rva(rva)
    if st is None: continue
    degis = any(rt[i] != st[i] for i in range(0, 0x1000))
    if not degis: continue
    # ASCII koşuları (uzunluk >= 4)
    i = 0
    while i < 0x1000:
        if 0x20 <= rt[i] < 0x7F:
            j = i
            while j < 0x1000 and 0x20 <= rt[j] < 0x7F: j += 1
            if j - i >= 4:
                s = rt[i:j].decode('ascii')
                if s.strip():
                    bulunan.append((PEB + rva + i, s))
            i = j
        else:
            i += 1
for va, s in bulunan[:40]:
    print(f'  {va:#x}: {s[:60]!r}')
print(f'toplam {len(bulunan)} koşu')
