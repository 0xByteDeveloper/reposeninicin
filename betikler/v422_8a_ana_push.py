#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V422-8a: ana arşiv push'u — rapor/katalog/JSON/betikler/kampanya.
Y336 dersi: kopyala(src, rel) — rel HER ZAMAN repo-göreli (mutlak yok)."""
import glob
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v422'
if os.path.exists(WORK):
    shutil.rmtree(WORK)
os.makedirs(WORK)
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

# raporlar (kök)
for f in ('DURUM_RAPORU_V422.md', 'v422_kritik_bulgular.json',
          'v422_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)

# kataloglar
for f in ('Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f)

# betikler
for f in (glob.glob('/home/z/my-project/scripts/v422_*.py')
          + glob.glob('/home/z/my-project/scripts/v422_*.sh')):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# analiz çıktıları (küçük JSON'lar)
for f in glob.glob(f'{W}/v422_*.json'):
    kopyala(f, f'v393_ciktilar/{os.path.basename(f)}')

# koşu özetleri + loglar
for tag in ('v422t9',):
    for sonek in ('ozet', 'api_insn', 'rdtsc'):
        kopyala(f'{W}/{tag}_{sonek}.json', f'v393_ciktilar/{tag}_{sonek}.json')
for f in glob.glob(f'{W}/log/v422_*.log'):
    kopyala(f, f'v393_ciktilar/log/{os.path.basename(f)}')

# kampanya kontrol noktaları (güncel) + loglar
for s in (0, 1):
    kopyala(f'{W}/v418_2c_ckpt_s{s}.jsonl',
            f'ham_veri/v393/v418_2c_ckpt_s{s}.jsonl')
    for etiket in ('v421_kampanya', 'v422_kampanya'):
        kopyala(f'{W}/log/{etiket}_s{s}.log',
                f'ham_veri/v393/{etiket}_s{s}.log')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v422.log')

git('add', '-A')
r = git('commit', '-m',
        'V422: MOB 0-8M emülasyonu UÇTAN UCA (4M-8M 3.999.999/3.999.999 '
        'sapma 0; bölge 17-28 commit 12/12) + fetch-kanalı deşifremesi '
        '(0x10be804f: statik 0xc8/fetch 0x09/veri 0xc8 — V418-#9 yeniden '
        'sınıflandı; overlay fetch-only) + M1 motor semantiği (maskeli '
        'faz ECX kanıtı; commit=~ECX init=0 final=^FF) + 16M iz-ufku '
        '(determinizm: ilk 7.999.999 satır birebir; bölge-29 öngörü GEÇTİ '
        '0x3032dad5 @#8.133.784; bölge 30-65 keşfi 36/36 değer-kanıtı; '
        'bölge 1-65=778.687 bayt; bölge-66 öngörüsü 0x9d6e2a6d) + '
        'YAZRING 60.000 dersi (halka döndü, izden telafi) + SING aynası '
        'KAPALI (MOB mimarisi yok; 683 işaretçi-listesi + 0x43→ffbc→0x82) '
        '+ Y337-Y342 · MOB 84,5 · SING 75,2 · GENEL 80,8')
if r.returncode != 0:
    print('COMMIT:', r.stdout[-200:], r.stderr[-300:])
r = git('push', 'origin', 'HEAD:main')
if r.returncode != 0:
    print('PUSH:', p.stdout[-300:] if (p := r) else '', r.stderr[-300:])
    sys.exit(1)
print('PUSH OK:', git('rev-parse', 'HEAD').stdout.strip())
