#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-0b: sandbox geri-dönüşümü sonrası eksik emülatör modüllerini
GitHub arşivinden (DEEPSCAN/emulator/) scripts/ altına geri yükle.
Yalnızca lokalde eksik olanlar indirilir; içerik sha ile doğrulanır."""
import hashlib
import json
import os
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
HDR = ['curl', '-s', '-H', f'Authorization: token {PAT}']
AGAC = json.load(open('/tmp/agac.json'))
SK = '/home/z/my-project/scripts'

emu = [t for t in AGAC['tree']
       if t['path'].startswith('DEEPSCAN/emulator/')
       and t['path'].endswith('.py') and t['type'] == 'blob']
lokal = set(os.listdir(SK))
eksik = [t for t in emu if os.path.basename(t['path']) not in lokal]
print(f'repo: {len(emu)} modül · eksik: {len(eksik)}')

hata, tamam = [], 0
for t in eksik:
    ad = os.path.basename(t['path'])
    url = ('https://raw.githubusercontent.com/0xByteDeveloper/'
           f'reposeninicin/main/{t["path"]}')
    r = subprocess.run(HDR + ['-o', f'{SK}/{ad}', url],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(f'{SK}/{ad}') or \
            os.path.getsize(f'{SK}/{ad}') < 20:
        hata.append(ad)
        continue
    # blob sha doğrulaması (git blob sha1: 'blob {boyut}\\0{içerik}')
    icerik = open(f'{SK}/{ad}', 'rb').read()
    sha = hashlib.sha1(b'blob %d\0' % len(icerik) + icerik).hexdigest()
    if sha != t['sha']:
        hata.append(ad + '(sha-uymadi)')
        continue
    tamam += 1
print(f'geri yüklendi: {tamam}/{len(eksik)} · hata: {hata[:5]}')
sys.exit(0 if not hata else 1)
