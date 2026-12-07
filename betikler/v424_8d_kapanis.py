#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V424-8d: kapanış push'u — 8b'deki iki hatanın onarımı:
(1) Y336 nüksü: kopyala_gz'e MUTLAK yol verildi → repo içinde iç içe
    tmp/push_v424_ham/repo/… ağacı oluştu. Onarım: sahte ağaç silinir,
    koşu günlükleri ham_veri/v393/kosu_v424u1/'ye REL-yolla kopyalanır.
(2) 2b öz-off-by-one: '16.000.000/16.000.000' yanlıştı — json 15.999.999
    (#16.000.001-#31.999.999). Rapor/TotalGuided/tamamlanma düzeltildi.
Ayrıca: düzeltilmiş rapor/kataloglar + doğrulama betiği + push logları."""
import glob
import gzip
import os
import shutil
import subprocess
import sys

REPO = '/tmp/push_v424_ham/repo'   # fd3488d, temiz olmalı
W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'


def git(*a):
    return subprocess.run(['git'] + list(a), cwd=REPO,
                          capture_output=True, text=True)


st = git('status', '--porcelain')
if st.stdout.strip():
    print('TEMİZ DEĞİL:', st.stdout[:200])
    sys.exit(1)
head = git('rev-parse', 'HEAD').stdout.strip()
print('HEAD:', head[:7])
if not head.startswith('fd3488d'):
    print('BEKLENMEYEN HEAD')
    sys.exit(1)


def kopyala(src, rel):
    if not os.path.exists(src):
        print(f'  YOK: {src}')
        return
    dst = f'{REPO}/{rel}'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def kopyala_gz(src, rel, esik=3 * 1024 * 1024):
    if not os.path.exists(src):
        print(f'  YOK: {src}')
        return
    dst = f'{REPO}/{rel}'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.getsize(src) > esik:
        with open(src, 'rb') as fi, gzip.open(dst + '.gz', 'wb', 6) as fo:
            shutil.copyfileobj(fi, fo)
        print(f'  {rel}.gz ({os.path.getsize(src)/1e6:.1f} MB → '
              f'{os.path.getsize(dst + ".gz")/1e6:.1f} MB)')
    else:
        shutil.copy2(src, dst)
        print(f'  {rel} ({os.path.getsize(src)/1e3:.1f} KB)')


# (1) sahte ağacı sil (repo içindeki tmp/)
sahte = f'{REPO}/tmp'
if os.path.exists(sahte):
    shutil.rmtree(sahte)
    print('sahte tmp/ ağacı silindi (Y336 nüksü onarımı)')

# koşu günlükleri — REL yolla (Y336: rel HER ZAMAN repo-göreli)
for ad in ('v424u1_ozet', 'v424u1_olay_yazma', 'v424u1_olay_okuma',
           'v424u1_son_yazma', 'v424u1_son_okuma', 'v424u1_keylog',
           'v424u1_blob_sira', 'v424u1_sayfa_okuma', 'v424u1_sayfa_yazma',
           'v424u1_api_insn', 'v424u1_rdtsc'):
    kopyala_gz(f'{W}/{ad}.json', f'ham_veri/v393/kosu_v424u1/{ad}.json')

# (2) düzeltilmiş rapor/katalog/tamamlanma
for f in ('DURUM_RAPORU_V424.md', 'v424_tamamlanma_analizi.json',
          'TotalGuided.md'):
    kopyala(f'{D}/{f}', f)

# doğrulama + kapanış betikleri (nihai hâl)
for f in (glob.glob('/home/z/my-project/scripts/v424_8c_dogrulama.py')
          + glob.glob('/home/z/my-project/scripts/v424_8d_kapanis.py')):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# push logları
for f in ('v424_8a_push.log', 'v424_8b_push.log'):
    kopyala(f'{W}/log/{f}', f'log/{f}')

git('add', '-A')
r = git('commit', '-m',
        'V424 kapanış: 8b onarımı — (1) Y336 nüksü: koşu günlükleri '
        'mutlak-yol hatasıyla repo-içi tmp/ ağacına düşmüştü; silindi, '
        'ham_veri/v393/kosu_v424u1/ düzgün kopyalandı (TAM yazma 210.031 '
        'İLK kayıttan + okuma 201.772). (2) 2b düzeltme: 15.999.999/'
        '15.999.999 (#16.000.001-#31.999.999) — "16.000.000" öz-off-by-'
        'one idi; rapor/TotalGuided/tamamlanma düzeltildi. Doğrulama '
        'betiği + push logları eklendi')
if r.returncode != 0:
    print('COMMIT:', r.stdout[-200:], r.stderr[-300:])
p = git('push', 'origin', 'HEAD:main')
if p.returncode != 0:
    print('PUSH:', p.stdout[-300:], p.stderr[-300:])
else:
    head = git('rev-parse', 'HEAD').stdout.strip()
    print(f'KAPANIŞ PUSH OK — HEAD {head[:7]}')
    with open(f'{W}/log/v424_8d_push.log', 'w') as f:
        f.write(f'head: {head}\n')
