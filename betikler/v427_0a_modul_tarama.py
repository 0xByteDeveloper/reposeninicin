#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-0: KAPSAMLI MODÜL KURTARMA — sandbox geri-dönüşümü sonrası
scripts/ altındaki betiklerin yerel importlarının TAMAMINI doğrula.
v426_0b yalnız DEEPSCAN/emulator/ tarıyordu; bu betik ağacın TÜM .py
dosyalarını (basename→repo-yolu haritası) kullanır:
  1) scripts/*.py içindeki yerel importları bul (importlib ile değil,
     AST ile — çalıştırmadan).
  2) Eksik dosyaları repo-yol haritasından indir, blob sha doğrula.
Kullanım: python3 v427_0a_modul_tarama.py [--kur]
"""
import ast
import hashlib
import json
import os
import re
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
SK = '/home/z/my-project/scripts'
AGAC = json.load(open('/tmp/agac.json'))
KUR = '--kur' in sys.argv

# basename -> repo yolu haritası (tüm ağaç)
harita = {}
for t in AGAC['tree']:
    if t['path'].endswith('.py') and t['type'] == 'blob':
        ad = os.path.basename(t['path'])
        # betikler/ öncelikli (canlı sürüm), sonra DEEPSCAN/emulator
        harita.setdefault(ad, []).append(t)

# 1) yerel import tara
eksik_import = set()
for kok in os.listdir(SK):
    if not kok.endswith('.py'):
        continue
    try:
        tree = ast.parse(open(f'{SK}/{kok}').read())
    except Exception:
        continue
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                m = a.name.split('.')[0]
                if re.match(r'^v\d', m):
                    eksik_import.add(m + '.py')
        elif isinstance(node, ast.ImportFrom) and node.module:
            m = node.module.split('.')[0]
            if re.match(r'^v\d', m):
                eksik_import.add(m + '.py')

eksik = sorted(m for m in eksik_import if not os.path.exists(f'{SK}/{m}'))
print(f'yerel import referansı: {len(eksik_import)} · eksik dosya: {len(eksik)}')
for m in eksik:
    print('  eksik:', m)
if not eksik:
    sys.exit(0)
if not KUR:
    print('(kurulum için --kur)')
    sys.exit(1)

# 2) indir + sha doğrula
hata, tamam = [], 0
for m in eksik:
    if m not in harita:
        hata.append(m + '(ağaçta-yok)')
        continue
    t = harita[m][0]  # ilk yol (betikler/ öncelikli sıralamada gelir)
    url = ('https://raw.githubusercontent.com/0xByteDeveloper/'
           f'reposeninicin/main/{t["path"]}')
    r = subprocess.run(['curl', '-s', '-H', f'Authorization: token {PAT}',
                        '-o', f'{SK}/{m}', url], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(f'{SK}/{m}') or \
            os.path.getsize(f'{SK}/{m}') < 20:
        hata.append(m)
        continue
    icerik = open(f'{SK}/{m}', 'rb').read()
    sha = hashlib.sha1(b'blob %d\0' % len(icerik) + icerik).hexdigest()
    if sha != t['sha']:
        hata.append(m + '(sha-uymadi)')
        continue
    tamam += 1
    print(f'  geri yüklendi: {m} ← {t["path"]}')
print(f'toplam: {tamam}/{len(eksik)} · hata: {hata}')
sys.exit(0 if not hata else 1)
