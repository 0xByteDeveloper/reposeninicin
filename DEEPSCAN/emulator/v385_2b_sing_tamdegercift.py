#!/usr/bin/env python3
"""V385-2b: SING TAM-DEĞER İKİ-BAYT ÇİFT TARAMASI — cebirsel MITM.

Sınıf: İKİ baytta rastgele değer değişikliği (δ1,δ2 ∈ 1..255, konumlar farklı).
  Brute: C(4,017,2) × 255² ≈ 5.25×10¹¹ çift × ~1,000 adım ≈ 10¹⁴ işlem.
  MITM:  final koşulu ~2×10⁶; ara-durum koşulu Σ 255k ≈ 2.06×10⁹ (numpy).
V385-2'nin bulguları üzerine: T = std ⊕ K (anahtar iptal — düz CRC-32),
üstüste-binme 60/60 doğrulandı. İki-bit taraması: final 0 hit + 315 ara-durum
(şansıl) hit. Bu betik aynı taramayı TAM-DEĞER sınıfına genişletir:
  1) FINAL koşulu (farklı-yapı hipotezinin ana testi): E1 ⊕ E2 = FINAL ⊕ SENTINEL
  2) ARA-DURUM koşulu (V384 metodolojisi: tüm adımlar)
  3) V385-2'nin 315 iki-bit hitinden 3'ü brute-ile uçtan-uca doğrulanır
"""
import struct, json, time
import numpy as np

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
SENTINEL = 0x6a8864dd
BOLGE = 0x1036b5e0
UZUN = 4017
SBOX_AD = 0x1048c704
MODEL_FINAL = 0x1ab8c464


class PE:
    def __init__(self, yol):
        self.img = open(yol, 'rb').read()
        e = struct.unpack('<I', self.img[0x3C:0x40])[0]
        nsec = struct.unpack('<H', self.img[e+6:e+8])[0]
        opts = struct.unpack('<H', self.img[e+20:e+22])[0]
        so = e + 24 + opts
        self.bol = []
        for i in range(nsec):
            s = self.img[so+40*i:so+40*i+40]
            vs, va, rs, ra = struct.unpack('<IIII', s[8:24])
            self.bol.append((va, vs, ra, rs))

    def oku(self, adres, n):
        rva = adres - 0x10000000
        for va, vs, ra, rs in self.bol:
            if va <= rva < va + max(vs, rs):
                d = rva - va
                if d + n <= rs:
                    return self.img[ra+d:ra+d+n]
        return None


sing = PE(f'{WORK}/binaries/Singularity_final.UNPACKED.dll')
bolge = sing.oku(BOLGE, UZUN)

std = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    std.append(c)
stdnp = np.array(std, dtype=np.uint32)

RAP = []


def R(s):
    print(s, flush=True); RAP.append(s)


# ---- temel durumlar ----
S = np.zeros(UZUN + 1, dtype=np.uint32)
s = 0
for i, b in enumerate(bolge):
    s = ((s >> 8) ^ std[(b ^ s) & 0xFF]) & M32
    S[i + 1] = s

# ---- Vfull[d][δ-1] = P^d(std[δ]) — 4,017 × 255 ----
Vfull = np.zeros((UZUN, 255), dtype=np.uint32)
Vfull[0] = std[1:]


def P_np(v):
    return ((v >> np.uint32(8)) ^ stdnp[(v & np.uint32(0xFF)).astype(np.int64)])


for d in range(1, UZUN):
    Vfull[d] = P_np(Vfull[d - 1])

# ---- 3) V385-2 iki-bit hitlerinden 3'ü brute uçtan-uca ----
v2 = json.load(open(f'{WORK}/v379/v385_sing_uzakcift.json'))
dogrulanan = 0
for h in v2['hitler'][:3]:
    b2 = bytearray(bolge)
    b2[h['flip1']['konum']] ^= 1 << h['flip1']['bit']
    b2[h['flip2']['konum']] ^= 1 << h['flip2']['bit']
    st = 0
    durumlar = []
    for bb in b2:
        st = ((st >> 8) ^ std[(bb ^ st) & 0xFF]) & M32
        durumlar.append(st)
    ok = durumlar[h['adim'] - 1] == SENTINEL
    dogrulanan += ok
    R(f"3) iki-bit hit doğrulama: adım #{h['adim']:,} "
      f"(bayt {h['flip1']['konum']}+{h['flip2']['konum']}) → "
      f"{durumlar[h['adim']-1]:#010x} {'== sentinel ✓' if ok else '✗'}")

