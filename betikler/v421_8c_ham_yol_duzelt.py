#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V421-8c: ham arşiv yol düzeltmesi.
2e98bf4'te 38 dosya `tmp/push_v421_ham/repo/ham_veri/v393/...` iç içe yolunda
commit edildi (kopyala_gz rel parametresine mutlak HD verildi + fonksiyon
{WORK}/repo/ öneki ekledi). Bu script dosyaları doğru `ham_veri/v393/...`
konumuna taşır (içerik değişmez — yalnızca yol), tmp/ ağacını siler ve iter.
Ön koşullar (doğrulandı): gzip -t OK · 7.999.999 satır · SHA-256 kaynakla özdeş.
"""
import os
import subprocess
import sys

REPO = '/tmp/push_v421_ham/repo'
KAYNAK = 'tmp/push_v421_ham/repo/ham_veri/v393'
HEDEF = 'ham_veri/v393'


def git(*a):
    r = subprocess.run(['git'] + list(a), cwd=REPO, capture_output=True, text=True)
    return r


# 0) temiz başlangıç
st = git('status', '--porcelain')
if st.stdout.strip():
    print('TEMİZ DEĞİL — dur:', st.stdout[:300])
    sys.exit(1)
head = git('rev-parse', 'HEAD').stdout.strip()
print('HEAD:', head[:7])
if not head.startswith('2e98bf4'):
    print('BEKLENMEYEN HEAD — dur')
    sys.exit(1)

# 1) taşınacak dosyaları listele
r = git('ls-tree', '-r', '--name-only', 'HEAD')
dosyalar = [l for l in r.stdout.splitlines() if l.startswith(KAYNAK + '/')]
print(f'taşınacak: {len(dosyalar)} dosya')

# 2) hedef çakışması kontrolü
mevcut = set(l for l in r.stdout.splitlines() if l.startswith(HEDEF + '/'))
cakisma = [d for d in dosyalar if HEDEF + d[len(KAYNAK):] in mevcut]
if cakisma:
    print('ÇAKIŞMA:', cakisma)
    sys.exit(1)
print('hedef çakışması: yok')

# 3) taşı (git mv — içerik blob'u değişmez)
for d in dosyalar:
    hedef = HEDEF + d[len(KAYNAK):]
    os.makedirs(os.path.dirname(f'{REPO}/{hedef}'), exist_ok=True)
    rr = git('mv', d, hedef)
    if rr.returncode != 0:
        print('MV HATA:', d, rr.stderr[:200])
        sys.exit(1)

# 4) tmp/ ağacını sil (boş kalan dizinler)
kalan = git('ls-files', '--error-unmatch', 'tmp/push_v421_ham', '--').returncode
rr = git('rm', '-r', '--ignore-unmatch', 'tmp')
if rr.returncode != 0:
    print('RM HATA:', rr.stderr[:200])
    sys.exit(1)

# 5) özet + doğrulama
r = git('status', '--porcelain')
eklenen = sum(1 for l in r.stdout.splitlines() if l.startswith('R') or l.startswith('A'))
silinen = sum(1 for l in r.stdout.splitlines() if l.startswith('D'))
print(f' aşama: {eklenen} taşıma/ekleme · {silinen} silme')
r2 = git('ls-tree', '-r', '--name-only', 'HEAD')
tmp_adet = sum(1 for l in r2.stdout.splitlines() if l.startswith('tmp/'))
print(f' eski HEAD ağacında tmp/: {tmp_adet} dosya (düzeltilmiş ağaçta 0 olmalı)')

# 6) commit + push
c = git('commit', '-m',
        'V421 HAM DÜZELTME: 2e98bf4 iç içe yol hatası — 38 dosya '
        'tmp/push_v421_ham/repo/ham_veri/v393/ → ham_veri/v393/ konumuna '
        'taşındı (içerik blob değişmedi; 8M iz gzip -t OK · 7.999.999 satır · '
        'SHA-256 c8bd8d49 kaynakla özdeş doğrulandı). Kök neden: '
        'kopyala_gz(rel=HD mutlak) × dst={WORK}/repo/{rel} önek birleşmesi.')
if c.returncode != 0:
    print('COMMIT:', c.stdout[-200:], c.stderr[-300:])
    sys.exit(1)
p = git('push', 'origin', 'HEAD:main')
if p.returncode != 0:
    print('PUSH:', p.stdout[-300:], p.stderr[-300:])
    sys.exit(1)
print('PUSH OK:', git('rev-parse', 'HEAD').stdout.strip())
