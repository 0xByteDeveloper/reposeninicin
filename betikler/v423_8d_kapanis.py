#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-8d: kapanış push'u — doğrulama betiği nihai hali + push logları +
mesaj-düzeltme notu (ana/ham push mesajlarındaki 'AÇILMIŞ YÜK / runtime
payload' ifadeleri oku() hatası artefaktıydı — Y350 geri çekmesi)."""
import os
import shutil
import subprocess
import sys

REPO = '/tmp/push_v423_ham/repo'   # e5d9112, temiz olmalı


def git(*a):
    return subprocess.run(['git'] + list(a), cwd=REPO, capture_output=True,
                          text=True)


st = git('status', '--porcelain')
if st.stdout.strip():
    print('TEMİZ DEĞİL:', st.stdout[:200])
    sys.exit(1)
head = git('rev-parse', 'HEAD').stdout.strip()
print('HEAD:', head[:7])
if not head.startswith('e5d9112'):
    print('BEKLENMEYEN HEAD')
    sys.exit(1)


def kopyala(src, rel):
    if not os.path.exists(src):
        print(f'  YOK: {src}')
        return
    dst = f'{REPO}/{rel}'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    print(f'  {rel}')


for f in ('v423_7a_teslimat.py', 'v423_8a_ana_push.py',
          'v423_8b_ham_push.py', 'v423_8c_dogrulama.py',
          'v423_8d_kapanis.py', 'v423_1a_mob_8m16m.py',
          'v423_1b_statik_kanit.py', 'v423_1c_mob_16m32m.py',
          'v423_1d_mob_bolge84.py', 'v423_1e_statik_kanit_85_100.py',
          'v423_3a_bolge_cikarim.py', 'v423_3b_dev_sapma_noktasi.py',
          'v423_3c_payload_cikarim.py', 'v423_4a_sing_isaretci_semantik.py',
          'v423_4b_sing_isaretci_disasm.py', 'v423_kosu_u1.sh',
          'v423_5a_indirme_dongusu.sh'):
    kopyala(f'/home/z/my-project/scripts/{f}', f'betikler/{f}')
kopyala('/home/z/my-project/work/v393/log/v423_8b.log',
        'ham_veri/v393/log/v423_8b.log')
kopyala('/home/z/my-project/work/v393/log/v423_8b_push.log',
        'ham_veri/v393/log/v423_8b_push.log')
kopyala('/home/z/my-project/work/v393/log/v423_8a_push.log',
        f'log/v423_8a_push.log')
# kapanış özet logu (bu betiğin çıktısı push sonrası yazılır — özet):
with open(f'{REPO}/log/v423_8d_kapanis.log', 'w') as f:
    f.write('V423 kapanış: doğrulama 44/44 · ana 12e10a1 · ham e5d9112\n'
            'mesaj-düzeltme: AÇILMIŞ YÜK/runtime-payload ifadeleri geri '
            'çekildi (Y350)\n')

git('add', '-A')
r = git('commit', '-m',
        'V423 KAPANIŞ: bağımsız doğrulama 44/44 (temiz klon e5d9112: 32M iz '
        'split p1-p4 satır 8M+8M+8M+7.999.999 + baş/son satır spotları · '
        'olay günlükleri + DUMP_NOTU · payload örneği (statikle 0 fark — '
        'düzeltme sonrası) · kaynak tamlığı: analiz JSON 10/10 + rapor + '
        'kataloglar Y343-Y351 + kampanya/ağ · içerik spotları: üçlü test '
        '0x9d6e2a6d · 35/35 statik kanıt · iz-sonu ECX · SING 662/662 · '
        'GENEL 82,0) + push betikleri 7a/8a-8d. MESAJ-DÜZELTME NOTU: ana '
        '(12e10a1) ve ham (e5d9112) push commit mesajlarındaki "AÇILMIŞ '
        'YÜK CRCsi / runtime payload geri çıkarımı" ifadeleri oku() '
        'kopyala-yapıştır hatası artefaktıdır — bölge-84 HAM imaj okur, '
        'bulgu Y350 ile GERİ ÇEKİLDİ; arşivdeki dosyalar (rapor/katalog/'
        'JSON) düzeltilmiş anlatıyı içerir (doğrulama spotlarıyla '
        'kanıtlı)')
if r.returncode != 0:
    print('COMMIT:', r.stdout[-200:], r.stderr[-300:])
p = git('push', 'origin', 'HEAD:main')
if p.returncode != 0:
    print('PUSH:', p.stdout[-300:], p.stderr[-300:])
else:
    head = git('rev-parse', 'HEAD').stdout.strip()
    print(f'KAPANIŞ PUSH OK — HEAD {head[:7]}')
    with open('/home/z/my-project/work/v393/log/v423_8d_push.log',
              'w') as f:
        f.write(f'head: {head}\n')
