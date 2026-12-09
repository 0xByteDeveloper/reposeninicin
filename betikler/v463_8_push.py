#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V463-8: ARŞİV PUSH — oturum kapanış turu (V460-V463)."""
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
WORK = '/tmp/push_v463'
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
for f in ('DURUM_RAPORU_V460.md', 'DURUM_RAPORU_V461.md',
          'DURUM_RAPORU_V462.md', 'DURUM_RAPORU_V463.md',
          'v460_kritik_bulgular.json', 'v460_tamamlanma_analizi.json',
          'Yontemler.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
for f in ('DURUM_RAPORU_V460.md', 'DURUM_RAPORU_V461.md',
          'DURUM_RAPORU_V462.md', 'DURUM_RAPORU_V463.md',
          'v460_kritik_bulgular.json', 'v460_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)

# ham veri: bu oturumun çıktıları
for f in ('v460_0_kampanya_kurtarma.json', 'v460_0b_determinizm8.json',
          'v461_acik_kanallar.json', 'v461e_yazici_baglami.json',
          'v461_sonuc.json', 'v462_l2_sozluk_tam.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')

# betikler
for f in sorted(glob.glob('/home/z/my-project/scripts/v46[0-3]*.py') +
                glob.glob('/home/z/my-project/scripts/v46[0-3]*.sh')):
    kopyala(f, f"betikler/{os.path.basename(f)}")

for rel in ('teslimatlar/DURUM_RAPORU_V463.md',
            'teslimatlar/v460_kritik_bulgular.json',
            'ham_veri/v393/v462_l2_sozluk_tam.json',
            'ham_veri/v393/v460_0b_determinizm8.json'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v463_8c_dogrulama.json',
                          'w'), indent=1)

git('add', '-A')
git('config', 'user.email', 'analist@yerel')
git('config', 'user.name', 'V463-8 push')
msj = ('V463-8: oturum kapanisi V460-V463 — kurtarma-2 (regen sha TAM + '
       'determinizm #8) + egress kozmosu (alan-adi kistimi + S3 kesfi, '
       'Y453) + acik kanallar #1/#11 kimligi (17/17, Y454) + L2 sozluk '
       'tam dokum 41/41 + izleyici-30 yeniden tasarim')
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
          open('/home/z/my-project/work/v393/v463_8d_kapanis.json', 'w'),
          indent=1, ensure_ascii=False)
print(f'→ v463_8d_kapanis.json ({time.time()-t0:.0f} sn)')
