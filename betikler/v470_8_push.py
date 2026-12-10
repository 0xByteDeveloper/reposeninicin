#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V470-8: ARŞİV PUSH — V468 + V469 + V470 (git-data API — 1 GB klon YOK).

Tespit (V470 başı): GitHub main HEAD 90c7247 (V467-8) idi — V468/V469 hiç
push edilmemişti. Bu betik İKİ commit iter:
  A) V468+V469 monorepo aracı (yerel git 53a407a durumu — tarihsel doğru hali)
  B) V470 karşı-üretim kapsülü + İKİ ölü-yol düzeltmesi (yerel 55957a4 durumu)

Yöntem: /git/trees (base_tree + satır-içi content) → /git/commits →
PATCH /git/refs/heads/main (fast-forward). Var olan 1 GB'lık bloblar
indirilmez; yalnız yeni küçük metin dosyaları yüklenir.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
API = 'https://api.github.com/repos/0xByteDeveloper/reposeninicin'
KOK = '/home/z/my-project'
V469_REV = '53a407a'      # V469 yerel commit (V468 içerikleriyle birlikte)
t0 = time.time()


def istek(metot, yol, govde=None, deneme=3):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}',
                 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v470-push'}
            if veri:
                h['Content-Type'] = 'application/json'
            req = urllib.request.Request(API + yol, data=veri, headers=h,
                                         method=metot)
            with urllib.request.urlopen(req, timeout=180) as r:
                govde_ham = r.read()
                return json.loads(govde_ham) if govde_ham else {}
        except Exception as e:
            if d == deneme - 1:
                raise
            print(f'  yeniden deneme ({d + 1}/{deneme}): {e}')
            time.sleep(5 * (d + 1))


def git_goster(yol):
    r = subprocess.run(['git', '-C', KOK, 'show', f'{V469_REV}:{yol}'],
                       capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f'git show başarısız: {yol}')
    return r.stdout.decode('utf-8')


def dosyadan(yol):
    with open(os.path.join(KOK, yol), encoding='utf-8') as f:
        return f.read()


# --- commit A: V468+V469 (53a407a durumu) ---------------------------------
VMP = ['__init__', '__main__', 'cli', 'pe32', 'kb', 'asama_tespit', 'asama_lzma',
       'asama_bolum', 'asama_import', 'asama_oep', 'asama_tohum', 'x86mini',
       'manifest']
KB = ['imzalar', 'lzma', 'bolumler', 'import', 'oep', 'altin', 'tohum']
TST = ['ortak', 'test_altin', 'test_tespit', 'test_fikstur', 'test_kb',
       'test_tohum']
DOC = ['BL_01_LZMA', 'BL_02_Bolumler', 'BL_03_Import_IAT', 'BL_04_OEP',
       'BL_05_Tespit', 'BL_06_Devirt_Tohum']
BETIK_A = ['v468_0_kesif.py', 'v468_0b_kesif2.py', 'v468_0c_kesif3.py',
           'v468_0d_kesif4.py', 'v469_0_kesif.py', 'v469_0b_kesif2.py',
           'v469_0c_kesif3.py', 'v469_1_parite.py', 'v469_2_fpu_tablo.py']

A_harita = [('DEV_PROJECT_GUIDE.md', 'DEV_PROJECT_GUIDE.md'),
            ('CHANGELOG.md', 'CHANGELOG.md')]
A_harita += [(f'vmp394/{m}.py', f'vmp394/{m}.py') for m in VMP]
A_harita += [(f'knowledge/{k}.yaml', f'knowledge/{k}.yaml') for k in KB]
A_harita += [(f'tests/{t}.py', f'tests/{t}.py') for t in TST]
A_harita += [(f'doc/{d}.md', f'doc/{d}.md') for d in DOC]
A_harita += [('download/DURUM_RAPORU_V468.md',
              'teslimatlar/DURUM_RAPORU_V468.md'),
             ('download/DURUM_RAPORU_V469.md',
              'teslimatlar/DURUM_RAPORU_V469.md')]
A_harita += [(f'scripts/{b}', f'betikler/{b}') for b in BETIK_A]

