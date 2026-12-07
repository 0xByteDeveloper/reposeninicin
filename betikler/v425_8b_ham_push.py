#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V425-8b: ham arşiv push'u — v425u1 izi (57,1M satır, 1:1 tam).
Parçalar: /tmp/v425_parcalar/v425u1_tamiz.p?? (52 MB bayt-bölme, gzip -9).
Doğrulama: cat parçalar | gunzip | sha256 == yerel iz sha256.
Geri yükleme: cat /tmp/v425_parcalar/v425u1_tamiz.p* | gunzip > v425u1_tamiz.txt
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = (f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/"
       f"reposeninicin.git")
W = '/home/z/my-project/work/v393'
IZIN = f'{W}/v425u1_tamiz.txt'
PDIR = '/home/z/my-project/work/v425_parcalar'
FAZ = sys.argv[1] if len(sys.argv) > 1 else 'dogrula'

if FAZ == 'dogrula':
    t0 = time.time()
    # 1) yerel iz sha256
    h = hashlib.sha256()
    with open(IZIN, 'rb') as f:
        for blok in iter(lambda: f.read(1 << 22), b''):
            h.update(blok)
    iz_sha = h.hexdigest()
    print(f'yerel iz sha256: {iz_sha} ({time.time()-t0:.0f} sn)')
    # 2) parçaların birleşik akışı → gunzip → sha256
    parcalar = sorted(os.path.join(PDIR, p) for p in os.listdir(PDIR)
                      if p.startswith('v425u1_tamiz.p'))
    print(f'parça sayısı: {len(parcalar)}')
    h2 = hashlib.sha256()
    for p in parcalar:
        with open(p, 'rb') as f:
            for blok in iter(lambda: f.read(1 << 22), b''):
                h2.update(blok)
    akis_sha = h2.hexdigest()
    print(f'birleşik gzip akış sha256: {akis_sha}')
    # 3) içerik doğrulaması (cat | gunzip | sha256)
    r = subprocess.run(f"cat {' '.join(parcalar)} | gunzip | sha256sum",
                       shell=True, capture_output=True, text=True)
    icerik_sha = r.stdout.split()[0]
    print(f'cat|gunzip|sha256: {icerik_sha}')
    esit = (icerik_sha == iz_sha)
    print('İÇERİK SHA EŞİTLİĞİ:', '✓ KANITLANDI' if esit else '✗ FARK')
    json.dump({'iz_sha256': iz_sha, 'akis_sha256': akis_sha,
               'icerik_sha256': icerik_sha, 'esit': esit,
               'parca': len(parcalar), 'satir': 57_100_000},
              open(f'{PDIR}/dogrulama.json', 'w'), indent=1)
    sys.exit(0 if esit else 1)

if FAZ == 'it':
    WORK = '/tmp/push_v425b'
    if os.path.exists(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    r = subprocess.run(['git', 'clone', '--depth', '1', URL, 'repo'],
                       cwd=WORK, capture_output=True, text=True)
    if not os.path.exists(f'{WORK}/repo/.git'):
        print('CLONE FAIL', r.stderr[-300:])
        sys.exit(1)

    def git(*a):
        return subprocess.run(['git'] + list(a), cwd=f'{WORK}/repo',
                              capture_output=True, text=True)
    hedef = f'{WORK}/repo/ham_veri/v393'
    os.makedirs(hedef, exist_ok=True)
    # parçalar
    for p in sorted(os.listdir(PDIR)):
        if p.startswith('v425u1_tamiz.p'):
            shutil.copy2(f'{PDIR}/{p}', f'{hedef}/{p}.gz')
            print(' ', p, '→', f'{p}.gz')
    # koşu günlükleri + TAM yazma/okuma (Y356 disiplini)
    for f in ('v425u1_son_yazma.json', 'v425u1_son_okuma.json',
              'v425u1_rdtsc.json', 'v425u1_keylog.json',
              'v425u1_olay_yazma.json', 'v425u1_olay_okuma.json',
              'v425u1_olay_ring.txt', 'v425u1_ozet.json'):
        if os.path.exists(f'{W}/{f}'):
            shutil.copy2(f'{W}/{f}', f'{hedef}/{f}')
    # dogrulama + DUMP_NOTU
    if os.path.exists(f'{PDIR}/dogrulama.json'):
        shutil.copy2(f'{PDIR}/dogrulama.json', f'{hedef}/v425u1_parca_dogrulama.json')
    d = json.load(open(f'{PDIR}/dogrulama.json'))
    notu = {
        'tag': 'v425u1', 'dll': 'metin2-mobware-v3.dll',
        'butce': 97_600_000, 'trace_from': 40_500_000,
        'satir': 57_100_000, 'delta_ne1': 0,
        'iz_notu': 'BAŞTAN SONA 1:1 — v424u1 sıçrasının (Y357 disk kaybı) '
                   'temiz yeniden-üretimi; b84-b113 commit zeminli',
        'parca_format': 'gzip -9 bayt-bölme 52MB — cat p* | gunzip ile birleşir',
        'iz_sha256': d['iz_sha256'], 'akis_sha256': d['akis_sha256'],
        'capalar': 'yazma 210.031/210.031 · okuma 201.772/201.772 · rdtsc 30/30',
        'commitler': 'b84-b113 (30) — 27/27 b84-b110 çapa + b111/b112/b113 yasa'}
    json.dump(notu, open(f'{hedef}/DUMP_NOTU_v425u1.json', 'w'),
              indent=1, ensure_ascii=False)
    git('add', '-A')
    git('commit', '-m',
        'V425-8b: v425u1 ham iz (57,1M satır 1:1) + TAM günlükler + DUMP_NOTU')
    r = git('push', 'origin', 'HEAD:main')
    print(r.stdout[-200:], r.stderr[-200:])
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                          capture_output=True, text=True).stdout.strip()
    print('HAM PUSH HEAD:', head[:7])
