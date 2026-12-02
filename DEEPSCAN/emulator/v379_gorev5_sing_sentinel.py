#!/usr/bin/env python3
"""V379 Görev 5: SING APP-CHECK SENTİNEL SİMÜLASYONU — çatlak bayt haritası.
Bilinen: keyed-CRC s' = (s>>8) ^ T[(b^s)&0xFF] ^ K, K=0x71847985, init=0,
         4.017 bayt @0x1036b5e0..0x1036c590 (SING imajı, .UzA0 handler kodu),
         bizim final=0x1ab8c464, beklenen ara-sentinel 0x6a8864dd (0 kez görüldü → FAIL).
Soru: hangi TEK bayt flip'i (veya değeri) diziyi 0x6a8864dd'e götürürdü?
Yöntem: (1) temel sim doğrulaması; (2) bit-flip taraması (8×4017);
         (3) tam-değer taraması (numpy vektörel, 255 değer × konum)."""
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
assert bolge and sbox_ham, 'bölge/SBOX okunamadı'
T = list(struct.unpack('<256I', sbox_ham))
Tnp = np.array(T, dtype=np.uint32)
print(f"bölge: {UZUN} bayt, SBOX[0]={T[0]:#x} SBOX[255]={T[255]:#x}")

# ---------- (1) temel sim ----------
def hash_sim(veri):
    s = 0
    durumlar = [s]
    for b in veri:
        s = ((s >> 8) ^ T[(b ^ s) & 0xFF] ^ K) & M32
        durumlar.append(s)
    return s, durumlar

final, durumlar = hash_sim(bolge)
sentinel_var = SENTINEL in durumlar
print(f"\ntemel sim: final=0x{final:08x} (beklenen 0x1ab8c464)  {'✓' if final == 0x1ab8c464 else '✗'}")
print(f"sentinel 0x{SENTINEL:08x} dizide var mı: {sentinel_var}")

# ---------- (2) bit-flip taraması ----------
print("\n--- bit-flip taraması (8 bit × 4017 konum) ---")
t0 = time.time()
bulunan = []
for i in range(UZUN):
    orij = bolge[i]
    for bit in range(8):
        v = orij ^ (1 << bit)
        s = 0
        for j in range(i):
            b = bolge[j]
            s = ((s >> 8) ^ T[(b ^ s) & 0xFF] ^ K) & M32
        s = ((s >> 8) ^ T[(v ^ s) & 0xFF] ^ K) & M32
        if s == SENTINEL:
            bulunan.append((i, 'bit', bit, v, 'anında (i+1. durum)'))
        for j in range(i+1, UZUN):
            b = bolge[j]
            s = ((s >> 8) ^ T[(b ^ s) & 0xFF] ^ K) & M32
            if s == SENTINEL:
                bulunan.append((i, 'bit', bit, v, f'j={j} durumunda'))
print(f"bit-flip: {len(bulunan)} hit, süre {time.time()-t0:.1f}s")
for b in bulunan[:10]:
    print(f"  konum {b[0]} (0x{BOLGE+b[0]:08x}): {b[1]}-{b[2]} → değer 0x{b[3]:02x}, sentinel {b[4]}")

# ---------- (3) tam-değer taraması (numpy vektörel) ----------
print("\n--- tam-değer taraması (255 değer × konum, vektörel) ---")
t0 = time.time()
bulunan2 = []
veri_np = np.frombuffer(bolge, dtype=np.uint8)
# ön-durumlar: s_i (orijinal akış, flip NOKTASINA kadar aynı)
on_durum = np.zeros(UZUN + 1, dtype=np.uint64)
s = 0
for i in range(UZUN + 1):
    on_durum[i] = s
    if i < UZUN:
        s = ((s >> 8) ^ T[(bolge[i] ^ s) & 0xFF] ^ K) & M32
Ku = np.uint32(K)
for i in range(UZUN):
    si = np.uint32(on_durum[i])
    degerler = np.array([v for v in range(256) if v != bolge[i]], dtype=np.uint8)
    sv = ((si >> np.uint32(8)) ^ Tnp[(degerler ^ np.uint8(si & 0xFF)).astype(np.int64)] ^ Ku)
    # sv artık flip'ten sonraki durum vektörü (i+1. durum)
    eslesen = np.where(sv == np.uint32(SENTINEL))[0]
    for e in eslesen:
        bulunan2.append((i, int(degerler[e]), 'anında'))
    for j in range(i+1, UZUN):
        bj = np.uint8(bolge[j])
        sv = ((sv >> np.uint32(8)) ^ Tnp[(bj ^ sv.astype(np.uint8)).astype(np.int64)] ^ Ku)
        eslesen = np.where(sv == np.uint32(SENTINEL))[0]
        for e in eslesen:
            bulunan2.append((i, int(degerler[e]), f'j={j}'))
    if i % 1000 == 0:
        print(f"  konum {i}/{UZUN} ({time.time()-t0:.0f}s), hit: {len(bulunan2)}")
print(f"\ntam-değer: {len(bulunan2)} hit, süre {time.time()-t0:.1f}s")
for b in bulunan2[:20]:
    print(f"  konum {b[0]} (0x{BOLGE+b[0]:08x}): değer 0x{b[1]:02x} (orijinal 0x{bolge[b[0]]:02x}), sentinel {b[2]}")

json.dump({'temel_final': hex(final), 'sentinel_dizide': sentinel_var,
           'bit_flip_hit': [(b[0], b[3], b[4]) for b in bulunan],
           'tam_deger_hit': [(b[0], b[1], b[2]) for b in bulunan2]},
          open(f'{WORK}/v379/v379_sing_sentinel.json', 'w'), indent=1)
print(f"\n→ v379/v379_sing_sentinel.json")
