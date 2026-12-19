#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V442-PRE: ÖNCÜL ÖNGÖRÜ DOSYASI — v442u1 izi analiz edilmeden ÖNCE (Y398).
V441'den devralınan kanıtlanmış yapı:
  - b173-b178 ALTI blok üç-eksen TAM (yasa 178/178 · denklem 98/98 ·
    zincir 70/70) · b179 yürüyüşü @117.172.117 görüldü (taban 0x106a9a48 ·
    zincir +0 · gövde 28.529) — komit bütçe dışı;
  - b179 B'si v441u1 izinde ÜRETİLDİ (@117.171.010): 0x937b73ea;
  - w_b179 = 0x220204e5 r=7 (shld @117.168.585) — Y-köprüsüyle çapraz
    doğrulandı: Y_b179(0xb07b059e) ⊕ (w ⊕ ROL(w,7)) = 0x937b73ea ✓.
BU BETİK v441u1 izinden b179 penceresini çıkarır, Y407 yörünge çözümüyle
çapraz doğrular ve v442u1 için ÖNCÜLLERİ zaman damgalı yazar:
  1) b179 KOMİT ÖNGÖRÜSÜ: #117.628.586 (denklem) + crc 0x9279017b
     (statik) — YEDİNCİ tur üst üste komit ÖNCÜLÜ (b141→b162 zinciri);
  2) b180 TABAN = 0x10b9262a (YEDİNCİ koşu-öncesi taban öngörüsü:
     b148, b152, b156, b160, b163, b173, b180);
  3) b180 yürüyüş-başı = #117.668.080 (zincir +39.494);
  4) b180-b190 A-çizelge değerleri (statik okuma);
  5) ON ALTINCI tam-band çapası: v442u1 ⊇ v441u1 (16.219.784 satır).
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


# ---- 1) v441u1 izinden b179 penceresi: shld (w) + B_b180 ----
B179_YUR = 117_172_117
B179_TABAN = 0x106a9a48
B179_GOVDE = 28_529
PENCERE = (B179_YUR - 160_000, B179_YUR + 20_000)
b_site, shld_site = [], []
with gzip.open(f'{W}/v441u1_tamiz.txt.gz', 'rt') as f:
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
aday_b = [e for e in b_olaylar if B179_YUR - 1500 < e['insn'] <= B179_YUR - 500]
B_B180 = aday_b[-1]['B'] if aday_b else None
print(f"B_b180 = {B_B180:#010x} @({aday_b[-1]['insn']:,}) "
      f"{'✓' if aday_b and aday_b[-1]['xnor'] else '?'}")

# ---- 2) w_b179: Y-köprüsünü sağlayan shld + Y407 yörünge çözümü ----
_, A179, X179, Y179 = cizelge(179)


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
if B_B180 is not None:
    for n, w, r in shld_site:
        if (Y179 ^ w ^ rol(w, r)) & M32 == B_B180:
            w_aday = {'insn': n, 'w': w, 'r': r}
            break
D_hedef = (B_B180 ^ Y179) & M32 if B_B180 is not None else None
w_yorunge = None
if D_hedef is not None:
    cozum = w_coz_dan(D_hedef, 7)
    if cozum is not None and (cozum ^ rol(cozum, 7)) & M32 == D_hedef:
        w_yorunge = {'r': 7, 'w_cozum': cozum,
                     'aday_ile_uyum': w_aday is not None
                     and cozum in (w_aday['w'], w_aday['w'] ^ M32)}
print(f"w_b179: shld-aday "
      f"{('#' + format(w_aday['w'], '08x') + ' r=' + str(w_aday['r']) + ' @' + format(w_aday['insn'], ',')) if w_aday else 'YOK'}"
      f" · Y407-çözüm {('#' + format(w_yorunge['w_cozum'], '08x')) if w_yorunge else 'YOK'}"
      f" · çifte-yol uyum: {w_yorunge['aday_ile_uyum'] if w_yorunge else '?'}")

# ---- 3) b179 komit öngörüsü: denklem + statik crc ----
DENKLEM_B179 = B179_YUR + 16 * B179_GOVDE + 5
CRC_B179 = crc_aile(oku(B179_TABAN, B179_GOVDE))
print(f'b179 komit öngörüsü: @{DENKLEM_B179:,} · crc {CRC_B179:#010x} '
      f'(denklem: yürüyüş + 16×gövde + 5)')

# ---- 4) b180 TABAN + yürüyüş öngörüsü ----
_, A180, X180, Y180 = cizelge(180)
YUR_B180 = DENKLEM_B179 + 39_494
TABAN_B180 = 0x10000000 | (A180 ^ B_B180) if B_B180 is not None else None
print(f'b180 yürüyüş öngörüsü: #{YUR_B180:,} (zincir +39.494)')
print(f'b180 TABAN öngörüsü: A={A180:#010x} ⊕ B={B_B180:#010x} → '
      f'TABAN={TABAN_B180:#010x}')

