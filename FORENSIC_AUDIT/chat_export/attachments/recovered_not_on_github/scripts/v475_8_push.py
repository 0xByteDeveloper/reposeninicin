#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V475-8: ARŞİV PUSH — V475 (git-data API — V473-6/V474-8 yöntemi).

Zincir: 5c3bdad (V474 push) → bu commit (V475, 19 dosya).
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
EBEVEYN = '5c3bdad784ceab022f87039cde598a4b4e640d95'

DOSYALAR = [
    ('vmp394/emulatu.py', '100644', 'blob'),
    ('vmp394/asama_devirt.py', '100644', 'blob'),
    ('vmp394/__init__.py', '100644', 'blob'),
    ('tests/test_emulatu.py', '100644', 'blob'),
    ('tests/test_yontem.py', '100644', 'blob'),
    ('tests/test_devirt.py', '100644', 'blob'),
    ('knowledge/yontem_endeksi.yaml', '100644', 'blob'),
    ('doc/BL_07_Mutasyon.md', '100644', 'blob'),
    ('DEV_PROJECT_GUIDE.md', '100644', 'blob'),
    ('CHANGELOG.md', '100644', 'blob'),
    ('scripts/v475_0_entegrasyon_denetimi.py', '100644', 'blob'),
    ('scripts/v475_1_stub_inceleme.py', '100644', 'blob'),
    ('scripts/v475_2_emulator_izleme.py', '100644', 'blob'),
    ('scripts/v475_3_saflik_olcumu.py', '100644', 'blob'),
    ('scripts/v475_4_yakinsama_baglama.py', '100644', 'blob'),
    ('scripts/v475_5_icine_bakma.py', '100644', 'blob'),
    ('scripts/v475_6_yontem_endeksi.py', '100644', 'blob'),
    ('download/DURUM_RAPORU_V475.md', '100644', 'blob'),
    ('vmp394/cli.py', '100644', 'blob'),
]

MESAJ = """V475: H4 adım-1 — x86 emülatör + çoklu-yol izleme + yöntem kataloğu 445/445 + içine bakma

- vmp394/emulatu.py (yeni, ~1000 satır, 24 birim testi): x86-32 alt-küme
  yürütücü — tam bayrak semantiği · SIB/disp32 · seyrek sayfa + yumuşak
  mod + yazma günlüğü (geri sarma) · leke (retaddr + SABİT tohumu +
  bellek-yuvası) · belirsizlik izi + DalBelirsiz çatal sinyali (Ö61)
- Ö62: dönüş adresi tiyatrosu — stub retaddr'ı argüman yuvasına DEPOLAR
  (SIB-iptalli xchg: ebx+0x8e756a5e = +0x10 mod 2^32 — V474'ün 'hatalı
  erişim' sandığı yığın-içi gerçek erişim); kimlik kanalı SABİTLERDE
- Ö63: belirsizlik-izli ÇATAL arama (geri-sarmalı DFS) — kod-içi dolaylı
  call/jmp zincir halkası olarak izlenir; deterministik terminal
  (belirsizlik=0) = kimlik adayı: IMGUIM 14/80, ayrışma 14/14 tekil
- Ö64 (dürüst): ≥%90 ad-bağlama bu tur KARŞILANAMADI — kimlikler
  koçan-başına tekil; küme-oylama denemeleri tekil-küme yanılsaması
  gerekçesiyle reddedildi; ad bağlama = çalışma-zamanı tablosu (H4-2)
- YÖNTEM KATALOĞU kapanışı: knowledge/yontem_endeksi.yaml 445/445 Y
  (durumlu: 14 aracta · 13 belge · 418 arşiv) + test_yontem (7) —
  'kayıp yok' iddiası artık makine-denetlenebilir (denetim: 31/446 idi)
- İçine bakma: SING2 token formu [Singularity (Beta)] 'Enter your
  token:' · SING 72 HEADER_CG_* + 17 hook + 18 pattern imzası +
  cheat-engine/scylla tespiti · MOB ActivationRequest + imgui_impl_dx11
  · hepsi Dear ImGui 1.90.6 (F12 menü)
- Rehber v1.5 (M1-M12 metrik sistemi, ağırlıklı ~%91) · BL_07 §4d ·
  CHANGELOG v0.5.0
- Testler: 98 → 134/134 (+24 emulatu +7 yontem +5 devirt)
"""


def istek(metot, yol, govde=None, deneme=5):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}',
                 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v475-push'}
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
    print('V475 push — zincir:', EBEVEYN[:7], '→ yeni')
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
