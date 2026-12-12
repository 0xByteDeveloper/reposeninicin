#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · 11 — kilitli-tohumlu LM tırmanışı (v2).
Tohum (18 çift — çoğu çift-bağımsız kanıtlı): e a m N : ' ' % s D r i v g n c 3 . 1
LM: .rdata dizgeleri 3× tekrar + HWID alan tablosu ek olarak."""
import json, re, math, random
from collections import Counter, defaultdict

DL = '/home/z/my-project/download'
data = open(f'{DL}/Singularity.vmp.UNPACKED.dll', 'rb').read()
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))
lmdata = json.load(open('/home/z/my-project/scripts/v486_lm.json'))
havuzlar = [bytes.fromhex(s['pool']) for s in sf['sayfalar']]

KILIT = {0x01:'e', 0x06:'a', 0x2b:'m', 0x14:'N', 0x22:':', 0x26:' ', 0x35:'%',
         0x11:'s', 0x33:'D', 0x32:'r', 0x16:'i', 0x1d:'v', 0x3e:'g', 0x3b:'n', 0x17:'c',
         0x13:'3', 0x0d:'.', 0x10:'1'}
KILIT_R = {c: b for b, c in KILIT.items()}

# LM korpusu: .rdata dizgeleri + HWID tablosu (ağırlıklı)
KORP = ' '.join(lmdata['lm']) + ' ' + ' '.join(lmdata['lm'])
EK = ('MachineGUID hwid_data.json DriveSerial MACAddress ProcessorID DriveName PCName '
      'Machine GUID: %s Drive Serial: %s MAC Address: %s Processor ID: %s Drive Name: %s '
      'PC Name: %s alnum generic system DriveName Name: %s Rank: %d Level: %d '
      'Battle Type: %d Exp: %d Gold: %d - %d Aggressive Sight: %d AggresiveHPPct: %d '
      'Drop Item Vnum: %d InstanceBase: 0x%X SSD Samsung Kingston Seagate SK hynix '
      'DESKTOP- SV300S37A120G 850EVO120G SN5701TB 970EVOPlus1TB CT500P5SSD8 '
      'Name: %s Rank: %d Locale Name: %s Level: %d')
KORP += ' ' + EK * 3
alfabe = sorted(set(KORP))
tri = Counter(); di = Counter(); tek = Counter()
for i in range(len(KORP)-2):
    tri[KORP[i:i+3]] += 1
    di[KORP[i:i+2]] += 1
    tek[KORP[i]] += 1
V = len(alfabe)
def uc_p(a, b, c):
    return (tri.get(a+b+c, 0) + 0.25) / (di.get(a+b, 0) + 0.25*V)

def puanla(Fd, ceza=5.0):
    top = 0.0
    bilinmeyen = 0
    for hav in havuzlar:
        d = ''.join(Fd.get(b, '·') for b in hav)
        for k in range(len(d)-2):
            a, b, c = d[k], d[k+1], d[k+2]
            if '·' in (a, b, c):
                bilinmeyen += 1
                continue
            top += math.log(uc_p(a, b, c))
    return top - ceza*bilinmeyen

tum = Counter()
for h in havuzlar:
    tum.update(h)
sik = [b for b, n in tum.most_common() if n >= 4]

def baslangic(rast):
    Fd = dict(KILIT)
    Frd = dict(KILIT_R)
    kalan_b = [b for b in sik if b not in Fd]
    kalan_c = [c for c in alfabe if c not in Frd]
    kalan_c.sort(key=lambda c: -tek.get(c, 0))
    if rast:
        kalan_c.sort(key=lambda c: -tek.get(c, 0)*(0.4+random.random()))
    for j, b in enumerate(kalan_b):
        if j < len(kalan_c):
            Fd[b] = kalan_c[j]
            Frd[kalan_c[j]] = b
    return Fd

random.seed(20261213)
en_iyi = None
for deneme in range(14):
    Fd = baslangic(deneme > 0)
    s = puanla(Fd)
    for adim in range(500):
        acik = [b for b in sik if b in Fd and b not in KILIT]
        if not acik:
            break
        b1 = random.choice(acik)
        if random.random() < 0.55:
            b2 = random.choice(acik)
            if b1 == b2:
                continue
            c1, c2 = Fd[b1], Fd[b2]
            Fd[b1], Fd[b2] = c2, c1
            s2 = puanla(Fd)
            if s2 > s:
                s = s2
            else:
                Fd[b1], Fd[b2] = c1, c2
        else:
            kullanilmayan = [c for c in alfabe if c not in Fd.values()]
            if not kullanilmayan:
                continue
            c1 = Fd[b1]
            c2 = random.choice(kullanilmayan)
            Fd[b1] = c2
            s2 = puanla(Fd)
            if s2 > s:
                s = s2
            else:
                Fd[b1] = c1
    if en_iyi is None or s > en_iyi[0]:
        en_iyi = (s, dict(Fd))
    print(f"  deneme {deneme}: puan={s:.0f}")

Fd = en_iyi[1]
print(f"\n=== F TABLOSU ({len(Fd)}) — tırmanış sonrası ===")
for b in sorted(Fd):
    k = 'KİLİT' if b in KILIT else 'tahmin'
    print(f"  {b:02x} → {Fd[b]!r}  [{k}]")

def coz(hav):
    return ''.join(Fd.get(b, '·') for b in hav)
print("\n=== KULLANICI 15 ===")
for k in kull:
    va = k['va']
    hit = next((s for s in sf['sayfalar'] if s['pool_va'] <= va < s['pool_va'] + len(bytes.fromhex(s['pool'])) + 8), None)
    if not hit:
        continue
    rel = va - hit['pool_va']
    hav = bytes.fromhex(hit['pool'])
    print(f"  {hex(va)}: {coz(hav[rel:rel+k['uzunluk']])!r}")
for va in (0x1017f4c4, 0x1017f640, 0x10181664, 0x1017fe38):
    s = next(x for x in sf['sayfalar'] if x['va'] == va)
    print(f"--- {hex(va)} ---")
    print(coz(bytes.fromhex(s['pool']))[:300])
json.dump({'F': {f'{b:02x}': c for b, c in Fd.items()}, 'puan': en_iyi[0]},
          open('/home/z/my-project/scripts/v486_F_final.json', 'w'), indent=1)
print("kaydedildi: v486_F_final.json")
