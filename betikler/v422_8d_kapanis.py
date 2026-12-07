#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V422-8d: kapanış push'u — doğrulama betiği nihai hali + push logu."""
import os
import shutil
import subprocess
import sys

REPO = '/tmp/push_v422_ham/repo'   # 34842bc, temiz olmalı


def git(*a):
    return subprocess.run(['git'] + list(a), cwd=REPO, capture_output=True, text=True)


st = git('status', '--porcelain')
if st.stdout.strip():
    print('TEMİZ DEĞİL:', st.stdout[:200])
    sys.exit(1)
head = git('rev-parse', 'HEAD').stdout.strip()
print('HEAD:', head[:7])
if not head.startswith('34842bc'):
    print('BEKLENMEYEN HEAD')
    sys.exit(1)


def kopyala(src, rel):
    if not os.path.exists(src):
        print(f'  YOK: {src}')
        return
    dst = f'{REPO}/{rel}'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    print(f'  {rel}')


for f in ('v422_8a_ana_push.py', 'v422_8b_ham_push.py',
          'v422_8c_dogrulama.py', 'v422_8d_kapanis.py'):
    kopyala(f'/home/z/my-project/scripts/{f}', f'betikler/{f}')
kopyala('/home/z/my-project/work/v393/log/v422_8b_push.log',
        'ham_veri/v393/log/v422_8b_push.log')

git('add', '-A')
r = git('commit', '-m',
        'V422 KAPANIŞ: bağımsız doğrulama 23/23 (temiz klon: split iz p1/p2 '
        'satır sayıları + baş/son satır spotları kaynakla özdeş · RING_NOTU '
        '· kaynak tamlığı 28/28 · bölge-29 öngörü-kayıtlı · 30-65 36/36 · '
        'bölge-66 öngörüsü · GENEL 80,8) + push betikleri 8a-8d + ham push '
        'logu. (Doğrulama düzeltmeleri: strip tutarlılığı — veri doğruydu, '
        'karşılaştırma kodu hatalıydı; Y336 tamlık kapsamı push-log hariç.)')
if r.returncode != 0:
    print('COMMIT:', r.stdout[-200:], r.stderr[-300:])
    sys.exit(1)
p = git('push', 'origin', 'HEAD:main')
if p.returncode != 0:
    print('PUSH:', p.stdout[-300:], p.stderr[-300:])
    sys.exit(1)
print('PUSH OK:', git('rev-parse', 'HEAD').stdout.strip())
