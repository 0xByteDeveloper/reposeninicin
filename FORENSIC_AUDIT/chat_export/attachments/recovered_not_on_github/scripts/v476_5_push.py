#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V476-5: ARŞİV PUSH — V476 (git-data API — V473-6/V474-8/V475-8 yöntemi).

Zincir: aa15c361 (V475 push) → bu commit (V476).
Yöntem: /git/blobs (base64, diskten) → /git/trees (base_tree) →
/git/commits → PATCH /git/refs/heads/main.
EBEBEYN canlı ref'ten okunur (HEAD=main) — elle sabit DEĞİL.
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


def istek(metot, yol, govde=None, deneme=5):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}',
                 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v476-push'}
            if veri:
                h['Content-Type'] = 'application/json'
            req = urllib.request.Request(API + yol, data=veri, headers=h,
                                         method=metot)
            with urllib.request.urlopen(req, timeout=900) as r:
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


DOSYALAR = [
    ('scripts/v476_0_kesif.py', '100644', 'blob'),
    ('scripts/v476_1_idata_harita.py', '100644', 'blob'),
    ('scripts/v476_2_akis_kirma.py', '100644', 'blob'),
    ('scripts/v476_3_stub_erisim.py', '100644', 'blob'),
    ('scripts/v476_4_fullunpack.py', '100644', 'blob'),
    ('download/Yontemler.md', '100644', 'blob'),
    ('knowledge/yontem_endeksi.yaml', '100644', 'blob'),
    ('doc/BL_03_Import_IAT.md', '100644', 'blob'),
    ('DEV_PROJECT_GUIDE.md', '100644', 'blob'),
    ('CHANGELOG.md', '100644', 'blob'),
    ('download/DURUM_RAPORU_V476.md', '100644', 'blob'),
    ('download/ImguimDemo.vmp_FULLUNPACK.exe', '100644', 'blob'),
]

MESAJ = """V476: H4-adım-2 keşif dilimi + kopyasız FULLUNPACK + x1/x3 yanıtları

- Ö65 .idata yapı-haritası (Y455): IAT+OFT dizileri özgün yuvalarında
  şifreli akış; NULL sonlandırıcı sıfırları şifresiz (sınırlar dosyadan
  okunur); isim tabloları sıyırlmış (173→1); 168 yuvanın 5'i ŞİFRESİZ
- Ö66 kalıcı-18: paketli DD[1] .]9M'de düz metin (18 DLL × 1 giriş,
  .x' IAT); anahtar-akışı aileleri Y17-rotl(16-bit) ve doğrusal K+i·C
  EŞLEŞMEDİ → kırık .Okv'de (H4-2b)
- Ö67 stub erişim günlüğü: koçanlar .idata/.x' OKUMAZ — çözümleyici
  tablo .Okv içinde (kanal tespiti)
- x1 KOPYASIZ FULLUNPACK (Y458): özgün dosya üretim yolunda ASLA;
  ImguimDemo.vmp_FULLUNPACK.exe (30,2 MB, EP=CRT 0xb1dcd) + bölüm
  karnesi (.text %0,304 · .rdata %0,564 · .idata %62,83 · .rsrc %82,8)
- Y457 .rdata metadata-sıyırma (100+ raporda gözden kaçan): DEBUG/PDB
  strip (DD[6]) · TLS taşıma (DD[9]) · safe-SEH listesi (DD[10) ·
  RSDS/GUID — 5 bölge DataDirectory kimliğiyle çözüldü
- Y456 yapısal OEP ayırtıcı: 3 CRT adayı → int3-dolgu + 55 8b ec +
  saçma-rel32 puanlamasıyla 0xb1dcd (özgünle özdeş)
- Yöntem kataloğu 445 → 449/449 (+Y455-Y458) · test_yontem 7/7
- Rehber v1.6 (H4-2a/H4-2b) · BL_03 §5 · CHANGELOG V476
- x1.1-x1.6 yanıtları: V463 karnesi kapsam ayrımı · katman sırası ·
  koşul-sistemi (VAR: parmak izi + profil + bağımlılık genişletmesi) ·
  GOD SSS TIER MVP mesafesi ~8 puan (ağırlıklı ~%92)
"""


def main():
    t0 = time.time()
    ref = istek('GET', '/git/ref/heads/main')
    ebeveyn = ref['object']['sha']
    print(f'V476 push — zincir: {ebeveyn[:7]} → yeni')
    agac = []
    for yol, mod, tip in DOSYALAR:
        sha = blob_yukle(yol)
        agac.append({'path': yol, 'mode': mod, 'type': tip, 'sha': sha})
    print(f'ağaç: {len(agac)} girdi')

    t = istek('POST', '/git/trees', {'base_tree': ebeveyn, 'tree': agac})
    print('tree:', t['sha'][:10])

    c = istek('POST', '/git/commits',
              {'message': MESAJ, 'tree': t['sha'], 'parents': [ebeveyn]})
    print('commit:', c['sha'][:10])

    r = istek('PATCH', '/git/refs/heads/main',
              {'sha': c['sha'], 'force': False})
    print('ref güncellendi:', r['object']['sha'][:10])
    dt = time.time() - t0
    print(f'TAMAM — {dt:.1f} sn')
    json.dump({'ebeveyn': ebeveyn, 'yeni': c['sha'], 'sure_sn': round(dt, 1),
               'dosya': len(DOSYALAR)},
              open(f'{KOK}/work/v476_push.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
