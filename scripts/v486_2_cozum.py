#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · İş-1b — TAM ÇÖZÜCÜ: mono-F ikame tablosu.
Aşama 1: çapa-yayılım — .rdata sözlüğü + tohum-A (Name: %s) + injektivite
Aşama 2: trigram-LM tırmanışı (kalan baytlar)
Aşama 3: sözlük-snap + rapor
Girdi: v485_0_sayfalar.json (112 havuz) · v486_lm.json (LM korpus)
Çıktı: v486_F.json (F tablosu) + konsol raporu"""
import json, re, math, random
from collections import Counter, defaultdict

DL = '/home/z/my-project/download'
data = open(f'{DL}/Singularity.vmp.UNPACKED.dll', 'rb').read()
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))
lmdata = json.load(open('/home/z/my-project/scripts/v486_lm.json'))

havuzlar = [bytes.fromhex(s['pool']) for s in sf['sayfalar']]
havuz_va = [s['pool_va'] for s in sf['sayfalar']]

# ---- sözlük: .rdata tam bölge, kod-deseni hariç ----
rdata = data[0xa02c00:0xa02c00+0xab200]
kod_mu = lambda w: (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w) or ('EB ?' in w) or ('CC CC' in w)
sozluk = sorted({w for w in (m.decode() for m in re.findall(rb'[!-~]{2,}', rdata)) if not kod_mu(w)})
soz_uz = defaultdict(list)
for w in sozluk:
    soz_uz[len(w)].append(w)
print(f"sözlük: {len(sozluk)} dizge")

# ---- LM: trigram + digram ----
KORP = ' '.join(lmdata['lm'])
alfabe = sorted(set(KORP))
tri = Counter()
di = Counter()
for i in range(len(KORP)-2):
    tri[KORP[i:i+3]] += 1
    di[KORP[i:i+2]] += 1
V = len(alfabe)
alfa = 0.15
def uc_p(a, b, c):
    return (tri.get(a+b+c, 0) + alfa) / (di.get(a+b, 0) + alfa*V)
def iki_p(a, b):
    return (di.get(a+b, 0) + alfa) / (sum(di[k] for k in di if k[0] == a) + alfa*V)

# ---- F durumu ----
F = {}   # cipher bayt -> düzmetin karakter
Fr = {}  # düzmetin karakter -> cipher bayt
def F_kilitle(b, c):
    F[b] = c; Fr[c] = b
def F_serbest_mi(b):
    return b not in KILIT
KILIT = set()
def kilitle_tohum():
    for b, c in [(0x14, 'N'), (0x06, 'a'), (0x2b, 'm'), (0x01, 'e'), (0x22, ':'),
                 (0x26, ' '), (0x35, '%'), (0x11, 's')]:
        F_kilitle(b, c); KILIT.add(b)
kilitle_tohum()

def coz(hav, Fd=None):
    Fd = Fd or F
    return ''.join(Fd.get(b, '·') for b in hav)

# ============ AŞAMA 1: çapa-yayılım ============
def uyumlu_mu(hav, i, w, Fd):
    """w, hav[i:i+len(w)] ile F-tutarlı mı (çift yönlü injektivite)"""
    yerel = {}
    for j, c in enumerate(w):
        b = hav[i+j]
        if b in Fd:
            if Fd[b] != c:
                return None
        if c in Fr and Fr[c] != b and c not in yerel:
            if Fr[c] != b:
                return None
        if c in yerel:
            if yerel[c] != b:
                return None
        else:
            yerel[c] = b
        # aynı bayt iki farklı harfe değil:
        for cc, bb in yerel.items():
            pass
    # ters: aynı bayt farklı harflere düşmemeli
    ters = {}
    for c, b in yerel.items():
        if b in ters and ters[b] != c:
            return None
        ters[b] = c
    return yerel

def asama1(tur_say=8):
    for tur in range(tur_say):
        adaylar = []
        for hav in havuzlar:
            for i in range(len(hav)):
                for L, kelimeler in soz_uz.items():
                    if i + L > len(hav):
                        continue
                    for w in kelimeler:
                        if len(w) < 4 and tur == 0 and w.count(w[0]) < 2:
                            continue
                        yerel = uyumlu_mu(hav, i, w, F)
                        if yerel is None:
                            continue
                        yeni = sum(1 for c, b in yerel.items() if b not in F)
                        # güven: uzunluk + 2×tekrar-harf + yeni-çift×3
                        tekrar = len(w) - len(set(w))
                        guven = L + 2*tekrar + 3*yeni
                        # bilinen-çift desteği: F'de zaten olan çiftler
                        bilinen_cift = sum(1 for c, b in yerel.items() if b in F)
                        guven += 2*bilinen_cift
                        adaylar.append((guven, yeni, hav, i, w, yerel))
        if not adaylar:
            break
        adaylar.sort(key=lambda a: (-a[0], -a[1]))
        eklendi = 0
        for guven, yeni, hav, i, w, yerel in adaylar[:400]:
            cakisma = False
            for c, b in yerel.items():
                if b in F and F[b] != c:
                    cakisma = True; break
                if c in Fr and Fr[c] != b:
                    cakisma = True; break
            if cakisma:
                continue
            for c, b in yerel.items():
                if b not in F and c not in Fr:
                    F_kilitle(b, c)
                    eklendi += 1
            if eklendi and tur >= 0:
                pass
        print(f"  aşama1 tur{tur}: aday={len(adaylar)} yeni-çift={eklendi} | F={len(F)}")
        if eklendi == 0:
            break

print("=== AŞAMA 1: çapa-yayılım ===")
asama1()

# ============ AŞAMA 2: LM tırmanışı ============
def puanla(Fd):
    top = 0.0
    bilinmeyen = 0
    for hav in havuzlar:
        d = coz(hav, Fd)
        for k in range(len(d)-2):
            a, b, c = d[k], d[k+1], d[k+2]
            if '·' in (a, b, c):
                bilinmeyen += 1
                continue
            top += math.log(uc_p(a, b, c))
    return top - 6.0*bilinmeyen

tum_hav = Counter()
for hav in havuzlar:
    tum_hav.update(hav)
sik_baytlar = [b for b, n in tum_hav.most_common() if n >= 4]
print(f"\n=== AŞAMA 2: LM tırmanışı — {len(sik_baytlar)} sık bayt ===")

# başlangıç: kilitliler + frekans hizası
def baslangic_F(rast):
    Fd = dict(F)
    Frd = dict(Fr)
    kalan_b = [b for b in sik_baytlar if b not in Fd]
    kalan_c = [c for c in alfabe if c not in Frd]
    # LM frekansına göre sırala
    kalan_c.sort(key=lambda c: -KORP.count(c))
    if rast:
        random.shuffle(kalan_c)
    for j, b in enumerate(kalan_b):
        if j < len(kalan_c):
            Fd[b] = kalan_c[j]
            Frd[kalan_c[j]] = b
    return Fd

en_iyi = None
for deneme in range(25):
    rast = deneme > 0
    Fd = baslangic_F(rast)
    s = puanla(Fd)
    gelisme = True
    adim = 0
    while gelisme and adim < 900:
        gelisme = False
        adim += 1
        acik = [b for b in sik_baytlar if b in Fd and b not in KILIT]
        if not acik:
            break
        b1 = random.choice(acik)
        if random.random() < 0.5:
            b2 = random.choice(acik)
            if b1 == b2:
                continue
            c1, c2 = Fd[b1], Fd[b2]
            Fd[b1], Fd[b2] = c2, c1
            s2 = puanla(Fd)
            if s2 > s:
                s = s2; gelisme = True
            else:
                Fd[b1], Fd[b2] = c1, c2
        else:
            # kullanılmayan karaktere ata
            kullanilmayan = [c for c in alfabe if c not in Fd.values()]
            if not kullanilmayan:
                continue
            c1 = Fd[b1]
            c2 = random.choice(kullanilmayan)
            Fd[b1] = c2
            s2 = puanla(Fd)
            if s2 > s:
                s = s2; gelisme = True
            else:
                Fd[b1] = c1
    if en_iyi is None or s > en_iyi[0]:
        en_iyi = (s, dict(Fd))
        print(f"  deneme {deneme}: puan={s:.0f} (en iyi)")
    else:
        print(f"  deneme {deneme}: puan={s:.0f}")

F.clear(); Fr.clear()
for b, c in en_iyi[1].items():
    F[b] = c; Fr[c] = b

# ============ AŞAMA 3: rapor ============
print(f"\n=== F TABLOSU ({len(F)} giriş) ===")
for b in sorted(F):
    print(f"  {b:02x} → {F[b]!r}")

print("\n=== KULLANICI 15 (çözülmüş) ===")
for k in kull:
    va = k['va']
    hit = next((s for s in sf['sayfalar'] if s['pool_va'] <= va < s['pool_va'] + len(bytes.fromhex(s['pool'])) + 8), None)
    if not hit:
        print(f"  {hex(va)}: DIŞ"); continue
    rel = va - hit['pool_va']
    hav = bytes.fromhex(hit['pool'])
    seg = hav[rel:rel+k['uzunluk']]
    print(f"  {hex(va)}: {seg.hex(' ')} → {coz(seg)!r}")

print("\n=== ÖRNEK SAYFALAR (tam) ===")
for va in (0x1017f3e4, 0x10181664, 0x101817b8, 0x1017fe38, 0x1018283c, 0x1017ef64):
    s = next(x for x in sf['sayfalar'] if x['va'] == va)
    hav = bytes.fromhex(s['pool'])
    print(f"--- {hex(va)} ---")
    print(coz(hav)[:400])

json.dump({'F': {f'{b:02x}': c for b, c in F.items()},
           'puan': en_iyi[0]},
          open('/home/z/my-project/scripts/v486_F.json', 'w'), indent=1)
print("kaydedildi: v486_F.json")
