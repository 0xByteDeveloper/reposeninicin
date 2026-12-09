#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V467-8: ARŞİV PUSH — oturum V464-V467 (izleme-5 + VM durum makinesi +
kapasite envanteri + tespitçi prototipi)."""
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
WORK = '/tmp/push_v467'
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

# teslimatlar
for f in ('DURUM_RAPORU_V464.md', 'DURUM_RAPORU_V465.md',
          'DURUM_RAPORU_V466.md', 'DURUM_RAPORU_V467.md',
          'KAPASITE_ENVANTERI.md', 'vmp394_tespitci.py', 'vmp394_aile.yar'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
# araç kökte de dursun (çalıştırılabilir teslimat)
for f in ('vmp394_tespitci.py', 'vmp394_aile.yar'):
    kopyala(f'{D}/{f}', f)

# ham veri
for f in ('v464_1_izleme5.json', 'v465_vm_durum_makinesi.json',
          'v466_pe_envanteri.json', 'v467_tespitci_test.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')

# betikler
for f in sorted(glob.glob('/home/z/my-project/scripts/v46[4-7]*.py') +
                glob.glob('/home/z/my-project/scripts/v46[4-7]*.sh')):
    kopyala(f, f"betikler/{os.path.basename(f)}")

for rel in ('teslimatlar/DURUM_RAPORU_V467.md',
            'teslimatlar/KAPASITE_ENVANTERI.md',
            'teslimatlar/vmp394_tespitci.py',
            'ham_veri/v393/v465_vm_durum_makinesi.json',
            'ham_veri/v393/v467_tespitci_test.json'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v467_8c_dogrulama.json',
                          'w'), indent=1)

git('add', '-A')
git('config', 'user.email', 'analist@yerel')
git('config', 'user.name', 'V467-8 push')
msj = ('V467-8: oturum V464-V467 — izleme-5 (temiz hiz penceresi 4,36M/s) + '
       'VM durum makinesi (faz KAPALI-FORMUL 126/126 + tip=karakter '
       'siniflandirici 126/126 + gizli durum YOK) + kapasite envanteri (12 '
       'bilesen + tespit + aninda cozum matrisi) + tespitci prototipi 7/7 '
       'test + YARA')
c = git('commit', '-m', msj)
print('COMMIT:', c.stdout.strip()[:80], c.stderr.strip()[:120])
p = git('push', 'origin', 'HEAD:main')
print('PUSH:', ('OK' if p.returncode == 0 else 'FAIL ' + p.stderr[-200:]))
h = git('rev-parse', '--short', 'HEAD')
print('YENI HEAD:', h.stdout.strip())
json.dump({'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
           'head': h.stdout.strip(),
           'mesaj': msj,
           'sha_kayit': sha_kayit,
           'sure_sn': round(time.time() - t0, 1)},
          open('/home/z/my-project/work/v393/v467_8d_kapanis.json', 'w'),
          indent=1, ensure_ascii=False)
print(f'→ v467_8d_kapanis.json ({time.time()-t0:.0f} sn)')