# --- commit B: V470 (mevcut ağaç) -----------------------------------------
B_harita = [
    ('vmp394/uretici.py', 'vmp394/uretici.py'),
    ('vmp394/asama_import.py', 'vmp394/asama_import.py'),
    ('vmp394/x86mini.py', 'vmp394/x86mini.py'),
    ('vmp394/__init__.py', 'vmp394/__init__.py'),
    ('tests/test_karsi_uretim.py', 'tests/test_karsi_uretim.py'),
    ('knowledge/karsi_uretim.yaml', 'knowledge/karsi_uretim.yaml'),
    ('doc/BL_12_Kapali_Dongu.md', 'doc/BL_12_Kapali_Dongu.md'),
    ('DEV_PROJECT_GUIDE.md', 'DEV_PROJECT_GUIDE.md'),
    ('CHANGELOG.md', 'CHANGELOG.md'),
    ('download/DURUM_RAPORU_V470.md', 'teslimatlar/DURUM_RAPORU_V470.md'),
    ('scripts/v470_karsi_uretim.py', 'betikler/v470_karsi_uretim.py'),
    ('scripts/v470_8_push.py', 'betikler/v470_8_push.py'),
    ('work/v393/v470_karsi_uretim_sonuc.json',
     'ham_veri/v393/v470_karsi_uretim_sonuc.json'),
]

print(f'A commit: {len(A_harita)} dosya · B commit: {len(B_harita)} dosya')

# --- içerikleri oku --------------------------------------------------------
A_icerik = [(rp, git_goster(lp)) for lp, rp in A_harita]
B_icerik = [(rp, dosyadan(lp)) for lp, rp in B_harita]

# --- API zinciri -----------------------------------------------------------
ref = istek('GET', '/git/ref/heads/main')
ebeveyn = ref['object']['sha']
print(f'GitHub HEAD (eski): {ebeveyn[:7]}')
kok_commit = istek('GET', f'/git/commits/{ebeveyn}')
taban = kok_commit['tree']['sha']


def agac_olustur(taban_sha, icerikler):
    tree = [{'path': rp, 'mode': '100644', 'type': 'blob', 'content': c}
            for rp, c in icerikler]
    return istek('POST', '/git/trees',
                 {'base_tree': taban_sha, 'tree': tree})['sha']


def commit_olustur(mesaj, tree_sha, ebeveynler):
    return istek('POST', '/git/commits',
                 {'message': mesaj, 'tree': tree_sha,
                  'parents': ebeveynler})['sha']


MSJ_A = ('V468+V469: vmp394 monorepo aracı — tek-komut unpack hattı v0.1.0 '
         '(tespit 7/7 + LZMA reçetesi + altın bayt-özdeş 2/2 + import çift-mod '
         '+ OEP 32/32 + 27 test) + devirt tohum v0.2.0 (asama_tohum + x86mini '
         '%99,5 capstone paritesi; MOB 2.970 / SING 1.997 site + tramplen + '
         'L1L2; 12 test → 39/39) + BL_01-06 + 7 KB yaml + DEV_PROJECT_GUIDE '
         '(15 kilitli karar + yol haritası + Ö1-Ö20)')
t1 = agac_olustur(taban, A_icerik)
c1 = commit_olustur(MSJ_A, t1, [ebeveyn])
print(f'commit A: {c1[:7]}')

MSJ_B = ('V470: karşı-üretim kapsülü v0.3.0 — uretici.py (5 ayar deterministik '
         'motor-vekili; kapalı döngü Y24/Y25) + 16 test (55/55) + BL_12 + '
         'karsi_uretim.yaml + regresyon havuzu — 5/5 ayar TAM (7 halka) + CLI '
         'rc=0; iki ölü-yol hatası yakalandı ve düzeltildi: Mod B fallback KB '
         'yolu + x86mini tampon-ucu — Ö21-Ö26')
t2 = agac_olustur(t1, B_icerik)
c2 = commit_olustur(MSJ_B, t2, [c1])
print(f'commit B: {c2[:7]}')

istek('PATCH', '/git/refs/heads/main', {'sha': c2, 'force': False})
dogrulama = istek('GET', '/git/ref/heads/main')
yeni = dogrulama['object']['sha']
print(f'GitHub HEAD (yeni): {yeni[:7]}  '
      f'{"BAŞARILI" if yeni == c2 else "HATALI!"}')

# --- kapanış kaydı ---------------------------------------------------------
sha_kayit = {}
for rp, c in A_icerik + B_icerik:
    sha_kayit[rp] = __import__('hashlib').sha256(c.encode('utf-8')).hexdigest()
json.dump({'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
           'yontem': 'git-data API (klon yok)',
           'eski_head': ebeveyn[:7], 'yeni_head': yeni[:7],
           'commit_a': c1[:7], 'commit_b': c2[:7],
           'a_dosya': len(A_harita), 'b_dosya': len(B_harita),
           'mesajlar': [MSJ_A, MSJ_B], 'sha_kayit': sha_kayit,
           'sure_sn': round(time.time() - t0, 1)},
          open('/home/z/my-project/work/v393/v470_8d_kapanis.json', 'w'),
          indent=1, ensure_ascii=False)
print(f'→ v470_8d_kapanis.json ({time.time() - t0:.0f} sn)')
sys.exit(0 if yeni == c2 else 1)
