#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V459-8: ARŞİV PUSH — oturum kapanış turu (V456-V459)."""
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
WORK = '/tmp/push_v459'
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
for f in ('DURUM_RAPORU_V459.md', 'v459_kritik_bulgular.json',
          'v459_tamamlanma_analizi.json', 'Yontemler.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
for f in ('DURUM_RAPORU_V459.md', 'v459_kritik_bulgular.json',
          'v459_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)
kopyala(f'{W}/v459_1_kampanya_izleme3.json',
        'ham_veri/v393/v459_1_kampanya_izleme3.json')
for f in sorted(glob.glob('/home/z/my-project/scripts/v459_*.py')):
    kopyala(f, f"betikler/{os.path.basename(f)}")
for rel in ('teslimatlar/DURUM_RAPORU_V459.md',
            'teslimatlar/v459_kritik_bulgular.json',
            'ham_veri/v393/v459_1_kampanya_izleme3.json'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v459_8c_dogrulama.json',
                          'w'), indent=1)
sayim = {
    'tur': 'V459-8d', 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'oturum': 'V456+V457+V458+V459 (4 tam tur)',
    'ana_bulgu': 'oturum kapanisi: kampanya kurtarildi ve 2 shard paralel '
                  'akiyor (kapsam %16,6, hit 0, P(0)=%61) + MOB mesaj '
                  'makinesi hucre-yollariylauctan-uca cozuldu (karakter '
                  'kanali 126/126 + cikti tamponu 0x2f711c LPCWSTR '
                  '126/126) + 3 yontem (Y450-Y452)',
}
json.dump(sayim, open(f'{WORK}/repo/ham_veri/v393/v459_8d_kapanis.json', 'w'),
          indent=1, ensure_ascii=False)
git('add', '-A')
cm = git('commit', '-m',
         'V459-8: oturum kapanisi — 4 tur (kurtarma+restart, DFG L1+karakter '
         'kanali, cikti tamponu 0x2f711c, izleme-3) + seriler + Y450-Y452')
print('commit:', cm.stdout.strip()[:80] or cm.stderr.strip()[:80])
p = git('push', 'origin', 'HEAD:main')
print('push:', 'TAM' if p.returncode == 0 else f'FAIL {p.stderr[-200:]}')
if p.returncode == 0:
    print('HEAD:', git('log', '--oneline', '-1').stdout.strip())
print(f'{time.time()-t0:.0f} sn')
