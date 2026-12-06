#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-6b: Ham koşu çıktılarının GitHub arşivine push'u (v378 kaybının dersi).
work/v418_arsiv/v393_ham/*.gz → repo ham_veri/v393/ altına.
Tek dosya <90MB, toplam 188MB — GitHub limitleri içinde."""
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
if not PAT:
    print('token yok')
    sys.exit(1)
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v418_ham'
SRC = '/home/z/my-project/work/v418_arsiv/v393_ham'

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


hedef_kok = f'{WORK}/repo/ham_veri/v393'
os.makedirs(hedef_kok, exist_ok=True)
n = 0
for kok, _, dosyalar in os.walk(SRC):
    for ad in dosyalar:
        src = os.path.join(kok, ad)
        rel = os.path.relpath(src, SRC)
        dst = os.path.join(hedef_kok, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        n += 1
print(f'kopyalanan: {n} dosya')

# plan.json da
shutil.copy2('/home/z/my-project/work/v418_arsiv/plan.json',
             f'{WORK}/repo/ham_veri/v393/_arsiv_plan.json')

git('add', 'ham_veri')
git('commit', '-m',
    'V418-6a: ham kosu ciktilarinin arsivi (v378 kaybinin dersi) - '
    '415 dosya gzip 188MB: tam izler, keyloglar, olay halkalari, snapler, '
    'kontrol noktalari, pencere dokumleri, loglar')
r = git('push', 'origin', 'main')
if r.returncode != 0:
    print('PUSH FAIL', r.stderr[-500:])
    sys.exit(1)
print('PUSH OK')
r = git('rev-parse', 'HEAD')
print('commit:', r.stdout.strip())
