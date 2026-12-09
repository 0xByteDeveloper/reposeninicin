#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V457-8: ARŞİV PUSH — handler DFG + karakter kanalı turu."""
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
WORK = '/tmp/push_v457'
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
for f in ('DURUM_RAPORU_V457.md', 'v457_kritik_bulgular.json',
          'v457_tamamlanma_analizi.json', 'Yontemler.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
for f in ('DURUM_RAPORU_V457.md', 'v457_kritik_bulgular.json',
          'v457_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)
for f in ('v457_1_handler_dfg_l1.json', 'v457_2_dfg_deger_duzlemi.json',
          'v457_3_karakter_kanali.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
for f in sorted(glob.glob('/home/z/my-project/scripts/v457_*.py')):
    kopyala(f, f"betikler/{os.path.basename(f)}")
for rel in ('teslimatlar/DURUM_RAPORU_V457.md',
            'teslimatlar/v457_kritik_bulgular.json',
            'ham_veri/v393/v457_1_handler_dfg_l1.json',
            'ham_veri/v393/v457_3_karakter_kanali.json'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v457_8c_dogrulama.json',
                          'w'), indent=1)
sayim = {
    'tur': 'V457-8d', 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'ana_bulgu': 'handler DFG L1 75/75 Jaccard-1,0 (graf tur-degismez) + '
                  'mesaj karakter kanali 0x2f705c #9 yazisi = 126/126 '
                  'birebir (yazar L2:0x1056fc2d) + 126 kokeni kapandi '
                  '(= mesaj uzunlugu) + aile aynasi 0x2f705c + 6 yedekli '
                  'tur-sayaci + Y451',
}
json.dump(sayim, open(f'{WORK}/repo/ham_veri/v393/v457_8d_kapanis.json', 'w'),
          indent=1, ensure_ascii=False)
git('add', '-A')
cm = git('commit', '-m',
         'V457-8: handler DFG L1 Jaccard-1,0 + karakter kanali 126/126 '
         'birebir + 126 kokeni kapandi + aile aynasi 0x2f705c + Y451')
print('commit:', cm.stdout.strip()[:80] or cm.stderr.strip()[:80])
p = git('push', 'origin', 'HEAD:main')
print('push:', 'TAM' if p.returncode == 0 else f'FAIL {p.stderr[-200:]}')
if p.returncode == 0:
    print('HEAD:', git('log', '--oneline', '-1').stdout.strip())
print(f'{time.time()-t0:.0f} sn')
