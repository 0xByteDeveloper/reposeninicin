#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V425-8d: kapanış push'u — güncellenmiş raporlar (Y361 dahil) +
doğrulama betiği + kalan betikler. 241d5ec üstüne."""
import glob
import os
import shutil
import subprocess

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/reposeninicin.git"
WORK = '/tmp/push_v425d'
if os.path.exists(WORK):
    shutil.rmtree(WORK)
os.makedirs(WORK)
r = subprocess.run(['git', 'clone', '--depth', '1', URL, 'repo'], cwd=WORK,
                   capture_output=True, text=True)
if not os.path.exists(f'{WORK}/repo/.git'):
    print('CLONE FAIL', r.stderr[-300:])
    raise SystemExit(1)


def git(*a):
    return subprocess.run(['git'] + list(a), cwd=f'{WORK}/repo',
                          capture_output=True, text=True)


D = '/home/z/my-project/download'
R = f'{WORK}/repo'
# güncellenmiş raporlar + katalog
for f in ('DURUM_RAPORU_V425.md', 'v425_kritik_bulgular.json',
          'v425_tamamlanma_analizi.json', 'Yontemler.md'):
    shutil.copy2(f'{D}/{f}', f'{R}/{f}')
# kalan v425 betikleri
for f in glob.glob('/home/z/my-project/scripts/v425_*.py') + \
         glob.glob('/home/z/my-project/scripts/v425_*.sh'):
    shutil.copy2(f, f'{R}/betikler/{os.path.basename(f)}')
git('add', '-A')
git('commit', '-m', 'V425-8d kapanış: Y361 yürüyüş semantiği (XOR-kamufle '
                    'CRC32, 256/256) + tamamlanma 84,2 + doğrulama betiği')
r = git('push', 'origin', 'HEAD:main')
print(r.stdout[-200:], r.stderr[-200:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=R,
                      capture_output=True, text=True).stdout.strip()
print('KAPANIŞ HEAD:', head[:7])
