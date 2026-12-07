#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V425-8c: bağımsız doğrulama — temiz klon + parça bütünlüğü + içerik.
Beklenen HEAD: 241d5ec (ana push)."""
import hashlib
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = (f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/"
       f"reposeninicin.git")
W = '/tmp/dogrulama_v425'
OK, HATA = [], []
BEKLENEN_HEAD = sys.argv[1] if len(sys.argv) > 1 else '241d5ec'
AKIS_SHA = '224cff47f4d235124f7f7fed13f14e7d520d8752c022fd77e12a0a5f321ccdbd'
ICERIK_SHA = '4cc7067aecb94bfd6bde783310f3e0d3912ae385778e024bec65dbb47c6e80f8'


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


if os.path.exists(W):
    shutil.rmtree(W)
os.makedirs(W)
r = subprocess.run(['git', 'clone', URL, 'repo'], cwd=W,
                   capture_output=True, text=True)
if not os.path.exists(f'{W}/repo/.git'):
    print('KLON HATA:', r.stderr[-300:])
    sys.exit(1)
R = f'{W}/repo'
head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True,
                      text=True, cwd=R).stdout.strip()
print('KLON OK, HEAD:', head[:7])
print(subprocess.run(['git', 'log', '--oneline', '-3'],
                     capture_output=True, text=True, cwd=R).stdout)
kontrol(f'HEAD = {BEKLENEN_HEAD[:7]} (ana push)', head.startswith(BEKLENEN_HEAD))

# ---- 1) ham iz parçaları: birleşik akış + içerik sha ----
import glob as _glob
pd = f'{R}/ham_veri/v393'
parcalar = sorted(_glob.glob(f'{pd}/v425u1_tamiz.p*.gz'))
kontrol('7 iz parçası mevcut', len(parcalar) == 7, f'{len(parcalar)} adet')
h = hashlib.sha256()
for p in parcalar:
    with open(p, 'rb') as f:
        for blok in iter(lambda: f.read(1 << 22), b''):
            h.update(blok)
kontrol('birleşik gzip akış sha256 == kayıtlı', h.hexdigest() == AKIS_SHA,
        h.hexdigest()[:16])
r2 = subprocess.run(f"cat {' '.join(parcalar)} | gunzip | sha256sum",
                    shell=True, capture_output=True, text=True)
kontrol('cat|gunzip|sha256 == iz sha256 (içerik)', r2.stdout.split()[0] == ICERIK_SHA)

# ---- 2) raporlar + katalog ----
for f in ('DURUM_RAPORU_V425.md', 'v425_kritik_bulgular.json',
          'v425_tamamlanma_analizi.json'):
    kontrol(f'{f} mevcut', os.path.exists(f'{R}/{f}'))
yont = open(f'{R}/Yontemler.md').read()
for y in ('Y357', 'Y358', 'Y359', 'Y360', 'Y361'):
    kontrol(f'Yontemler.md: {y} maddesi', f'YÖNTEM {y}' in yont)

# ---- 3) betikler ----
for f in ('v425_kosu_u1.sh', 'v425_1b_b111_test.py', 'v425_1c_sonuc.py',
          'v425_3a_sing_dispatch_derinlik.py', 'v425_8b_ham_push.py',
          'v425_0a_unicorn_kanca_testi.py'):
    kontrol(f'betikler/{f}', os.path.exists(f'{R}/betikler/{f}'))

# ---- 4) analiz çıktıları + koşu günlükleri ----
for f in ('v393_ciktilar/v425_1c_sonuc.json',
          'v393_ciktilar/v425_3a_sing_dispatch_derinlik.json',
          'log/v425u1.log', 'log/v425d1.log'):
    kontrol(f, os.path.exists(f'{R}/{f}'))

# ---- 5) içerik spotları ----
s = json.load(open(f'{R}/v393_ciktilar/v425_1c_sonuc.json'))
kontrol('b111 crc tam isabet kaydı', s['b111_testi']['crc_tam_isabet'])
kontrol('yasa 113/113 kaydı', '113/113' in s['yasa_uzantisi']['toplam'])
kontrol('iz 1:1 kaydı', 'SIRÇA YOK' in s['iz_butunlugu']['v425u1']['sonuc'])
k = json.load(open(f'{R}/v425_kritik_bulgular.json'))
kontrol('Y352 geri çekme kaydı', 'GERİ ÇEKİLDİ' in
        k['iz_butunlugu']['v424u1_duzeltmesi']['Y352_duzeltmesi'])
t = json.load(open(f'{R}/v425_tamamlanma_analizi.json'))
kontrol('tamamlanma 84,2 (Y361 güncellemesi)', t['genel']['yeni'] == 84.2)

# ---- 6) DUMP_NOTU ----
dn = json.load(open(f'{pd}/DUMP_NOTU_v425u1.json'))
kontrol('DUMP_NOTU: delta_ne1=0', dn['delta_ne1'] == 0)
kontrol('DUMP_NOTU: iz sha eşleşmesi',
        dn['iz_sha256'] == ICERIK_SHA)

print(f'\n===== DOĞRULAMA: {len(OK)}/{len(OK)+len(HATA)} =====')
if HATA:
    print('HATALAR:', HATA)
    sys.exit(1)
print('TÜM KONTROLLER GEÇTİ — arşiv bağımsız doğrulandı')
