#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V443-PRE: ÖNCÜL ÖNGÖRÜ DOSYASI — v443u1 izi analiz edilmeden ÖNCE (Y398).
V442'den devralınan kanıtlanmış yapı:
  - b179-b192 ON DÖRT blok üç-eksen TAM (yasa 192/192 · denklem 112/112 ·
    zincir 85/85) · b193 yürüyüşü @119.341.471 görüldü (taban 0x105a06ac ·
    zincir +0 · gövde 29.110) — komit bütçe dışı;
  - b193 B'si v442u1 izinde ÜRETİLDİ (@119.340.364): 0x1757ae0c;
  - w_b193 = Y407 yörünge çözümüyle çapraz doğrulanacak;
  - Q KAPALI FORMÜLÜ (V442-2): Q = gövde & ~in1 · in2 = ~gövde ·
    in1 = P|δ · δ⊆gövde · P∩gövde=0 (13/13).
BU BETİK v442u1 izinden (gz) b193 penceresini çıkarır ve v443u1 için
ÖNCÜLLERİ zaman damgalı yazar:
  1) b193 KOMİT ÖNGÖRÜSÜ: #119.807.236 + crc 0x4478552e — SEKİZİNCİ tur;
  2) b194 TABAN = 0x10605e38 (SEKİZİNCİ koşu-öncesi taban);
  3) b194 yürüyüş-başı = #119.846.730 (zincir +39.494);
  4) b194-b204 A-çizelge değerleri;
  5) ON YEDİNCİ tam-band çapası: v443u1 ⊇ v442u1 (18.780.000 satır).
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


# ---- 1) v442u1 izinden (gz) b193 penceresi: shld (w) + B_b194 ----
B193_YUR = 119_341_471
B193_TABAN = 0x105a06ac
B193_GOVDE = 29_110
PENCERE = (B193_YUR - 160_000, B193_YUR + 20_000)
b_site, shld_site = [], []
with gzip.open(f'{W}/v442u1_tamiz.txt.gz', 'rt') as f:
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
aday_b = [e for e in b_olaylar if B193_YUR - 1500 < e['insn'] <= B193_YUR - 500]
B_B194 = aday_b[-1]['B'] if aday_b else None
print(f"B_b194 = {B_B194:#010x} @({aday_b[-1]['insn']:,}) "
      f"{'✓' if aday_b and aday_b[-1]['xnor'] else '?'}")

# ---- 2) w_b193: Y-köprüsünü sağlayan shld + Y407 yörünge çözümü ----
_, A193, X193, Y193 = cizelge(193)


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
if B_B194 is not None:
    for n, w, r in shld_site:
        if (Y193 ^ w ^ rol(w, r)) & M32 == B_B194:
            w_aday = {'insn': n, 'w': w, 'r': r}
            break
D_hedef = (B_B194 ^ Y193) & M32 if B_B194 is not None else None
w_yorunge = None
if D_hedef is not None:
    cozum = w_coz_dan(D_hedef, 7)
    if cozum is not None and (cozum ^ rol(cozum, 7)) & M32 == D_hedef:
        w_yorunge = {'r': 7, 'w_cozum': cozum,
                     'aday_ile_uyum': w_aday is not None
                     and cozum in (w_aday['w'], w_aday['w'] ^ M32)}
print(f"w_b193: shld-aday "
      f"{('#' + format(w_aday['w'], '08x') + ' r=' + str(w_aday['r']) + ' @' + format(w_aday['insn'], ',')) if w_aday else 'YOK'}"
      f" · Y407-çözüm {('#' + format(w_yorunge['w_cozum'], '08x')) if w_yorunge else 'YOK'}"
      f" · çifte-yol uyum: {w_yorunge['aday_ile_uyum'] if w_yorunge else '?'}")

# ---- 3) b193 komit öngörüsü: denklem + statik crc ----
DENKLEM_B193 = B193_YUR + 16 * B193_GOVDE + 5
CRC_B193 = crc_aile(oku(B193_TABAN, B193_GOVDE))
print(f'b193 komit öngörüsü: @{DENKLEM_B193:,} · crc {CRC_B193:#010x}')

