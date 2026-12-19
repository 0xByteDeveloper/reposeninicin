#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V490 · 2 — S-KUTUSU TAM KIRIMI (artımlı skorlu hill-climbing).

Model (V488 kanıtı): cipher[VA] = S(plain) ⊕ CYCLE[VA%8]  ·  S(0)=0 bijeksiyon.
Kanıtlı çıpalar SABİT: %→16 s→34 ,→20 ' '→21 .→0A 0→0B f→37 p→24 x→03
Kalan S: 4-gram istatistik kırımı (Mobware plaintext korpusu 385KB).

VA NOTU (V490 düzeltmesi): .data RVA=0x159000; V488/V489 etiketleri 0x1017A000
bazlıydı (0x21000=8'in katı kayma → fazlar hep doğru, etiketler kayıktı).
Rapor etiketleri V488 uyumu için 0x1017A000 bazında tutulur; faz = gerçek VA%8.
"""
import sys, json, pickle, random, struct, math
from collections import Counter, defaultdict

sys.path.insert(0, '/home/z/my-project/vmp394')
import string_sifre as ss

UNP = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
CYCLE = ss.CYCLE
ETIKET_BAZ = 0x1017A000          # V488-rapor bazası (görüntü)
GERCEK_BAZ = 0x10159000          # .data gerçek başlangıç (faz hesabı)

# ---------- 1) SEGMENTLER ----------
_b = open(UNP, 'rb').read()
_pe = struct.unpack_from('<I', _b, 0x3c)[0]
_nsec = struct.unpack_from('<H', _b, _pe + 6)[0]
_opt = struct.unpack_from('<H', _b, _pe + 20)[0]
_so = _pe + 24 + _opt
for i in range(_nsec):
    nm = _b[_so + i * 40:_so + i * 40 + 8].rstrip(b'\x00').decode()
    vs, va, rs, ro = struct.unpack_from('<IIII', _b, _so + i * 40 + 8)
    if nm == '.data':
        DATA_RO, DATA_SZ = ro, rs
dd = _b[DATA_RO:DATA_RO + DATA_SZ]

sayfalar = ss.sayfa_ayristir(dd, (0, ss.AILE_PENCERESI))
segments = []
for syf in sayfalar:
    offs = [0] + syf['offs']
    for a, b in zip(offs, offs[1:]):
        seg = syf['pool'][a:b]
        if len(seg) >= 2:
            # gerçek VA = GERCEK_BAZ + pool_off + a  (faz: %8)
            # etiket  = ETIKET_BAZ + pool_off + a  (V488 uyumu)
            segments.append((GERCEK_BAZ + syf['pool_off'] + a,
                             ETIKET_BAZ + syf['pool_off'] + a, seg))
print(f'{len(sayfalar)} sayfa, {len(segments)} segment')

# ---------- 2) GRAMLAR ----------
gramlar = []          # (x0,x1,x2,x3) — null hariç ardışık koşular
for gva, eva, seg in segments:
    koşu = []
    for i, c in enumerate(seg):
        x = c ^ CYCLE[(gva + i) % 8]
        if x == 0:
            koşu = []
            continue
        koşu.append(x)
        if len(koşu) >= 4:
            gramlar.append(tuple(koşu[-4:]))
        # segment sonu → koşu kırılır (blok sınırı)
print('4-gram:', len(gramlar))

# ---------- 3) KORPUS ----------
M = pickle.load(open('/home/z/my-project/scripts/v490_korpus_model.pkl', 'rb'))
c4 = defaultdict(float)
for k, v in M['c4'].items():
    c4[k] = v
TOT4 = sum(c4.values()) or 1.0
LOGS = {}
def gram_logp(g):
    v = c4.get(g, 0.0)
    if v == 0.0:
        return math.log(0.1 / TOT4) - 2.0     # ceza
    return math.log((v + 0.1) / TOT4)
c1 = Counter({k: v for k, v in M['c1'].items() if k != 0})

# X frekansları
xfrek = Counter()
for gva, eva, seg in segments:
    for i, c in enumerate(seg):
        x = c ^ CYCLE[(gva + i) % 8]
        if x != 0:
            xfrek[x] += 1
X_DEGERLERI = sorted(xfrek.keys())
print('farklı X:', len(X_DEGERLERI), 'toplam pozisyon:', sum(xfrek.values()))

# ---------- 4) KANITLI ÇIPALAR ----------
SABIT_X = {0x16: '%', 0x34: 's', 0x20: ',', 0x21: ' ', 0x0A: '.',
           0x0B: '0', 0x37: 'f', 0x24: 'p', 0x03: 'x'}
sabit_xler = set(SABIT_X.keys())

# ---------- 5) ARTIMLI SKOR ----------
x2gram = defaultdict(list)          # x → gram indeksleri
for gi, g in enumerate(gramlar):
    for x in set(g):
        x2gram[x].append(gi)

def decode_gram(g, Sinv):
    b = bytes((Sinv.get(x, 0) for x in g))
    if 0 in b:
        return None
    return b

class Durum:
    def __init__(self, Sinv):
        self.S = dict(Sinv)
        self.skor = sum(gram_logp(decode_gram(g, self.S))
                       for g in gramlar if decode_gram(g, self.S))
        # not: decode_gram None → katkı yok (null karışan gram)
    def swap_delta(self, a, b):
        idx = list(set(x2gram[a]) | set(x2gram[b]))
        eski = sum(gram_logp(decode_gram(gramlar[i], self.S))
                   for i in idx if decode_gram(gramlar[i], self.S))
        va_, vb_ = self.S[a], self.S[b]
        self.S[a], self.S[b] = vb_, va_
        yeni = sum(gram_logp(decode_gram(gramlar[i], self.S))
                   for i in idx if decode_gram(gramlar[i], self.S))
        self.skor += yeni - eski
        return yeni - eski, (va_, vb_)
    def geri(self, a, b, eski_degerler):
        self.S[a], self.S[b] = eski_degerler[0], eski_degerler[1]

# ---------- 6) BAŞLANGIÇ ----------
korpus_sira = [k for k, _ in c1.most_common()]
def baseline(rast=0.0):
    sirali = sorted(X_DEGERLERI, key=lambda x: -xfrek[x])
    kullanilmis_c = set(ord(ch) for ch in SABIT_X.values())
    avail = [c for c in korpus_sira if c not in kullanilmis_c]
    Sinv = {x: ord(SABIT_X[x]) for x in sabit_xler}
    for i, x in enumerate(sirali):
        if x in sabit_xler:
            continue
        if rast and random.random() < rast and avail:
            c = avail.pop(random.randrange(min(len(avail), 40)))
        elif i < len(avail):
            c = avail[i]
        else:
            kalan = [ch for ch in range(0x21, 0x7F) if ch not in Sinv.values()]
            c = kalan[0] if kalan else 0x3F
        if c in Sinv.values():
            kalan = [ch for ch in range(0x21, 0x7F) if ch not in Sinv.values()]
            c = kalan[0] if kalan else 0x3F
        Sinv[x] = c
    # bijeksiyon tamamla (kalan X → kalan görünür char)
    kalan_c = [ch for ch in range(0x21, 0x7F) if ch not in Sinv.values()]
    for x in X_DEGERLERI:
        if x not in Sinv and kalan_c:
            Sinv[x] = kalan_c.pop(0)
    for x in X_DEGERLERI:
        if x not in Sinv:
            Sinv[x] = 0x3F
    return Sinv

# ---------- 7) HILL-CLIMBING ----------
EN_IYI, EN_SKOR = None, -1e18
random.seed(0x490)
for restart in range(24):
    Sinv = baseline(0.0 if restart == 0 else 0.35)
    D = Durum(Sinv)
    for tur in range(60):
        iyilesme = 0
        for _ in range(400):
            a, b = random.sample(X_DEGERLERI, 2)
            if a in sabit_xler or b in sabit_xler:
                continue
            if D.S[a] == D.S[b]:
                continue
            d, kayit = D.swap_delta(a, b)
            if d <= 0:
                D.geri(a, b, kayit)
                D.skor -= d
            else:
                iyilesme += 1
        if iyilesme == 0:
            break
    if D.skor > EN_SKOR:
        EN_SKOR, EN_IYI = D.skor, dict(D.S)
    print(f'restart {restart:2d}: skor={D.skor:.1f}  (en iyi {EN_SKOR:.1f})')

print('\nEN İYİ SKOR:', EN_SKOR)
json.dump({str(x): v for x, v in sorted(EN_IYI.items())},
          open('/home/z/my-project/scripts/v490_S_kutusu.json', 'w'), indent=1)

# ---------- 8) ÇÖZÜM ----------
KELIME_TEST = ['Aimbot', 'Speed', 'Player', 'Name', 'ESP', 'Config', 'Save',
               'Load', 'Menu', 'Window', 'Game', 'metin', 'Level', 'Value',
               'Color', 'Text', 'Time', 'Aim', 'Fov', 'Target', 'Attack',
               'Distance', 'Hack', 'Active', 'Enable']
Sinv = EN_IYI
lines, hit_kelimeler = [], Counter()
okunur = toplam_k = 0
for gva, eva, seg in segments:
    satir = []
    for i, c in enumerate(seg):
        x = c ^ CYCLE[(gva + i) % 8]
        satir.append(Sinv.get(x, 0x3F))
    metin = ''.join(chr(b) if 0x20 <= b < 0x7F else ('' if b == 0 else '?') for b in satir)
    coz_k = sum(1 for b in satir if b != 0x3F and b != 0)
    toplam_k += len(satir)
    okunur += coz_k
    lines.append(f'0x{eva:X} ({len(satir)}): {metin}')
    for w in KELIME_TEST:
        if w in metin:
            hit_kelimeler[w] += 1
open('/home/z/my-project/scripts/v490_cozum.txt', 'w').write('\n'.join(lines))
print(f'karakter kapsamı: {okunur}/{toplam_k} = %{100*okunur/toplam_k:.1f}')
print('kelime isabetleri:', dict(hit_kelimeler))
print('\n--- ÖRNEK 30 ---')
for l in lines[:30]:
    print(l[:96])
