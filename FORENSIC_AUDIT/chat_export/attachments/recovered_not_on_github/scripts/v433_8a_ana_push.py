#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-8a: ANA ARŞİV PUSH'u — rapor/katalog/betikler/analiz/kampanya."""
import glob
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v433a'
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


D = '/home/z/my-project/download'
W = '/home/z/my-project/work/v393'

# raporlar (kök)
for f in ('DURUM_RAPORU_V433.md', 'v433_kritik_bulgular.json',
          'v433_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)

# kataloglar (Y395-Y397 eklenmiş hâl)
for f in ('Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f)

# betikler
for f in glob.glob('/home/z/my-project/scripts/v433_*.py') + \
         glob.glob('/home/z/my-project/scripts/v433_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# koşu günlükleri (ana özet)
for f in ('log/v433u1_baslat.log', 'log/v433u1.log',
          'log/v431_kampanya_sing_s0.log'):
    kopyala(f'{W}/{f}', f'log/{os.path.basename(f)}')

# kampanya checkpoint durumu
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v433.jsonl')

# indirme günlüğü
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v433.log')

git('add', '-A')
git('commit', '-m', 'V433-8a: b133 üç-eksen #7 + b134/b135 bonus + b136 '
                    'zincir (yasa 135/135 · denklem 55/55 · zincir 21/21) + '
                    'yedinci çapa 2,7M tam-band (önceki izin tamamı) + '
                    'üretici ÜÇLÜ kol yasası (kapalı form, 18 bant) + işçi '
                    'minimal gramer (46/46 ≤3 sabit) + Y395-Y397')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-200:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                      capture_output=True, text=True).stdout.strip()
print('ANA PUSH HEAD:', head[:7])
# Y357 disiplini: /tmp klonunu hemen temizle
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
