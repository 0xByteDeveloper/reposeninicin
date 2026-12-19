#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-8b: HAM VERİ PUSH'u — v433u1 izi (sha kanıtlı) + olay dökümleri +
analiz JSON'ları + betikler + teslimatlar."""
import glob
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v433b'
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

# ham iz (gzip) — txt silindi; sha kaydı 8a öncesi üretildi (özdeş: True)
kopyala(f'{W}/v433u1_tamiz.txt.gz', 'ham_veri/v393/v433u1_tamiz.txt.gz')

# olay/keşif dökümleri (v433u1)
for f in glob.glob(f'{W}/v433u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')

# analiz sonuçları
for f in ('v433_1_b133_test.json', 'v433_2a_eax_zinciri.json',
          'v433_2b_eax_kapali.json', 'v433_2c_uclu_yasa.json',
          'v433_2d_ab_soyaci.json', 'v433_2e_boru_parizi.json',
          'v433_2f_yeni_bantlar.json', 'v433_3a_isci_model_v4.json',
          'v433_3b_aile_sabiti.json', 'v433_3c_imza_sabiti.json',
          'v433_3d_minimal_gramer.json', 'v433_3e_sabit_kokeni.json',
          'v433_0_v414s3_gerikurulum.json', 'v433_kritik_bulgular.json',
          'v433_tamamlanma_analizi.json', 'v433_iz_sha.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')

# koşu günlükleri
for f in ('log/v433u1.log', 'log/v433u1_baslat.log'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/log/{os.path.basename(f)}')

# betikler (V433 üretimi)
for f in glob.glob('/home/z/my-project/scripts/v433_*.py') + \
         glob.glob('/home/z/my-project/scripts/v433_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# teslimatlar
for f in ('DURUM_RAPORU_V433.md', 'v433_kritik_bulgular.json',
          'v433_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'/home/z/my-project/download/{f}', f'teslimatlar/{f}')

# iz sha kanıtı (gz)
sha_kayit = json.load(open(f'{W}/v433_iz_sha.json'))
kopyala(f'{W}/v433_iz_sha.json', 'ham_veri/v393/v433_iz_sha.json')
print('iz sha kaydı:', sha_kayit)

git('add', '-A')
git('commit', '-m',
    'V433-8b: ham veri — v433u1 izi (sha kanıtlı, 4,15M satır, txt-gz '
    'özdeş) + b133-b136 üç-eksen + üretici üçlü yasa A/B soyacı + işçi '
    'minimal gramer (küme-örtüsü) + v414s3 deterministik geri-kurulum')
r = git('push', 'origin', 'main')
print((r.stdout + r.stderr)[-200:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                      capture_output=True, text=True).stdout.strip()
print('HAM PUSH HEAD:', head[:7])
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
