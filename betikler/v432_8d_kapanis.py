#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432-8d: KAPANIŞ — doğrulama kaydı + kampanya anlık görüntüsü +
teslimatlar + kapanış push'u."""
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v432d'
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
D = '/home/z/my-project/download'

kopyala(f'{W}/v432_8c_dogrulama_kaydi.json',
        'ham_veri/v393/v432_8c_dogrulama_kaydi.json')
kopyala(f'{W}/v432_8b_commit.txt', 'ham_veri/v393/v432_8b_commit.txt')
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl',
        'ham_veri/v393/v432_sing_ckpt_s0_anlik.jsonl')
kopyala(f'{W}/log/v431_kampanya_sing_s0.log',
        'ham_veri/v393/log/v431_kampanya_sing_s0.log')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v432_kapanis.log')
# teslimatlar (nihai hâl)
for f in ('DURUM_RAPORU_V432.md', 'v432_kritik_bulgular.json',
          'v432_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')

git('add', '-A')
git('commit', '-m',
    'V432-8d KAPANIŞ: bağımsız doğrulama (temiz klon) — on döngü üç-eksen '
    '(yasa 132/132 · denklem 52/52 · zincir 17/17) + 1,26M altıncı çapa + '
    'üretici 5-imza 14/14 + kol-AND 14/14 + M-çözümü + model v3; '
    'v432u1 .txt sha-özdeşliği sonrası silindi')
r = git('push', 'origin', 'main')
print('push:', (r.stdout + r.stderr)[-200:])
if r.returncode != 0:
    print('PUSH FAIL')
    sys.exit(1)
r = git('rev-parse', 'HEAD')
print('KAPANIŞ HEAD:', r.stdout.strip()[:7])
shutil.rmtree(WORK, ignore_errors=True)
print('kapanış tamam')
