#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-8a: ANA ARŞİV PUSH'u — rapor/katalog/betikler/analiz/kampanya."""
import glob
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v426a'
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
for f in ('DURUM_RAPORU_V426.md', 'v426_kritik_bulgular.json',
          'v426_tamamlanma_analizi.json'):
    kopyala(f'{D}/{f}', f)

# kataloglar (Y362-Y367 eklenmiş hâl)
for f in ('Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f)

# betikler
for f in glob.glob('/home/z/my-project/scripts/v426_*.py') + \
         glob.glob('/home/z/my-project/scripts/v426_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')

# koşu günlükleri (ana özet)
for f in ('log/v426u1_baslat.log', 'log/v426u2_baslat.log'):
    kopyala(f'{W}/{f}', f'log/{os.path.basename(f)}')

# analiz çıktıları (v393_ciktilar altına)
for f in ('v426_0a_motor_sonda.json', 'v426_1b_b114_test.json',
          'v426_1e_b116_test.json', 'v426_2a_bolge_tablosu.json',
          'v426_2b_b84_derin.json', 'v426_2c_sing_regen_dogrulama.json',
          'v426_2d_bolge_yukleyici.json', 'v426_4a_sing_vm_program_haritasi.json',
          'v426_4b_sing_vm_cevrim_refine.json',
          'v426_4c_sing_vm_nihai_harita.json',
          'v426_tamamlanma_analizi.json'):
    kopyala(f'{W}/{f}', f'v393_ciktilar/{f}')

# kampanya checkpoint durumu
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v426.jsonl')
kopyala(f'{W}/v418_2c_kontrol_sonuc.json',
        'kampanya/v418_2c_kontrol_v426.json')

# indirme günlüğü
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v426.log')

git('add', '-A')
git('commit', '-m', 'V426-8a: tam konum denklemi (yasa 116/116, denklem '
                    '36/36) + iz-prova 3,49M adım + bölge mekanizması + '
                    'SING VM-program haritası (Y362-Y367)')
r = git('push', 'origin', 'HEAD:main')
print(r.stdout[-200:], r.stderr[-200:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                      capture_output=True, text=True).stdout.strip()
print('ANA PUSH HEAD:', head[:7])
# Y357 disiplini: /tmp klonunu hemen temizle (disk baskını önleme)
shutil.rmtree(W, ignore_errors=True)
print('/tmp klonu temizlendi')
