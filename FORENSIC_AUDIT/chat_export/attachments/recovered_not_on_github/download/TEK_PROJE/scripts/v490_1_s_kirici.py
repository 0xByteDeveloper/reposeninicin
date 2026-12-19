#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V490 · 1 — S-KUTUSU TAM KIRIMI (hill-climbing mono-substitution).

Model (V488 kanıtı): cipher[VA] = S(plain) ⊕ CYCLE[VA%8]  ·  S(0)=0 bijeksiyon.
Kanıtlı 9 çıpa SABİT: %→16 s→34 ,→20 ' '→21 .→0A 0→0B f→37 p→24 x→03
Kalan S: 4-gram istatistik kırımı (Mobware plaintext korpusu 385KB).

Yöntem: artımlı skorlu hill-climbing — her swap yalnız etkilenen pozisyonların
4-gram katkısını yeniden hesaplar. 40 restart × 6K iterasyon.
Çıktı: scripts/v490_S_kutusu.json + scripts/v490_cozum.txt (tam decode).
"""
import sys, json, pickle, random, struct
from collections import Counter, defaultdict

sys.path.insert(0, '/home/z/my-project/vmp394')
import string_sifre as ss

UNP = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
PEB = 0x10000000
CYCLE = ss.CYCLE

# ---------- 1) SEGMENTLER ----------
_b = open(UNP, 'rb').read()
_pe = struct.unpack_from('<I', _b, 0x3c)[0]
_nsec = struct.unpack_from('<H', _b, _pe + 6)[0]
_opt = struct.unpack_from('<H', _b, _pe + 20)[0]
DATA_RVA = DATA_SZ = DATA_RO = None
_so = _pe + 24 + _opt
for i in range(_nsec):
    nm = _b[_so + i * 40:_so + i * 40 + 8].rstrip(b'\x00').decode()
    vs, va, rs, ro = struct.unpack_from('<IIII', _b, _so + i * 40 + 8)
    if nm == '.data':
        DATA_RVA, DATA_SZ, DATA_RO = va, rs, ro
dd = _b[DATA_RO:DATA_RO + DATA_SZ]
print(f'.data RVA={DATA_RVA:#x} uzunluk={len(dd):#x}')

sayfalar = ss.sayfa_ayristir(dd, (0, ss.AILE_PENCERESI))
segments = []
for syf in sayfalar:
    offs = [0] + syf['offs']
    for a, b in zip(offs, offs[1:]):
        seg = syf['pool'][a:b]
        if len(seg) >= 2:
            segments.append((PEB + DATA_RVA + syf['pool_off'] + a, seg))
print(f'sayı={len(sayfalar)} sayfa, {len(segments)} segment')

# ---------- 2) X DİZİSİ ----------
# X[i] = cipher ⊕ CYCLE[VA%8] = S(plain)
pos = []            # (x, va_i) tüm pozisyonlar (null dahil: x=0→plain 0)
for va, seg in segments:
    for i, c in enumerate(seg):
        pos.append((c ^ CYCLE[(va + i) % 8], va + i))
xs = [p[0] for p in pos]
N = len(xs)
xfrek = Counter(xs)
print(f'X pozisyon sayısı: {N}, farklı X: {len(xfrek)}')

# ---------- 3) KORPUS MODELİ ----------
M = pickle.load(open('/home/z/my-project/scripts/v490_korpus_model.pkl', 'rb'))
c4 = defaultdict(float)
for k, v in M['c4'].items():
    c4[k] = v
c1 = Counter({k: v for k, v in M['c1'].items()})
TOTAL4 = sum(c4.values()) or 1

# korpus karakter frekans sırası (plaintext adayları)
korpus_sira = [k for k, _ in c1.most_common() if k != 0]

# ---------- 4) KANITLI ÇIPALAR ----------
SABIT = {0x16: '%', 0x34: 's', 0x20: ',', 0x21: ' ', 0x0A: '.',
         0x0B: '0', 0x37: 'f', 0x24: 'p', 0x03: 'x', 0x00: '\x00'}

# ---------- 5) DECODE + SKOR ----------
# pozisyon gram bağlamları: her i>=3 için (x[i-3],x[i-2],x[i-1],x[i])
# null'lar (x==0) skor dışı; gram'ı null'suz 4'lü dizilerde kuruyoruz.
gram_noktaları = []      # (idx_of_4th_pos, [x1,x2,x3,x4])
akış = []                # ardışık null'suz koşu pozisyonları (segment içi)
for va, seg in segments:
    koşu = []
    for i, c in enumerate(seg):
        x = c ^ CYCLE[(va + i) % 8]
        if x == 0:
            koşu = []
            continue
        koşu.append(x)
        if len(koşu) >= 4:
            gram_noktaları.append((x, koşu[-4], koşu[-3], koşu[-2], koşu[-1]))
        # koşu sonunda temizlemeye gerek yok — segment sonu zaten kırılır
    # segment sonunda koşu sıfırlanır (yeni segment yeni koşu — string blokları)

print('4-gram noktası:', len(gram_noktaları))

LOGP = {}
def gram_skor(g):
    v = c4.get(g, 0.0)
    return (v + 0.1) / (TOTAL4 + 0.1 * 1)   # smoothing'lu olasılık (log sonra)

def toplam_skor(Sinv):
    t = 0.0
    for x3, x0, x1, x2, x3b in gram_noktaları:
        p0 = Sinv.get(x0); p1 = Sinv.get(x1); p2 = Sinv.get(x2); p3 = Sinv.get(x3b)
        if None in (p0, p1, p2, p3) or 0 in (p0, p1, p2, p3):
            continue
        g = bytes((p0, p1, p2, p3))
        v = c4.get(g, 0.0)
        t += (v + 0.1) / TOTAL4
    return t

# ---------- 6) HILL-CLIMBING ----------
X_DEGERLERI = [x for x in xfrek if x != 0]        # null hariç
KORPUS_HARF = [k for k in korpus_sira if k != 0]
# karakter havuzu: korpus'taki karakterler + görünür ascii tamları
HAVUZ = set()
for x in X_DEGERLERI:
    if x in SABIT:
        continue
HAVUZ_KALAN = [k for k in KORPUS_HARF]
tum_karakterler = sorted(set(list(HAVUZ_KALAN) + list(range(0x21, 0x7F))))

def baseline_sinv(rast=0.0):
    """X frekans sırası ↔ korpus harf frekansı eşleşmesi."""
    siralix = sorted(X_DEGERLERI, key=lambda x: -xfrek[x])
    avail = [c for c in KORPUS_HARF if c not in [ord(v) for v in SABIT.values()]]
    Sinv = {x: ord(SABIT[x]) for x in SABIT}
    for i, x in enumerate(siralix):
        if x in SABIT:
            continue
        c = avail[i] if i < len(avail) else (0x21 + (i % 0x5E))
        if rast > 0 and random.random() < rast:
            j = random.randrange(len(avail))
            c = avail[j]
        while c in Sinv.values():
            avail2 = [a for a in tum_karakterler if a not in Sinv.values()]
            c = avail2[0] if avail2 else c
            if not avail2:
                break
        Sinv[x] = c
    # bijeksiyon tamamla
    kullanilan = set(Sinv.values())
    kalan_c = [c for c in tum_karakterler if c not in kullanilan]
    for x in X_DEGERLERI:
        if x not in Sinv and kalan_c:
            Sinv[x] = kalan_c.pop(0)
    return Sinv

def coz_dec(Sinv):
    out = []
    for va, seg in segments:
        satir = []
        for i, c in enumerate(seg):
            x = c ^ CYCLE[(va + i) % 8]
            b = Sinv.get(x, -1)
            satir.append(b if b != -1 else 0x3F)
        out.append((va, satir))
    return out

EN_IYI = None
EN_IYI_SKOR = -1
for restart in range(40):
    Sinv = baseline_sinv(rast=0.25 if restart else 0.0)
    skor = toplam_skor(Sinv)
    sabit_x = set(SABIT.keys())
    iterasyon = 0
    improved = True
    while improved and iterasyon < 6000:
        improved = False
        for _ in range(300):
            iterasyon += 1
            a, b = random.sample(X_DEGERLERI, 2)
            if a in sabit_x or b in sabit_x:
                continue
            va_, vb_ = Sinv[a], Sinv[b]
            if va_ == vb_:
                continue
            Sinv[a], Sinv[b] = vb_, va_
            yeni = toplam_skor(Sinv)
            if yeni > skor:
                skor = yeni
                improved = True
            else:
                Sinv[a], Sinv[b] = va_, vb_
        if not improved:
            break
    print(f'restart {restart:2d}: skor={skor:.4f}')
    if skor > EN_IYI_SKOR:
        EN_IYI_SKOR = skor
        EN_IYI = dict(Sinv)

print('\nEN İYİ SKOR:', EN_IYI_SKOR)

# ---------- 7) RAPOR ----------
S_kutusu = {x: EN_IYI[x] for x in sorted(EN_IYI)}
json.dump({str(x): v for x, v in S_kutusu.items()},
          open('/home/z/my-project/scripts/v490_S_kutusu.json', 'w'), indent=1)

bilinen = sum(1 for x in X_DEGERLERI if x in SABIT)
print(f'S girişleri: {len(S_kutusu)} (kanıtlı {bilinen}, kırılmış {len(S_kutusu)-bilinen})')

# çözüm yazımı
lines = []
okunur = 0
toplam_k = 0
for va, satir in coz_dec(EN_IYI):
    metin = ''.join(chr(b) if 0x20 <= b < 0x7F else ('' if b == 0 else '·') for b in satir)
    coz_k = sum(1 for b in satir if b not in (-1, 0x3F))
    toplam_k += len(satir)
    okunur += coz_k
    lines.append(f'0x{va:X} ({len(satir)}): {metin}')
open('/home/z/my-project/scripts/v490_cozum.txt', 'w').write('\n'.join(lines))
print(f'karakter çözümü: {okunur}/{toplam_k} = %{100*okunur/toplam_k:.1f}')
print('\n--- İLK 40 ÖRNEK ---')
for l in lines[:40]:
    print(l[:100])
