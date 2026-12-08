#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-8b: HAM VERİ PUSH'u — v435u1 izi (sha kanıtlı 5.930.000 satır) +
olay dökümleri + analiz JSON'ları + öncül kanıt dosyaları + betikler."""
import glob
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v435b'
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

# ham iz (gzip) — sha kanıtı üretildi (özdeş: True)
kopyala(f'{W}/v435u1_tamiz.txt.gz', 'ham_veri/v393/v435u1_tamiz.txt.gz')

# olay/keşif dökümleri (v435u1)
for f in glob.glob(f'{W}/v435u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')

# analiz sonuçları + öncül kanıtlar
for f in ('v435_1_b141_test.json', 'v435_1b_duzeltme.json',
          'v435_pre_cizelge_veri.json', 'v435_pre_ongoru.json',
          'v436_pre_ongoru.json', 'v435_iz_sha.json',
          'v435_2a_bpay_formul.json', 'v435_2a2_xy_yapi.json',
          'v435_2ab_buretici.json', 'v435_2ac_buretim_pencere.json',
          'v435_2ad_b_kapali.json', 'v435_2ae_cizelge_tuketim.json',
          'v435_2af_xy_tuketim.json', 'v435_2ag_girdi_tuketim.json',
          'v435_2ah_imlec_akis.json', 'v435_2ai_pq_koken.json',
          'v435_2al_uv_ilkuretim.json', 'v435_2a_bpay_kapali_ozet.json',
          'v435_2b_cizelge_sinirlari.json', 'v435_2b2_cizelge_gercek_sinir.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')

# koşu günlükleri
for f in ('log/v435u1.log', 'log/v435u1_baslat.log'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/log/{os.path.basename(f)}')

# betikler (V435 üretimi)
for f in glob.glob('/home/z/my-project/scripts/v435_*.py') + \
         glob.glob('/home/z/my-project/scripts/v435_*.sh') + \
         glob.glob('/home/z/my-project/scripts/v436_*.py') + \
         glob.glob('/home/z/my-project/scripts/v436_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# teslimatlar
for f in ('DURUM_RAPORU_V435.md', 'v435_kritik_bulgular.json',
          'v435_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'/home/z/my-project/download/{f}', f'teslimatlar/{f}')

sha_kayit = json.load(open(f'{W}/v435_iz_sha.json'))
print('iz sha kaydı:', sha_kayit['sha256_txt'][:16], '· özdeş:',
      sha_kayit['ozdes'], '· satır', sha_kayit['satir'])

git('add', '-A')
git('commit', '-m',
    'V435-8b: ham veri — v435u1 izi (sha kanıtlı 5.930.000 satır, txt-gz '
    'özdeş) + b141-b146 altı üç-eksen kanıt dosyaları + B-payı kapalı formu '
    'analiz zinciri (2a-2al) + çizelge sınır çözümü + v436 öncül dosyası '
    '(b148 taban 0x106d325c — koşu-öncesi)')
r = git('push', 'origin', 'main')
print((r.stdout + r.stderr)[-200:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                      capture_output=True, text=True).stdout.strip()
print('HAM PUSH HEAD:', head[:7])
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
