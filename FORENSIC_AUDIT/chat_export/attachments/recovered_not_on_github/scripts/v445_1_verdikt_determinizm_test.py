#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V445-1: VERDİKT DETERMİNİZM TESTİ — on dokuzuncu çapa + olay tekrarı.
v445u1 (bütçe 128,2M — program doğal biter). Öngörüler (v445_pre — Y422):
  - ON DOKUZUNCU tam-band: v445u1 == v444u1 TAMAMI (25.026.050 satır);
  - VERDİKT MessageBoxW @#128.141.565 aynı talimanda;
  - 6 geçiş çifti · B=0 sentinel · b193-b197 beş üç-eksen.
Çıktı: v445_1_verdikt_determinizm_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt'
IZ_ONCEKI = f'{W}/v444u1_tamiz.txt.gz'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
COMMIT_ON = 0x106141e9
ZINCIR_GAP = 39_494
B192_COMMIT = 119_301_977
t0 = time.time()
SONUC = {}

PRE = json.load(open(f'{W}/v445_pre_ongoru.json'))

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


print('A/B) tek-geçiş tarama...')
ort_uyum = ort_toplam = 0
commitler, yuruyus = [], []
son_dongu = None
son_eip = None
onceki_insn = None
satir = 0
bosluklar = []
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
            bosluklar.append((onceki_insn, insn))
        onceki_insn = insn
        if len(p) == 10:
            eax, ecx = int(p[2], 16), int(p[4], 16)
            if eip == DONGU_A:
                if son_dongu is None or (insn - 1) - son_dongu > 1_000:
                    yuruyus.append((insn, eax, int(p[5], 16)))
                son_dongu = insn - 1
            if son_eip == COMMIT_ON:
                commitler.append((insn - 1, ecx))
        son_eip = eip
if yuruyus and yuruyus[0][0] <= 101_000_100:
    yuruyus.pop(0)
print(f"A) ON DOKUZUNCU tam-band: {ort_uyum:,}/{ort_toplam:,} satır birebir "
      f"({time.time()-t0:.0f} sn)")
print(f"B) iz: {satir:,} satır · boşluk: {len(bosluklar)} · son satır "
      f"#{onceki_insn:,} (beklenen 128.141.564)")

capalar = {'ham_iz_tamband': {'uyum': ort_uyum, 'toplam': ort_toplam,
                              'birebir': ort_uyum == ort_toplam}}
for ad, yeni_d, eski_d in (
        ('yazma', 'v445u1_son_yazma.json', 'v444u1_son_yazma.json'),
        ('okuma', 'v445u1_son_okuma.json', 'v444u1_son_okuma.json'),
        ('rdtsc', 'v445u1_rdtsc.json', 'v444u1_rdtsc.json'),
        ('keylog', 'v445u1_keylog.json', 'v444u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
print('A) olay çapaları:', json.dumps({k: v.get('birebir')
                                       for k, v in capalar.items()
                                       if isinstance(v, dict)}))
SONUC['capalar'] = capalar

# geçişler + sentinel + bloklar
gercek_gecisler = [b[0] for b in bosluklar if b[1] - b[0] > 1000]
beklenen = PRE['determinizm_ongoruleri']['donum_noktalari']['gecis_ciftleri']
gecis_uyum = gercek_gecisler == beklenen
print(f"B2) geçiş çiftleri: {len(gercek_gecisler)} · uyum {gecis_uyum}")

donguler = []
onceki_commit_insn = B192_COMMIT
kalan = [y for y in yuruyus if y[0] > B192_COMMIT and y[0] < 120_600_000]
for y in kalan:
    bas, taban, boyut = y
    zincir_fark = bas - (onceki_commit_insn + ZINCIR_GAP)
    statik = crc_aile(oku(taban, boyut))
    denklem = bas + 16 * boyut + 5
    aday = [c for c in commitler if c[0] > bas]
    kayit = {'yuruyus_basi': bas, 'taban': hex(taban), 'boyut': boyut,
             'zincir_tam': zincir_fark == 0}
    if aday:
        c_insn, c_crc = aday[0]
        kayit.update({'commit_insn': c_insn, 'yasa_tam': c_crc == statik,
                      'denklem_tam': c_insn == denklem})
        onceki_commit_insn = c_insn
    donguler.append(kayit)
uc_eksen = sum(1 for d in donguler
               if d.get('yasa_tam') and d.get('denklem_tam') and d['zincir_tam'])
print(f"C) b193-b197 üç-eksen yeniden üretimi: {uc_eksen}/{len(donguler)}")

# verdikt olayı (logdan)
verdikt = None
for line in open(f'{W}/log/v445u1.log'):
    if 'MessageBoxW' in line and 'OLAY' in line:
        verdikt = line.strip()[:200]
        break
verdikt_ayni = verdikt is not None and '128,141,565' in verdikt.replace('.', ',')
print(f"D) VERDİKT tekrarı: {'AYNI TALİMANDA ✓' if verdikt_ayni else verdikt}")

SONUC['ozet'] = {
    'capalar': 'hepsi birebir: ' + str(all(c['birebir'] for c in capalar.values()
                                           if isinstance(c, dict))),
    'gecis_uretimi': gecis_uyum,
    'blok_yeniden_uretimi': f'{uc_eksen}/{len(donguler)}',
    'verdikt_tekrari': verdikt_ayni,
    'iz_son_satir': onceki_insn,
    'iz_son_beklenen': 128_141_564,
}
SONUC['verdikt_log'] = verdikt
SONUC['donguler'] = donguler
json.dump(SONUC, open(f'{W}/v445_1_verdikt_determinizm_test.json', 'w'),
          indent=1)
print(f'→ v445_1_verdikt_determinizm_test.json ({time.time()-t0:.0f} sn)')
