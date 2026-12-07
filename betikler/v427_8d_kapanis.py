#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-8d: KAPANIŞ — yerel kampanya checkpoint + doğrulama sonucu +
kapanış kaydı push'u."""
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v427d'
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

# güncel kampanya ilerlemesi + doğrulama sonucu + 8a/8b HEAD kayıtları
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v427.jsonl')
kopyala(f'{W}/v427_8c_dogrulama.json', 'v393_ciktilar/v427_8c_dogrulama.json')
kopyala(f'{W}/log/v427_kampanya_s0.log', 'kampanya/log/v427_kampanya_s0.log')
kopyala(f'{W}/v427_ana_push_head.txt', 'v393_ciktilar/v427_ana_push_head.txt')
kopyala(f'{W}/v427_ham_push_head.txt', 'v393_ciktilar/v427_ham_push_head.txt')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'orijinal/indirme_denemeleri.log')

# betikler (8c dahil — Y368 protokolü: betikler arşivde şart)
for f in ('v427_8a_analizler.py', 'v427_8b_ham_push.py',
          'v427_8c_dogrulama.py', 'v427_8d_kapanis.py'):
    kopyala(f'/home/z/my-project/scripts/{f}', f'betikler/{f}')

git('add', '-A')
git('commit', '-m', 'V427-8d: kapanış — bağımsız doğrulama 28/28 (0 hata) · '
                    'kampanya shard-0 ilerlemesi (v427 anlık görüntü) · '
                    'iz sha kanıtları · arşiv HEAD kayıtları')
r = git('push', 'origin', 'HEAD:main')
print(r.stdout[-150:], r.stderr[-200:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                      capture_output=True, text=True).stdout.strip()
print('KAPANIŞ PUSH HEAD:', head[:7])
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')

# disk disiplini
os.system("df -h / | tail -1")
