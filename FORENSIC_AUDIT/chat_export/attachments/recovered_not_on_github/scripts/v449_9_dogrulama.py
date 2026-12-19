#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V449-9: BAĞIMSIZ DOĞRULAMA — push sonrası taze klonla kanıt kontrolü.

Taze klon → teslimat/ham dosyaların varlığı + sha birebirliği + sayımlar.
10 madde: (1-4) dört teslimat dosyası sha · (5) v449s1 oku-pencere sha ·
(6) v449s2 oku-pencere sha · (7) ham analiz sayısı · (8) betik sayısı ·
(9) V448 raporu arşivde · (10) kapanış JSON içeriği.
"""
import hashlib
import json
import os
import shutil
import subprocess
import time

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/reposeninicin.git"
T = '/tmp/dogrulama_v449'
if os.path.exists(T):
    shutil.rmtree(T)
os.makedirs(T)
t0 = time.time()
subprocess.run(['git', 'clone', '--depth', '1', URL, 'repo'], cwd=T,
               capture_output=True, text=True)
R = f'{T}/repo'
D = '/home/z/my-project/download'
W = '/home/z/my-project/work/v393'


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


TESTLER = []


def kontrol(ad, kosul, detay=''):
    TESTLER.append((ad, bool(kosul), detay))
    print(f'  [{"TAM" if kosul else "FAIL"}] {ad} {detay}')


print('BAĞIMSIZ DOĞRULAMA (taze klon):')
# 1-4: teslimatlar
for f in ('DURUM_RAPORU_V448.md', 'DURUM_RAPORU_V449.md',
          'v449_kritik_bulgular.json', 'v449_tamamlanma_analizi.json'):
    a, b = f'{R}/teslimatlar/{f}', f'{D}/{f}'
    kontrol(f'teslimat {f}', os.path.exists(a) and os.path.exists(b)
            and sha(a) == sha(b))

# 5-6: koşu ürünleri
for f in ('v449s1_oku_pencere.json', 'v449s2_oku_pencere.json'):
    a, b = f'{R}/ham_veri/v393/{f}', f'{W}/{f}'
    kontrol(f'ham {f}', os.path.exists(a) and sha(a) == sha(b),
            f'({os.path.getsize(b):,} B)')

# 7: ham analiz sayısı
ham = [x for x in os.listdir(f'{R}/ham_veri/v393') if x.startswith('v449_')
       or x.startswith('v449s')]
kontrol('ham v449 dosya sayısı >= 16', len(ham) >= 16, f'({len(ham)} dosya)')

# 8: betikler
bet = [x for x in os.listdir(f'{R}/betikler') if x.startswith('v449_')]
kontrol('betik v449 sayısı >= 10', len(bet) >= 10, f'({len(bet)} betik)')

# 9: V448 raporu artık arşivde
kontrol('DURUM_RAPORU_V448.md arşivde (gecikmiş kapanış)',
        os.path.exists(f'{R}/DURUM_RAPORU_V448.md'))

# 10: kapanış içeriği
k = json.load(open(f'{R}/ham_veri/v393/v449_8d_kapanis.json'))
kontrol('kapanış ana bulgu kaydı', '126 tur = 126 karakter'
        in k.get('ana_bulgu', ''))

tam = sum(1 for _a, ok, _d in TESTLER if ok)
SONUC = {
    'tur': 'V449-9 bağımsız doğrulama',
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'sonuc': f'{tam}/{len(TESTLER)} TAM',
    'testler': [{'ad': a, 'tam': ok, 'detay': d} for a, ok, d in TESTLER],
}
json.dump(SONUC, open(f'{W}/v449_9_dogrulama.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\nSONUÇ: {tam}/{len(TESTLER)} TAM · {time.time()-t0:.0f} sn')
if tam < len(TESTLER):
    raise SystemExit(1)
