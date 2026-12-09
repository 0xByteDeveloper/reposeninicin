#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V449-8: BİRLEŞİK ARŞİV PUSH'u.

8a: teslimatlar (V448 gecikmiş raporu + V449 raporu + JSON'lar + Yontemler
    + TotalGuided)
8b: ham analiz + koşu ürünleri (v449s1/s2 oku-pencere dahil)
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
WORK = '/tmp/push_v449'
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
for f in ('DURUM_RAPORU_V448.md', 'DURUM_RAPORU_V449.md',
          'v449_kritik_bulgular.json', 'v449_tamamlanma_analizi.json',
          'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
    if f != 'Yontemler.md':
        kopyala(f'{D}/{f}', f)

# ---- 8b: ham analiz + koşu ürünleri ----
HAM = [
    'v449_0_geri_kurulum.json', 'v449_2_tur_yazim.json',
    'v449_2b_tur_deger_duzlemi.json', 'v449_3_yuruyus_sonu_tarama.json',
    'v449_4_mesaj_kokeni.json', 'v449_5_karakter_talimati.json',
    'v449_5b_karakter_zinciri.json', 'v449_6_kosu_analiz.json',
    'v449s1_oku_pencere.json', 'v449s1_ozet.json', 'v449s1_olay_yazma.json',
    'v449s2_oku_pencere.json', 'v449s2_ozet.json', 'v449s2_olay_yazma.json',
    'v449s1_sayfa_okuma.json', 'v449s2_sayfa_okuma.json',
]
for f in HAM:
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')

# betikler
for f in sorted(glob.glob('/home/z/my-project/scripts/v449_*.py') +
                glob.glob('/home/z/my-project/scripts/v449_*.sh')):
    kopyala(f, f"betikler/{os.path.basename(f)}")

# ---- 8c: doğrulama ----
for rel in ('teslimatlar/DURUM_RAPORU_V448.md',
            'teslimatlar/DURUM_RAPORU_V449.md',
            'teslimatlar/v449_kritik_bulgular.json',
            'ham_veri/v393/v449_2b_tur_deger_duzlemi.json',
            'ham_veri/v393/v449s1_oku_pencere.json',
            'ham_veri/v393/v449s2_oku_pencere.json'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v449_8c_dogrulama.json',
                          'w'), indent=1)

# ---- 8d: kapanış ----
sayim = {
    'tur': 'V449-8d', 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'teslimat': ['DURUM_RAPORU_V448.md (gecikmiş kapanış)',
                 'DURUM_RAPORU_V449.md', 'v449_kritik_bulgular.json',
                 'v449_tamamlanma_analizi.json'],
    'ham_cikti': len(HAM), 'betik': len(glob.glob(
        '/home/z/my-project/scripts/v449_*')),
    'ana_bulgu': '126 tur = 126 karakter (verdikt mesaj fabrikası) · '
                 'karakter yazıcı 0x10593048 (+22.033) · u16 tampon '
                 '[0x2f711c,0x2f7218) yazıcı 0x10789d5a imleç +2t 127/127 · '
                 'tur girdisi 417 sabit hücre × 126 · MessageBoxW olay-metin '
                 'birebir teyit · doğal bitiş 128.178.817',
    'kurtarma': '23 dosya (4 DLL + v445u1 iz açılım-sha birebir + 12 JSON '
                '+ 7 v448 çıktısı) + v414s3 deterministik üretim + OKPMAX '
                'env-yaması',
}
json.dump(sayim, open(f'{WORK}/repo/ham_veri/v393/v449_8d_kapanis.json',
                      'w'), indent=1, ensure_ascii=False)

# ---- push ----
git('add', '-A')
cm = git('commit', '-m',
         'V449-8: mesaj fabrikası çözüldü — 126 tur = 126 karakter '
         '(karakter yazıcı + u16 tampon 127/127 + girdi haritası 417×126) + '
         'V448 gecikmiş rapor kapanışı + sandbox kurtarma kaydı')
print('commit:', cm.stdout.strip()[:80] or cm.stderr.strip()[:80])
p = git('push', 'origin', 'HEAD:main')
ok = p.returncode == 0
print('push:', 'TAM' if ok else f'FAIL {p.stderr[-200:]}')
if ok:
    lo = git('log', '--oneline', '-1')
    print('HEAD:', lo.stdout.strip())
print(f'{time.time()-t0:.0f} sn')
