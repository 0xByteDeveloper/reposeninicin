#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V410-1d — ALT-PROGRAM İŞ-ANLAMLARI: değer dizilerinin yapısal okuması
========================================================================
Her segmentin slot-yazım dizisi (sırayla) → yapısal desenler:
  (1) TRİPOT adayları: İMAJ-adres + küçük-tamsayı + YIĞIN-adres ardışığı
      (= çağrı hazırlığı: taban/uzunluk/hedef — S13 CRC-geçidi referansı)
  (2) PROTOKOL yazımları: 0x200800a/0x3008016/0x6008030 nerede, hangi slota
  (3) 1db0-ailesi (0x1db0/0x1db1) bağlamı — ardışık yazımlar (sayaç/bayrak?)
  (4) S13 referans imzası çıkarılır → diğer segmentlerle eşleştirilir
Çıktı: work/v392/v410_1d_is_anlamlari.json"""
import json
from collections import Counter, defaultdict

DL = '/home/z/my-project/download'
OUT = '/home/z/my-project/work/v392'

prog = json.load(open(f'{DL}/v409_mob_svm_programi.json'))
har = json.load(open(f'{DL}/v409_akis_haritasi.json'))
adimlar = prog['adimlar']

def parz(s):
    s = s.replace('#', '').replace(',', '')
    if '(' in s: s = s.split('(')[0]
    lo, hi = s.split('-')
    return int(lo), int(hi)

segs = {}
for m in har['mob_segmentler']:
    lo, hi = parz(m['insn'])
    segs[m['ad']] = (lo, hi, m['bolge'])

def adimlar_seg(ad):
    lo, hi, _ = segs[ad]
    return [a for a in adimlar if lo <= a['insn_bayt'] <= hi]

def sinif(v):
    v &= 0xFFFFFFFF
    if v in (0x200800a, 0x3008016, 0x6008030):
        return 'PROTOKOL'
    if 0x2f7000 <= v <= 0x2f9000:
        return 'YIĞIN'
    if 0x10550000 <= v <= 0x10c01000:
        return 'İMAJ'
    if v in (0x1db0, 0x1db1):
        return '1DB0'
    if v <= 0xff:
        return 'SABİT'
    return 'DEĞER'

# --- segment başına sıralı yazım dizisi ---
rapor = {}
for ad in segs:
    A = adimlar_seg(ad)
    if not A:
        rapor[ad] = {'adim': 0, 'not': 'iz-penceresi dışı (V409 rekonstrüksiyonu eksik)'}
        continue
    dizi = []
    for a in A:
        for eax, deger in a.get('slot_yaz', []):
            slot = eax // 4 if eax % 4 == 0 and eax < 64 else None
            dizi.append((a['insn_bayt'], slot, deger, sinif(deger)))
    rapor[ad] = {'adim': len(A), 'yazım': len(dizi), 'dizi': dizi}

# --- (1) TRİPOT adayları ---
print('=== TRİPOT ADAYLARI (İMAJ + SABİT/DEĞER + YIĞIN ardışığı) ===')
tripotlar = {}
for ad, r in rapor.items():
    d = r.get('dizi', [])
    tp = []
    for i in range(len(d) - 2):
        c = [d[i][3], d[i+1][3], d[i+2][3]]
        if c == ['İMAJ', 'SABİT', 'YIĞIN'] or c == ['İMAJ', 'DEĞER', 'YIĞIN'] \
           or c == ['İMAJ', 'SABİT', 'SABİT'] and d[i+2][2] > 0x100:
            tp.append(d[i:i+3])
    if tp:
        tripotlar[ad] = tp
        for t in tp:
            print(f"  {ad}: " + ' | '.join(f"slot{t2[1]}←0x{t2[2]:x}({t2[3]})" for t2 in t))

# --- (2) PROTOKOL yazımları ---
print('\n=== PROTOKOL SABİTLERİ (0x200800a/0x3008016/0x6008030) ===')
prot = defaultdict(list)
for ad, r in rapor.items():
    for insn, slot, deger, s in r.get('dizi', []):
        if s == 'PROTOKOL':
            prot[ad].append((insn, slot, hex(deger)))
for ad, lst in prot.items():
    print(f"  {ad}: {lst}")

# --- (3) 1DB0 bağlamı ---
print('\n=== 0x1db0/0x1db1 BAĞLAMI (öncesi-sonrası) ===')
for ad, r in rapor.items():
    d = r.get('dizi', [])
    for i, (insn, slot, deger, s) in enumerate(d):
        if s == '1DB0':
            önce = d[max(0, i-2):i]
            sonra = d[i+1:i+3]
            print(f"  {ad} slot{slot}←0x{deger:x} @#{insn}")
            for z in önce: print(f"      önce: slot{z[1]}←0x{z[2]:x}({z[3]})")
            for z in sonra: print(f"      sonra: slot{z[1]}←0x{z[2]:x}({z[3]})")

# --- (4) S13 referans imzası: CRC geçidinden önceki yazımlar ---
print('\n=== S13 (CRC-geçit referansı) yazım dizisi (tam) ===')
s13 = rapor.get('S13', {}).get('dizi', [])
for insn, slot, deger, s in s13:
    print(f"  #{insn} slot{slot}←0x{deger:08x} ({s})")

# S13 imzası: son 8 yazımın sınıf-otorit — diğerlerinde ara
s13_imza = [s for *_, s in s13[-8:]]
print(f"S13 son-8 sınıf imzası: {s13_imza}")
print('\n=== İMZA EŞLEŞMELERİ (son-8 sınıf dizisi S13 ile aynı olan segmentler) ===')
for ad, r in rapor.items():
    d = r.get('dizi', [])
    if len(d) >= 8 and ad != 'S13':
        imza = [s for *_, s in d[-8:]]
        if imza == s13_imza:
            print(f'  {ad}: SON-8 İMZA EŞİT')

# --- (5) slot-rol tutarlılığı: hangi slotlar hep aynı sınıfı taşıyor ---
print('\n=== SLOT-ROL TUTARLILIĞI (slot → sınıf dağılımı, tüm segmentler) ===')
slot_sinif = defaultdict(Counter)
for ad, r in rapor.items():
    for insn, slot, deger, s in r.get('dizi', []):
        if slot is not None:
            slot_sinif[slot][s] += 1
for slot in sorted(slot_sinif):
    print(f"  slot {slot:>2}: {dict(slot_sinif[slot])}")

# --- (6) İMAJ adreslerinin kimliği: hangi bölgeye işaret ediyorlar ---
print('\n=== İMAJ ADRESLERİ (slota yazılan) — bölge kimliği ===')
def bolge_ad(va):
    if 0x105d9984 <= va < 0x105ddeae: return 'CRC-bölge-1 (17.7KB)'
    if 0x106e4000 <= va < 0x106f0000: return 'akış/tanımlayıcı bölgesi'
    if 0x106f10dc <= va < 0x106f14cd: return 'TANIMLAYICI-AKIŞI'
    if 0x106ea6aa <= va < 0x106ea829: return 'S1 akışı'
    return 'diğer'
img_adres = Counter()
for ad, r in rapor.items():
    for insn, slot, deger, s in r.get('dizi', []):
        if s == 'İMAJ':
            img_adres[(hex(deger), bolge_ad(deger))] += 1
for (va, b), n in img_adres.most_common(20):
    print(f"  {va} ({b}) ×{n}")

json.dump({'rapor': {k: {'adim': v.get('adim'), 'yazım': v.get('yazım'),
                          'dizi': [[i, s, d, c] for i, s, d, c in v.get('dizi', [])]}
                      for k, v in rapor.items()},
           'tripotlar': {k: [[[i, s, d, c] for i, s, d, c in t] for t in v] for k, v in tripotlar.items()},
           's13_imza': s13_imza},
          open(f'{OUT}/v410_1d_is_anlamlari.json', 'w'), indent=1)
print(f'\n→ {OUT}/v410_1d_is_anlamlari.json')
