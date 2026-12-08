#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432-8b: HAM VERİ PUSH'u — v432u1 izi (gzip) + TAM günlükler + analiz
JSON'ları + iz sha kanıtları + betikler + teslimatlar."""
import glob
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v432b'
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


def kopyala(src, rel):
    if not os.path.exists(src):
        print(f'  YOK: {src}')
        return
    dst = f'{WORK}/repo/{rel}'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


W = '/home/z/my-project/work/v393'

# ham iz (gzip)
kopyala(f'{W}/v432u1_tamiz.txt.gz', 'ham_veri/v393/v432u1_tamiz.txt.gz')

# TAM günlükler
for f in glob.glob(f'{W}/v432u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')

# analiz sonuçları
for f in ('v432_1_b123_test.json', 'v432_2a_gap_kesif.json',
          'v432_2b_gap_yapi.json', 'v432_2c_uretici_yasalar.json',
          'v432_2d_kol_zinciri.json', 'v432_3a_isci_model_v3.json',
          'v432_3b_kacak_varyant.json', 'v432_kritik_bulgular.json',
          'v432_tamamlanma_analizi.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')

# koşu günlükleri
for f in ('log/v432u1.log', 'log/v432u1_baslat.log', 'log/v432_3a.log',
          'log/v431_kampanya_sing_s0.log'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/log/{os.path.basename(f)}')

# betikler (V432 üretimi)
for f in glob.glob('/home/z/my-project/scripts/v432_*.py') + \
         glob.glob('/home/z/my-project/scripts/v432_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# teslimatlar
for f in ('DURUM_RAPORU_V432.md', 'v432_kritik_bulgular.json',
          'v432_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'/home/z/my-project/download/{f}', f'teslimatlar/{f}')

# iz sha kanıtı (txt + gz özdeşliği)
sha_kayit = {}
gz = f'{W}/v432u1_tamiz.txt.gz'
if os.path.exists(gz):
    h = hashlib.sha256(open(gz, 'rb').read()).hexdigest()
    satir = sum(1 for _ in gzip.open(gz, 'rt'))
    sha_kayit['v432u1'] = {'gz_sha256': h, 'satir': satir}
txt = f'{W}/v432u1_tamiz.txt'
if os.path.exists(txt):
    h = hashlib.sha256(open(txt, 'rb').read()).hexdigest()
    sha_kayit['v432u1']['txt_sha256'] = h
    sha_kayit['v432u1']['txt_gz_ozdes'] = (
        h == hashlib.sha256(gzip.open(gz, 'rb').read()).hexdigest())
json.dump(sha_kayit, open(f'{W}/v432_iz_sha.json', 'w'), indent=1)
kopyala(f'{W}/v432_iz_sha.json', 'ham_veri/v393/v432_iz_sha.json')

git('add', '-A')
git('commit', '-m',
    'V432-8b: ham veri — v432u1 izi (sha kanıtlı, 2,7M satır) + b123-b132 '
    'on üç-eksen + üretici 5-imza yasası + kol-AND + işçi model v3 '
    '(467 aday varyant taraması)')
r = git('push', 'origin', 'main')
print('push:', (r.stdout + r.stderr)[-200:])
if r.returncode != 0:
    print('PUSH FAIL')
    sys.exit(1)
r = git('rev-parse', 'HEAD')
commit = r.stdout.strip()
open(f'{W}/v432_8b_commit.txt', 'w').write(commit)
print('HAM COMMIT:', commit)
shutil.rmtree(WORK)
print('temizlik tamam')
