#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V474-8: ARŞİV PUSH — V474 (git-data API — V473-6 yöntemi).

Zincir: d6f09d3 (V473 push) → bu commit (V474, 10 dosya).
Yöntem: /git/blobs (base64, diskten) → /git/trees (base_tree) →
/git/commits → PATCH /git/refs/heads/main.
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
EBEVEYN = 'd6f09d3ae3f8672d60fe7987b3a49cf4189f2b0d'

DOSYALAR = [
    ('vmp394/asama_devirt.py', '100644', 'blob'),
    ('vmp394/cli.py', '100644', 'blob'),
    ('vmp394/__init__.py', '100644', 'blob'),
    ('tests/test_devirt.py', '100644', 'blob'),
    ('doc/BL_07_Mutasyon.md', '100644', 'blob'),
    ('DEV_PROJECT_GUIDE.md', '100644', 'blob'),
    ('CHANGELOG.md', '100644', 'blob'),
    ('scripts/v474_1_stub_kimlik.py', '100644', 'blob'),
    ('scripts/v474_2_kesim_serimi.py', '100644', 'blob'),
    ('scripts/v474_3_graf_serimi.py', '100644', 'blob'),
    ('scripts/v474_4_hash_tarama.py', '100644', 'blob'),
    ('download/DURUM_RAPORU_V474.md', '100644', 'blob'),
]

MESAJ = """V474: Aşama H adım-3 ilk dilim — referanssız devirt (asama_devirt) + SING2 unpack çıktısı

- Referanssız envanter: e8→VM taraması — IMGUIM 437 aday (411'in TAMAMI,
  testli) · SING2 1.166 giriş (697 koçan-tarzı) (Ö58)
- Stub anatomisi: decoy-yama 9c/81/44/24/04 (dönüş adresi yaması, Ö56) ·
  aile parmak izi (IMGUIM push/e8 · SING2 %99,6 NOP-öncülü) ·
  VIP=RETADDR (Y34-Y35) görünür · derin-imm kopya-başına benzersiz
  (IMGUIM 191/193 · SING2 560/581 → kimlik aritmetik zincirde, Ö59;
  basit hash aileleri eşleşmedi)
- Dinamik isim kayıtları: IMGUIM 18 DLL (özgün setin tamamı) + 23 isim ·
  SING2 21 DLL (WS2_32/bcrypt/d3dx9_43) — referanssız kurtarma (Ö57);
  decode .idata 0/168 ad (16-bayt şifreli kümeler)
- Dürüst rapor: V473-2b anatomi ham-yanlış-ofset okuması düzeltildi (Ö60)
- vm_bolumu_bul max-VA kuralı (SING2 .data tuzağı düzeltmesi)
- CLI: --stage devirt referanssız mod artık üretken
- SING2 tam statik unpack: download/Singularity.vmp.UNPACKED.dll
- Rehber v1.4 (§1b tamamlanma karnesi) · BL_07 §4c · CHANGELOG v0.4.2
- Testler: 88 → 98/98 (test_devirt 8→18)
"""


def istek(metot, yol, govde=None, deneme=5):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}',
                 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v474-push'}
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
    sha = hashlib.sha256(ham).hexdigest()
    print(f'  blob: {yol} ({len(ham):,} B, sha256 {sha[:12]}…)')
    r = istek('POST', '/git/blobs',
              {'content': base64.b64encode(ham).decode('ascii'),
               'encoding': 'base64'})
    return r['sha']


def main():
    t0 = time.time()
    print('V474 push — zincir:', EBEVEYN[:7], '→ yeni')
    agac = []
    for yol, mod, tip in DOSYALAR:
        sha = blob_yukle(yol)
        agac.append({'path': yol, 'mode': mod, 'type': tip, 'sha': sha})
    print(f'ağaç: {len(agac)} girdi')

    t = istek('POST', '/git/trees', {'base_tree': EBEVEYN, 'tree': agac})
    print('tree:', t['sha'][:10])

    c = istek('POST', '/git/commits',
              {'message': MESAJ, 'tree': t['sha'], 'parents': [EBEVEYN]})
    print('commit:', c['sha'][:10])

    r = istek('PATCH', '/git/refs/heads/main',
              {'sha': c['sha'], 'force': False})
    print('ref güncellendi:', r['object']['sha'][:10])
    print(f'TAMAM — {time.time() - t0:.1f} sn')


if __name__ == '__main__':
    main()
