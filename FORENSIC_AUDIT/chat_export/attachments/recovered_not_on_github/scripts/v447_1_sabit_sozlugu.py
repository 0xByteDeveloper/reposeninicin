#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V447-1: HANDLER SABİT SÖZLÜĞÜ — kod çözücü parametre uzayı.

V446-1 gövde dökümünden (v446_1_handler_govde.json): 218 handler'ın
TÜM anlık sabitleri (xor/add/sub/adc/lea imm) + döndürme miktarları
(rol/ror/shl/shr imm) + FETCH/STORE genişlikleri.

ÜRETİLEN:
  1) genel sabit havuzu: hangi sabit kaç handler'da geçiyor;
  2) anahtar-güncelleme tipi dağılımı (xor bl,cl vs xor ebx,r32);
  3) döndürme miktarı dağılımı;
  4) handler başına 'kod çözücü imzası': sabit listesi + rol seti —
     VM'nin parametre tablosu (delta sözlüğü);
  5) L1/L2 sabit ayrışması (ayrık kümeler mi — tasarım ayrımı?).

Çıktı: v447_1_sabit_sozlugu.json
"""
import json
import re
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()

hv = json.load(open(f'{W}/v446_1_handler_govde.json'))

SABIT_RE = re.compile(r'0x[0-9a-f]+')
ARIT = {'xor', 'add', 'sub', 'adc', 'sbb', 'or', 'and', 'imul'}
DON = {'rol', 'ror', 'shl', 'shr', 'sar', 'rcl', 'rcr'}

havuz = Counter()               # sabit → handler sayısı
havuz_kat = defaultdict(set)    # sabit → {katman}
don_havuz = Counter()
anahtar_tip = Counter()
genislik = Counter()
sozluk = {'l1': [], 'l2': []}

for kat in ('l1', 'l2'):
    for g in hv[kat]['govdeler']:
        sabitler = []
        roller = []
        for t in g['talimatlar']:
            m, op = t['m'], t['op']
            if m in ARIT:
                for s in SABIT_RE.findall(op):
                    v = int(s, 16)
                    if v > 0xff or (v > 0x10 and m in ('xor', 'sub', 'adc')):
                        sabitler.append((m, v))
                        havuz[v] += 1
                        havuz_kat[v].add(kat)
            elif m in DON:
                for s in SABIT_RE.findall(op):
                    v = int(s, 16)
                    if 0 < v < 32:
                        roller.append((m, v))
                        don_havuz[(m, v)] += 1
            if m == 'xor' and op.split(',')[0].strip() in ('bl', 'ebx'):
                anahtar_tip[(kat, op)] += g['calisma']
            if m == 'mov' and op.startswith(('dword ptr [', 'word ptr [',
                                             'byte ptr [')):
                genislik[op.split(' ')[0]] += 1
        sozluk[kat].append({
            'giris': g['giris'], 'calisma': g['calisma'],
            'sabitler': [[m, hex(v)] for m, v in sabitler],
            'roller': [[m, v] for m, v in roller],
            'omurga_uzunluk': len(g['omurga']),
        })

print(f'1) sabit havuzu: {len(havuz)} tekil · toplam geçiş '
      f'{sum(havuz.values())}')
print(f'   en sık 10: {[(hex(k), v) for k, v in havuz.most_common(10)]}')
ortak = {v for v, katlar in havuz_kat.items() if len(katlar) == 2}
print(f'2) L1∩L2 ortak sabit: {len(ortak)} '
      f'({100*len(ortak)/max(1,len(havuz)):.1f}%)')
print(f'3) döndürme havuzu: {dict(don_havuz.most_common(8))}')
print(f'4) anahtar tipi: ')
for (kat, op), c in anahtar_tip.most_common(10):
    print(f'   {kat} · {op}: {c:,} çalışma')
print(f'5) bellek genişliği: {dict(genislik)}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'sabit_tekil': len(havuz),
    'sabit_toplam_gecis': sum(havuz.values()),
    'sabit_en_sik_20': [(hex(k), v) for k, v in havuz.most_common(20)],
    'l1_l2_ortak_sabit': len(ortak),
    'l1_sadece': sum(1 for v, k in havuz_kat.items() if k == {'l1'}),
    'l2_sadece': sum(1 for v, k in havuz_kat.items() if k == {'l2'}),
    'donmusteri_dagilimi': {f'{m} {v}': c for (m, v), c in
                            don_havuz.most_common()},
    'anahtar_tipi': {f'{kat} {op}': c for (kat, op), c in
                     anahtar_tip.most_common()},
    'genislik': dict(genislik),
    'sozluk_l1': sozluk['l1'],
    'sozluk_l2': sozluk['l2'],
}
json.dump(SONUC, open(f'{W}/v447_1_sabit_sozlugu.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn)')
