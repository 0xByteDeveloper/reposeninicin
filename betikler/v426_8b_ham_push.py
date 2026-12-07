#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-8b: HAM VERİ PUSH'u — v426u1/v426u2 izleri (gzip) + TAM günlükler
+ analiz çıktıları + motor kurtarma kanıtları."""
import glob
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v426b'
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

# ham izler (gzip, <100MB GitHub sınırı içinde)
for f in ('v426u1_tamiz.txt.gz', 'v426u2_tamiz.txt.gz'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')

# TAM günlükler (her iki koşu)
for tag in ('v426u1', 'v426u2'):
    for f in glob.glob(f'{W}/{tag}_*.json'):
        ad = os.path.basename(f)
        if ad.endswith('_tamiz.txt'):
            continue
        kopyala(f, f'ham_veri/v393/{ad}')

# koşu günlükleri
for f in ('log/v426u1.log', 'log/v426u1_baslat.log', 'log/v426u2.log',
          'log/v426u2_baslat.log', 'log/v426p1.log', 'log/v426_2b_b84_derin.log',
          'log/v426_kampanya_kontrol.log', 'log/v414s3.log',
          'log/v414s3_regen_baslat.log'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/log/{os.path.basename(f)}')

# v414s3 regen günlükleri (kurtarma kanıtı)
for f in glob.glob(f'{W}/v414s3_*.json'):
    ad = os.path.basename(f)
    if ad == 'v414s3_tamiz.txt':
        continue
    kopyala(f, f'ham_veri/v393/v414s3_regen_{ad}')

# analiz çıktıları
for f in ('v426_0a_motor_sonda.json', 'v426_1b_b114_test.json',
          'v426_1e_b116_test.json', 'v426_2a_bolge_tablosu.json',
          'v426_2b_b84_derin.json', 'v426_2c_sing_regen_dogrulama.json',
          'v426_2d_bolge_yukleyici.json', 'v426_4a_sing_vm_program_haritasi.json',
          'v426_4b_sing_vm_cevrim_refine.json',
          'v426_4c_sing_vm_nihai_harita.json'):
    kopyala(f'{W}/{f}', f'v393_ciktilar/{f}')

# iz sha kanıtı
import hashlib
for f, ad in ((f'{W}/v426u1_tamiz.txt', 'v426u1'),
              (f'{W}/v426u2_tamiz.txt', 'v426u2')):
    if os.path.exists(f):
        h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
        satir = sum(1 for _ in open(f))
        kopyala_devam = True
json.dump({'v426u1_tamiz': {'sha256': hashlib.sha256(
               open(f'{W}/v426u1_tamiz.txt', 'rb').read()).hexdigest(),
           'satir': sum(1 for _ in open(f'{W}/v426u1_tamiz.txt'))},
           'v426u2_tamiz': {'sha256': hashlib.sha256(
               open(f'{W}/v426u2_tamiz.txt', 'rb').read()).hexdigest(),
           'satir': sum(1 for _ in open(f'{W}/v426u2_tamiz.txt'))}},
          open(f'{W}/v426_iz_sha.json', 'w'), indent=1)
kopyala(f'{W}/v426_iz_sha.json', 'ham_veri/v393/v426_iz_sha.json')

git('add', '-A')
git('commit', '-m', 'V426-8b: v426u1+v426u2 ham izleri (yasa 116/116, denklem '
                    '36/36) + TAM günlükler + v414s3 regen kanıtları')
r = git('push', 'origin', 'HEAD:main')
print(r.stdout[-200:], r.stderr[-200:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                      capture_output=True, text=True).stdout.strip()
print('HAM PUSH HEAD:', head[:7])
# Y357 disiplini: /tmp klonunu hemen temizle (disk baskını önleme)
shutil.rmtree(W, ignore_errors=True)
print('/tmp klonu temizlendi')
