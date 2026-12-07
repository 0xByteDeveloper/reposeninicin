#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V424-8a: ana arşiv push'u — rapor/katalog/betikler/analiz/kampanya."""
import glob
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v424'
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
for f in ('DURUM_RAPORU_V424.md', 'v424_kritik_bulgular.json',
          'v424_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)

# kataloglar (Y352-Y356 eklenmiş hâl)
for f in ('Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f)

# betikler
for f in (glob.glob('/home/z/my-project/scripts/v424_*.py')
          + glob.glob('/home/z/my-project/scripts/v424_*.sh')):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# analiz çıktıları (küçük JSON'lar)
for ad in ('v424_1b_zemin_testi', 'v424_1c_oncul_statik',
           'v424_1d_b111_ongoru', 'v424_2b_mob_16m32m',
           'v424_4a_sing_rdtsc_analiz'):
    kopyala(f'{W}/{ad}.json', f'v393_ciktilar/{ad}.json')

# koşu özetleri + loglar
for f in ('v424u1.log', 'v424u1_baslat.log', 'v424_1b.log', 'v424_1c.log',
          'v424_1d.log', 'v424_2a_iz_geri.log', 'v424_2b.log',
          'v424_2b_emulasyon.log', 'v424_6.log'):
    kopyala(f'{W}/log/{f}', f'log/{f}')

# kampanya canlı durum (shard-0 tarama sürüyor)
kopyala(f'{W}/v417_2a_sing_tekbayt.json', 'kampanya/v417_2a_sing_tekbayt.json')
kopyala(f'{W}/log/v424_kampanya_s0.log', 'kampanya/log/v424_kampanya_s0.log')
for f in ('v418_2c_ckpt_s0.jsonl', 'v418_2c_ckpt_s1.jsonl'):
    kopyala(f'{W}/{f}', f'kampanya/{f}')

# indirme günlüğü
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ag/indirme_denemeleri.log')

git('add', '-A')
r = git('commit', '-m',
        'V424: 96M iz-ufku (bütçe 97,1M; iz #1) — zemin b29-b100 72/72 '
        'TÜMÜ EŞLEŞTİ (konum h.insn + crc sıfır fark; b84-b100 artık iz '
        'zemînli) + b101 @#95.061.984 ÖNGÖRÜ TAM İSABET + b101-b110 keşfi '
        '(10/10 statik) + BİRLEŞİK öz-checksum yasası b1-b110 (öncül faz '
        'b1-b28: 28/28) + yürüyüş-hızı yasası 16,1 talimat/bayt → b111 '
        'öngörüsü @#97.338.939 crc 0x87dc6c02 + MOB 16M-32M iz-sürülı '
        'emülasyon 16.000.000/16.000.000 (FAZ-1 SON = 32M izi son satırı) '
        '+ SING rdtsc işlevsel sınıflandırma (2 işlevsel / 1 yazmaç / 1 '
        'ölü yem; TSC-hi=0 → VM yığına 0) + Y349 dump-cap yaması sahada '
        '(yazma günlüğü ilk kayıttan 210.031) + dersler Y352-Y356')
if r.returncode != 0:
    print('COMMIT:', r.stdout[-200:], r.stderr[-300:])
p = git('push', 'origin', 'HEAD:main')
if p.returncode != 0:
    print('PUSH:', p.stdout[-300:], p.stderr[-300:])
else:
    head = git('rev-parse', 'HEAD').stdout.strip()
    print(f'ANA PUSH OK — HEAD {head[:7]}')
    with open(f'{W}/log/v424_8a_push.log', 'w') as f:
        f.write(f'head: {head}\n')
