#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V451-8: ARŞİV PUSH — ikame mimarisi turu."""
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
WORK = '/tmp/push_v451'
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
for f in ('DURUM_RAPORU_V451.md', 'v451_kritik_bulgular.json',
          'v451_tamamlanma_analizi.json', 'Yontemler.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
for f in ('DURUM_RAPORU_V451.md', 'v451_kritik_bulgular.json',
          'v451_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)
kopyala(f'{W}/v451_1_uretim_roundu.json', 'ham_veri/v393/v451_1_uretim_roundu.json')
for f in sorted(glob.glob('/home/z/my-project/scripts/v451_*.py') +
                glob.glob('/home/z/my-project/scripts/v451_*.sh')):
    kopyala(f, f"betikler/{os.path.basename(f)}")
for rel in ('teslimatlar/DURUM_RAPORU_V451.md',
            'teslimatlar/v451_kritik_bulgular.json',
            'ham_veri/v393/v451_1_uretim_roundu.json'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v451_8c_dogrulama.json', 'w'), indent=1)
sayim = {
    'tur': 'V451-8d', 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'ana_bulgu': 'ikame mimarisi: char[t]=yigin-tablosu[esp+sabit-indeks] · '
                 't-kanali tablo iceriginden (0x2f7080/0x2f708c 126 tekil) · '
                 'indeks=f(image bayti, EBX) sabit · uretim yollari 84/84 · '
                 'hesaplanmis dispatch rolü netlesti',
}
json.dump(sayim, open(f'{WORK}/repo/ham_veri/v393/v451_8d_kapanis.json', 'w'),
          indent=1, ensure_ascii=False)
git('add', '-A')
cm = git('commit', '-m',
         'V451-8: ikame mimarisi çözüldü — sabit indeks + tur-değişken '
         'yığın tablosu (t-kanalı içerikten) + üretim yolları 84/84 + '
         'Y441 iki-faz ayrıştırması')
print('commit:', cm.stdout.strip()[:80] or cm.stderr.strip()[:80])
p = git('push', 'origin', 'HEAD:main')
print('push:', 'TAM' if p.returncode == 0 else f'FAIL {p.stderr[-200:]}')
if p.returncode == 0:
    print('HEAD:', git('log', '--oneline', '-1').stdout.strip())
print(f'{time.time()-t0:.0f} sn')
