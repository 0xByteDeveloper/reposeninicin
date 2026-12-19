#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-8b: HAM VERİ PUSH'u — v431u1 izi (gzip) + TAM günlükler + analiz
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
WORK = '/tmp/push_v431b'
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
kopyala(f'{W}/v431u1_tamiz.txt.gz', 'ham_veri/v393/v431u1_tamiz.txt.gz')

# TAM günlükler
for f in glob.glob(f'{W}/v431u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')

# analiz sonuçları
for f in ('v431_1_b121_test.json', 'v431_2_uretici_gap4.json',
          'v431_2b_toplayici_kaynak.json', 'v431_2c_bellek_kaynak.json',
          'v431_2d_komut_cozumleme.json', 'v431_2e_zincir_arkeoloji.json',
          'v431_2_nihai.json', 'v431_3a_isci_kesif.json',
          'v431_3b_isci_boru.json', 'v431_3c_isci_kapali.json',
          'v431_3d_isci_final.json', 'v431_kritik_bulgular.json',
          'v431_tamamlanma_analizi.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')

# koşu günlükleri
for f in ('log/v431u1.log', 'log/v431u1_baslat.log',
          'log/v431_kampanya_sing_s0.log'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/log/{os.path.basename(f)}')

# betikler (V431 üretimi)
for f in glob.glob('/home/z/my-project/scripts/v431_*.py') + \
         glob.glob('/home/z/my-project/scripts/v431_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# teslimatlar
for f in ('DURUM_RAPORU_V431.md', 'v431_kritik_bulgular.json',
          'v431_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'/home/z/my-project/download/{f}', f'teslimatlar/{f}')

# iz sha kanıtı
sha_kayit = {}
gz = f'{W}/v431u1_tamiz.txt.gz'
if os.path.exists(gz):
    h = hashlib.sha256(open(gz, 'rb').read()).hexdigest()
    satir = sum(1 for _ in gzip.open(gz, 'rt'))
    sha_kayit['v431u1'] = {'gz_sha256': h, 'satir': satir}
txt = f'{W}/v431u1_tamiz.txt'
if os.path.exists(txt):
    h = hashlib.sha256(open(txt, 'rb').read()).hexdigest()
    sha_kayit['v431u1']['txt_sha256'] = h
    sha_kayit['v431u1']['txt_gz_ozdes'] = (
        h == hashlib.sha256(gzip.open(gz, 'rb').read()).hexdigest())
json.dump(sha_kayit, open(f'{W}/v431_iz_sha.json', 'w'), indent=1)
kopyala(f'{W}/v431_iz_sha.json', 'ham_veri/v393/v431_iz_sha.json')

git('add', '-A')
git('commit', '-m',
    'V431-8b: ham veri — v431u1 izi (sha kanıtlı, 1,26M satır) + b121 '
    'üç-eksen + b122 bonus üç-eksen + üretici zinciri komut-seviyesi '
    'arkeolojisi + işçi gövde evrensel yapı (1228/1228 kapalı form)')
r = git('push', 'origin', 'main')
print('push:', (r.stdout + r.stderr)[-200:])
if r.returncode != 0:
    print('PUSH FAIL')
    sys.exit(1)
r = git('rev-parse', 'HEAD')
commit = r.stdout.strip()
open(f'{W}/v431_8b_commit.txt', 'w').write(commit)
print('HAM COMMIT:', commit)
shutil.rmtree(WORK)
print('temizlik tamam')
