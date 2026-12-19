#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-8a: ANA ARŞİV PUSH'u — rapor/katalog/betikler/analiz/kampanya."""
import glob
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v435a'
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
for f in ('DURUM_RAPORU_V435.md', 'v435_kritik_bulgular.json',
          'v435_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)

# kataloglar (Y401-Y405 eklenmiş hâl)
for f in ('Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f)

# betikler
for f in sorted(glob.glob('/home/z/my-project/scripts/v435_*.py') +
                glob.glob('/home/z/my-project/scripts/v435_*.sh')):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# koşu günlükleri (ana özet)
for f in ('log/v435u1_baslat.log', 'log/v435u1.log',
          'log/v435_kampanya_sing_s0.log'):
    kopyala(f'{W}/{f}', f'log/{os.path.basename(f)}')

# kampanya checkpoint durumu
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v435.jsonl')

# indirme günlüğü
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v435.log')

# öncül öngörü dosyaları (Y398 kanıtı)
for f in ('v435_pre_ongoru.json', 'v436_pre_ongoru.json',
          'v435_1_b141_test.json', 'v435_1b_duzeltme.json'):
    kopyala(f'{W}/{f}', f'ongoru/{f}')

# B-kapalı-form analiz çıktıları
for f in ('v435_2a_bpay_kapali_ozet.json', 'v435_2ad_b_kapali.json',
          'v435_2b2_cizelge_gercek_sinir.json', 'v435_2b_cizelge_sinirlari.json'):
    kopyala(f'{W}/{f}', f'analiz/{f}')

git('add', '-A')
git('commit', '-m', 'V435-8a: b141 komit ÖNCÜL birebir (konum+crc) + '
                    'b142-b146 beş üç-eksen (yasa 146/146 · denklem 66/66 · '
                    'zincir 34/34) + b147 zinciri rekor gövde 59.653 + '
                    'dokuzuncu çapa 5,12M tam-band + B-payı kapalı formu '
                    '(XNOR çökmesi 100/100) + RVA=A⊕B kapalı çevrim 6/6 + '
                    'b148 taban koşu-öncesi öngörüldü + çizelge imleç-yürüyüş '
                    'çözümü + Y401-Y405')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-200:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                      capture_output=True, text=True).stdout.strip()
print('ANA PUSH HEAD:', head[:7])
# Y357 disiplini: /tmp klonunu hemen temizle
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
