#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V455-9: BAĞIMSIZ DOĞRULAMA — V455 teslimatı taze yeniden hesap."""
import json
import os
import subprocess
import sys

D = '/home/z/my-project/download'
W = '/home/z/my-project/work/v393'
testler = []


def tk(ad, tam, detay=''):
    testler.append({'ad': ad, 'tam': tam, 'detay': detay})
    print(f"  [{'TAM' if tam else 'FAIL'}] {ad} {detay}")


print('=== V455-9 BAĞIMSIZ DOĞRULAMA ===')
for f in ('DURUM_RAPORU_V455.md', 'v455_kritik_bulgular.json',
          'v455_tamamlanma_analizi.json'):
    tk(f'teslimat {f}', os.path.getsize(f'{D}/{f}') > 500,
       f'({os.path.getsize(f"{D}/{f}"):,} B)')
for f in ('v455_1_kampanya_analiz.json',
          'v455_2_kampanya_analiz_duzeltilmis.json'):
    tk(f'ham {f}', os.path.exists(f'{W}/{f}'))

# süreç topolojisi: çift koşu BİTMİŞ olmalı, iki süreç (s0+s1) çalışmalı
r = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
satirlar = [l for l in r.stdout.splitlines() if 'v418_2c' in l and 'grep' not in l]
tk('çift koşu bitti (tek shard-0 süreci)',
   sum(1 for l in satirlar if 'tara 0' in l or l.strip().endswith('0')) <= 1,
   f'({len(satirlar)} kampanya süreci: {[l.split()[1] for l in satirlar]})')
tk('shard-1 süreci çalışıyor',
   any('tara 1' in l for l in satirlar))

# ckpt durumları
s0 = sum(1 for _ in open(f'{W}/v418_2c_ckpt_s0.jsonl'))
tk('shard-0 ckpt ≥ 426', s0 >= 426, f'({s0})')
s1yol = f'{W}/v418_2c_ckpt_s1.jsonl'
tk('shard-1 ckpt dosyası var', os.path.exists(s1yol))

# düzeltilmiş analiz yeniden hesap (bağımsız)
sat = [json.loads(l) for l in open(f'{W}/v418_2c_ckpt_s0.jsonl')]
seg = [[sat[0]]]
for i in range(1, len(sat)):
    if sat[i]['sure_sn'] < sat[i - 1]['sure_sn']:
        seg.append([])
    seg[-1].append(sat[i])
artis = []
for s in seg:
    for j in range(1, len(s)):
        d = s[j]['sure_sn'] - s[j - 1]['sure_sn']
        if d >= 0:
            artis.append(d)
ort = sum(artis) / len(artis)
medyan = sorted(artis)[len(artis) // 2]
A = json.load(open(f'{W}/v455_2_kampanya_analiz_duzeltilmis.json'))
tk('medyan ≈ 47 sn (yeniden hesap)',
   abs(medyan - A['gercek_birim_sure']['medyan_sn']) <= max(3, 0.05 * medyan),
   f'(benim {medyan:.0f} · kayıt {A["gercek_birim_sure"]["medyan_sn"]})')
tk('ort ≈ 164 sn (yeniden hesap)',
   abs(ort - A['gercek_birim_sure']['ort_sn']) <= max(5, 0.05 * ort),
   f'(benim {ort:.0f} · kayıt {A["gercek_birim_sure"]["ort_sn"]})')
tk('restart sayısı 9',
   A['segmentler']['restart_sayisi'] == len(seg) - 1,
   f'({len(seg)-1})')
eta_tam = max((1303 - s0) * ort / 3600, 1303 * ort / 3600)
tk('ETA ~59 sa mertebesi', 40 <= eta_tam <= 80,
   f'(yeniden {eta_tam:.0f} sa · kayıt {A["eta_saat"]["tam_uzay_paralel"]})')

# kritik bulgu + rapor
K = json.load(open(f'{D}/v455_kritik_bulgular.json'))
tk('kritik bulgu 6 başlık',
   len([k for k in K if k not in ('tur', 'zaman', 'yontem')]) == 6)
rp = open(f'{D}/DURUM_RAPORU_V455.md').read()
for ifade in ('2× hızland', '~59 SAAT', 'P(0 hit)=%61', 'k=0xd2de0f0d',
              'Y449', '9 restart'):
    tk(f'rapor içeriği: {ifade!r}', ifade in rp)
tk('Yontemler Y449', 'YÖNTEM Y449' in open(f'{D}/Yontemler.md').read())

sonuc = f"{sum(1 for x in testler if x['tam'])}/{len(testler)} TAM"
print(f'\nSONUÇ: {sonuc}')
json.dump({'tur': 'V455-9 bağımsız doğrulama',
           'zaman': __import__('time').strftime('%Y-%m-%d %H:%M:%S'),
           'sonuc': sonuc, 'testler': testler},
          open(f'{W}/v455_9_dogrulama.json', 'w'), indent=1, ensure_ascii=False)
