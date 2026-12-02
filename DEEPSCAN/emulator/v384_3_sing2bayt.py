#!/usr/bin/env python3
"""V384-3: SING İKİ-BAYT ÇATLAK TARAMASI (Y140 — V379'un ≥2-bayt hükmünden sonra).
Model: keyed-CRC s' = (s>>8) ^ T[(b^s)&0xFF] ^ K; K=0x71847985; 4,017 bayt
@0x1036b5e0; bizim final=0x1ab8c464; sentinel=0x6a8864dd (tek-bayt: 0 hit — V379).
Kapsam (lokal-çatlak hipotezi):
  A) aynı-bayt iki-bit flip: 4,017 × C(8,2)=28 çift
  B) komşu-bayt bit çifti:    4,016 × 8×8=64 çift
Yöntem: numpy paralel durum-uzayı — tüm çiftlerin CRC durumları aynı anda
ilerletilir, her adımda sentinel eşleşmesi taranır (tüm ara durumlar).
"""
import struct, json, time
import numpy as np

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
K = 0x71847985
SENTINEL = 0x6a8864dd
BOLGE = 0x1036b5e0
UZUN = 4017
SBOX_AD = 0x1048c704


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
sbox_ham = sing.oku(SBOX_AD, 1024)
T = list(struct.unpack('<256I', sbox_ham))
Tnp = np.array(T, dtype=np.uint32)
Ku = np.uint32(K)
SENu = np.uint32(SENTINEL)
print(f"bölge {UZUN} bayt, temiz doğrulama: ", end='')
s = 0
for b in bolge:
    s = ((s >> 8) ^ T[(b ^ s) & 0xFF] ^ K) & M32
print(f"final=0x{s:08x} {'✓' if s == 0x1ab8c464 else '✗'}")


def akis_tara(baslangic_durum, flip_adim, flip_deger, etiket):
    """flip_adim'ta (0-index) flip_deger uygula; TÜM ara durumlarda sentinel ara.
    baslangic_durum: numpy uint32 vektör (her deneme bir eleman).
    Dönen: hit listesi [(deneme_idx, durum_adımı)]"""
    durum = baslangic_durum.copy()
    hitler = []
    if flip_adim == 0:
        durum = ((durum >> np.uint32(8)) ^ Tnp[(flip_deger ^ durum.astype(np.uint8)).astype(np.int64)] ^ Ku)
        es = np.where(durum == SENu)[0]
        for e in es:
            hitler.append((int(e), 1))
    for j in range(flip_adim, UZUN):
        bj = np.uint8(bolge[j])
        v = flip_deger if j == flip_adim else None
        if v is not None and j == flip_adim:
            durum = ((durum >> np.uint32(8)) ^ Tnp[(v ^ durum.astype(np.uint8)).astype(np.int64)] ^ Ku)
        else:
            durum = ((durum >> np.uint32(8)) ^ Tnp[(bj ^ durum.astype(np.uint8)).astype(np.int64)] ^ Ku)
        es = np.where(durum == SENu)[0]
        for e in es:
            hitler.append((int(e), j + 1))
    return hitler


SONUC = {'temel_final': hex(s), 'kapsam': {}, 'hit': []}

# ---------- A) aynı-bayt iki-bit flip ----------
print("\n--- A) aynı-bayt İKİ-BİT flip (4,017 × 28 çift) ---")
t0 = time.time()
hitA = []
for i in range(UZUN):
    orij = bolge[i]
    # ön-durum (akış i'ye kadar)
    si = 0
    for j in range(i):
        si = ((si >> 8) ^ T[(bolge[j] ^ si) & 0xFF] ^ K) & M32
    # tüm 2-bit çiftlerin flip değerleri (28)
    ciftler = []
    for b1 in range(8):
        for b2 in range(b1 + 1, 8):
            ciftler.append(orij ^ (1 << b1) ^ (1 << b2))
    deger_v = np.array(ciftler, dtype=np.uint8)
    si_v = np.full(len(ciftler), si, dtype=np.uint32)
    durum = ((si_v >> np.uint32(8)) ^ Tnp[(deger_v ^ si_v.astype(np.uint8)).astype(np.int64)] ^ Ku)
    es = np.where(durum == SENu)[0]
    for e in es:
        hitA.append((i, int(deger_v[e]), 'anında'))
    for j in range(i + 1, UZUN):
        bj = np.uint8(bolge[j])
        durum = ((durum >> np.uint32(8)) ^ Tnp[(bj ^ durum.astype(np.uint8)).astype(np.int64)] ^ Ku)
        es = np.where(durum == SENu)[0]
        for e in es:
            hitA.append((i, int(deger_v[e]), f'j={j}'))
    if i % 1000 == 0:
        print(f"  konum {i}/{UZUN} ({time.time()-t0:.0f}s) hit:{len(hitA)}")
