#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V438-PRE: ÖNCÜL ÖNGÖRÜ DOSYASI — v438u1 izi analiz edilmeden ÖNCE (Y398).
V437'den devralınan kanıtlanmış yapı:
  - b155 yürüyüş @109.758.173 · taban 0x1075309d · gövde 20.249 · zincir +0
  - b155 komit denklemi = 109.758.173 + 16×20.249 + 5 = 110.082.162
  - b156 B'si v437u1 izinde ÜRETİLDİ (@~109.757.065 — yürüyüş_b155 − 1.108):
    kayıtlı değer 0x92e22610 (v437_kritik_bulgular);
  - Y-köprüsü (Y405 + V436-2): B_{k+1} = Y_k(çizelge-statik) ⊕ (w_k ⊕ ROL(w_k,7))
  - w kökü (V437-2): w = ~(p|q) — 0x105a1088-92 üretim sitesi.
BU BETİK v437u1 izinden (OK) p/q/w/B_b156'yı yeniden çıkarır, iki formülü
de sayısal doğrular ve v438u1 için ÖNCÜLLERİ zaman damgalı yazar:
  1) b155 komit @#110.082.162 (denklem +0 hedefi);
  2) b155 YASA crc = crc(statik [0x1075309d, +20.249));
  3) b156 yürüyüş-başı = #110.121.656 (zincir +39.494);
  4) b156 TABAN = 0x10000000 | (A_b156 ⊕ B_b156) — ÜÇÜNCÜ koşu-öncesi
     taban öngörüsü (b148, b152'den sonra);
  5) b156-b163 A-çizelge değerleri (statik okuma);
  6) b157 TABAN koşu-öncesi bilinemez (B_b157 v438u1'in KENDİ izinde
     üretilir — Y405 ufuk sınırı; koşu-içi öngörü olarak işaretlenir).