# ---- 4) b194 TABAN + yürüyüş öngörüsü ----
_, A194, X194, Y194 = cizelge(194)
YUR_B194 = DENKLEM_B193 + 39_494
TABAN_B194 = 0x10000000 | (A194 ^ B_B194) if B_B194 is not None else None
print(f'b194 yürüyüş öngörüsü: #{YUR_B194:,} (zincir +39.494)')
print(f'b194 TABAN öngörüsü: A={A194:#010x} ⊕ B={B_B194:#010x} → '
      f'TABAN={TABAN_B194:#010x}')

cizelge_ileri = {}
for blok in range(194, 205):
    ad, a, x, y = cizelge(blok)
    cizelge_ileri[blok] = {'adres': hex(ad), 'A': f'0x{a:08x}',
                           'X': f'0x{x:08x}', 'Y': f'0x{y:08x}'}

SONUC = {
    'yazim_zamani': time.strftime('%Y-%m-%d %H:%M:%S'),
    'epok': time.time(),
    'disiplin': 'Y398 — v443u1 izi OKUNMADAN yazıldı (v442u1 izi okundu)',
    'temel_kayitlar': {
        'b192_komit': 119_301_977, 'b193_yuruyus': 119_341_471,
        'b193_taban': hex(B193_TABAN), 'b193_govde': B193_GOVDE,
        'b193_cizelge': {'A': hex(A193), 'X': hex(X193), 'Y': hex(Y193)},
        'b194_B_uretim': {'insn': aday_b[-1]['insn'] if aday_b else None,
                          'B': hex(B_B194) if B_B194 is not None else None},
        'w_b193_uretim': ({'kaynak': 'shld @0x1061be48', 'w': hex(w_aday['w']),
                           'r': w_aday['r'], 'insn': w_aday['insn']}
                          if w_aday else None),
        'y407_cozum': ({'w': hex(w_yorunge['w_cozum']), 'r': 7,
                        'aday_ile_uyum': w_yorunge['aday_ile_uyum']}
                       if w_yorunge else None),
    },
    'ongoruler': {
        'b193_komit_insn': DENKLEM_B193,
        'b193_komit_crc': f'0x{CRC_B193:08x}',
        'b193_komit_kaynak': 'denklem (yürüyüş + 16×gövde + 5) + statik crc '
                             '(taban 0x105a06ac, gövde 29.110) — SEKİZİNCİ '
                             'tur üst üste komit ÖNCÜLÜ',
        'b194_yuruyus_basi': YUR_B194,
        'b194_taban_ongoru': f'0x{TABAN_B194:08x}' if TABAN_B194 else None,
        'b194_taban_hesap': f'A(çizelge)={A194:#010x} ⊕ B(v442u1 izinden)='
                            f'{B_B194:#010x}' if B_B194 else None,
        'cizelge_ileri_b194_b204': cizelge_ileri,
        'y_kopru': 'B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)) — V436-2c/d',
        'q_kapali_formulu': 'Q = gövde & ~in1 · in2=~gövde · in1=P|δ · '
                            'δ⊆gövde · P∩gövde=0 (V442-2: 13/13) — yeni '
                            'hipotez: Q|δ = gövde (bölüşüm — V443-2 testi)',
        'delta_kokeni_hedefi': 'in1 yazarlarının (0x10718327/0x106ba3c1 '
                               'ailesi) EDX/EAX kaynak izi — δ enjeksiyon '
                               'noktası',
        'on_yedinci_capa': 'v443u1 [101.0M, 119.78M) ⊇ v442u1 tamamı — '
                           '18.780.000 satır',
        'butce_v443': 122_700_000,
        'butce_gerekce': 'Y385/Y395: b193 komiti 119.807.236 + b194 yürüyüşü '
                         '119.846.730 + b194 komiti en kötü (rekor gövde '
                         '86.512: 121.230.927) + b195 yürüyüşü 121.270.421 '
                         '+ b195 komiti en kötü 122.654.618 + pay ~45.000',
    },
    'kaynak_sha_dll': hashlib.sha256(D).hexdigest(),
}
json.dump(SONUC, open(f'{W}/v443_pre_ongoru.json', 'w'), indent=1)
print(f'→ v443_pre_ongoru.json (Y398 — koşu-öncesi, zaman damgalı, '
      f'{time.time()-t0:.0f} sn)')
