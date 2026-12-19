#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V456-8: ARŞİV PUSH — kampanya kurtarma + restart turu."""
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/reposeninicin.git"
WORK = '/tmp/push_v456'
if os.path.exists(WORK):
    shutil.rmtree(WORK)
os.makedirs(WORK)
t0 = time.time()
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
sha_kayit = {}
for f in ('DURUM_RAPORU_V456.md', 'v456_kritik_bulgular.json',
          'v456_tamamlanma_analizi.json', 'Yontemler.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
for f in ('DURUM_RAPORU_V456.md', 'v456_kritik_bulgular.json',
          'v456_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)
for f in ('v456_0_kampanya_kurtarma.json', 'v456_3_kampanya_izleme.json',
          'v433_0_v414s3_gerikurulum.json', 'v418_2c_kontrol_sonuc.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
for f in sorted(glob.glob('/home/z/my-project/scripts/v456_*.py') +
                glob.glob('/home/z/my-project/scripts/v456_*.sh')):
    kopyala(f, f"betikler/{os.path.basename(f)}")
for rel in ('teslimatlar/DURUM_RAPORU_V456.md',
            'teslimatlar/v456_kritik_bulgular.json',
            'ham_veri/v393/v456_0_kampanya_kurtarma.json',
            'ham_veri/v393/v456_3_kampanya_izleme.json'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v456_8c_dogrulama.json',
                          'w'), indent=1)
sayim = {
    'tur': 'V456-8d', 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'ana_bulgu': 'en sert geri-donusum tam kurtarildi (regen sha uclusu '
                  'V433 kayitlariyla TAM + determinizm kaniti 7: iki '
                  'bagimsiz kosu walk bandi 820/820 birebir) + pozitif '
                  'kontrol TEK hit + s0/s1 paralel restart + egress '
                  'haritasi (429 = sandbox nginx katmani) + Y450',
}
json.dump(sayim, open(f'{WORK}/repo/ham_veri/v393/v456_8d_kapanis.json', 'w'),
          indent=1, ensure_ascii=False)
git('add', '-A')
cm = git('commit', '-m',
         'V456-8: kampanya kurtarma — regen sha TAM + determinizm #7 + '
         'pozitif kontrol + s0/s1 paralel + egress haritasi + Y450')
print('commit:', cm.stdout.strip()[:80] or cm.stderr.strip()[:80])
p = git('push', 'origin', 'HEAD:main')
print('push:', 'TAM' if p.returncode == 0 else f'FAIL {p.stderr[-200:]}')
if p.returncode == 0:
    print('HEAD:', git('log', '--oneline', '-1').stdout.strip())
print(f'{time.time()-t0:.0f} sn')
