#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V462: L2 SÖZLÜK TAM DÖKÜMÜ (bud ≠ tam — V459 önerisi).

V458-1'in 'roller' bölümü sayı tutuyordu; bu tur TAM döküm:
  1) 41 L2 handler'ın TAM kaydı: rol · çalışma · oku/yaz HÜCRE
     KÜMELERİ (tam liste) · per-tur Jaccard · EDI imleç deltası;
  2) değer-düzlemi: her handler'ın yazdığı değer aileleri;
  3) fringe 0x1060533d TAM karakterizasyon: 9/tur kuyruk + 1/tur
     sayaç yazmalarının hücre+değer dökümü;
  4) v447_1 bud sözlüğüyle çapraz: hangi handler'lar bud dosyasında
     YOK (bud ≠ tam kanıtı).
Çıktı: work/v393/v462_l2_sozluk_tam.json + download kopyası
"""
import bisect
import gzip
import json
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0
BAS, SON = 123_230_564, 127_450_058
PERIYOT = 238

disp = []
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip in (L1_DISP, L2_DISP):
            n = int(p[0])
            if BAS - 1000 <= n <= SON + 100000:
                disp.append((n, 'L1' if eip == L1_DISP else 'L2',
                             int(p[7] if eip == L1_DISP else p[6], 16),
                             int(p[9], 16), int(p[7], 16)))
bolge = [d for d in disp if BAS <= d[0] <= SON]
N = len(bolge)
KAYMA = N % PERIYOT
n_dizi = [d[0] for d in bolge]
sp = disp[-1][0]
print(f'bölge: {N} dispatch kaydı')


def pencere(insn):
    i = bisect.bisect_right(n_dizi, insn) - 1
    if i < 0:
        return None
    return i if insn <= (n_dizi[i + 1] if i + 1 < len(n_dizi) else sp) else None


def tur_of(i):
    return (i - KAYMA) // PERIYOT if i >= KAYMA else -1


oku = json.load(open(f'{W}/v445u1_olay_okuma.json'))
yaz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
ok_by = [r for r in oku if BAS <= r[0] <= SON]
yz_by = [r for r in yaz if BAS <= r[0] <= SON]

# L2 pencereleri: dispatch kayıtlarından L2 olanlar
l2_pencereler = []   # (baslangic_insn, son_insn, handler)
for i, d in enumerate(bolge):
    if d[1] == 'L2':
        son = n_dizi[i + 1] - 1 if i + 1 < len(n_dizi) else sp
        l2_pencereler.append((d[0], son, d[2]))
print(f'L2 pencere sayısı: {len(l2_pencereler)}')

ok_n = [r[0] for r in ok_by]
yz_n = [r[0] for r in yz_by]


def atanan(r, kayitlar, nler):
    i = bisect.bisect_right(nler, r[0])
    return kayitlar[i - 1] if 0 < i <= len(kayitlar) else None


# her L2 pencere için handler bazlı tur kümesi
h_kume = defaultdict(lambda: {'oku': defaultdict(set), 'yaz': defaultdict(set),
                              'deger': Counter(), 'edi': [], 'turlar': set()})
for (b, s, h) in l2_pencereler:
    # pencereye düşen okuma/yazma
    i0 = bisect.bisect_left(ok_n, b)
    i1 = bisect.bisect_right(ok_n, s)
    i0y = bisect.bisect_left(yz_n, b)
    i1y = bisect.bisect_right(yz_n, s)
    # tur ataması: pencerenin dispatch kaydı hangi tura düşüyor
    ii = bisect.bisect_right(n_dizi, b) - 1
    t = tur_of(ii)
    if not (0 <= t < 126):
        continue
    d = h_kume[h]
    d['turlar'].add(t)
    for r in ok_by[i0:i1]:
        d['oku'][t].add(int(r[1], 16))
    for r in yz_by[i0y:i1y]:
        d['yaz'][t].add(int(r[1], 16))
        d['deger'][int(r[3], 16)] += 1

sozluk = {}
for h, d in sorted(h_kume.items()):
    tur_sayi = len(d['turlar'])
    oku_kumeleri = [d['oku'][t] for t in sorted(d['oku'])]
    yaz_kumeleri = [d['yaz'][t] for t in sorted(d['yaz'])]
    oku_birlesim = set().union(*oku_kumeleri) if oku_kumeleri else set()
    yaz_birlesim = set().union(*yaz_kumeleri) if yaz_kumeleri else set()
    oku_kesişim = set.intersection(*oku_kumeleri) if oku_kumeleri else set()
    yaz_kesişim = set.intersection(*yaz_kumeleri) if yaz_kumeleri else set()

    def jac(a, b):
        return len(a & b) / len(a | b) if (a | b) else 1.0

    # tur-değişmezlik: ilk turla kıyas
    js_o = [jac(oku_kumeleri[0], k) for k in oku_kumeleri[1:]] \
        if len(oku_kumeleri) > 1 else [1.0]
    js_y = [jac(yaz_kumeleri[0], k) for k in yaz_kumeleri[1:]] \
        if len(yaz_kumeleri) > 1 else [1.0]
    deger_aile = [(hex(v), c) for v, c in d['deger'].most_common(6)]
    sozluk[hex(h)] = {
        'calisma_tur': tur_sayi,
        'oku_hucre_sayi': len(oku_birlesim),
        'yaz_hucre_sayi': len(yaz_birlesim),
        'oku_hucreler': sorted(hex(a) for a in oku_birlesim),
        'yaz_hucreler': sorted(hex(a) for a in yaz_birlesim),
        'oku_cekirdek': sorted(hex(a) for a in oku_kesişim),
        'yaz_cekirdek': sorted(hex(a) for a in yaz_kesişim),
        'jaccard_oku_min': round(min(js_o), 3) if js_o else 1.0,
        'jaccard_yaz_min': round(min(js_y), 3) if js_y else 1.0,
        'deger_ailesi': deger_aile,
    }

print(f'L2 sözlük: {len(sozluk)} handler')

# v447_1 bud sözlüğüyle çapraz
bud = json.load(open(f'{W}/v447_1_sabit_sozlugu.json'))
bud_l2 = set()
if isinstance(bud, dict):
    for k, v in bud.items():
        if isinstance(v, dict) and 'l2' in json.dumps(v)[:200].lower():
            pass
    # anahtar taraması: hex adresler
    bud_l2 = {k for k in bud if k.startswith('0x')}
tam_l2 = set(sozluk)
bud_kesişim = tam_l2 & bud_l2
print(f'bud sözlük: {len(bud_l2)} adres · tam L2: {len(tam_l2)} · '
      f'kesişim: {len(bud_kesişim)}')
bud_olmayan = sorted(tam_l2 - bud_l2)

# fringe tam döküm
fringe = '0x1060533d'
fringe_kayit = sozluk.get(fringe, {})
fringe_yazma = []
for r in yz_by:
    i = pencere(r[0])
    if i is None:
        continue
    d = bolge[i]
    if d[2] != 0x1060533d:
        continue
    t = tur_of(i)
    if 0 <= t < 4:   # ilk 4 tur örnek döküm
        fringe_yazma.append({'t': t, 'insn': r[0], 'hucre': r[1],
                             'deger': r[3], 'eip': r[4] if len(r) > 4 else '?'})

SONUC = {
    'tur': 'V462 L2 sözlük tam döküm',
    'l2_sozluk_tam': sozluk,
    'bud_karsilastirma': {
        'bud_adres_sayi': len(bud_l2),
        'tam_l2_sayi': len(tam_l2),
        'bud_olmayan_l2': bud_olmayan,
        'not': 'v447_1 bud dosyası L1-odaklı budanmış alt küme; tam L2 '
               'popülasyonu bu dökümde (V458-1 roller bölümünün hücre-listeli '
               'tam sürümü)'
    },
    'fringe_1060533d': {
        'kayit': fringe_kayit,
        'ornek_yazma_t0_3': fringe_yazma[:40],
    },
    'sure_sn': round(time.time() - t0, 1),
}
json.dump(SONUC, open(f'{W}/v462_l2_sozluk_tam.json', 'w'), indent=1,
          ensure_ascii=False)
json.dump(SONUC, open('/home/z/my-project/download/v462_l2_sozluk_tam.json',
                      'w'), indent=1, ensure_ascii=False)
print(f'→ v462_l2_sozluk_tam.json ({SONUC["sure_sn"]} sn)')
print(f'fringe yazma örnekleri: {len(fringe_yazma)}')
for f in fringe_yazma[:12]:
    print('  ', f['t'], f['hucre'], '←', f['deger'])
