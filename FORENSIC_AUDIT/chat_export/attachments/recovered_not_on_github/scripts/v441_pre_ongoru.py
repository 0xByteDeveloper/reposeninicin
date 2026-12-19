#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V441-PRE: ÖNCÜL ÖNGÖRÜ DOSYASI — v441u1 izi analiz edilmeden ÖNCE (Y398).
V440'tan devralınan kanıtlanmış yapı:
  - b162-b172 ON BİR blok üç-eksen TAM (tek koşu rekoru) · b172 komiti
    @115.746.093 → b173 yürüyüşü = 115.785.587 (zincir +39.494);
  - b173 B'si v440u1 izinde ÜRETİLDİ (@115.743.333 — yürüyüş_b172 − 1.107):
    0x3d533c95;
  - b173 yürüyüşü v440u1 bütçesinin 19.561 komut ötesinde — gövde HENÜZ
    bilinmiyor (komit öngörüsü yok; TABAN öngörüsü var).
  - Y-köprüsü: B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7));
  - p/q yasaları (V438-2): w = ~(P|Q) · P⊥Q · ~w = P+Q · sahneleme =
    yürüyüş − 4.590 · P←0x1057cd42 / Q←0x10b44d93 dedicated röleleri.
BU BETİK v440u1 izinden w_b172'yi (shld) çıkarır, Y407 yörünge çözümüyle
çapraz doğrular ve v441u1 için ÖNCÜLLERİ zaman damgalı yazar:
  1) b173 yürüyüş-başı = #115.785.587 (zincir +39.494);
  2) b173 TABAN = 0x10000000 | (A_b173 ⊕ B_b173) → ALTINCI koşu-öncesi
     taban öngörüsü (b148, b152, b156, b160, b163, b173);
  3) b173-b180 A-çizelge değerleri (statik okuma);
  4) b173 komit denklemi koşu-öncesi bilinemez (gövde izlenecek — Y405
     ufuk sınırının yeni tipi: yürüyüş de ötesinde);
  5) b174 TABAN koşu-öncesi bilinemez (B_b174 v441u1'in kendi izinde).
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
    r &= 31
    return ((x << r) | (x >> (32 - r))) & M32


TABLO_B120 = 0x1074848f


def cizelge(blok):
    ad = TABLO_B120 + 12 * (blok - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    return ad, a, x, y


# ---- 1) v440u1 izinden b172 penceresi: shld (w) + B_b173 ----
B172_YUR = 115_744_440
PENCERE = (B172_YUR - 160_000, B172_YUR + 20_000)
b_site, shld_site = [], []
with gzip.open(f'{W}/v440u1_tamiz.txt.gz', 'rt') as f:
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
print(f'pencere: {len(b_site)} B-site · {len(shld_site)} shld '
      f'({time.time()-t0:.0f} sn)')

q_deger = p_deger = None
b_olaylar = []
for n, eip, eax, ecx in b_site:
    if eip == 0x1055ec85:
        q_deger = ecx
    if eip == 0x1055ec8b:
        p_deger = eax
    if eip == 0x1055ec93:
        if p_deger is not None and q_deger is not None:
            b_olaylar.append({'insn': n, 'B': eax,
                              'xnor': eax == (~(p_deger & q_deger)) & M32})
aday_b = [e for e in b_olaylar if B172_YUR - 1500 < e['insn'] <= B172_YUR - 500]
B_B173 = aday_b[-1]['B'] if aday_b else None
print(f"B_b173 = {B_B173:#010x} @({aday_b[-1]['insn']:,}) "
      f"{'✓' if aday_b and aday_b[-1]['xnor'] else '?'}")

# ---- 2) w_b172: Y-köprüsünü sağlayan shld + Y407 yörünge çözümü ----
_, A172, X172, Y172 = cizelge(172)


def w_coz_dan(Dl, r):
    w = [None] * 32
    for b0 in range(32):
        if w[b0] is not None:
            continue
        w[b0] = 0
        b = b0
        while True:
            nb = (b + r) % 32
            val = w[b] ^ ((Dl >> nb) & 1)
            if w[nb] is None:
                w[nb] = val
                b = nb
            else:
                if w[nb] != val:
                    return None
                break
    return sum(w[b] << b for b in range(32))


w_aday = None
if B_B173 is not None:
    for n, w, r in shld_site:
        if (Y172 ^ w ^ rol(w, r)) & M32 == B_B173:
            w_aday = {'insn': n, 'w': w, 'r': r}
            break
D_hedef = (B_B173 ^ Y172) & M32 if B_B173 is not None else None
w_yorunge = None
if D_hedef is not None:
    cozum = w_coz_dan(D_hedef, 7)
    if cozum is not None and (cozum ^ rol(cozum, 7)) & M32 == D_hedef:
        w_yorunge = {'r': 7, 'w_cozum': cozum,
                     'aday_ile_uyum': w_aday is not None
                     and cozum in (w_aday['w'], w_aday['w'] ^ M32)}
print(f"w_b172: shld-aday "
      f"{('#' + format(w_aday['w'], '08x') + ' r=' + str(w_aday['r']) + ' @' + format(w_aday['insn'], ',')) if w_aday else 'YOK'}"
      f" · Y407-çözüm {('#' + format(w_yorunge['w_cozum'], '08x')) if w_yorunge else 'YOK'}"
      f" · çifte-yol uyum: {w_yorunge['aday_ile_uyum'] if w_yorunge else '?'}")

# ---- 3) b173 gövde bilinmiyor — crc öngörüsü koşu-SONRASI ----
b173_crc_not = 'gövde v441u1 izinde okunacak — Y405 yeni ufuk tipi'

# ---- 4) b173 TABAN öngörüsü ----
_, A173, X173, Y173 = cizelge(173)
TABAN_B173 = None
if B_B173 is not None:
    TABAN_B173 = 0x10000000 | (A173 ^ B_B173)
    print(f'b173 TABAN öngörüsü: A={A173:#010x} ⊕ B={B_B173:#010x} → '
          f'TABAN={TABAN_B173:#010x}')

cizelge_ileri = {}
for blok in range(173, 181):
    ad, a, x, y = cizelge(blok)
    cizelge_ileri[blok] = {'adres': hex(ad), 'A': f'0x{a:08x}',
                           'X': f'0x{x:08x}', 'Y': f'0x{y:08x}'}

SONUC = {
    'yazim_zamani': time.strftime('%Y-%m-%d %H:%M:%S'),
    'epok': time.time(),
    'disiplin': 'Y398 — v441u1 izi OKUNMADAN yazıldı (v440u1 izi okundu)',
    'temel_kayitlar': {
        'b172_komit': 115_746_093, 'b173_yuruyus_ongoru': 115_785_587,
        'b172_cizelge': {'A': hex(A172), 'X': hex(X172), 'Y': hex(Y172)},
        'b173_B_uretim': {'insn': aday_b[-1]['insn'] if aday_b else None,
                          'B': hex(B_B173) if B_B173 is not None else None},
        'w_b172_uretim': ({'kaynak': 'shld @0x1061be48', 'w': hex(w_aday['w']),
                           'r': w_aday['r'], 'insn': w_aday['insn']}
                          if w_aday else None),
        'y407_cozum': ({'w': hex(w_yorunge['w_cozum']), 'r': 7,
                        'aday_ile_uyum': w_yorunge['aday_ile_uyum']}
                       if w_yorunge else None),
    },
    'ongoruler': {
        'b173_yuruyus_basi': 115_785_587,
        'b173_taban_ongoru': f'0x{TABAN_B173:08x}' if TABAN_B173 else None,
        'b173_taban_hesap': f'A(çizelge)={A173:#010x} ⊕ B(v440u1 izinden)='
                            f'{B_B173:#010x}' if B_B173 else None,
        'b173_komit_not': b173_crc_not,
        'b174_not': 'koşu-öncesi bilinemez — B_b174 v441u1 izinde üretilir '
                    '(Y405 ufuk sınırı)',
        'cizelge_ileri_b173_b180': cizelge_ileri,
        'y_kopru': 'B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)) — V436-2c/d + V438 PRE',
        'pq_yasalari': 'w = ~(P|Q) · P⊥Q · ~w = P+Q · sahneleme=yürüyüş−4590 '
                       '· Q≤gövde (V440-2: 17/17)',
        'on_besinci_capa': 'v441u1 [101.0M,115.766.026) ⊇ v440u1 tamamı — '
                           '14.766.026 satır',
        'butce_v441': 117_219_784,
        'butce_gerekce': 'Y385/Y395: b173 yürüyüşü 115.785.587 + b173 komiti '
                         'en kötü (rekor gövde 86.512): 117.169.784 + pay '
                         '50.000',
    },
    'kaynak_sha_dll': hashlib.sha256(D).hexdigest(),
}
json.dump(SONUC, open(f'{W}/v441_pre_ongoru.json', 'w'), indent=1)
print(f'→ v441_pre_ongoru.json (Y398 — koşu-öncesi, zaman damgalı, '
      f'{time.time()-t0:.0f} sn)')
