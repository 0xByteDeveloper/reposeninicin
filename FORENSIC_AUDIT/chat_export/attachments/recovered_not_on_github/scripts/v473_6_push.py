#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V473-6: ARŞİV PUSH — V473 (git-data API — klon YOK, V471-1 yöntemi).

Zincir: 29fb158 (V471-1 push betiği) → bu commit (V473, 12 dosya).
Yöntem: /git/blobs (base64, DISK'TEN okuma — YEREL_REV artık yok) →
/git/trees (base_tree) → /git/commits → PATCH /git/refs/heads/main.
İkili dahil: Singularity.vmp.dll (9,66 MB blob).
"""
import base64
import hashlib
import json
import os
import time
import urllib.request

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
API = 'https://api.github.com/repos/0xByteDeveloper/reposeninicin'
KOK = '/home/z/my-project'
EBEVEYN = '29fb158048268232944d26170784954e50e2c352'

DOSYALAR = [
    ('vmp394/asama_devirt.py', '100644', 'blob'),
    ('vmp394/cli.py', '100644', 'blob'),
    ('vmp394/__init__.py', '100644', 'blob'),
    ('knowledge/imzalar.yaml', '100644', 'blob'),
    ('knowledge/imzalar_v2.yaml', '100644', 'blob'),
    ('tests/test_devirt.py', '100644', 'blob'),
    ('tests/test_surum.py', '100644', 'blob'),
    ('doc/BL_07_Mutasyon.md', '100644', 'blob'),
    ('DEV_PROJECT_GUIDE.md', '100644', 'blob'),
    ('CHANGELOG.md', '100644', 'blob'),
    ('download/DURUM_RAPORU_V473.md', '100644', 'blob'),
    ('work/binaries/Singularity.vmp.dll', '100644', 'blob'),
]

MESAJ = """V473: Aşama H adım-1/2 (asama_devirt — koçan envanteri + IAT geri-yazım) + SING2 profili

- IMGUIM: 1179 ff -> 408 VM-yönelen + 689 bayt-aynı (seçici koruma, Ö52);
  IAT dizini kurtarma (DataDirectory=0, Ö53); 408/408 geri-yazım +
  ikinci tur 13 bölge -> .text 752128/752128 BAYT-ÖZDEŞ (Ö54);
  koruma sınıfı: import-koçan, kod sanallaştırması YOK (Ö55)
- SING2 (Singularity.vmp.dll, .fyb ailesi): tespit 5/5 · 4 akış ·
  kalıcı-IAT .fyb1 rol paraleli · reloc korunmuş (185 HIGHLOW) ·
  aynı soy FARKLI bina (0/204) · OEP 0xc81a0 tek aday (Ö44-Ö51)
- Matris: 5 örnek · 4 tamam · 0 uyumsuz · universalAllver 2/12
- Testler: 88/88 (test_devirt 8 yeni + test_surum 25)
- Rehber v1.3 · BL_07 §4b · CHANGELOG v0.4.1 · DURUM_RAPORU_V473
"""


def istek(metot, yol, govde=None, deneme=5):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}',
                 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v473-push'}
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


def blob_yukle(yol):
    ham = open(os.path.join(KOK, yol), 'rb').read()
    sha = hashlib.sha256(ham).hexdigest()  # yerel bütünlük logu
    print(f'  blob: {yol} ({len(ham):,} B, sha256 {sha[:12]}…)')
    r = istek('POST', '/git/blobs',
              {'content': base64.b64encode(ham).decode('ascii'),
               'encoding': 'base64'})
    return r['sha']


def main():
    t0 = time.time()
    print('V473 push — zincir:', EBEVEYN[:7], '→ yeni')
    agac = []
    for yol, mod, tip in DOSYALAR:
        sha = blob_yukle(yol)
        agac.append({'path': yol, 'mode': mod, 'type': tip, 'sha': sha})
    print(f'ağaç: {len(agac)} girdi')

    t = istek('POST', '/git/trees',
              {'base_tree': EBEVEYN, 'tree': agac})
    print('tree:', t['sha'][:10])

    c = istek('POST', '/git/commits',
              {'message': MESAJ, 'tree': t['sha'],
               'parents': [EBEVEYN]})
    print('commit:', c['sha'][:10])

    r = istek('PATCH', '/git/refs/heads/main',
              {'sha': c['sha'], 'force': False})
    print('ref güncellendi:', r['object']['sha'][:10])
    print(f'TAMAM — {time.time() - t0:.1f} sn')


if __name__ == '__main__':
    main()
