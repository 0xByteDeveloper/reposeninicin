#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V422-0b: 8M izin GitHub arşivinden geri yüklenmesi (Y335 sigortası).
v421t7_tamiz.txt.gz (56.4 MB) — SHA-256 c8bd8d49... kaynakla doğrulanmıştı
(1e266a0'da). Geri yükleme + SHA-256 + satır sayısı üçlü kanıtı."""
import gzip
import hashlib
import os
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = (f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/"
       f"reposeninicin.git")
K = '/home/z/my-project/work/v393'
GZ = f'{K}/v421t7_tamiz.txt.gz'
BEKLENEN_SHA = 'c8bd8d490e7adaeb851882cec9180c0bf7a9c297e9896c8a34da99dba8df8bb0'

# 1) ham dosyadan tek blob çek (klon yapmak yerine — repo 200MB+ olur)
print('raw blob çekiliyor (ham_veri/v393/v421t7_tamiz.txt.gz)...')
raw = (f'https://raw.githubusercontent.com/0xByteDeveloper/reposeninicin/'
       f'main/ham_veri/v393/v421t7_tamiz.txt.gz')
r = subprocess.run(['curl', '-sL', '-H',
                    f'Authorization: token {PAT}', '-o', GZ, raw],
                   capture_output=True, text=True)
boyut = os.path.getsize(GZ) if os.path.exists(GZ) else 0
print(f'  indi: {boyut} bayt')
if boyut < 50_000_000:
    print('  HATA: boyut beklenen 56.4M altında')
    sys.exit(1)

# 2) gzip bütünlüğü
gt = subprocess.run(['gzip', '-t', GZ]).returncode == 0
print(f'gzip -t: {"OK" if gt else "HATA"}')
if not gt:
    sys.exit(1)

# 3) SHA-256 (decompressed — arşiv kanıtıyla aynı yöntem)
h = hashlib.sha256()
satir = 0
with gzip.open(GZ, 'rb') as f:
    for parca in iter(lambda: f.read(8 * 1024 * 1024), b''):
        h.update(parca)
sha = h.hexdigest()
with gzip.open(GZ, 'rb') as f:
    for _ in f:
        satir += 1
print(f'SHA-256 (dekomprese): {sha}')
print(f'satır: {satir}')
ok = (sha == BEKLENEN_SHA) and (satir == 7_999_999)
print('SONUÇ:', 'ÖZDEŞ ✓' if ok else 'UYUŞMAZLIK ✗')
sys.exit(0 if ok else 1)
