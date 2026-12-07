#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-8a: ana arşiv push'u — rapor/katalog/JSON/betikler/kampanya.
Y336 dersi: kopyala(src, rel) — rel HER ZAMAN repo-göreli."""
import glob
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v423'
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
for f in ('DURUM_RAPORU_V423.md', 'v423_kritik_bulgular.json',
          'v423_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)

# kataloglar (Y343+ dersler eklenmiş hâl)
for f in ('Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f)

# betikler
for f in (glob.glob('/home/z/my-project/scripts/v423_*.py')
          + glob.glob('/home/z/my-project/scripts/v423_*.sh')):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# analiz çıktıları (küçük JSON'lar)
for f in glob.glob(f'{W}/v423_*.json'):
    kopyala(f, f'v393_ciktilar/{os.path.basename(f)}')

# koşu özetleri + loglar
for f in ('v423u1.log', 'v423u1_baslat.log', 'v423_1a.log',
          'v423_1a_emulasyon.log', 'v423_1b.log', 'v423_1c.log',
          'v423_1c_emulasyon.log', 'v423_1d.log', 'v423_1d_emulasyon.log',
          'v423_3a.log', 'v423_4a.log'):
    kopyala(f'{W}/log/{f}', f'log/{f}')

# kampanya kontrol noktaları + loglar (canlı durum)
for f in ('v418_2c_ckpt_s0.jsonl', 'v418_2c_ckpt_s1.jsonl'):
    kopyala(f'{W}/{f}', f'kampanya/{f}')
for f in ('v421_kampanya_s0.log', 'v421_kampanya_s1.log'):
    kopyala(f'{W}/log/{f}', f'kampanya/log/{f}')

# indirme günlüğü
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ag/indirme_denemeleri.log')

git('add', '-A')
r = git('commit', '-m',
        'V423: MOB 0-16M uçtan uca emülasyon (8M-16M 7.999.999/7.999.999 '
        'birebir) + bölge-66 ÜÇLÜ tam isabet (öngörü=serbest-koşu=zemin) '
        '+ serbest-koşu 16M→32M eşdeğerlik (b66-83, 18/18 insn+crc) + '
        '32M iz-ufku (determinizm bayt-bayt; bölge 66-83 kanıtlı; '
        'sonlanma 16/28/65/83) + DEV bölge-84 (3,9 MB) = AÇILMIŞ YÜK '
        'CRCsi + İZDEN 164.889 bayt runtime payload geri çıkarımı + '
        'SING 683-liste = VM dispatch (662/662 disasm-kanıtlı) + dersler '
        'Y343-Y350 (Y340 teşhis düzeltmesi: dump-cap)')
if r.returncode != 0:
    print('COMMIT:', r.stdout[-200:], r.stderr[-300:])
p = git('push', 'origin', 'HEAD:main')
if p.returncode != 0:
    print('PUSH:', p.stdout[-300:], p.stderr[-300:])
else:
    head = git('rev-parse', 'HEAD').stdout.strip()
    print(f'ANA PUSH OK — HEAD {head[:7]}')
    with open(f'{W}/log/v423_8a_push.log', 'w') as f:
        f.write(f'head: {head}\n')