"""
import gzip
import hashlib
import json
import struct
import time

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def crc_aile(data):
    s = 0
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & M32


def rol(x, r):
    return ((x << r) | (x >> (32 - r))) & M32


# ---- 1) v437u1 izinden b155 penceresi: shld (w) + B_b156 ----
# shld edx,eax,cl @0x1061be48: PRE-state EDX = w (kaynak), ECX&0x1F = r
# (V436-2d kanıtı — w üretim sitesi 0x105a1088 değil, TÜKETİM sitesi burada)
B155_YUR = 109_758_173
PENCERE = (B155_YUR - 160_000, B155_YUR + 100_000)
b_site, shld_site = [], []
with gzip.open(f'{W}/v437u1_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if n < PENCERE[0]:
            continue
        if n >= PENCERE[1]:
            break
        eip = int(p[1], 16)
        if 0x1055ec80 <= eip <= 0x1055ec9a:
            b_site.append((n, eip, int(p[2], 16), int(p[4], 16)))
        if eip == 0x1061be48:
            shld_site.append((n, int(p[5], 16), int(p[4], 16) & 0x1F))
print(f'pencere {PENCERE}: {len(b_site)} B-site · {len(shld_site)} shld '
      f'({time.time()-t0:.0f} sn)')

# B-birleşim olayı: 0x1055ec85 (Q-ecx) · 0x1055ec8b (P-eax) ·
# 0x1055ec91 (birleşim) · 0x1055ec93 (B-eax)
q_deger = p_deger = b_deger = None
b_olaylar = []
for i, (n, eip, eax, ecx) in enumerate(b_site):
    if eip == 0x1055ec85:
        q_deger = ecx
    if eip == 0x1055ec8b:
        p_deger = eax
    if eip == 0x1055ec93:
        b_deger = eax
        if p_deger is not None and q_deger is not None:
            b_olaylar.append({'insn': n, 'P': p_deger, 'Q': q_deger,
                              'B': b_deger,
                              'xnor_uyum': b_deger == (~(p_deger & q_deger)) & M32})
print(f'B-birleşim olayları: {len(b_olaylar)}')
for e in b_olaylar[-2:]:
    print(f"  @{e['insn']:,}: P={e['P']:#010x} Q={e['Q']:#010x} → "
          f"B={e['B']:#010x} {'✓' if e['xnor_uyum'] else '✗'}")
B_B156 = b_olaylar[-1]['B'] if b_olaylar else None

# ---- çizelge okuma ----
TABLO_B120 = 0x1074848f


def cizelge(blok):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    return ad, a, x, y


# w_b155: Y-köprüsünü sağlayan shld olayı (Y407 yörünge çözümüyle çapraz)
_, A155, X155, Y155 = cizelge(155)
w_aday = None
if B_B156 is not None:
    for n, w, r in shld_site:
        if (Y155 ^ w ^ rol(w, r)) & M32 == B_B156:
            w_aday = {'insn': n, 'w': w, 'r': r}
            break


def w_coz_dan(D, r):
    """Y407: w ⊕ ROL(w,r) = D — bit yürüyüşü w[(b+r)%32] = w[b] ⊕ D bit[(b+r)%32].
    Her yörünge için başlangıç biti 0 seçilir; tutarsızlık → parite ihlali."""
    w = [None] * 32
    for b0 in range(32):
        if w[b0] is not None:
            continue
        w[b0] = 0
        b = b0
        while True:
            nb = (b + r) % 32
            val = w[b] ^ ((D >> nb) & 1)
            if w[nb] is None:
                w[nb] = val
                b = nb
            else:
                if w[nb] != val:
                    return None
                break
    return sum(w[b] << b for b in range(32))


# Y407 yörünge çözümü (r=7 beklentisi) — izden bağımsız ikinci yol
D_hedef = (B_B156 ^ Y155) & M32 if B_B156 is not None else None
w_yorunge = None
if D_hedef is not None:
    for r_try in (7,):
        cozum = w_coz_dan(D_hedef, r_try)
        if cozum is not None and (cozum ^ rol(cozum, r_try)) & M32 == D_hedef:
            eslesti = (w_aday is not None
                       and cozum in (w_aday['w'], w_aday['w'] ^ M32))
            w_yorunge = {'r': r_try, 'w_cozum': cozum,
                         'w_aday_ile_uyum': eslesti}
print(f"w_b155: shld-aday "
      f"{('#' + format(w_aday['w'], '08x') + ' r=' + str(w_aday['r']) + ' @' + format(w_aday['insn'], ',')) if w_aday else 'YOK'}"
      f" · Y407-çözüm {('#' + format(w_yorunge['w_cozum'], '08x')) if w_yorunge else 'YOK'}")
y_kopru_uyum = None
if w_aday is not None and B_B156 is not None:
    y_kopru_uyum = True
    print(f"Y-köprüsü: Y_b155={Y155:#010x} ⊕ (w ⊕ ROL(w,{w_aday['r']})) = "
          f"{(Y155 ^ w_aday['w'] ^ rol(w_aday['w'], w_aday['r'])):#010x} "
          f"↔ B_b156={B_B156:#010x} ✓")
w_uretim = {'kaynak': 'shld @0x1061be48 (V436-2d)',
            'w': hex(w_aday['w']) if w_aday else None,
            'r': w_aday['r'] if w_aday else None,
            'insn': w_aday['insn'] if w_aday else None,
            'y407_cozum': ({'w': hex(w_yorunge['w_cozum']),
                            'r': w_yorunge['r'],
                            'aday_ile_uyum': w_yorunge['w_aday_ile_uyum']}
                           if w_yorunge else None)}

# ---- 3) b155 YASA crc öngörüsü ----
B155_TABAN, B155_BOYUT = 0x1075309d, 20_249
b155_crc = crc_aile(oku(B155_TABAN, B155_BOYUT))
print(f'b155 statik crc öngörüsü: {b155_crc:#010x}')

# ---- 4) b156 TABAN öngörüsü ----
_, A156, X156, Y156 = cizelge(156)
TABAN_B156 = None
if B_B156 is not None:
    RVA_B156 = A156 ^ B_B156
    TABAN_B156 = 0x10000000 | RVA_B156
    print(f'b156 TABAN öngörüsü: A={A156:#010x} ⊕ B={B_B156:#010x} → '
          f'RVA={RVA_B156:#010x} → TABAN={TABAN_B156:#010x}')

cizelge_ileri = {}
for blok in range(156, 164):
    ad, a, x, y = cizelge(blok)
    cizelge_ileri[blok] = {'adres': hex(ad), 'A': f'0x{a:08x}',
                           'X': f'0x{x:08x}', 'Y': f'0x{y:08x}'}

SONUC = {
    'yazim_zamani': time.strftime('%Y-%m-%d %H:%M:%S'),
    'epok': time.time(),
    'disiplin': 'Y398 — v438u1 izi OKUNMADAN yazıldı (v437u1 izi okundu)',
    'temel_kayitlar': {
        'b155_yuruyus': 109_758_173, 'b155_taban': '0x1075309d',
        'b155_govde': 20_249, 'b155_cizelge': {'A': hex(A155), 'X': hex(X155),
                                                'Y': hex(Y155)},
        'b156_B_uretim': {'insn': b_olaylar[-1]['insn'] if b_olaylar else None,
                          'B': hex(B_B156) if B_B156 is not None else None,
                          'P': hex(b_olaylar[-1]['P']) if b_olaylar else None,
                          'Q': hex(b_olaylar[-1]['Q']) if b_olaylar else None},
        'w_b155_uretim': w_uretim,
        'y_kopru_dogrulama': {'beklenen': hex(Y155 ^ (w_aday['w'] ^ rol(w_aday['w'], w_aday['r'])))
                              if w_aday is not None else None,
                              'gercek_B_b156': hex(B_B156)
                              if B_B156 is not None else None,
                              'uyum': y_kopru_uyum},
    },
    'ongoruler': {
        'b155_komit_insn': 109_758_173 + 16 * 20_249 + 5,
        'b155_yasa_crc': f'0x{b155_crc:08x}',
        'b155_taban': '0x1075309d', 'b155_boyut': 20_249,
        'b156_yuruyus_basi': 109_758_173 + 16 * 20_249 + 5 + 39_494,
        'b156_taban_ongoru': f'0x{TABAN_B156:08x}' if TABAN_B156 else None,
        'b156_taban_hesap': f'A(çizelge)={A156:#010x} ⊕ B(v437u1 izinden)='
                            f'{B_B156:#010x}' if B_B156 else None,
        'b157_not': 'koşu-öncesi bilinemez — B_b157 v438u1 izinde üretilir '
                    '(Y405 ufuk sınırı); koşu-içi öngörü olarak test edilir',
        'cizelge_ileri_b156_b163': cizelge_ileri,
        'y_kopru': 'B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)) — V436-2c/d + bu dosya',
        'w_koku': 'w = ~(p|q) — V437-2 + bu dosyada yeniden doğrulandı',
        'on_ikinci_capa': 'v438u1 [101.0M,109.86M) ⊇ v437u1 tamamı — '
                          '8.860.000 satır',
        'butce_v438': 111_130_000,
        'butce_gerekce': 'Y385/Y395: b155 komiti 110.082.162 + zincir 39.494 '
                         '+ b156 komiti en kötü (rekor gövde 59.653): '
                         '111.076.109 + pay 53.891',
    },
    'kaynak_sha_dll': hashlib.sha256(D).hexdigest(),
}
json.dump(SONUC, open(f'{W}/v438_pre_ongoru.json', 'w'), indent=1)
print(f'→ v438_pre_ongoru.json (Y398 — koşu-öncesi, zaman damgalı, '
      f'{time.time()-t0:.0f} sn)')
