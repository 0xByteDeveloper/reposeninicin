#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V446-8: BİRLEŞİK ARŞİV PUSH'u (8a+8b+8c+8d).

8a: teslimatlar (rapor + JSON + Yontemler + TotalGuided)
8b: ham analiz çıktıları (v446_*.json — gövde JSON'u budanmış: talimat
    dizileri çıkarılır, omurga+sabit+istatistik kalır; 74 MB → ~2 MB)
8c: doğrulama kaydı (sha listesi)
8d: kapanış (bağımsız sayım)
"""
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v446'
if os.path.exists(WORK):
    shutil.rmtree(WORK)
os.makedirs(WORK)
t0 = time.time()
r = subprocess.run(['git', 'clone', '--depth', '1', URL, 'repo'], cwd=WORK,
                   capture_output=True, text=True)
if not os.path.exists(f'{WORK}/repo/.git'):
    print('CLONE FAIL', r.stderr[-300:])
    sys.exit(1)


def git(*a):
    return subprocess.run(['git'] + list(a), cwd=f'{WORK}/repo',
                          capture_output=True, text=True)


def kopyala(src, rel):
    if not os.path.exists(src):
        print(f'  YOK: {src}')
        return
    dst = f'{WORK}/repo/{rel}'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


D = '/home/z/my-project/download'
W = '/home/z/my-project/work/v393'
sha_kayit = {}

# ---- 8a ----
for f in ('DURUM_RAPORU_V446.md', 'v446_kritik_bulgular.json',
          'v446_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
    if f.startswith(('DURUM', 'v446_')):
        kopyala(f'{D}/{f}', f)

# ---- 8b: ham analiz çıktıları ----
kopyala(f'{W}/v446_0_iz_geri_kurulum.json', 'ham_veri/v393/v446_0_iz_geri_kurulum.json')
kopyala(f'{W}/v446_0b_sha_dogrulama.json', 'ham_veri/v393/v446_0b_sha_dogrulama.json')
kopyala(f'{W}/v446_1b_dispatch_zinciri.json', 'ham_veri/v393/v446_1b_dispatch_zinciri.json')
kopyala(f'{W}/v446_1c_sbox.json', 'ham_veri/v393/v446_1c_sbox.json')
kopyala(f'{W}/v446_2_anahtar_soy.json', 'ham_veri/v393/v446_2_anahtar_soy.json')
kopyala(f'{W}/v446_3_y_tablo_b198.json', 'ham_veri/v393/v446_3_y_tablo_b198.json')
kopyala(f'{W}/v446_3b_tablo_iz_gorunum.json', 'ham_veri/v393/v446_3b_tablo_iz_gorunum.json')

# gövde JSON — budanmış sürüm (talimat dizileri çıkık)
hv = json.load(open(f'{W}/v446_1_handler_govde.json'))
bud = {k: v for k, v in hv.items() if k not in ('l1', 'l2')}
bud['l1'] = {'tekil': hv['l1']['tekil'],
             'govdeler': [{kk: vv for kk, vv in g.items() if kk != 'talimatlar'}
                          for g in hv['l1']['govdeler']]}
bud['l2'] = {'tekil': hv['l2']['tekil'],
             'govdeler': [{kk: vv for kk, vv in g.items() if kk != 'talimatlar'}
                          for g in hv['l2']['govdeler']]}
json.dump(bud, open(f'{WORK}/repo/ham_veri/v393/v446_1_handler_govde_bud.json',
                    'w'), indent=1, ensure_ascii=False)
sha_kayit['v446_1_handler_govde (tam, yerel)'] = hashlib.sha256(
    open(f'{W}/v446_1_handler_govde.json', 'rb').read()).hexdigest()
print('  gövde budandı:', len(json.dumps(bud)) // 1024, 'KB')

# betikler
for f in sorted(glob.glob('/home/z/my-project/scripts/v446_*.py') +
                glob.glob('/home/z/my-project/scripts/v446_*.sh')):
    kopyala(f, f"betikler/{os.path.basename(f)}")

# ---- 8c: doğrulama ----
for rel in ('teslimatlar/DURUM_RAPORU_V446.md',
            'teslimatlar/v446_kritik_bulgular.json',
            'ham_veri/v393/v446_1b_dispatch_zinciri.json'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v446_8c_dogrulama.json',
                          'w'), indent=1)

# ---- 8d: kapanış ----
sayim = {
    'tur': 'V446-8d', 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'teslimat': ['DURUM_RAPORU_V446.md', 'v446_kritik_bulgular.json',
                 'v446_tamamlanma_analizi.json'],
    'ham_cikti': 8, 'betik': len(glob.glob(
        '/home/z/my-project/scripts/v446_*')),
    'ozet': 'hesaplanmış dispatch (0 mutlak) + 88/218 dallanan handler + '
            'verdikt formülü + 1096×127 döngü + ikinci bölge YOK',
}
json.dump(sayim, open(f'{WORK}/repo/ham_veri/v393/v446_8d_kapanis.json',
                      'w'), indent=1, ensure_ascii=False)

# ---- push ----
git('add', '-A')
cm = git('commit', '-m',
         'V446-8: kapanış — hesaplanmış dispatch + verdikt formülü + '
         'ikinci-bölge yokluk kanıtı (kurtarma + 3 analiz turu)')
print('commit:', cm.stdout.strip()[:80] or cm.stderr.strip()[:80])
p = git('push', 'origin', 'HEAD:main')
ok = p.returncode == 0
print('push:', 'TAM' if ok else f'FAIL {p.stderr[-200:]}')
if ok:
    lo = git('log', '--oneline', '-1')
    print('HEAD:', lo.stdout.strip())
print(f'{time.time()-t0:.0f} sn')
