#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-0b: ÖZYİNELEMELİ MODÜL KURTARMA — bağımlılık zincirinin tamamı.
v427_0a yalnız mevcut betikleri tarıyordu; indirilen dosyaların KENDİ
bağımlılıkları (statik import + spec_from_file_location) da çözülür:
  kuyruk = [başlangıç dosyaları]
  her dosya için: statik importlar (AST, ^v\d) + dinamik scripts/*.py ref
  eksik → repo ağacından indir (blob sha doğrula) → kuyruğa ekle
Kullanım: python3 v427_0b_modul_zincir.py <dosya1.py> [dosya2.py ...]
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

harita = {}
for t in AGAC['tree']:
    if t['path'].endswith('.py') and t['type'] == 'blob':
        ad = os.path.basename(t['path'])
        harita.setdefault(ad, []).append(t)

def bagimliliklar(yol):
    """Bir .py dosyasının yerel bağımlılık adlarını döndür."""
    try:
        src = open(yol).read()
    except Exception:
        return set()
    sonuc = set()
    try:
        tree = ast.parse(src)
    except Exception:
        pass
    else:
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    m = a.name.split('.')[0]
                    if re.match(r'^v\d', m):
                        sonuc.add(m + '.py')
            elif isinstance(node, ast.ImportFrom) and node.module:
                m = node.module.split('.')[0]
                if re.match(r'^v\d', m):
                    sonuc.add(m + '.py')
    for m in re.findall(r"scripts/([A-Za-z0-9_]+\.py)", src):
        sonuc.add(m)
    return sonuc

baslangic = sys.argv[1:]
gorulen, kuruldu, hata = set(), [], []
kuyruk = list(baslangic)
while kuyruk:
    ad = kuyruk.pop()
    if ad in gorulen:
        continue
    gorulen.add(ad)
    yol = f'{SK}/{ad}'
    if not os.path.exists(yol):
        if ad not in harita:
            hata.append(ad + '(ağaçta-yok)')
            continue
        # betikler/ yolu öncelikli
        t = sorted(harita[ad], key=lambda x: 0 if x['path'].startswith('betikler/') else 1)[0]
        url = ('https://raw.githubusercontent.com/0xByteDeveloper/'
               f'reposeninicin/main/{t["path"]}')
        r = subprocess.run(['curl', '-s', '-H', f'Authorization: token {PAT}',
                            '-o', yol, url], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(yol) or os.path.getsize(yol) < 20:
            hata.append(ad)
            continue
        icerik = open(yol, 'rb').read()
        sha = hashlib.sha1(b'blob %d\0' % len(icerik) + icerik).hexdigest()
        if sha != t['sha']:
            hata.append(ad + '(sha-uymadi)')
            continue
        kuruldu.append(f'{ad} ← {t["path"]}')
        print(f'  kuruldu: {ad} ← {t["path"]}')
    for b in bagimliliklar(yol):
        if b not in gorulen:
            kuyruk.append(b)

print(f'çözülen dosya: {len(gorulen)} · kurulan: {len(kuruldu)} · hata: {hata}')
sys.exit(0 if not hata else 1)
