#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V471-1: ARŞİV PUSH — V471+V472 (git-data API — klon YOK, V470-8 yöntemi).

Zincir: 51481b1 (V470) → bu commit (V471+V472, 28 dosya).
Yöntem: /git/blobs (base64, yerel commit 18b3e2c içeriği) → /git/trees
(base_tree) → /git/commits → PATCH /git/refs/heads/main (fast-forward).
Büyük ikililer (rar 17,8 MB + çift 19,8 MB) blob-blob yüklenir.
"""
import base64
import json
import subprocess
import sys
import time
import urllib.request

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
API = 'https://api.github.com/repos/0xByteDeveloper/reposeninicin'
KOK = '/home/z/my-project'
YEREL_REV = '18b3e2c'
TAHMINI_EBEVEYN = '51481b1717b5a84a40cc35900c993fb97dfe8ea8'
t0 = time.time()


def istek(metot, yol, govde=None, deneme=4):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}',
                 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v471-push'}
            if veri:
                h['Content-Type'] = 'application/json'
            req = urllib.request.Request(API + yol, data=veri, headers=h,
                                         method=metot)
            with urllib.request.urlopen(req, timeout=600) as r:
                ham = r.read()
                return json.loads(ham) if ham else {}
        except Exception as e:
            if d == deneme - 1:
                raise
            print(f'  yeniden deneme ({d + 1}/{deneme}): {e}')
            time.sleep(8 * (d + 1))


def git_goster_byte(yol):
    r = subprocess.run(['git', '-C', KOK, 'show', f'{YEREL_REV}:{yol}'],
                       capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f'git show başarısız: {yol}')
    return r.stdout


# --- 0) uzak HEAD doğrula ---------------------------------------------------
ref = istek('GET', '/git/refs/heads/main')
uzak_sha = ref['object']['sha']
print(f'uzak HEAD: {uzak_sha}')
if uzak_sha != TAHMINI_EBEVEYN:
    print(f'UYARI: beklenen ebeveyn {TAHMINI_EBEVEYN} değil — yine de devam '
          f'(fast-forward denenecek)')

# --- 1) değişen dosya listesi (yerel commit) --------------------------------
r = subprocess.run(['git', '-C', KOK, 'diff-tree', '--no-commit-id',
                    '--name-only', '-r', YEREL_REV], capture_output=True,
                   text=True)
dosyalar = [x for x in r.stdout.strip().split('\n') if x]
print(f'{len(dosyalar)} dosya yüklenecek')

# --- 2) blob'lar -------------------------------------------------------------
METIN_UZANTILARI = ('.py', '.md', '.yaml', '.json', '.txt', '.log', '.jsonl')
girdiler = []
for i, yol in enumerate(dosyalar, start=1):
    icerik = git_goster_byte(yol)
    metin = yol.endswith(METIN_UZANTILARI)
    if metin:
        govde = {'content': icerik.decode('utf-8'), 'encoding': 'utf-8'}
    else:
        govde = {'content': base64.b64encode(icerik).decode('ascii'),
                 'encoding': 'base64'}
    b = istek('POST', '/git/blobs', govde)
    girdiler.append({'path': yol, 'mode': '100644', 'type': 'blob',
                     'sha': b['sha']})
    mb = len(icerik) / 1e6
    print(f'  [{i}/{len(dosyalar)}] {yol} ({mb:.1f} MB) → blob {b["sha"][:8]}')

# --- 3) ağaç ------------------------------------------------------------------
uzak_commit = istek('GET', f'/git/commits/{uzak_sha}')
agac = istek('POST', '/git/trees',
             {'base_tree': uzak_commit['tree']['sha'], 'tree': girdiler})
print(f'ağaç: {agac["sha"]}')

# --- 4) commit + ref ----------------------------------------------------------
mesaj = subprocess.run(
    ['git', '-C', KOK, 'log', '-1', '--format=%B', YEREL_REV],
    capture_output=True, text=True).stdout.strip()
yeni = istek('POST', '/git/commits',
             {'message': mesaj, 'tree': agac['sha'],
              'parents': [uzak_sha]})
print(f'commit: {yeni["sha"]}')
istek('PATCH', '/git/refs/heads/main', {'sha': yeni['sha']})
print(f'REF GÜNCELLENDİ: {uzak_sha[:7]} → {yeni["sha"][:7]} '
      f'({time.time() - t0:.0f} sn)')