cizelge_ileri = {}
for blok in range(180, 191):
    ad, a, x, y = cizelge(blok)
    cizelge_ileri[blok] = {'adres': hex(ad), 'A': f'0x{a:08x}',
                           'X': f'0x{x:08x}', 'Y': f'0x{y:08x}'}

SONUC = {
    'yazim_zamani': time.strftime('%Y-%m-%d %H:%M:%S'),
    'epok': time.time(),
    'disiplin': 'Y398 — v442u1 izi OKUNMADAN yazıldı (v441u1 izi okundu)',
    'altyapi_notu': 'V442-0 geri kurulum: sandbox geri-dönüşümü sonrası '
                    'emülatör+DLL GitHub arşivinden kurtarıldı; duman testi '
                    'EP 0x1078777d birebir; SING kampanyası ckpt 301''den '
                    'yeniden başlatıldı',
    'temel_kayitlar': {
        'b178_komit': 117_132_623, 'b179_yuruyus': 117_172_117,
        'b179_taban': hex(B179_TABAN), 'b179_govde': B179_GOVDE,
        'b179_cizelge': {'A': hex(A179), 'X': hex(X179), 'Y': hex(Y179)},
        'b180_B_uretim': {'insn': aday_b[-1]['insn'] if aday_b else None,
                          'B': hex(B_B180) if B_B180 is not None else None},
        'w_b179_uretim': ({'kaynak': 'shld @0x1061be48', 'w': hex(w_aday['w']),
                           'r': w_aday['r'], 'insn': w_aday['insn']}
                          if w_aday else None),
        'y407_cozum': ({'w': hex(w_yorunge['w_cozum']), 'r': 7,
                        'aday_ile_uyum': w_yorunge['aday_ile_uyum']}
                       if w_yorunge else None),
    },
    'ongoruler': {
        'b179_komit_insn': DENKLEM_B179,
        'b179_komit_crc': f'0x{CRC_B180 if False else CRC_B179:08x}',
        'b179_komit_kaynak': 'denklem (yürüyüş + 16×gövde + 5) + statik crc '
                             '(taban 0x106a9a48, gövde 28.529) — YEDİNCİ tur '
                             'üst üste komit ÖNCÜLÜ',
        'b180_yuruyus_basi': YUR_B180,
        'b180_taban_ongoru': f'0x{TABAN_B180:08x}' if TABAN_B180 else None,
        'b180_taban_hesap': f'A(çizelge)={A180:#010x} ⊕ B(v441u1 izinden)='
                            f'{B_B180:#010x}' if B_B180 else None,
        'b180_not': 'b180 komiti v442u1''in kendi izinde (gövde koşuda '
                    'okunacak — Y405 ufuk sınırı); b181 yürüyüşü öngörüsü '
                    'komit denkleminden sonra kesinleşir',
        'cizelge_ileri_b180_b190': cizelge_ileri,
        'y_kopru': 'B_{k+1} = Y_k ⊕ (w_k ⊕ ROL(w_k,7)) — V436-2c/d + V438 PRE',
        'pq_yasalari': 'w = ~(P|Q) · P⊥Q · ~w = P+Q · sahneleme=yürüyüş−4590 '
                       '· Q≤gövde (V441-2: 23/23)',
        'q_girdi_zinciri_hedefi': 'Q-üretim bölgesi 0x10be9651-69 '
                                  '(mov ecx,[ebp] → xor/shr/sar → mov '
                                  'eax,[ebp+4]) — v442u1 izinde girdi izi',
        'on_altinci_capa': 'v442u1 [101.0M, 117.219.784) ⊇ v441u1 tamamı — '
                           '16.219.784 satır',
        'butce_v442': 119_780_000,
        'butce_gerekce': 'Y385/Y395: b179 komiti 117.628.586 + b180 yürüyüşü '
                         '117.668.080 + b180 komiti en kötü (rekor gövde '
                         '86.512: 119.052.277) + b181 yürüyüşü 119.091.771 '
                         '+ b181 komiti en kötü 119.731.776 + pay ~48.000',
    },
    'kaynak_sha_dll': hashlib.sha256(D).hexdigest(),
}
json.dump(SONUC, open(f'{W}/v442_pre_ongoru.json', 'w'), indent=1)
print(f'→ v442_pre_ongoru.json (Y398 — koşu-öncesi, zaman damgalı, '
      f'{time.time()-t0:.0f} sn)')
