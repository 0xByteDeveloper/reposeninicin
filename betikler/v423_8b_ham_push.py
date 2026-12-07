#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-8b: ham arşiv push'u — 32M iz SPLIT 4 gzip parça + olay günlükleri
+ payload örneği + emülasyon/çıkarım logları.
GitHub tek dosya <90MB kısıtı: 2.87GB iz → 4 parça (8M+8M+8M+7.999.999
satır) ayrı gzip (-6). Y349 dump-cap dersi belgelenmiş hâlde (yazma
günlüğü YİNE 60.000 olay — v373_diff.py:1105 [-60000:] dilimleyicisi;
kurban: ≤#12.787.195 yazmaları; telafi: v421t7+v422t9 birleşimi +
determinizm + izden commit çıkarımı)."""
import gzip
import os
import shutil
import subprocess
import sys
import time

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = (f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/"
       f"reposeninicin.git")
WORK = '/tmp/push_v423_ham'
W = '/home/z/my-project/work/v393'
IZIN = f'{W}/v423u1_tamiz.txt'

if os.path.exists(WORK):
    shutil.rmtree(WORK)
os.makedirs(WORK)
r = subprocess.run(['git', 'clone', '--depth', '1', URL, 'repo'], cwd=WORK,
                   capture_output=True, text=True)
if not os.path.exists(f'{WORK}/repo/.git'):
    print('CLONE FAIL', r.stderr[-300:])
    sys.exit(1)


def git(*a):
    return subprocess.run(['git'] + list(a), cwd=f'{WORK}/repo',
                          capture_output=True, text=True)


def kopyala_gz(src, rel, esik=3 * 1024 * 1024):
    if not os.path.exists(src):
        print(f'  YOK: {src}')
        return
    dst = f'{WORK}/repo/{rel}'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.getsize(src) > esik:
        with open(src, 'rb') as fi, gzip.open(dst + '.gz', 'wb', 6) as fo:
            shutil.copyfileobj(fi, fo)
        print(f'  {rel}.gz ({os.path.getsize(src)/1e6:.1f} MB → gz '
              f'{os.path.getsize(dst + ".gz")/1e6:.1f} MB)')
    else:
        shutil.copy2(src, dst)
        print(f'  {rel} ({os.path.getsize(src)/1e3:.1f} KB)')


t0 = time.time()
# ---- 32M iz split: 8M satırlık 4 parça ----
os.makedirs(f'{WORK}/repo/ham_veri/v393', exist_ok=True)
sayilar = [0, 0, 0, 0]
fh = [gzip.open(f'{WORK}/repo/ham_veri/v393/v423u1_tamiz.p{i+1}.txt.gz',
                'wb', 6) for i in range(4)]
with open(IZIN, 'rb') as fi:
    for i, line in enumerate(fi, 1):
        k = min((i - 1) // 8_000_000, 3)
        fh[k].write(line)
        sayilar[k] += 1
for f in fh:
    f.close()
boyutlar = [os.path.getsize(
    f'{WORK}/repo/ham_veri/v393/v423u1_tamiz.p{i+1}.txt.gz') / 1e6
    for i in range(4)]
print(f'iz split: {[f"{s:,}" for s in sayilar]} satır · gz '
      f'{[f"{b:.1f} MB" for b in boyutlar]} · {time.time()-t0:.0f} sn')
assert sayilar == [8_000_000, 8_000_000, 8_000_000, 7_999_999]

# ---- olay günlükleri ----
for f in ('v423u1_olay_yazma.json', 'v423u1_olay_okuma.json',
          'v423u1_keylog.json', 'v423u1_olay_ring.txt',
          'v423u1_son_okuma.json', 'v423u1_son_yazma.json',
          'v423u1_sayfa_okuma.json', 'v423u1_sayfa_yazma.json',
          'v423u1_blob_sira.json', 'v423u1_olay_yigin.bin',
          'v423u1_ozet.json', 'v423u1_api_insn.json', 'v423u1_rdtsc.json'):
    kopyala_gz(f'{W}/{f}', f'ham_veri/v393/{f}')

# ---- payload örneği (izden geri çıkarılan runtime yük) ----
kopyala_gz(f'{W}/v423_3c_payload_ornek.bin', 'ham_veri/v393/'
           'v423_3c_payload_ornek.bin')

# ---- koşu + emülasyon + çıkarım logları ----
for f in ('v423u1.log', 'v423u1_baslat.log'):
    kopyala_gz(f'{W}/log/{f}', f'ham_veri/v393/log/{f}')
for f in ('v423_1a.log', 'v423_1a_emulasyon.log', 'v423_1c.log',
          'v423_1c_emulasyon.log', 'v423_1d.log', 'v423_1d_emulasyon.log',
          'v423_3a.log'):
    kopyala_gz(f'{W}/log/{f}', f'ham_veri/v393/log/{f}')

# ---- Y349 dump-cap notu ----
with open(f'{WORK}/repo/ham_veri/v393/v423u1_DUMP_NOTU.md', 'w') as f:
    f.write('''# v423u1 yazma-günlüğü notu (Y349 — Y340 teşhis düzeltmesi)
YAZRING=800.000 konfigüre edildi; olay_yazma.json YİNE tam 60.000 olay
(ilk insn #12.787.196 — ≤#12.787.195 yazmaları günlükte yok).
Kök neden: v373_diff.py:1105 döküm dilimleyicisi `[-60000:]` — deque
800K dolabiliyordu, DÖKÜM 60K kısılıyordu. Y340'ın "halka 60.000
kapasiteli" teşhisi yanlıştı (okuma dökümü zaten tam: 156.628 olay).
v373_diff.py yamalandı (tam deque dökümü) — V424+ koşuları TAM günlükler.
Telafi (bu koşu): v421t7 (≤#7.991.281) + v422t9 (#8.363.174-16M) +
v423u1 (#12.787.196-29.361.758) birleşimi + determinizm (ilk 16M satır
birebir) + izden commit çıkarımı (previous-line deseni) — hiçbir analiz
etkilenmedi.
''')

git('add', '-A')
r = git('commit', '-m',
        'V423 HAM: v423u1 32M iz-ufku koşusu — tam iz SPLIT 4 gzip parça '
        '(2.87 GB → 4×8M satır; determinizm kanıtı [ilk 16M satır 16M '
        'iziyle bayt-bayt] + bölge 66-84 birincil verisi) + olay '
        'günlükleri (Y349 DUMP-CAP dersi: yazma yine 60K — kök neden '
        'döküm dilimleyicisi, v373 yamalandı) + İZDEN GERİ ÇIKARILMIŞ '
        'runtime payload örneği (164.889 bayt) + koşu/emülasyon/çıkarım '
        'logları')
if r.returncode != 0:
    print('COMMIT:', r.stdout[-200:], r.stderr[-300:])
p = git('push', 'origin', 'HEAD:main')
if p.returncode != 0:
    print('PUSH:', p.stdout[-300:], p.stderr[-300:])
else:
    head = git('rev-parse', 'HEAD').stdout.strip()
    print(f'HAM PUSH OK — HEAD {head[:7]}')
    with open(f'{W}/log/v423_8b_push.log', 'w') as f:
        f.write(f'head: {head}\nparcalar: {sayilar}\n'
                f'gz_mb: {[round(b, 1) for b in boyutlar]}\n')
