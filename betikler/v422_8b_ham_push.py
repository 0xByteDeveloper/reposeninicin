#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V422-8b: ham arşiv push'u — 16M iz SPLIT 2 gzip parça + olay günlükleri.
GitHub tek dosya <90MB kısıtı: 1.43GB iz → satır 1-8M / 8M+15.999.999
parçaları ayrı gzip (-6). Y340 ring-dersi belgelenmiş hâlde (olay günlüğü
son-60.000 kayıt — min insn #8.363.174 notuyla)."""
import gzip
import os
import shutil
import subprocess
import sys
import time

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = (f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/"
       f"reposeninicin.git")
WORK = '/tmp/push_v422_ham'
W = '/home/z/my-project/work/v393'
IZIN = f'{W}/v422t9_tamiz.txt'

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


def kopyala_gz(src, rel, esik=3 * 1024 * 1024):
    if not os.path.exists(src):
        print(f'  YOK: {src}')
        return
    dst = f'{WORK}/repo/{rel}'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.getsize(src) > esik:
        with open(src, 'rb') as fi, gzip.open(dst + '.gz', 'wb', 6) as fo:
            shutil.copyfileobj(fi, fo)
        print(f'  {rel}.gz ({os.path.getsize(src)/1e6:.1f} MB → gz '
              f'{os.path.getsize(dst + ".gz")/1e6:.1f} MB)')
    else:
        shutil.copy2(src, dst)
        print(f'  {rel} ({os.path.getsize(src)/1e3:.1f} KB)')


t0 = time.time()
# ---- 16M iz split: satır 1-8.000.000 / 8.000.001-15.999.999 ----
PARCA1 = f'{WORK}/repo/ham_veri/v393/v422t9_tamiz.p1.txt.gz'
PARCA2 = f'{WORK}/repo/ham_veri/v393/v422t9_tamiz.p2.txt.gz'
os.makedirs(os.path.dirname(PARCA1), exist_ok=True)
n1 = n2 = 0
with open(IZIN, 'rb') as fi, \
     gzip.open(PARCA1, 'wb', 6) as f1, \
     gzip.open(PARCA2, 'wb', 6) as f2:
    for i, line in enumerate(fi, 1):
        if i <= 8_000_000:
            f1.write(line)
            n1 += 1
        else:
            f2.write(line)
            n2 += 1
print(f'iz split: p1 {n1:,} satır ({os.path.getsize(PARCA1)/1e6:.1f} MB gz) '
      f'· p2 {n2:,} satır ({os.path.getsize(PARCA2)/1e6:.1f} MB gz) · '
      f'{time.time()-t0:.0f} sn')
assert n1 == 8_000_000 and n2 == 7_999_999

# ---- olay günlükleri (ring-ders notuyla) ----
for f in ('v422t9_olay_yazma.json', 'v422t9_olay_okuma.json',
          'v422t9_keylog.json', 'v422t9_olay_ring.txt',
          'v422t9_son_okuma.json', 'v422t9_son_yazma.json',
          'v422t9_sayfa_okuma.json', 'v422t9_sayfa_yazma.json',
          'v422t9_blob_sira.json', 'v422t9_olay_yigin.bin',
          'v422t9_ozet.json', 'v422t9_api_insn.json', 'v422t9_rdtsc.json',
          'v422t9_snap.bin', 'v422t9_snap_idx.json', 'v422t9_canli.json',
          'v422t9_yaz_pencere.json'):
    kopyala_gz(f'{W}/{f}', f'ham_veri/v393/{f}')

# ---- koşu + başlatma logları ----
for f in ('v422t9.log', 'v422_t9_baslat.log', 'v422_1a.log',
          'v422_1b.log', 'v422_1a_emulasyon.log', 'v422_1b_emulasyon.log'):
    kopyala_gz(f'{W}/log/{f}', f'ham_veri/v393/log/{f}')

# ---- ring-ders notu ----
with open(f'{WORK}/repo/ham_veri/v393/v422t9_RING_NOTU.md', 'w') as f:
    f.write('''# v422t9 yazma-halkası notu (Y340)
YAZRING=800000 → 60.000 kayıt kapasitesi. 16M koşusunda halka DÖNDÜ:
0-#8.363.173 yazmaları kayboldu; kalan son 60.000 kayıt (min insn
#8.363.174). 8M koşusu (v421t7) 60.000 yazma ile tam sınırdı.
Telafi: iz birebir (ilk 7.999.999 satır 8M iziyle aynı — determinizm);
commit değerleri previous-line deseniyle izden çıkarıldı (v422_3b).
''')

git('add', '-A')
r = git('commit', '-m',
        'V422 HAM: v422t9 16M iz-ufku koşusu — tam iz SPLIT 2 gzip parça '
        '(1.43 GB → p1 8M satır + p2 7.999.999 satır; determinizm kanıtı + '
        'bölge 29-66 birincil verisi) + olay günlükleri (RING DERSİ: '
        'YAZRING 60.000 kayıt döndü, son-60.000 — RING_NOTU.md) + koşu '
        'logları + emülasyon logları (v422_1a/1b)')
if r.returncode != 0:
    print('COMMIT:', r.stdout[-200:], r.stderr[-300:])
p = git('push', 'origin', 'HEAD:main')
if p.returncode != 0:
    print('PUSH:', p.stdout[-300:], p.stderr[-300:])
    sys.exit(1)
print('PUSH OK:', git('rev-parse', 'HEAD').stdout.strip())
