#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V424-1b: 96M İZ ZEMİN TESTİ — b84-b100 commit'lerinin iz gerçekliği.

v424u1 koşusu (bütçe 97.1M, iz #1'den) bittiğinde çalışır. Kanıt katmanları:
  A. DETERMİNİZM: v424u1 izinin ilk 31.999.999 satırı, v423u1 32M iziyle
     bayt-bayt (cmp) — yeniden birleştirilen /tmp/v423u1_tamiz.txt.
  B. TEK GEÇİŞ TARAMA: 97.1M satır — commit (cur EIP 0x106141e9 → nxt ECX),
     ffbc (cur EIP 0x105df782), yürüyüş-başları (EIP 0x10721d6d, ≥1.000
     talimat sessizlik kuralı — 1d deseni), satır sayısı.
  C. GÜNLÜK ÇAPALARI: v424u1 yazma/okuma günlüklerinin ≤#29.361.758
     kesimi, v423u1 TAM günlükleriyle (163.159 / 156.628) birebir —
     yazma-olay düzeyi determinizm (Y349 saha doğrulaması: bu koşunun
     olay_yazma'sı YAMALI kodla yazıldı → TAM beklenir).
  D. ZEMİN TESTİ: izden çıkan commit tablosu ↔ v422_3b (b29-b65, 37) +
     v423_1e (b66-b100, 35) — insn+crc sıfır fark; b101+ KEŞFİ (yeni
     bölgeler: taban/boyut yürüyüş-başlarından, statik crc_aile kanıtı).
  E. rdtsc determinizm (7 site / 30 okuma zemin) + sonlanma sayısı
     (seri: 4M→16 · 8M→28 · 16M→65 · 32M→83 · 96M→?).
"""
import json
import struct
import subprocess
import sys
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ96 = f'{W}/v424u1_tamiz.txt'
IZ32 = '/tmp/v423u1_tamiz.txt'
M32 = 0xFFFFFFFF

COMMIT_CRC_EIP = 0x106141e9
COMMIT_FFBC_EIP = 0x105df782
DONGU_A = 0x10721d6d
KOPYA_SINIRI = 31_999_999     # v423u1 satır sayısı

t0 = time.time()
SONUC = {}

# ---- A) ilk 32M satır: bayt-bayt cmp ----
# /tmp/v423u1_tamiz.txt (2.7GB) disk'e yazılmaz — 4 parça gzip akışı
# süreç-ikamesiyle cmp'e beslenir (V424 disk disiplini; parçalar 2a
# günlüğüyle bayt-bayt doğrulandı: 56402385/56316497/54309047/54687964).
PARCALAR = ' '.join(f'/tmp/v423u1_tamiz.p{i}.txt.gz' for i in (1, 2, 3, 4))
r = subprocess.run(['bash', '-c',
                    f'head -n {KOPYA_SINIRI} {IZ96} | cmp - <(cat {PARCALAR} | gunzip); '
                    f'echo CMP_RC=$?'],
                   capture_output=True, text=True)
cmp_rc = None
for line in r.stdout.splitlines():
    if line.startswith('CMP_RC='):
        cmp_rc = int(line.split('=')[1])
det_birebir = (cmp_rc == 0)
SONUC['determinizm_32m'] = {'cmp_rc': cmp_rc, 'birebir': det_birebir}
print(f'A) ilk 32M satır cmp: rc={cmp_rc} → '
      f'{"BİREBİR" if det_birebir else "FARK VAR"} '
      f'({r.stdout.splitlines()[0][:80] if not det_birebir else ""})')

# ---- B) tek geçiş tarama ----
commitler = []       # (insn, crc)
ffbc = []            # insn
yuruyus = []         # (insn, eax_taban, edx_boyut)
son_dongu_a = None
satir = 0
son_eip = None
with open(IZ96) as f:
    for line in f:
        satir += 1
        p = line.split()
        if len(p) != 10:
            continue
        eip = int(p[1], 16)
        # V424-1b KOORDİNAT DÜZELTMESİ: konumlar SATIR değil h.insn —
        # iz yalnız 32-bit tarafı yazar; HG (Heaven's Gate) 64-bit talimatlar
        # (kopru/gz) h.insn'e eklenir ama izde satır üretmez. b84 aralığında
        # (#29.32M-#91.94M) 35.552.153 HG talimatı var → satır/h.insn farkı.
        # Konum = p[0] (h.insn) − 1 (commit/ffbc talimatının kendisi).
        if son_eip == COMMIT_CRC_EIP:
            # bu satır = commit talimatı SONRASI durum; p[4] → ECX = crc
            commitler.append((int(p[0]) - 1, int(p[4], 16)))
        elif son_eip == COMMIT_FFBC_EIP:
            ffbc.append(int(p[0]) - 1)
        if eip == DONGU_A:
            if son_dongu_a is None or (int(p[0]) - 1) - son_dongu_a > 1_000:
                yuruyus.append((int(p[0]), int(p[2], 16), int(p[5], 16)))
            son_dongu_a = int(p[0]) - 1
        son_eip = eip
SONUC['iz'] = {'satir': satir, 'commit': len(commitler), 'ffbc': len(ffbc),
               'yuruyus_basi': len(yuruyus),
               'commit_listesi': commitler, 'ffbc_listesi': ffbc,
               'yuruyus_listesi': yuruyus}
print(f'B) tarama: {satir:,} satır · {len(commitler)} commit · '
      f'{len(ffbc)} ffbc · {len(yuruyus)} yürüyüş-başı · '
      f'{time.time()-t0:.0f} sn')

# ---- C) günlük çapaları ----
y96 = json.load(open(f'{W}/v424u1_son_yazma.json'))
o96 = json.load(open(f'{W}/v424u1_son_okuma.json'))
y32 = json.load(open(f'{W}/v423u1_son_yazma.json'))
o32 = json.load(open(f'{W}/v423u1_son_okuma.json'))
# v423u1 kapsamı: son olay #29.361.758 — v424u1'in aynı aralık kesiti
y96_kesit = [e for e in y96 if e[0] <= 29_361_758]
o96_kesit = o96[:len(o32)] if len(o96) >= len(o32) else o96
y_eslesti = (y96_kesit == y32)
o_eslesti = (o96[:len(o32)] == o32)
SONUC['guncel_capa'] = {
    'yazma_birebir': y_eslesti,
    'yazma_kesit': len(y96_kesit), 'yazma_32m': len(y32),
    'yazma_yeni': len(y96) - len(y96_kesit),
    'okuma_birebir': o_eslesti,
    'okuma_96m': len(o96), 'okuma_32m': len(o32)}
print(f'C) günlük çapaları: yazma {len(y96_kesit):,}/{len(y32):,} '
      f'{"BİREBİR" if y_eslesti else "FARK"} (yeni +{len(y96)-len(y96_kesit)}) · '
      f'okuma {len(o96)}/{len(o32)} '
      f'{"BİREBİR" if o_eslesti else "FARK"}')

# ---- D) zemin testi: iz tablosu ↔ 3b (29-65) + 1e (66-100) ----
# iz tablosundaki commit dizisi: bölge numaraları 29'dan başlar (ilk commit)
# — 1-28 bölgesi M1 mimarisi öncesi (ayrı faz); commitler dizisi
# bölge_29 + 30_plus ile hizalanır.
t3b = json.load(open(f'{W}/v422_3b_bolge30_63.json'))
tablo_3b = [(t3b['bolge29']['commit_insn'], int(t3b['bolge29']['crc'], 16))]
tablo_3b += [(b['commit_insn'], int(b['crc'], 16))
             for b in t3b['bolge30_plus']]
tablo_1e = json.load(open(f'{W}/v423_1e_statik_kanit_85_100.json'))
tablo_1e_66_100 = [(b['commit_insn'], int(b['crc'], 16))
                   for b in tablo_1e]          # 35: b66-b100
tablo_66 = tablo_3b + tablo_1e_66_100         # 72: b29-b100

# hizalama (V424-1b düzeltmesi): iz commit dizisi = [öncül-faz (b1-b28)]
# + [b29-b100 (72)] + [b101+]. Önceki seriler (4M→16 · 8M→28 · 16M→65 ·
# 32M→83) öncül fazı sayıyordu; ilk yazımda iz[0] b29 sanıldı → kayma.
# Düzeltme: tablo_66[0] (b29) izde aranır; iz[i:i+72]==tablo doğrulanır.
k0 = None
for i, c in enumerate(commitler):
    if c == tablo_66[0] and commitler[i:i + len(tablo_66)] == tablo_66:
        k0 = i
        break
if k0 is None:
    for i, c in enumerate(commitler):   # tolerans: yalnız konum eşleşmesi
        if c == tablo_66[0]:
            k0 = i
            break
oncul = list(commitler[:k0]) if k0 is not None else []
iz_tablo = list(commitler[k0:k0 + len(tablo_66)]) if k0 is not None else []
zemin_eslesti = (iz_tablo == tablo_66)
karsilastirma = []
for i in range(max(len(iz_tablo), len(tablo_66))):
    izc = iz_tablo[i] if i < len(iz_tablo) else (None, None)
    tb = tablo_66[i] if i < len(tablo_66) else (None, None)
    karsilastirma.append({'bolge': 29 + i, 'iz': izc, 'tablo': tb,
                          'eslesti': izc == tb})
hatali = [k for k in karsilastirma if not k['eslesti']]
SONUC['zemin_testi'] = {
    'b29_b100_beklenen': len(tablo_66),
    'izden_eslesen': len(iz_tablo),
    'hizalama_indisi': k0,
    'oncul_faz': {'commit_sayisi': len(oncul), 'commitler': oncul},
    'hepsi_eslesti': zemin_eslesti and len(iz_tablo) >= len(tablo_66),
    'hatalar': hatali[:10]}
print(f'D) zemin: hizalama i={k0} (öncül faz {len(oncul)} commit) · '
      f'b29-b100 tablo {len(tablo_66)} · izden {len(iz_tablo)} · '
      f'{"TÜMÜ EŞLEŞTİ" if zemin_eslesti else "FARK"}')
for k in hatali[:6]:
    print('   ✗', k['bolge'], 'iz:', k['iz'], 'tablo:', k['tablo'])

# ---- b101+ keşfi: hizalama sonrası commitler + yürüyüş-başı taban/boyut ----
KESIT = (k0 if k0 is not None else 0) + len(tablo_66)
yeni_commitler = list(commitler[KESIT:])
yeni_ffbc = list(ffbc[KESIT:])
# yürüyüş-başı listesi: b66 yürüyüşü = listede b65'in commit'inden sonra
# gelen ilk giriş... 1d deseni: [0]=b66 ORTA-yürüyüş, [1:]=b67+.
# Burada iz #1'den: ilk yürüyüş-başı b29'dan önce (b1-28 fazı ayrı) —
# hizalama: yürüyüşlerin b29+ eşleşmesi tablo uzunluğuyla yapılır.
yeni_yuruyusler = []
if len(yeni_commitler):
    # yeni bölgelerin yürüyüş-başları: son tablo yürüyüşünden sonrakiler
    kesit_idx = len(yeni_commitler) + len(tablo_66)   # tablo bölge sayısı
    # yürüyüş listesinde b66+ için 1d deseni: b(k) yürüyüşü, b(k-1)
    # commit'inden sonraki ilk giriş
    son_tablo_commit = tablo_66[-1][0] if tablo_66 else 0
    adaylar = [y for y in yuruyus if y[0] > son_tablo_commit]
    for k, (ci, crc) in enumerate(yeni_commitler):
        onceki_commit = yeni_commitler[k - 1][0] if k else son_tablo_commit
        y_basi = [y for y in adaylar if onceki_commit < y[0] <= ci]
        yeni_yuruyusler.append({'bolge': 101 + k, 'commit_insn': ci,
                                'crc': hex(crc),
                                'yuruyus_basi': y_basi[0] if y_basi else None})

# statik crc_aile — yeni bölgeler için
D = open('/home/z/my-project/work/binaries/'
         'metin2-mobware-v3.UNPACKED.dll', 'rb').read()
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
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF


for k, y in enumerate(yeni_yuruyusler):
    if y['yuruyus_basi']:
        _, taban, boyut = y['yuruyus_basi']
        statik = crc_aile(oku(taban, boyut))
        y['taban'] = hex(taban)
        y['boyut'] = boyut
        y['statik_crc'] = hex(statik)
        y['statik_eslesti'] = (statik == int(y['crc'], 16))
SONUC['b101_keşfi'] = {'yeni_commit': yeni_commitler,
                       'yeni_ffbc': yeni_ffbc,
                       'bolgeler': yeni_yuruyusler}
print(f'D+) b101+ keşfi: {len(yeni_commitler)} yeni commit')
for y in yeni_yuruyusler[:8]:
    print(f"   b{y['bolge']} @{y['commit_insn']:,} crc {y['crc']} "
          f"taban {y.get('taban')} boyut {y.get('boyut')} "
          f"statik {y.get('statik_crc')} "
          f"{'✓' if y.get('statik_eslesti') else '?'}")

# ---- E) rdtsc + sonlanma ----
try:
    rt96 = json.load(open(f'{W}/v424u1_rdtsc.json'))
    rt32 = json.load(open(f'{W}/v423u1_rdtsc.json'))
    rdtsc_eslesti = rt96 == rt32
    SONUC['rdtsc'] = {'adet_96m': len(rt96), 'adet_32m': len(rt32),
                      'birebir': rdtsc_eslesti}
    print(f'E) rdtsc: 96M {len(rt96)} · 32M {len(rt32)} · '
          f'{"BİREBİR" if rdtsc_eslesti else "FARK"}')
except FileNotFoundError as e:
    print('E) rdtsc:', e)

sonlanma = len(commitler)
SONUC['sonlanma'] = {'bolge_sayisi': sonlanma,
                     'seri': '4M→16 · 8M→28 · 16M→65 · 32M→83 · 97M→'
                             + str(sonlanma),
                     'b101_beklenti': '~#95.06M',
                     'yeni_commit_insn': [c[0] for c in yeni_commitler]}
print(f'E) sonlanma: {sonlanma} commit (b101 beklenti ~#95.06M; '
      f'yeni {len(yeni_commitler)} adet)')

json.dump(SONUC, open(f'{W}/v424_1b_zemin_testi.json', 'w'), indent=1)
print(f'→ v424_1b_zemin_testi.json ({time.time()-t0:.0f} sn)')
