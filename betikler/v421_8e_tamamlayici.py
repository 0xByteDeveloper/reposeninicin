#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V421-8e: tamamlayıcı ham arşiv — 8b listesinin v418 deseninden eksik kalanları.
v421_8d tamlık denetimi bulgusu: s5/s5b yaz_pencere·snap·canli·blob_sira·sayfa_*,
t7 olay_yigin·sayfa_yazma, başlatma logları ve yeni betikler (8c/8d/8e) repoda yok.
Kural (8b ile aynı): >3MB → gzip, aksi halde düz kopya."""
import gzip
import os
import shutil
import subprocess
import sys

REPO = '/tmp/push_v421_ham/repo'   # 6e0fa74, temiz
K = '/home/z/my-project/work/v393'


def git(*a):
    return subprocess.run(['git'] + list(a), cwd=REPO, capture_output=True, text=True)


st = git('status', '--porcelain')
if st.stdout.strip():
    print('TEMİZ DEĞİL:', st.stdout[:200])
    sys.exit(1)
head = git('rev-parse', 'HEAD').stdout.strip()
print('HEAD:', head[:7])
if not head.startswith('6e0fa74'):
    print('BEKLENMEYEN HEAD')
    sys.exit(1)


def kopyala(src, rel):
    if not os.path.exists(src):
        print(f'  YOK (atla): {src}')
        return
    dst = f'{REPO}/{rel}'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    boyut = os.path.getsize(src)
    if boyut > 3 * 1024 * 1024:
        with open(src, 'rb') as fi, gzip.open(dst + '.gz', 'wb', 6) as fo:
            shutil.copyfileobj(fi, fo)
        print(f'  {rel}.gz ({boyut/1e6:.1f} MB → gz)')
    else:
        shutil.copy2(src, dst)
        print(f'  {rel} ({boyut/1e3:.1f} KB)')


# SING ayna koşuları — v418 desenindeki tam dosya seti (eksikler)
for tag in ('v421s5', 'v421s5b'):
    for f in ('blob_sira.json', 'canli.json', 'sayfa_okuma.json',
              'sayfa_yazma.json', 'snap.bin', 'yaz_pencere.json'):
        kopyala(f'{K}/{tag}_{f}', f'ham_veri/v393/{tag}_{f}')

# 8M koşusu — eksik iki dosya
kopyala(f'{K}/v421t7_olay_yigin.bin', 'ham_veri/v393/v421t7_olay_yigin.bin')
kopyala(f'{K}/v421t7_sayfa_yazma.json', 'ham_veri/v393/v421t7_sayfa_yazma.json')

# loglar (başlatma + emülasyon; kampanya logları güncel haliyle)
for f in ('v421_3a_emulasyon.log', 'v421_s5_baslat.log', 'v421_s5b_baslat.log',
          'v421_t7_baslat.log', 'v421_3a.log'):
    kopyala(f'{K}/log/{f}', f'ham_veri/v393/log/{f}')

# yeni betikler (yol düzeltmesi + bağımsız doğrulama + bu script)
for f in ('v421_8c_ham_yol_duzelt.py', 'v421_8d_dogrulama.py',
          'v421_8e_tamamlayici.py'):
    kopyala(f'/home/z/my-project/scripts/{f}', f'betikler/{f}')

git('add', '-A')
r = git('commit', '-m',
        'V421 HAM TAMAMLAMA: 8b dosya listesi v418 arşiv deseninden eksikti — '
        's5/s5b tam set (yaz_pencere 76MB→gz · snap · canli · blob_sira · '
        'sayfa_okuma/yazma) + t7 olay_yigin/sayfa_yazma + başlatma logları + '
        'betikler 8c/8d/8e (yol düzeltmesi, bağımsız doğrulama, tamlık). '
        'Bulgu kaynağı: 8d kaynak-taraflı tamlık denetimi.')
if r.returncode != 0:
    print('COMMIT:', r.stdout[-200:], r.stderr[-300:])
    sys.exit(1)
p = git('push', 'origin', 'HEAD:main')
if p.returncode != 0:
    print('PUSH:', p.stdout[-300:], p.stderr[-300:])
    sys.exit(1)
print('PUSH OK:', git('rev-parse', 'HEAD').stdout.strip())
