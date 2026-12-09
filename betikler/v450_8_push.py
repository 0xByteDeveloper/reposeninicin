#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V450-8: ARŞİV PUSH — kapalı form turu teslimatları.

8a: teslimatlar (rapor + 2 JSON + Yontemler) · 8b: ham ürünler (v450
analizleri + v450s1 koşu çıktıları; imgdump dökümleri 11,2MB × 3 = 33,6MB —
GitHub sınırları içinde) · 8c: sha doğrulama · 8d: kapanış sayımı.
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
URL = f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/reposeninicin.git"
WORK = '/tmp/push_v450'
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

for f in ('DURUM_RAPORU_V450.md', 'v450_kritik_bulgular.json',
          'v450_tamamlanma_analizi.json', 'Yontemler.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
for f in ('DURUM_RAPORU_V450.md', 'v450_kritik_bulgular.json',
          'v450_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)

HAM = ['v450_1_pencereler.json', 'v450_3_imgdump_analiz.json',
       'v450_4_turetme_programi.json', 'v450s1_ozet.json',
       'v450s1_olay_yazma.json', 'v450s1_sayfa_okuma.json',
       'v450s1_imgdump_123253345.bin', 'v450s1_imgdump_123286833.bin',
       'v450s1_imgdump_123320321.bin']
for f in HAM:
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')

for f in sorted(glob.glob('/home/z/my-project/scripts/v450_*.py') +
                glob.glob('/home/z/my-project/scripts/v450_*.sh')):
    kopyala(f, f"betikler/{os.path.basename(f)}")

for rel in ('teslimatlar/DURUM_RAPORU_V450.md',
            'teslimatlar/v450_kritik_bulgular.json',
            'ham_veri/v393/v450_4_turetme_programi.json',
            'ham_veri/v393/v450s1_imgdump_123253345.bin'):
    p = f'{WORK}/repo/{rel}'
    if os.path.exists(p):
        sha_kayit[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(sha_kayit, open(f'{WORK}/repo/ham_veri/v393/v450_8c_dogrulama.json',
                          'w'), indent=1)

sayim = {
    'tur': 'V450-8d', 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'teslimat': ['DURUM_RAPORU_V450.md', 'v450_kritik_bulgular.json',
                 'v450_tamamlanma_analizi.json'],
    'ham_cikti': len(HAM), 'betik': len(glob.glob(
        '/home/z/my-project/scripts/v450_*')),
    'ana_bulgu': 'char[t]=EDX@tur+23.516 83/83 birebir (mov [ebp],edx '
                 '@0x1056cd87) · t-enjeksiyon: sbb edx,ecx @0x105e464e '
                 '(ECX=0x2f7f00+t) · 3 imgdump dökümü 0 bayt fark · '
                 '125-talimat türetme programı çözüldü (hesaplanmış dispatch '
                 'add edi,edx; jmp edi dahil) · iz-format düzeltmesi '
                 '(ESP/EBP sütun sırası kaynak-doğrulamalı)',
}
json.dump(sayim, open(f'{WORK}/repo/ham_veri/v393/v450_8d_kapanis.json', 'w'),
          indent=1, ensure_ascii=False)

git('add', '-A')
cm = git('commit', '-m',
         'V450-8: kapalı form kanıtlandı — char[t]=EDX@+23.516 83/83 '
         'birebir + t-enjeksiyon sbb edx,ecx (cursor 0x2f7f00+t) + 3×'
         'imgdump 0-fark + 125-talimat türetme programı (hesaplanmış '
         'dispatch) + iz-format ESP/EBP düzeltmesi')
print('commit:', cm.stdout.strip()[:80] or cm.stderr.strip()[:80])
p = git('push', 'origin', 'HEAD:main')
ok = p.returncode == 0
print('push:', 'TAM' if ok else f'FAIL {p.stderr[-200:]}')
if ok:
    print('HEAD:', git('log', '--oneline', '-1').stdout.strip())
print(f'{time.time()-t0:.0f} sn')
