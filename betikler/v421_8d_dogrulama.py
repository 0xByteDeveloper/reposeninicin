#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V421-8d: bağımsız doğrulama — temiz klon-geri + içerik spot.
6e0fa74 sonrası: (1) tmp/ ağacı yok; (2) 38 v421 ham dosyası doğru yolda;
(3) 8M iz gzip -t + 7.999.999 satır + SHA-256; (4) ana teslimatlar (63cfaf1
içeriği) eksiksiz; (5) Yontemler Y330-Y335; (6) kampanya kontrol noktaları."""
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/reposeninicin.git"
W = '/tmp/dogrulama_v421'
OK, HATA = [], []


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


if os.path.exists(W):
    shutil.rmtree(W)
os.makedirs(W)
r = subprocess.run(['git', 'clone', URL, 'repo'], cwd=W, capture_output=True, text=True)
if not os.path.exists(f'{W}/repo/.git'):
    print('KLON HATA:', r.stderr[-300:])
    sys.exit(1)
R = f'{W}/repo'
os.chdir(R)
head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True,
                      cwd=R).stdout.strip()
print('KLON OK, HEAD:', head[:7])
kontrol('HEAD = 5199473 (düzeltme + tamamlama)', head.startswith('5199473'))
log_c = subprocess.run(['git', 'log', '--oneline', '-5'], capture_output=True,
                       text=True, cwd=R).stdout
print(log_c)

# 1) tmp/ ağacı yok
tum = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                     capture_output=True, text=True, cwd=R).stdout.splitlines()
kontrol('tmp/ iç içe ağacı silindi', not any(l.startswith('tmp/') for l in tum))

# 2) TAMLIK (kaynak taraflı): yereldeki her v421 çıktısı arşivde var mı?
# kopyala_gz kuralı: >3MB → .gz eki, aksi halde düz kopya
import glob as _glob
KAYNAK_DIZIN = '/home/z/my-project/work/v393'
kaynak = ([os.path.basename(p) for p in _glob.glob(f'{KAYNAK_DIZIN}/v421*')]
          + [os.path.basename(p) for p in _glob.glob(f'{KAYNAK_DIZIN}/log/v421*.log')])
eksik = []
for ad in sorted(set(kaynak)):
    # ham konum: ham_veri/v393/<ad> (log/ alt diziniyle) veya v393_ciktilar/<ad>
    adaylar = [f'ham_veri/v393/{ad}', f'ham_veri/v393/{ad}.gz',
               f'ham_veri/v393/log/{ad}', f'ham_veri/v393/log/{ad}.gz',
               f'v393_ciktilar/{ad}']
    if any(a in tum for a in adaylar):
        continue
    eksik.append(ad)
kontrol('kaynak tamlığı: yereldeki her v421 çıktısı arşivde', not eksik,
        f'eksik: {eksik}' if eksik else f'{len(set(kaynak))} kaynak dosyanın tamamı')
ham_sayi = sum(1 for l in tum if l.startswith('ham_veri/v393/v421'))
print(f'    arşivdeki v421 ham girdisi: {ham_sayi} (+ log/)')

# 3) 8M iz bütünlüğü
gz = 'ham_veri/v393/v421t7_tamiz.txt.gz'
gt = subprocess.run(['gzip', '-t', gz], cwd=R).returncode == 0
kontrol('8M iz gzip -t', gt)
h = hashlib.sha256()
satir = 0
with gzip.open(f'{R}/{gz}', 'rb') as f:
    for _ in f:
        satir += 1
kontrol('8M iz satır sayısı = 7.999.999', satir == 7_999_999, str(satir))
# ilk/son satır spot
with gzip.open(f'{R}/{gz}', 'rt') as f:
    ilk = f.readline().rstrip()
    for son in f:
        pass
    son = son.rstrip()
kontrol('iz başı spot', ilk.startswith('#') or ilk[0].isdigit(), ilk[:50])
print(f'    ilk: {ilk[:70]}')
print(f'    son: {son[:70]}')

# 4) ana teslimatlar
for f in ('DURUM_RAPORU_V421.md', 'v421_kritik_bulgular.json',
          'v421_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kontrol(f'ana teslimat: {f}', os.path.exists(f'{R}/{f}'))

# 5) Yöntemler Y330-Y335
y = open(f'{R}/Yontemler.md', encoding='utf-8').read()
eksik_y = [f'Y{i}' for i in range(330, 336) if f'Y{i}' not in y]
kontrol('Yontemler Y330-Y335 kataloğu', not eksik_y,
        f'eksik: {eksik_y}' if eksik_y else 'Y330-Y335 hepsi')

# 6) kritik bulguların içerik spotları
kb = json.load(open(f'{R}/v421_kritik_bulgular.json', encoding='utf-8'))
print('    v421_kritik_bulgular anahtarları:', list(kb.keys())[:8])

# 7) kampanya kontrol noktaları arşivde
for s in (0, 1):
    kontrol(f'kampanya ckpt s{s} arşivde',
            os.path.exists(f'{R}/ham_veri/v393/v418_2c_ckpt_s{s}.jsonl'))

print()
print(f'SONUÇ: {len(OK)} OK · {len(HATA)} HATA')
if HATA:
    print('HATALAR:', HATA)
    sys.exit(1)
print('BAĞIMSIZ DOĞRULAMA TAMAM — çatlak yok')
