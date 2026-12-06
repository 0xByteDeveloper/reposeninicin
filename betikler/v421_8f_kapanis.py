#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V421-8f: oturum kapanış push'u — arşiv düzeltme ekleri.
DURUM_RAPORU_V421.md bölüm 10 + Yontemler Y336 + betikler 8c/8d/8e nihai
sürümleri + indirme günlüğü anlık görüntüsü (7. tur deneme 6)."""
import os
import shutil
import subprocess
import sys

REPO = '/tmp/push_v421_ham/repo'   # 5199473, temiz olmalı


def git(*a):
    return subprocess.run(['git'] + list(a), cwd=REPO, capture_output=True, text=True)


st = git('status', '--porcelain')
if st.stdout.strip():
    print('TEMİZ DEĞİL:', st.stdout[:200])
    sys.exit(1)
head = git('rev-parse', 'HEAD').stdout.strip()
print('HEAD:', head[:7])
if not head.startswith('5199473'):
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


D = '/home/z/my-project/download'
kopyala(f'{D}/DURUM_RAPORU_V421.md', 'DURUM_RAPORU_V421.md')
kopyala(f'{D}/Yontemler.md', 'Yontemler.md')
for f in ('v421_8c_ham_yol_duzelt.py', 'v421_8d_dogrulama.py',
          'v421_8e_tamamlayici.py', 'v421_8f_kapanis.py'):
    kopyala(f'/home/z/my-project/scripts/{f}', f'betikler/{f}')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v421.log')

git('add', '-A')
r = git('commit', '-m',
        'V421 KAPANIŞ: arşiv yol düzeltmesi (6e0fa74) + tamamlayıcı ham set '
        '(5199473) + nihai bağımsız doğrulama 14/14 (temiz klon: tmp/ yok · '
        'kaynak tamlığı 67/67 · 8M iz gzip+7.999.999 satır+SHA-256 özdeş) + '
        'DURUM_RAPORU bölüm 10 + Y336 (arşiv yol denetimi, kaynak-taraflı '
        'tamlık, süreç çifte-başlatma dersi) + indirme 7. tur anlık görüntü.')
if r.returncode != 0:
    print('COMMIT:', r.stdout[-200:], r.stderr[-300:])
    sys.exit(1)
p = git('push', 'origin', 'HEAD:main')
if p.returncode != 0:
    print('PUSH:', p.stdout[-300:], p.stderr[-300:])
    sys.exit(1)
print('PUSH OK:', git('rev-parse', 'HEAD').stdout.strip())
