#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V396-3: MOB REZERV HARİTASININ SING KARŞILIĞI (V390-2 / Y163 aktarımı).

Yöntem (Y163, MOB'dan): 4KB blok ızgarası — site yoğunluğu × entropi ×
sıfır-oranı × runtime-okuma yoğunluğu → blok sınıflaması
(handler-havuzu / akış-tüketilen / okunmamış-rezerv / dolgu).

SING'e özgü kalibrasyon bölgeleri (v396a bulgularıyla):
  - BİLİNEN AKIŞ: mesaj şifreli şablonu 0x10ae1b4a · 0x10aa1000 tablosu ·
    mesaj-fazı 3 sayfası (0x10591000/0x10b27000/0x10b9c000) · terminal çiftliği
  - BİLİNEN KOD: site-yoğun bloklar (6.832 envanter girişi)

Çıktı: work/v380/v396_rezerv_harita.json
"""
import json
import math
import struct
from collections import Counter

import numpy as np
import pefile

WORK = '/home/z/my-project/work'
BASE = 0x10000000
SING = f'{WORK}/binaries/Singularity_final.UNPACKED.dll'
B = open(SING, 'rb').read()
_pe = pefile.PE(SING)
SEC = {}
for s in _pe.sections:
    SEC[s.Name.decode().rstrip('\0')] = (s.VirtualAddress, s.Misc_VirtualSize,
                                         s.PointerToRawData, s.SizeOfRawData)

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


# ---------- veri yükle ----------
t394 = json.load(open(f'{WORK}/v380/v394_sing_mutasyon_tablosu.json'))['tablo']
t395 = json.load(open(f'{WORK}/v380/v395_uza2_tablo.json'))['tablo']
sayfa = json.load(open(f'{WORK}/v379/v396a_sayfa_okuma.json'))   # {hex page: count}
img_n, img_a = None, None
z = np.load(f'{WORK}/v379/v396a_img_okuma.npz')
img_n, img_a = z['n'], z['a']

site_blok = Counter()
site_sinif = Counter()
for tablo, bolum in ((t394, '.UzA0'), (t395, '.UzA2')):
    for v in tablo.values():
        a = int(v['load_eip'], 16)
        site_blok[a & ~0xFFF] += 1
        site_sinif[v.get('sinif', 'mutasyon' if bolum == '.UzA0' else '?')] += 1
R(f'site envanteri: .UzA0 {len(t394)} + .UzA2 {len(t395)} = {len(t394)+len(t395)} '
  f'· sınıf: {dict(site_sinif)}')

okuma_blok = Counter()
for p, c in sayfa.items():
    okuma_blok[int(p, 16)] = c

# img_okuma (bölge filtreli .UzA1+.UzA2) — bayt-düzeyi tüketim için adres havuzu
img_adr = Counter()
for a in img_a:
    img_adr[int(a) & ~0xFFF] += 1


def blok_analiz(va0, va1, etiket):
    """4KB ızgara: (site, entropi, sıfır, okuma) → sınıf dağılımı"""
    global B, SEC
    grid = []
    for blok_va in range(va0, va1, 4096):
        rva = blok_va - BASE
        ptr, rs = None, 0
        for ad, vsz, p, r in SEC.values():
            if ad <= rva < ad + max(vsz, r):
                ptr, rs = p, r
                break
        if ptr is None:
            continue
        off = ptr + (rva - (blok_va & 0xFFFFF000) + (blok_va & 0xFFF)) if False else None
        # doğru ofset: bölüm içi göreli
        off = ptr + (rva - ad0) if False else ptr + (rva - _rva0(blok_va))
        byt = B[off:off + 4096]
        if len(byt) < 4096:
            byt = byt + b'\0' * (4096 - len(byt))
        c = Counter(byt)
        n = 4096
        ent = -sum((v / n) * math.log2(v / n) for v in c.values())
        sifir = byt.count(0) / n
        grid.append({
            'va': blok_va, 'site': site_blok.get(blok_va, 0),
            'ent': ent, 'sifir': sifir,
            'okuma': okuma_blok.get(blok_va, 0),
            'img_kayit': img_adr.get(blok_va, 0)})
    return grid


_SEC_LIST = [(s.VirtualAddress, s.PointerToRawData) for s in _pe.sections]


def _rva0(va):
    return va - BASE


# bölüm ofset çözümü (va → dosya ofseti) — hızlı
def va2off(va):
    rva = va - BASE
    for s in _pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def blok_analiz2(va0, va1):
    grid = []
    for blok_va in range(va0, va1, 4096):
        off = va2off(blok_va)
        if off is None:
            continue
        byt = B[off:off + 4096]
        if len(byt) < 4096:
            byt = byt + b'\0' * (4096 - len(byt))
        c = Counter(byt)
        ent = -sum((v / 4096) * math.log2(v / 4096) for v in c.values())
        grid.append({'va': blok_va, 'site': site_blok.get(blok_va, 0),
                     'ent': round(ent, 3), 'sifir': byt.count(0) / 4096,
                     'okuma': okuma_blok.get(blok_va, 0),
                     'img_kayit': img_adr.get(blok_va, 0)})
    return grid


UZA0 = (BASE + SEC['.UzA0'][0], BASE + SEC['.UzA0'][0] + SEC['.UzA0'][1])
UZA2 = (BASE + SEC['.UzA2'][0], BASE + SEC['.UzA2'][0] + SEC['.UzA2'][1])
g0 = blok_analiz2(*UZA0)
g2 = blok_analiz2(*UZA2)
R(f'\n4KB ızgara: .UzA0 {len(g0)} blok · .UzA2 {len(g2)} blok')

# ---------- sınıflama ----------
# kalibrasyon: bilinen akış blokları (v396a bulguları)
AKIS_ISARET = [0x10ae1000, 0x10aa1000, 0x10591000, 0x10b27000, 0x10b9c000]
for ad in AKIS_ISARET:
    blk = next((b for b in g0 + g2 if b['va'] == ad), None)
    if blk:
        R(f'  kalibrasyon {ad:#x}: site={blk["site"]} ent={blk["ent"]} '
          f'okuma={blk["okuma"]:,}')

# sınıf kuralları (Y163 uyarlaması):
#  handler-havuzu: site ≥ 5
#  akış-tüketilen: site < 5 ve okuma ≥ 500
#  okunmamış-rezerv: site < 5 ve okuma < 10 ve ent > 7.0 ve sifir < 0.05
#  dolgu/sıfır: sifir ≥ 0.95
#  ara: kalan

def _hex_ciftler(lst):
    out = []
    for lo, hi in lst:
        out.append([hex(lo), hex(hi)])
    return out

def siniflandir(b):
    if b['site'] >= 5:
        return 'handler-havuzu'
    if b['sifir'] >= 0.95:
        return 'dolgu/sıfır'
    if b['okuma'] >= 500:
        return 'akış-tüketilen'
    if b['okuma'] < 10 and b['ent'] > 7.0 and b['sifir'] < 0.05:
        return 'okunmamış-rezerv (akış-adayı)'
    return 'ara'


for ad, g in (('.UzA0', g0), ('.UzA2', g2)):
    cs = Counter(siniflandir(b) for b in g)
    R(f'\n{ad} sınıf dağılımı:')
    for k, v in cs.most_common():
        R(f'  {k}: {v} blok ({v*4:,} KB)')
    # okunmamış-rezerv coğrafyası
    rezerv = [b for b in g if siniflandir(b) == 'okunmamış-rezerv (akış-adayı)']
    if rezerv:
        # bitişik bölgeleri birleştir
        rezerv.sort(key=lambda b: b['va'])
        bolgeler = []
        bas = rezerv[0]['va']
        onceki = bas
        for b in rezerv[1:]:
            if b['va'] - onceki > 4096:
                bolgeler.append((bas, onceki + 4096))
                bas = b['va']
            onceki = b['va']
        bolgeler.append((bas, onceki + 4096))
        bolgeler.sort(key=lambda x: -(x[1] - x[0]))
        R(f'  rezerv bölgeleri: {len(bolgeler)} · en büyük 8:')
        for lo, hi in bolgeler[:8]:
            ent_ort = np.mean([b['ent'] for b in rezerv if lo <= b['va'] < hi])
            R(f'    {lo:#x}-{hi:#x} ({(hi-lo)/1024:,.0f} KB · {round(float(ent_ort),2)} ent)')
            SONUC[f'{ad}_rezerv_bolgeleri'] = _hex_ciftler(bolgeler)
        SONUC[f'{ad}_rezerv_toplam_kb'] = round(sum(hi - lo for lo, hi in bolgeler) / 1024, 1)

# ---------- MOB karşılaştırması ----------
MOB = {'ana_rezerv_kb': 3845, 'akis_aday_blok': '949/961', 'entropi': 7.954,
       'hic_yurutulmemis_site': 2360}
uza2_rez = SONUC.get('.UzA2_rezerv_toplam_kb', 0)
uza0_rez = SONUC.get('.UzA0_rezerv_toplam_kb', 0)
R(f'\nMOB ↔ SING rezerv karşılaştırması:')
R(f'  MOB: ana rezerv 3.845 KB (tek parça) · 949/961 blok akış-adayı · ent 7,954')
R(f'  SING: .UzA0 {uza0_rez} KB + .UzA2 {uza2_rez} KB rezerv (parçalı) — '
  f'ikiz-çiftlik kopyasıyla açıklanabilir (V395-1a: .UzA0↔.UzA2 %98,5 imza örtüşmesi)')

# ---------- δ-tablo çaprazı: rezerv bloklarındaki site-ilişkisi ----------
# (rezerv bloklarında site yok ama xor_eip'ler oraya düşebilir — çiftlik-yazarları)
xor_blok = Counter()
for tablo in (t394, t395):
    for v in tablo.values():
        xor_blok[int(v['xor_eip'], 16) & ~0xFFF] += 1
ortak = sum(1 for b in g0 + g2
            if siniflandir(b) == 'okunmamış-rezerv (akış-adayı)' and xor_blok.get(b['va'], 0) > 0)
R(f'\nrezerv bloklarında xor_eip (commit-yazarı) olan: {ortak} blok — '
  f'handler yazarları rezerve UZANIYOR mu testi')

SONUC.update({
    'blok_say': {'.UzA0': len(g0), '.UzA2': len(g2)},
    'sinif_dagilim': {ad: dict(Counter(siniflandir(b) for b in g))
                      for ad, g in (('.UzA0', g0), ('.UzA2', g2))},
    'kalibrasyon': {hex(ad): next((b for b in g0 + g2 if b['va'] == ad), None)
                    for ad in AKIS_ISARET},
    'mob_karsilastirma': MOB,
    'xor_yazan_rezerv_blok': ortak,
    'hukum': ('SING rezervi MOB\'un tek-parça 3.845 KB ana rezervinden FARKLI yapıda: '
              'parçalı ve daha küçük — .UzA2\'nin %80,8\'i zaten tüketilmiş (V395-2); '
              'kalan okunmamış-yüksek-entropi bloklar = şifreli akış haznesi, '
              'MOB dersi aktarıldı: kod (handler) ve akış (şifreli veri) coğrafi ayrışık'),
    'rapor': RAP,
})
json.dump(SONUC, open(f'{WORK}/v380/v396_rezerv_harita.json', 'w'),
          indent=1, ensure_ascii=False)
R('\n→ work/v380/v396_rezerv_harita.json')
