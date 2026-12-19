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
WORK = '/tmp/push_v453'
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
for f in ('DURUM_RAPORU_V453.md', 'v453_kritik_bulgular.json',
          'v453_tamamlanma_analizi.json', 'Yontemler.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
for f in ('DURUM_RAPORU_V453.md', 'v453_kritik_bulgular.json',
          'v453_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)
for f in ('v453_1_koken_penceresi.json', 'v453_2_deger_dogusu.json',
          'v453_3_ilk_sapma.json', 'v453_4_t_giris.json',
          'v453_5_t_bayt.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
for f in sorted(glob.glob('/home/z/my-project/scripts/v453_*.py')):
    kopyala(f, f"betikler/{os.path.basename(f)}")
for rel in ('teslimatlar/DURUM_RAPORU_V453.md',
            'teslimatlar/v453_kritik_bulgular.json',
            'ham_veri/v393/v453_2_deger_dogusu.json'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v453_8c_dogrulama.json',
                          'w'), indent=1)
sayim = {
    'tur': 'V453-8d', 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'ana_bulgu': 'pay mimarisi char=(~A)|(~B) 126/126 ayrik paylar · '
                 'A@+5789 B@+4709 yazicilar 126/126 · t-sayaci hucresi '
                 '[0x2f705c]=t 126/126 · [0,+5901) EIP-dizisi 126 tur '
                 'ozdes + ebx/esi/edi/esp/ebp sifir sapma · t-rotasyon '
                 'sifresi (rcl ax,cl)',
}
json.dump(sayim, open(f'{WORK}/repo/ham_veri/v393/v453_8d_kapanis.json', 'w'),
          indent=1, ensure_ascii=False)
git('add', '-A')
cm = git('commit', '-m',
         'V453-8: karakter degerinin kokeni — pay mimarisi (~A)|(~B) '
         '126/126 + t-sayaci hucresi [0x2f705c]=t + sabit anahtar '
         'malzemesi + t-rotasyon sifresi + Y445-Y446')
print('commit:', cm.stdout.strip()[:80] or cm.stderr.strip()[:80])
p = git('push', 'origin', 'HEAD:main')
print('push:', 'TAM' if p.returncode == 0 else f'FAIL {p.stderr[-200:]}')
if p.returncode == 0:
    print('HEAD:', git('log', '--oneline', '-1').stdout.strip())
print(f'{time.time()-t0:.0f} sn')
