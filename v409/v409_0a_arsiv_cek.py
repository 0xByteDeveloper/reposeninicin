#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-0a: GitHub arşivini klonla, V408 çıktılarını work/v409/ altına kurtar.
Token work/.gh_token dosyasından okunur (ortam değişkenine basılmaz)."""
import os
import shutil
import subprocess
import sys

USER, REPO = '0xByteDeveloper', 'reposeninicin'
TOKEN = open('/home/z/my-project/work/.gh_token').read().strip()
URL = f"https://{USER}:{TOKEN}@github.com/{USER}/{REPO}.git"
WORK = '/home/z/my-project/work/v409/arsiv'

if os.path.exists(WORK):
    shutil.rmtree(WORK)
os.makedirs(os.path.dirname(WORK), exist_ok=True)
r = subprocess.run(['git', 'clone', '--depth', '50', URL, WORK],
                   capture_output=True, text=True)
if not os.path.exists(f'{WORK}/.git'):
    print('KLON HATASI:', r.stderr[-400:])
    sys.exit(1)
# token'ı git yapılandırmasından temizle
subprocess.run(['git', 'remote', 'set-url', 'origin',
                f'https://github.com/{USER}/{REPO}.git'], cwd=WORK)

print('=== SON COMMITS ===')
print(subprocess.run(['git', 'log', '--oneline', '-8'], cwd=WORK,
                     capture_output=True, text=True).stdout)
print('=== KOK LISTE ===')
for e in sorted(os.listdir(WORK)):
    if e.startswith('.'):
        continue
    print(' ', e)
