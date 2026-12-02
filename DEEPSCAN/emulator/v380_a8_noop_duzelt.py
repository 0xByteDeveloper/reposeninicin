#!/usr/bin/env python3
"""V380 Analiz A8: no-op düzeltme (+4) + bytecode fazı handler kodu dump.
1) slot no-op: bayt adresi = W_d_ESI + 4 (pre-dec: bayt okuma ESI-1'de değil, sub-sonrası ESI'de!)
   DÜZELTME: bayt adımı sub esi,1 SONRA okur → okuma adresi ESI_old-1; W_d ESI = ESI_old-5 → bayt = W_d_ESI+4
2) bytecode fazı: ilk ziyaretlerin glue'unu dump et (şekil kataloğu için)
"""
import re, json, struct
from collections import Counter

WORK = '/home/z/my-project/work'
BASE = 0x10000000

img = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
e = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e+6:e+8])[0]; opts = struct.unpack('<H', img[e+20:e+22])[0]
so = e + 24 + opts
bol = []
for i in range(nsec):
    s = img[so+40*i:so+40*i+40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24]); bol.append((va, vs, ra, rs))
def bayt(adres):
    rva = adres - BASE
    for va, vs, ra, rs in bol:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if d < rs: return img[ra+d]
    return None

def rol8(x, n):
    n %= 8
    return ((x << n) | (x >> (8 - n))) & 0xFF

kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
idx_by_insn = {r[0]: i for i, r in enumerate(kl)}

def faz(r):
    n, eip, ebx, esi, ebp = r
    if 128_056_200 <= n <= 128_067_000 and 0x10615b00 <= esi <= 0x10616000:
        return 'slot'
    if n > 128_067_000: return 'son'
    return 'bytecode'

ziyaretler = []
for r in kl:
    n, eip, ebx, esi, ebp = r
    if ziyaretler and ziyaretler[-1][0] == ebp and n - ziyaretler[-1][2][-1][2] < 200:
        ziyaretler[-1][2].append((eip, esi, n, ebx))
    else:
        ziyaretler.append((ebp, faz(r), [(eip, esi, n, ebx)]))

h_cift = {}
for ebp, f, wr in ziyaretler:
    if len(wr) == 2:
        h_cift[ebp] = (wr[0][0], wr[1][0])

# ---- DÜZELTİLMİŞ no-op kontrolü ----
print("=== NO-OP KONTROL (düzeltilmiş adreslerle) ===")
noop_ok, noop_toplam = 0, 0
for ebp, f, wr in ziyaretler:
    if ebp in h_cift and len(wr) == 1:
        i = idx_by_insn[wr[0][2]]
        onceki = kl[i-1]
        bl = onceki[2] & 0xFF
        esi_wd = wr[0][1]
        if f == 'slot':
            esi_byte = esi_wd + 4    # DÜZELTME: pre-dec → bayt okuma W_d_ESI+4'te
            isaret_yonu = 'slot'
        else:
            esi_byte = esi_wd - 5    # bytecode: post-inc → W_b kaydı ESI_b+1, W_d kaydı ESI_d+4, ESI_d=ESI_b+1 → ESI_b = W_d_ESI-5
        c0 = bayt(esi_byte)
        noop_toplam += 1
        # boru: xor cl,bl; rol 1; inc; not; dec; (rol al,cl); rol cl,1
        c1 = c0 ^ bl
        c2 = rol8(c1, 1)
        c3 = (c2 + 1) & 0xFF
        c4 = (~c3) & 0xFF
        c5 = (c4 - 1) & 0xFF
        c6 = rol8(c5, 1)
        eslesme = (c6 == 0)
        print(f"  handler {ebp:#x} faz={f} #{wr[0][2]:,}: bayt[{esi_byte:#x}]={c0:#04x} bl={bl:#04x} → cl_final={c6:#04x} no-op={eslesme}")
        if eslesme: noop_ok += 1
print(f"no-op doğrulama: {noop_ok}/{noop_toplam}")

# ---- bayt boru formülünün TAM doğrulaması: tüm W_b'li ziyaretlerde bl_yeni öngörüsü ----
print("\n=== BAYT BORU FORMÜLİ TAM TEST (tüm 2-yazarlı ziyaretler) ===")
ok, toplam, uyusmaz = 0, 0, 0
for ebp, f, wr in ziyaretler:
    if len(wr) == 2:
        (wb_eip, wb_esi, wb_insn, wb_yeniebx), (wd_eip, wd_esi, wd_insn, wd_yeniebx) = wr
        i = idx_by_insn[wb_insn]
        onceki = kl[i-1]
        bl = onceki[2] & 0xFF
        if f == 'slot':
            c0 = bayt(wb_esi)          # slot: yüklemesi esi_log'da (V379 kuralı)
        else:
            c0 = bayt(wb_esi - 1)      # bytecode: yüklemesi esi_log-1'de
        c1 = c0 ^ bl
        c6 = rol8(((~(((rol8(c1,1) + 1) & 0xFF)) & 0xFF) - 1) & 0xFF, 1)
        bl_yeni = bl ^ c6
        gercek = wb_yeniebx & 0xFF
        toplam += 1
        if bl_yeni == gercek: ok += 1
        elif uyusmaz < 6:
            uyusmaz += 1
            print(f"  UYUŞMAZLIK: handler {ebp:#x} faz={f} #{wb_insn:,}: öngörü bl={bl_yeni:#04x} gerçek={gercek:#04x} (c0={c0:#04x} bl={bl:#04x})")
print(f"bayt boru formülü: {ok}/{toplam} W_b ziyaretinde bl_yeni birebir")

# ---- bytecode fazı handler glue dump (ilk 2-writer ziyaret) ----
def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
ridx = {n: i for i, (n, a, t) in enumerate(ring)}
bc = [z for z in ziyaretler if z[1] == 'bytecode' and len(z[2]) == 2]
z = bc[1]   # ilk ziyaretin girişi ring başına yakın olabilir, ikinciyi al
ebp_h, f, wr = z
n_ilk = wr[0][2]
i0 = ridx[n_ilk]
print(f"\n=== BYTECODE FAZI HANDLER DUMP: {ebp_h:#x} (ziyaret #{n_ilk:,}) ===")
print(f"yazarlar: W_b={wr[0][0]:#x} ESI={wr[0][1]:#x} / W_d={wr[1][0]:#x} ESI={wr[1][1]:#x}")
for j in range(max(0, i0 - 55), min(len(ring), ridx[wr[1][2]] + 8)):
    n, a, t = ring[j]
    isaret = ''
    if a == ebp_h: isaret += '  <<< HANDLER GİRİŞİ'
    if j == i0: isaret += '  <<< W_b (bayt)'
    if j == ridx[wr[1][2]]: isaret += '  <<< W_d (dword)'
    if re.match(r'j', t): isaret += '  [DALLANMA]'
    print(f"  #{n:,} {a:#x}: {t}{isaret}")