# ---- 1) FINAL koşulu MITM ----
t0 = time.time()
TARGET = np.uint32(MODEL_FINAL ^ SENTINEL)
A = Vfull.ravel()                                  # 1,024,335 vektör
d_lab = np.repeat(np.arange(UZUN), 255)            # konum-etiketi (d = N-1-p)
order = np.argsort(A, kind='stable')
As = A[order]; Ls = d_lab[order]
need = TARGET ^ A
pos = np.searchsorted(As, need)
np.clip(pos, 0, len(As) - 1, out=pos)
hm = As[pos] == need
final_hitler = []
for idx in np.nonzero(hm)[0]:
    d1 = int(d_lab[idx])
    lo = int(np.searchsorted(As, need[idx], 'left'))
    hi = int(np.searchsorted(As, need[idx], 'right'))
    for q in range(lo, hi):
        d2 = int(Ls[q])
        if d2 != d1:
            final_hitler.append({
                'konum1': UZUN - 1 - d1, 'delta1': int(idx) % 255 + 1,
                'konum2': UZUN - 1 - d2,
                'delta2': int(order[q]) % 255 + 1})   # orijinal indeks order[q]
# tekilleştir (simetri)
gorulen = set(); tekil_final = []
for h in final_hitler:
    a = ((h['konum1'], h['delta1']), (h['konum2'], h['delta2']))
    k = tuple(sorted(a))
    if k not in gorulen:
        gorulen.add(k); tekil_final.append(h)
R(f"1) TAM-DEĞER ÇİFT FINAL koşulu: {len(A):,} vektör MITM, {time.time()-t0:.0f} sn — "
  f"{len(tekil_final)} TEKİL HIT"
  + ('' if tekil_final else ' — İKİ-BAYT TAM-DEĞER UZAYINDA ÇÖZÜM YOK'))
for h in tekil_final[:12]:
    R(f"   bayt {h['konum1']} (0x{BOLGE+h['konum1']:x}) ⊕{h['delta1']:#04x} + "
      f"bayt {h['konum2']} (0x{BOLGE+h['konum2']:x}) ⊕{h['delta2']:#04x} → final=seninel ✓")

# ---- 2) ARA-DURUM koşulu (tüm adımlar) ----
t0 = time.time()
ara_hit_sayi = 0
ara_ornek = []
for k in range(1, UZUN + 1):
    Ak = Vfull[:k].ravel()
    lab = np.repeat(np.arange(k), 255)
    o2 = np.argsort(Ak, kind='stable')
    Aks = Ak[o2]; Lks = lab[o2]
    tk = np.uint32(int(S[k]) ^ SENTINEL)
    needk = tk ^ Ak
    pk = np.searchsorted(Aks, needk)
    np.clip(pk, 0, len(Aks) - 1, out=pk)
    hk = Aks[pk] == needk
    if not hk.any():
        continue
    for idx in np.nonzero(hk)[0]:
        d1 = int(lab[idx])
        lo = int(np.searchsorted(Aks, needk[idx], 'left'))
        hi = int(np.searchsorted(Aks, needk[idx], 'right'))
        fark_var = any(int(Lks[q]) != d1 for q in range(lo, hi))
        if fark_var:
            ara_hit_sayi += 1
            if len(ara_ornek) < 8:
                q2 = next(q for q in range(lo, hi) if int(Lks[q]) != d1)
                ara_ornek.append({'adim': k, 'konum1': k - 1 - d1,
                                  'delta1': int(idx) % 255 + 1,
                                  'konum2': k - 1 - int(Lks[q2]),
                                  'delta2': int(o2[q2]) % 255 + 1})
    if k % 1000 == 0:
        R(f"   ... adım {k:,}/{UZUN:,} ({time.time()-t0:.0f} sn, {ara_hit_sayi} hit)")
R(f"2) TAM-DEĞER ÇİFT ARA-DURUM: {ara_hit_sayi:,} (adım,çift) isabet "
  f"({time.time()-t0:.0f} sn) — şansıl yoğunluk beklenir (bkz. hüküm)")

SONUC = {'iki_bit_dogrulama': f'{dogrulanan}/3',
         'final_tam_deger_cift_hit': len(tekil_final),
         'final_hitler': tekil_final[:50],
         'ara_durum_tam_deger_hit': ara_hit_sayi,
         'ara_ornek': ara_ornek,
         'hukum': (('İKİ-BAYT TAM-DEĞER çözümü BULUNDU (final)' if tekil_final else
                    'final koşulu: iki-bit VE iki-bayt tam-değer uzayları TAMAMEN DIŞLANDI — '
                    'çatlak ≥3 bayt ya da yapısal (uzunluk/yerleşim) sınıfında')),
         'rapor': RAP}
json.dump(SONUC, open(f'{WORK}/v379/v385_sing_tamdegercift.json', 'w'), indent=1)
R(f'\n→ {WORK}/v379/v385_sing_tamdegercift.json')
