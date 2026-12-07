#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V425-8a: ana arşiv push'u — rapor/katalog/betikler/analiz/kampanya."""
import glob
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v425a'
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
for f in ('DURUM_RAPORU_V425.md', 'v425_kritik_bulgular.json',
          'v425_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)

# kataloglar (Y357-Y360 eklenmiş hâl)
for f in ('Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f)

# betikler
for f in glob.glob('/home/z/my-project/scripts/v425_*.py') + \
         glob.glob('/home/z/my-project/scripts/v425_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# koşu günlükleri
for f in ('log/v425u1.log', 'log/v425u1_baslat.log', 'log/v425d1.log',
          'log/v425d1_iz_ozeti.txt'):
    kopyala(f'{W}/{f}', f'log/{os.path.basename(f)}')

# analiz çıktıları
for f in ('v425_1b_b111_test.json', 'v425_1c_sonuc.json',
          'v425_3a_sing_dispatch_derinlik.json',
          'v424_1d_b111_ongoru.json'):
    kopyala(f'{W}/{f}', f'v393_ciktilar/{f}')

# kampanya checkpoint durumu
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v425.jsonl')

# indirme günlüğü
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v425.log')

git('add', '-A')
git('commit', '-m', 'V425-8a: b111 testi (yasa 113/113) + iz-bütünlüğü '
                    'çözümü (Y357-Y360) + SING dispatch derinliği')
r = git('push', 'origin', 'HEAD:main')
print(r.stdout[-300:], r.stderr[-300:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                      capture_output=True, text=True).stdout.strip()
print('ANA PUSH HEAD:', head[:7])
