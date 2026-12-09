#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V444-1: FAZ-UZATMA TESTİ — determinizm öngörüleri + 124,8M sonrası keşif.
v444u1 koşusu (bütçe 130M; iz #101,0M'den — ~26-29M satır).
Öngörüler (v444_pre_ongoru.json — Y422, koşu-öncesi):
  - ON SEKİZİNCİ tam-band çapa: v443u1 tamamı 21.700.000 satır birebir;
  - 6 geçiş çifti aynı konumlarda · B=0 sentinel @123.207.352;
  - b193-b197 beş üç-eksen yeniden üretimi;
  - keşif: 124.815.515 sonrası yeni faz gelişimi (+5,2M talimat).
Eksenler: A) çapa · B) Δ≠1 + dönüm noktaları · C) blok yeniden üretimi ·
D) A-çizelge · E) yeni-faz keşif profilı · F) V445 malzemesi.
Çıktı: v444_1_faz_uzatma_test.json
"""
import gzip
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v444u1_tamiz.txt'
IZ_ONCEKI = f'{W}/v443u1_tamiz.txt.gz'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
COMMIT_ON = 0x106141e9
ZINCIR_GAP = 39_494
B192_COMMIT = 119_301_977
ESKI_SON = 124_815_515
TABLO_B120 = 0x1074848f
t0 = time.time()
SONUC = {}

PRE = json.load(open(f'{W}/v444_pre_ongoru.json'))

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


# ---- A/B) TEK GEÇİŞ ----
print('A/B) tek-geçiş tarama başlıyor...')
ort_uyum = ort_toplam = 0
commitler, yuruyus = [], []
son_dongu = None
son_eip = None
delta_ne1 = 0
onceki_insn = None
satir = 0
bosluklar = []
b_site = []
hist_yeni = Counter()
with gzip.open(IZ_ONCEKI, 'rt') as f_prev, open(IZ) as f_new:
    prev_line = f_prev.readline().rstrip('\n')
    for line in f_new:
        p = line.split()
        if len(p) < 2:
            continue
        satir += 1
        insn = int(p[0])
        eip = int(p[1], 16)
        if prev_line is not None:
            ort_toplam += 1
            if prev_line == line.rstrip('\n'):
                ort_uyum += 1
            prev_line = f_prev.readline().rstrip('\n')
            if prev_line == '':
                prev_line = None
        if onceki_insn is not None and insn - onceki_insn != 1:
            delta_ne1 += 1
            bosluklar.append((onceki_insn, insn))
        onceki_insn = insn
        if insn > ESKI_SON:
            hist_yeni[eip] += 1
        if len(p) == 10:
            eax, ecx = int(p[2], 16), int(p[4], 16)
            if eip == DONGU_A:
                if son_dongu is None or (insn - 1) - son_dongu > 1_000:
                    yuruyus.append((insn, eax, int(p[5], 16)))
                son_dongu = insn - 1
            if son_eip == COMMIT_ON:
                commitler.append((insn - 1, ecx))
            if 0x1055ec80 <= eip <= 0x1055ec9a:
                b_site.append((insn, eip, eax, ecx))
        son_eip = eip
if yuruyus and yuruyus[0][0] <= 101_000_100:
    yuruyus.pop(0)
print(f"A2) ham iz tam-band: {ort_uyum:,}/{ort_toplam:,} satır birebir "
      f"({time.time()-t0:.0f} sn)")
print(f"B) iz: {satir:,} satır · Δ≠1: {delta_ne1} · {len(commitler)} komit · "
      f"{len(yuruyus)} yürüyüş · yeni faz [124,8M+]: "
      f"{sum(hist_yeni.values()):,} talimat · {len(hist_yeni):,} tekil EIP")

capalar = {'ham_iz_tamband': {'uyum': ort_uyum, 'toplam': ort_toplam,
                              'birebir': ort_uyum == ort_toplam}}
for ad, yeni_d, eski_d in (
        ('yazma', 'v444u1_son_yazma.json', 'v443u1_son_yazma.json'),
        ('okuma', 'v444u1_son_okuma.json', 'v443u1_son_okuma.json'),
        ('rdtsc', 'v444u1_rdtsc.json', 'v443u1_rdtsc.json'),
        ('keylog', 'v444u1_keylog.json', 'v443u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v.get('birebir')
                                       for k, v in capalar.items()
                                       if isinstance(v, dict)}))
SONUC['capalar'] = capalar

# ---- B2) dönüm noktası yeniden üretimi ----
beklenen_gecisler = PRE['determinizm_ongoruleri']['gecis_ciftleri']['beklenen']
gercek_gecisler = [b[0] for b in bosluklar if b[1] - b[0] > 1000]
gecis_uyum = gercek_gecisler == beklenen_gecisler
print(f"B2) geçiş çiftleri: beklenen {len(beklenen_gecisler)} · gerçek "
      f"{len(gercek_gecisler)} · sıra+konum uyum: {gecis_uyum}")
SONUC['gecis_uretimi'] = {'beklenen': beklenen_gecisler,
                          'gercek': gercek_gecisler, 'uyum': gecis_uyum}

# B=0 sentinel
sent_uyum = None
for n, eip, eax, ecx in b_site:
    if n == 123_207_352 and eip == 0x1055ec93:
        sent_uyum = (eax == 0)
print(f"B3) B=0 sentinel @123.207.352: {sent_uyum}")
SONUC['sentinel_uretimi'] = sent_uyum

# ---- C) blok yeniden üretimi (b193-b197) ----
donguler = []
onceki_commit_insn = B192_COMMIT
kalan_yuruyus = [y for y in yuruyus if y[0] > B192_COMMIT and y[0] < ESKI_SON - 100_000]
for y in kalan_yuruyus:
    bas, taban, boyut = y
    zincir_fark = bas - (onceki_commit_insn + ZINCIR_GAP)
    statik = crc_aile(oku(taban, boyut))
    denklem_commit = bas + 16 * boyut + 5
    aday = [c for c in commitler if c[0] > bas]
    kayit = {'yuruyus_basi': bas, 'taban': hex(taban), 'boyut': boyut,
             'statik_crc': hex(statik), 'zincir_fark': zincir_fark,
             'zincir_tam': zincir_fark == 0}
    if aday:
        c_insn, c_crc = aday[0]
        kayit.update({'commit_insn': c_insn, 'commit_crc': hex(c_crc),
                      'denklem_fark': c_insn - denklem_commit,
                      'denklem_tam': c_insn == denklem_commit,
                      'yasa_tam': c_crc == statik})
        onceki_commit_insn = c_insn
    donguler.append(kayit)
blok_no = 193
for d in donguler:
    tam = (d.get('yasa_tam') and d.get('denklem_tam') and d['zincir_tam'])
    print(f"C) b{blok_no}: @{d['yuruyus_basi']:,} · gövde {d['boyut']:,} · "
          f"{'ÜÇ-EKSEN TAM' if tam else '✗'}")
    blok_no += 1
SONUC['donguler'] = donguler

# ---- E) yeni faz keşif profili [124.8M+] ----
print('\nE) YENİ FAZ KEŞİF PROFİLİ [124.815.515+]:')
print(f'  talimat: {sum(hist_yeni.values()):,} · tekil EIP: {len(hist_yeni):,}')
top = hist_yeni.most_common(12)
for eip, c in top:
    print(f'  {eip:#010x}: {c:,} ×')
SONUC['yeni_faz_profili'] = {
    'talimat': sum(hist_yeni.values()), 'tekil_eip': len(hist_yeni),
    'histogram_ilk20': [{'eip': hex(e), 'adet': c} for e, c in
                        hist_yeni.most_common(20)],
    'yeni_gecisler_124M_sonrasi': [b for b in bosluklar if b[0] > ESKI_SON],
    'son_insn': onceki_insn,
    'yeni_yuruyusler': [y for y in yuruyus if y[0] > ESKI_SON],
    'yeni_komitler': [c for c in commitler if c[0] > ESKI_SON],
    'son_b_site': [b for b in b_site if b[0] > ESKI_SON][-10:],
}

# ---- F) V445 malzemesi ----
SONUC['ozet'] = {
    'capalar': 'hepsi birebir: ' + str(all(c['birebir'] for c in capalar.values()
                                           if isinstance(c, dict))),
    'gecis_uretimi': gecis_uyum,
    'sentinel': sent_uyum,
    'blok_yeniden_uretimi': f"{sum(1 for d in donguler if d.get('yasa_tam') and d.get('denklem_tam') and d['zincir_tam'])}/{len(donguler)}",
    'yeni_faz_talimat': sum(hist_yeni.values()),
}
json.dump(SONUC, open(f'{W}/v444_1_faz_uzatma_test.json', 'w'), indent=1)
print(f'\n→ v444_1_faz_uzatma_test.json ({time.time()-t0:.0f} sn)')
