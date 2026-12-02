#!/usr/bin/env python3
"""V380 Analiz A6: bayt-adımı ATLAMA mekanizması.
7 handler'da W_b'siz ziyaretler var. Ne zaman/atlanıyor? Ring'de o ziyaretlerin kodunu dump et.
Hipotezler: (a) faz-geçişi ziyareti, (b) opcode-koşullu dal, (c) farklı giriş noktası.
"""
import re, json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'

def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
ridx = {n: i for i, (n, a, t) in enumerate(ring)}
kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))

def faz(r):
    n, eip, ebx, esi, ebp = r
    if 128_056_200 <= n <= 128_067_000 and 0x10615b00 <= esi <= 0x10616000:
        return 'slot'
    if n > 128_067_000:
        return 'son'
    return 'bytecode'

ziyaretler = []
for r in kl:
    n, eip, ebx, esi, ebp = r
    if ziyaretler and ziyaretler[-1][0] == ebp and n - ziyaretler[-1][2][-1][2] < 200:
        ziyaretler[-1][2].append((eip, esi, n))
    else:
        ziyaretler.append((ebp, faz(r), [(eip, esi, n)]))

# 8 çakışan handler'ın ziyaretlerini detayla
hedefler = [0x105c762d, 0x105e2c0e, 0x106d21ec, 0x10734ffa, 0x1073c4e2, 0x107800ac, 0x10bca97f, 0x10bdaf6e]
for h in hedefler:
    zs = [z for z in ziyaretler if z[0] == h]
    print(f"\n=== handler {h:#x}: {len(zs)} ziyaret ===")
    for ebp, f, wr in zs:
        print(f"   faz={f} #{wr[0][2]:,}→#{wr[-1][2]:,}  yazarlar: {[(hex(w[0]), hex(w[1])) for w in wr]}")

# handler 0x107800ac'nin W_b'siz ziyaretinin ring kodu
print(f"\n\n########## RING DUMP: 0x107800ac W_b'siz ziyaret ##########")
zs = [z for z in ziyaretler if z[0] == 0x107800ac]
# W_b'li ziyaretin yazarları: 0x107800e9 (bayt), 0x10764ea5 (dword)
wb_siz = [z for z in zs if len(z[2]) == 1]
wb_li = [z for z in zs if len(z[2]) == 2]
if wb_siz:
    z = wb_siz[0]
    n_ilk = z[2][0][2]
    i0 = ridx[n_ilk]
    # ziyaretten ~60 talimat geriye (handler girişini yakalamak için)
    print(f"W_b'siz ziyaret: yazar #{n_ilk:,} {z[2][0][0]:#x}")
    for j in range(max(0, i0 - 60), min(len(ring), i0 + 6)):
        n, a, t = ring[j]
        isaret = ''
        if a == 0x107800ac: isaret = '  <<< HANDLER GİRİŞİ'
        if j == i0: isaret = '  <<< YAZAR (dword)'
        if a == 0x107800e9: isaret = '  <<< (bayt yazarı burada mı?)'
        if re.match(r'j', t): isaret += f'  [DALLANMA]'
        print(f"  #{n:,} {a:#x}: {t}{isaret}")

# karşılaştırma: W_b'li ziyaretin başı
if wb_li:
    z = wb_li[0]
    n_ilk = z[2][0][2]
    i0 = ridx[n_ilk]
    print(f"\n########## RING DUMP: 0x107800ac W_b'Lİ ziyaret (ilk 35) ##########")
    print(f"W_b'li ziyaret: yazar #{n_ilk:,} {z[2][0][0]:#x}")
    for j in range(max(0, i0 - 35), min(len(ring), i0 + 4)):
        n, a, t = ring[j]
        isaret = ''
        if a == 0x107800ac: isaret = '  <<< HANDLER GİRİŞİ'
        if j == i0: isaret = '  <<< YAZAR (bayt)'
        if re.match(r'j[a-z]+', t): isaret += f'  [DALLANMA]'
        print(f"  #{n:,} {a:#x}: {t}{isaret}")