print(f"A tamam: {len(hitA)} hit, {time.time()-t0:.0f}s")
for h in hitA[:10]:
    print(f"  konum {h[0]} (0x{BOLGE+h[0]:08x}): 0x{h[1]:02x}, sentinel {h[2]}")
SONUC['kapsam']['A_ayni_bayt_2bit'] = {'deneme': UZUN * 28, 'hit': len(hitA)}
SONUC['hit'].extend([('A', h[0], h[1], h[2]) for h in hitA])

# ---------- B) komşu-bayt bit çifti ----------
print("\n--- B) komşu-bayt BİT çifti (4,016 × 64) ---")
t0 = time.time()
hitB = []
for i in range(UZUN - 1):
    si = 0
    for j in range(i):
        si = ((si >> 8) ^ T[(bolge[j] ^ si) & 0xFF] ^ K) & M32
    o0, o1 = bolge[i], bolge[i + 1]
    # 64 çift: bit(i) × bit(i+1)
    v0ler, v1ler, idx = [], [], []
    for b0 in range(8):
        for b1 in range(8):
            v0ler.append(o0 ^ (1 << b0))
            v1ler.append(o1 ^ (1 << b1))
            idx.append((b0, b1))
    v0 = np.array(v0ler, dtype=np.uint8)
    v1 = np.array(v1ler, dtype=np.uint8)
    si_v = np.full(len(v0), si, dtype=np.uint32)
    d1 = ((si_v >> np.uint32(8)) ^ Tnp[(v0 ^ si_v.astype(np.uint8)).astype(np.int64)] ^ Ku)
    es = np.where(d1 == SENu)[0]
    for e in es:
        hitB.append((i, idx[e], 'anında-imkansız(ilk adım)'))
    d2 = ((d1 >> np.uint32(8)) ^ Tnp[(v1 ^ d1.astype(np.uint8)).astype(np.int64)] ^ Ku)
    es = np.where(d2 == SENu)[0]
    for e in es:
        hitB.append((i, idx[e], 'ikinci adım'))
    for j in range(i + 2, UZUN):
        bj = np.uint8(bolge[j])
        d2 = ((d2 >> np.uint32(8)) ^ Tnp[(bj ^ d2.astype(np.uint8)).astype(np.int64)] ^ Ku)
        es = np.where(d2 == SENu)[0]
        for e in es:
            hitB.append((i, idx[e], f'j={j}'))
    if i % 1000 == 0:
        print(f"  konum {i}/{UZUN} ({time.time()-t0:.0f}s) hit:{len(hitB)}")
print(f"B tamam: {len(hitB)} hit, {time.time()-t0:.0f}s")
for h in hitB[:10]:
    print(f"  konum {h[0]} (0x{BOLGE+h[0]:08x}) bitler {h[1]}, sentinel {h[2]}")
SONUC['kapsam']['B_komsu_bayt_bit'] = {'deneme': (UZUN - 1) * 64, 'hit': len(hitB)}
SONUC['hit'].extend([('B', h[0], str(h[1]), h[2]) for h in hitB])

json.dump(SONUC, open(f'{WORK}/v379/v384_sing_2bayt.json', 'w'), indent=1)
print(f"\n→ {WORK}/v379/v384_sing_2bayt.json")
print(f"TOPLAM hit: {len(hitA) + len(hitB)}"
      + (" — LOKAL iki-bit çatlak DIŞLANDI" if not (hitA or hitB) else " — ÇATLAK ADAYI BULUNDU!"))
