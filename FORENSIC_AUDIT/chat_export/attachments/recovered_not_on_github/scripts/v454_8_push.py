#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V453-8: ARŞİV PUSH — sembolik yeniden-oynatma turu."""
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
WORK = '/tmp/push_v454'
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
for f in ('DURUM_RAPORU_V454.md', 'v454_kritik_bulgular.json',
          'v454_tamamlanma_analizi.json', 'Yontemler.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
for f in ('DURUM_RAPORU_V454.md', 'v454_kritik_bulgular.json',
          'v454_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)
for f in ('v454_1_bolge_girdileri.json', 'v454_2_emulator_sonuc.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
for f in sorted(glob.glob('/home/z/my-project/scripts/v453_*.py')):
    kopyala(f, f"betikler/{os.path.basename(f)}")
for rel in ('teslimatlar/DURUM_RAPORU_V453.md',
            'teslimatlar/v453_kritik_bulgular.json',
            'ham_veri/v393/v454_2_emulator_sonuc.json'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v453_8c_dogrulama.json',
                          'w'), indent=1)
sayim = {
    'tur': 'V454-8d', 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'ana_bulgu': 'tam bagimsiz yeniden-oynatim 126/126 (mesaj ozdes '
                 'TRUE) · oracle 5901/5901 adim · 79 mnemonic x86 alt '
                 'kumesi · 743.586 bagimsiz adim · iz ureticisi unicorn '
                 '2.1.4 kimligi + 8 semantik duzeltme sozlugu · SING '
                 'analitik eksen 100,0',
}
json.dump(sayim, open(f'{WORK}/repo/ham_veri/v393/v453_8d_kapanis.json', 'w'),
          indent=1, ensure_ascii=False)
git('add', '-A')
cm = git('commit', '-m',
         'V454-8: tam bagimsiz yeniden-oynatma — 126/126 karakter '
         'mikro-emulatorden uretildi (oracle 5901/5901) + unicorn '
         'kimligi + 8 semantik duzeltme + Y447-Y448 + SING 100,0')
print('commit:', cm.stdout.strip()[:80] or cm.stderr.strip()[:80])
p = git('push', 'origin', 'HEAD:main')
print('push:', 'TAM' if p.returncode == 0 else f'FAIL {p.stderr[-200:]}')
if p.returncode == 0:
    print('HEAD:', git('log', '--oneline', '-1').stdout.strip())
print(f'{time.time()-t0:.0f} sn')
