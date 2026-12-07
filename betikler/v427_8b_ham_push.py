#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-8b: HAM VERİ PUSH'u — v427u1 (MOB) + v427u2 (SING) izleri (gzip)
+ TAM günlükler + iz sha kanıtları."""
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v427b'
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

# ham izler (gzip — GitHub 100MB sınırı içinde)
for f in ('v427u1_tamiz.txt.gz', 'v427u2_tamiz.txt.gz'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')

# TAM günlükler (her iki koşu — iz dosyaları hariç)
for tag in ('v427u1', 'v427u2'):
    for f in glob.glob(f'{W}/{tag}_*.json'):
        ad = os.path.basename(f)
        if ad.endswith('_tamiz.txt'):
            continue
        kopyala(f, f'ham_veri/v393/{ad}')

# koşu günlükleri + betikler
for f in ('log/v427u1.log', 'log/v427u1_baslat.log', 'log/v427u2.log',
          'log/v427u2_baslat.log', 'log/v427_kampanya_s0.log'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/log/{os.path.basename(f)}')
for f in ('v427_kosu_u1.sh', 'v427_kosu_u2.sh', 'v427_0a_modul_tarama.py',
          'v427_0b_modul_zincir.py', 'v427_1_b117_test.py',
          'v427_2a_bolge_kaynak.py', 'v427_2b_koken_zinciri.py',
          'v427_2c_nihai.py', 'v427_4a_prolog_statik.py',
          'v427_4b_prolog_ampirik.py', 'v427_4c_prolog_nihai.py',
          'v427_4d_birlesim.py', 'v427_7_rapor_katalog.py'):
    kopyala(f'/home/z/my-project/scripts/{f}', f'betikler/{f}')

# iz sha kanıtı (gzip üzerinden — yerel .txt sonra silinecek)
sha_kayit = {}
for tag in ('v427u1', 'v427u2'):
    gz = f'{W}/{tag}_tamiz.txt.gz'
    if os.path.exists(gz):
        h = hashlib.sha256(open(gz, 'rb').read()).hexdigest()
        sha_kayit[tag] = {'gz_sha256': h,
                          'gz_boyut': os.path.getsize(gz)}
json.dump(sha_kayit, open(f'{W}/v427_iz_sha.json', 'w'), indent=1)
kopyala(f'{W}/v427_iz_sha.json', 'ham_veri/v393/v427_iz_sha.json')
print('iz sha:', json.dumps(sha_kayit, indent=1))

git('add', '-A')
git('commit', '-m', 'V427-8b: v427u1+v427u2 ham izleri (b117 çift eksen '
                    'kesin; SING VM penceresi yazmaçlı 1,65M satır) + TAM '
                    'günlükler + sha kanıtları')
r = git('push', 'origin', 'HEAD:main')
print(r.stdout[-150:], r.stderr[-200:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                      capture_output=True, text=True).stdout.strip()
print('HAM PUSH HEAD:', head[:7])
open(f'{W}/v427_ham_push_head.txt', 'w').write(head)
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
