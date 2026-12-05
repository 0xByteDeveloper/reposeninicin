#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V410-1a/1b — 13 MOB ALT-PROGRAMININ ETKİ MATRİSİ + ŞABLON TESTLERİ
====================================================================
Girdi: v409_mob_svm_programi.json (1.103 adım; slot_yazimlari 605;
ebp_yaz 439) + v409_akis_haritasi.json (22 segment insn aralıkları).
Çıktılar (her segment için):
  - slot-yazım dizisi (slot, değer, adım-sırası) → ETKİ MATRİSİ
  - ebp-yazım dizisi (adres, değer)
  - esi_delta profili (geçiş yapısı) + değer sınıfları
  - S2==S4, 29'lular (S2b/S4b/S13b), çift-geçişler (S1a/S1b, S6a/S6b,
    S12a/S12b) bayt-bayt şablon eşitliği → 'GÖREV ŞABLONU' kanunu
Çıktı: work/v392/v410_1a_etki_matrisi.json"""
import json
import os
from collections import Counter, defaultdict

DL = '/home/z/my-project/download'
OUT = '/home/z/my-project/work/v392'
os.makedirs(OUT, exist_ok=True)

prog = json.load(open(f'{DL}/v409_mob_svm_programi.json'))
har = json.load(open(f'{DL}/v409_akis_haritasi.json'))
adimlar = prog['adimlar']
slot_yaz = prog['slot_yazimlari']
ebp_yaz = prog['ebp_yaz']

# --- segment insn aralıkları (haritadan) ---
def parz(s):
    """'#409,907-414,979' → (409907, 414979)"""
    s = s.replace('#', '').replace(',', '')
    lo, hi = s.split('-')[0], s.split('-')[1]
    return int(lo), int(hi)

segs = []
for m in har['mob_segmentler']:
    ad = m['ad']
    s = m['insn']
    if '(' in s:
        s = s.split('(')[0]
    lo, hi = parz(s)
    segs.append({'ad': ad, 'bolge': m['bolge'], 'cift': m['cift'], 'lo': lo, 'hi': hi})

# --- adımları segmentlere ata (insn_bayt aralığıyla) ---
def seg_bul(insn):
    for s in segs:
        if s['lo'] <= insn <= s['hi']:
            return s['ad']
    return None

# adım → segment
for a in adimlar:
    a['seg'] = seg_bul(a['insn_bayt'])

atansiz = [a for a in adimlar if a['seg'] is None]
print(f"adım-segment ataması: {len(adimlar)-len(atansiz)}/{len(adimlar)} atandı, {len(atansiz)} atamsız")
if atansiz:
    print('  atamsız insn örnekleri:', sorted(set(a['insn_bayt'] for a in atansiz))[:8])

# slot yazımlarını segmentlere ata
for sy in slot_yaz:
    sy['seg'] = seg_bul(sy['insn'])
for ey in ebp_yaz:
    ey_seg = seg_bul(ey[0])
    ey.append(ey_seg)

# --- değer sınıflandırıcı ---
def sinifla(v):
    v = v & 0xFFFFFFFF
    if v in (0x200800a, 0x3008016, 0x6008030):
        return 'PROTOKOL'
    if 0x2f7000 <= v <= 0x2f9000:
        return 'YIĞIN-ADRES'
    if 0x10550000 <= v <= 0x10c01000:
        return 'İMAJ-ADRES'
    if v in (0x1db0, 0x1db1):
        return '1db0-ailesi'
    if v <= 0xff:
        return 'KÜÇÜK-SABİT'
    return 'DİĞER'

# --- segment başına etki matrisi ---
matris = {}
for s in segs:
    ad = s['ad']
    seg_adimlar = [a for a in adimlar if a['seg'] == ad]
    seg_slot = [y for y in slot_yaz if y['seg'] == ad]
    seg_ebp = [e for e in ebp_yaz if e[2] is not None] if len(ebp_yaz[0]) > 2 else []
    # ebp_yaz kayıtları [insn, addr, value] + append(seg) → [insn, addr, value, seg]
    seg_ebp = [e for e in ebp_yaz if len(e) > 3 and e[3] == ad]

    # slot → değer dizisi (adım sırasıyla)
    slot_map = defaultdict(list)
    for y in sorted(seg_slot, key=lambda x: x['adim']):
        slot_map[y['slot']].append(y['deger'])

    # esi_delta profili
    deltas = [a.get('esi_delta') for a in seg_adimlar if a.get('esi_delta') is not None]

    # değer sınıf dağılımı
    sinif = Counter(sinifla(y['deger']) for y in seg_slot)

    matris[ad] = {
        'bolge': s['bolge'], 'cift': s['cift'],
        'adim_sayi': len(seg_adimlar),
        'slot_yazim_sayi': len(seg_slot),
        'slot_map': {str(k): v for k, v in sorted(slot_map.items())},
        'kullanilan_slotlar': sorted(slot_map.keys()),
        'ebp_yazim': [[e[1], e[2]] for e in seg_ebp],
        'esi_delta_ilk5': deltas[:5],
        'esi_delta_isaret': {'pozitif': sum(1 for d in deltas if d > 0),
                             'negatif': sum(1 for d in deltas if d < 0)},
        'deger_sinifi': dict(sinif),
        'yazilan_degerler_benzersiz': sorted(set(y['deger'] for y in seg_slot)),
    }

print('\n=== SEGMENT ETKİ ÖZETİ (slot-yazım sayısı / kullanılan slotlar / değer sınıfı) ===')
for ad in sorted(matris, key=lambda x: (len(x), x)):
    m = matris[ad]
    print(f"{m['bolge']:22s} {ad:5s} adım={m['adim_sayi']:4d} slotYaz={m['slot_yazim_sayi']:3d} "
          f"slotlar={m['kullanilan_slotlar']} sinif={m['deger_sinifi']}")

# --- şablon eşitlik testleri ---
# Segment çiftleri: aynı bölge (S1a/S1b aynı adres) + eş-uzunluk farklı-adres aileleri
print('\n=== ŞABLON TESTLERİ ===')

def seg_slot_dizisi(ad):
    return [(y['adim'], y['slot'], y['deger']) for y in sorted(slot_yaz, key=lambda x: x['insn'])
            if y['seg'] == ad]

def seg_adim_ozeti(ad):
    """(dec_bayt, dec_dword, esi_delta) dizisi — şablon parmak izi"""
    return [(a['dec_bayt'], a['dec_dword'], a.get('esi_delta')) for a in adimlar if a['seg'] == ad]

testler = [
    ('S2', 'S4'), ('S2b', 'S4b'), ('S2b', 'S13b'), ('S4b', 'S13b'),
    ('S1a', 'S1b'), ('S6a', 'S6b'), ('S12a', 'S12b'),
]
sonuclar = {}
for a, b in testler:
    if a not in matris or b not in matris:
        print(f'{a} vs {b}: segment yok'); continue
    za, zb = seg_slot_dizisi(a), seg_slot_dizisi(b)
    # değer dizisi eşitliği (adım-sırası görece: aynı şablon aynı değer akışını üretir mi?)
    va = [z[2] for z in za]; vb = [z[2] for z in zb]
    sa = [z[1] for z in za]; sb = [z[1] for z in zb]
    esit_deger = va == vb
    esit_slot = sa == sb
    oa, ob = seg_adim_ozeti(a), seg_adim_ozeti(b)
    esit_adim = oa == ob
    print(f'{a} vs {b}: değer-dizisi={"EŞİT" if esit_deger else "farklı"} '
          f'slot-dizisi={"EŞİT" if esit_slot else "farklı"} adım-özeti={"EŞİT" if esit_adim else "farklı"} '
          f'({len(va)} vs {len(vb)} yazım)')
    sonuclar[f'{a}_vs_{b}'] = {'deger_esit': esit_deger, 'slot_esit': esit_slot,
                               'adim_ozeti_esit': esit_adim, 'n_a': len(va), 'n_b': len(vb)}

# --- ham akış baytları: statik dosyadan şablon karşılaştırması ---
# (B10: akış baytları statik; S2==S4 'aynı program' iddiasını bayt düzeyinde doğrula)
DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
data = open(DLL, 'rb').read()

def rva_of(va):
    # UNPACKED: PE bölümleri — basit RVA=dosya-ofseti eşlemesi için PE ayrıştır
    return va - BASE  # düz-varsayım; bölümler hizalıysa doğru (V409'da 120/120 birebir doğrulandı)

def akis_baytlari(bolge_str, cift):
    lo, hi = [int(x, 16) for x in bolge_str.split('-')]
    off = rva_of(lo)
    # (bayt,dword) çiftleri: bayt*1 + dword*4 = 5B/çift... akış uzunluğu bölge aralığıyla sınırlı
    return data[off:off + (hi - lo)]

print('\n=== STATİK BAYT ŞABLONU (akış gövdeleri) ===')
bolge_ad = {s['ad']: s['bolge'] for s in segs}
cift_ad = {s['ad']: s['cift'] for s in segs}
for a, b in [('S2', 'S4'), ('S2b', 'S4b'), ('S2b', 'S13b'), ('S1a', 'S1b'), ('S6a', 'S6b'), ('S12a', 'S12b')]:
    try:
        ba = akis_baytlari(bolge_ad[a], cift_ad[a])
        bb = akis_baytlari(bolge_ad[b], cift_ad[b])
        # uzunluk: çift sayısı × 5 bayt
        la, lb = cift_ad[a] * 5, cift_ad[b] * 5
        ea, eb = ba[:la], bb[:lb]
        esit = ea == eb
        fark = sum(1 for x, y in zip(ea, eb) if x != y) if len(ea) == len(eb) else -1
        print(f'{a}({la}B) vs {b}({lb}B): {"BİREBİR EŞİT" if esit else f"farklı ({fark} bayt)"}')
        sonuclar.setdefault('statik_' + a + '_vs_' + b, {})['bayt_esit'] = bool(esit)
        sonuclar['statik_' + a + '_vs_' + b]['fark_bayt'] = fark
    except Exception as ex:
        print(f'{a} vs {b}: HATA {ex}')

# --- çıktı ---
json.dump({'matris': matris, 'sablon_testleri': sonuclar,
           'seg_sirasi': [s['ad'] for s in segs]},
          open(f'{OUT}/v410_1a_etki_matrisi.json', 'w'), indent=1)
print(f'\n→ {OUT}/v410_1a_etki_matrisi.json')
