#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-8b2: TAMAMLAYICI HAM PUSH — head-SIGPIPE kurbanı iki analiz
dosyası (v431_3a_isci_kesif.json · v431_2d_komut_cozumleme.json)."""
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/reposeninicin.git"
WORK = '/tmp/push_v431b2'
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


for f in ('v431_3a_isci_kesif.json', 'v431_2d_komut_cozumleme.json'):
    src = f'/home/z/my-project/work/v393/{f}'
    os.makedirs(f'{WORK}/repo/ham_veri/v393', exist_ok=True)
    shutil.copy2(src, f'{WORK}/repo/ham_veri/v393/{f}')

git('add', '-A')
git('commit', '-m',
    'V431-8b2: tamamlayıcı — işçi gövde keşif dökümü + üretici komut '
    'çözümlemesi (head-SIGPIPE kaybı telafi)')
r = git('push', 'origin', 'main')
print('push:', (r.stdout + r.stderr)[-200:])
if r.returncode != 0:
    sys.exit(1)
print('TAMAM:', subprocess.run(['git', 'rev-parse', 'HEAD'],
                               cwd=f'{WORK}/repo', capture_output=True,
                               text=True).stdout.strip()[:7])
shutil.rmtree(WORK)
