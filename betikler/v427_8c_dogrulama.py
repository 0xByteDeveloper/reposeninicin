#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-8c: BAĞIMSIZ DOĞRULAMA — temiz klon + iz bütünlüğü + içerik.
Beklenen: ana 07218c4 · ham 7083b30.
Kontroller:
  A) klon + HEAD + geçmiş push'lar
  B) iz blob sha (v427u1/v427u2 gz) + satır sayıları + Δ≠1
  C) b117 çift eksen (izden yeniden): commit @#100.248.576 crc 0xc47251fc
  D) b118 keşfi (izden): @#100.288.070 · 0x107763e3 · 13.626
  E) SING prolog ampirik yasa (izden yeniden): EBPΔ=5 oranı
  F) katalog Y368-Y371 + rapor varlığı
  G) kampanya checkpoint durumu"""
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = (f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/"
       f"reposeninicin.git")
W = '/tmp/dogrulama_v427'
OK, HATA = [], []


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' +
          (f' — {detay}' if detay else ''))


if os.path.exists(W):
    shutil.rmtree(W)
os.makedirs(W)
r = subprocess.run(['git', 'clone', URL, 'repo'], cwd=W,
                   capture_output=True, text=True)
if not os.path.exists(f'{W}/repo/.git'):
    print('KLON HATA:', r.stderr[-300:])
    sys.exit(1)
R = f'{W}/repo'
head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True,
                      text=True, cwd=R).stdout.strip()
print('KLON OK, HEAD:', head[:7])
print(subprocess.run(['git', 'log', '--oneline', '-3'],
                     capture_output=True, text=True, cwd=R).stdout)

# ---- A) HEAD'ler ----
kontrol('HEAD = 7083b30 (ham push)', head.startswith('7083b30'))
log = subprocess.run(['git', 'log', '--oneline', '-10'],
                     capture_output=True, text=True, cwd=R).stdout
kontrol('ana push 07218c4 geçmişte', '07218c4' in log)
kontrol('V426 kapanış 91c8e4a geçmişte', '91c8e4a' in log)

# ---- B) iz bütünlüğü ----
IZLER = {}
for tag, beklenen_sha in (('v427u1', None), ('v427u2', None)):
    p = f'{R}/ham_veri/v393/{tag}_tamiz.txt.gz'
    if not os.path.exists(p):
        kontrol(f'{tag} iz repoda', False)
        continue
    kontrol(f'{tag} iz repoda', True, f'{os.path.getsize(p):,} bayt')
    d = open(p, 'rb').read()
    sha = hashlib.sha256(d).hexdigest()
    kayit = json.load(open(f'{R}/ham_veri/v393/v427_iz_sha.json'))
    kontrol(f'{tag} sha256 = kayıt', kayit[tag]['gz_sha256'] == sha)
    # satır sayısı + Δ≠1 (stream)
    satir, onceki, dn1 = 0, None, 0
    commitler, yuruyus = [], []
    son_dongu, son_eip = None, None
    with gzip.open(p, 'rt') as f:
        for line in f:
            q = line.split()
            if not q:
                continue
            satir += 1
            insn = int(q[0])
            eip = int(q[1], 16)
            if onceki is not None and insn - onceki != 1:
                dn1 += 1
            onceki = insn
            if len(q) == 10:
                if eip == 0x10721d6d:
                    if son_dongu is None or (insn - 1) - son_dongu > 1000:
                        yuruyus.append((insn, int(q[2], 16), int(q[5], 16)))
                    son_dongu = insn - 1
                if son_eip == 0x106141e9:
                    commitler.append((insn - 1, int(q[4], 16)))
            son_eip = eip
    IZLER[tag] = {'satir': satir, 'dn1': dn1, 'commitler': commitler,
                  'yuruyus': yuruyus}
    print(f'  {tag}: {satir:,} satır · Δ≠1={dn1} · {len(commitler)} commit · '
          f'{len(yuruyus)} yürüyüş')

kontrol('v427u1 900.000 satır', IZLER.get('v427u1', {}).get('satir') == 900000)
kontrol('v427u1 Δ≠1 = 0', IZLER.get('v427u1', {}).get('dn1') == 0)
kontrol('v427u2 1.647.785 satır',
        IZLER.get('v427u2', {}).get('satir') == 1647785)

# ---- C) b117 çift eksen ----
c117 = [c for c in IZLER['v427u1']['commitler'] if c[0] == 100_248_576]
kontrol('b117 commit @#100.248.576 (denklem)',
        bool(c117), 'izde bulundu' if c117 else 'YOK')
if c117:
    kontrol('b117 crc = 0xc47251fc (yasa)', c117[0][1] == 0xc47251fc,
            hex(c117[0][1]))
y117 = [y for y in IZLER['v427u1']['yuruyus'] if y[0] == 99_540_491]
kontrol('b117 yürüyüş-başı @#99.540.491 taban 0x1061a31c',
        bool(y117) and y117[0][1] == 0x1061a31c and y117[0][2] == 44255)

# ---- D) b118 keşfi ----
y118 = [y for y in IZLER['v427u1']['yuruyus'] if y[0] == 100_288_070]
kontrol('b118 yürüyüş-başı @#100.288.070 · 0x107763e3 · 13.626',
        bool(y118) and y118[0][1] == 0x107763e3 and y118[0][2] == 13626)
if y118:
    denklem = y118[0][0] + 16 * y118[0][2] + 5
    kontrol('b118 commit denklemi = 100.506.091', denklem == 100_506_091,
            f'{denklem:,}')

# ---- E) SING prolog ampirik yasa (yeniden — v427_4c TANIMIYLA:
# açıklık = handler girişinden sonraki İZLENEN girişe (5 prolog + poz5
# + dispatch 0x1053b70b) — Y370'deki '278/278 açıklık' bu tanımdır) ----
POZLAR = (0x1077bdab, 0x10758a52, 0x10519296, 0x105c7477, 0x10566b43,
          0x1063fc4a, 0x1053b70b)
rows = []
with gzip.open(f'{R}/ham_veri/v393/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        q = line.split()
        if not q:
            continue
        eip = int(q[1], 16)
        if eip in POZLAR:
            rows.append((int(q[0]), eip, int(q[9], 16)))  # insn, eip, EBP
# prolog girişleri (poz0-4) için: açıklık = sonraki İZLENEN giriş
PROLOG_SET = set(POZLAR[:5])
deltas = Counter()
for i, (insn, eip, ebp) in enumerate(rows):
    if eip not in PROLOG_SET or i + 1 >= len(rows):
        continue
    deltas[rows[i + 1][2] - ebp] += 1
toplam = sum(deltas.values())
bes = deltas.get(5, 0)
kontrol(f'SING prolog açıklık EBPΔ=5 ({bes}/{toplam})',
        toplam > 0 and bes == toplam,
        f'%{100*bes/toplam:.1f}' if toplam else '-')

# ---- F) katalog + rapor ----
for f in ('Yontemler.md', 'TotalGuided.md', 'DURUM_RAPORU_V427.md',
          'v393_ciktilar/v427_kritik_bulgular.json',
          'v393_ciktilar/v427_tamamlanma_analizi.json',
          'v393_ciktilar/v427_4_sing_disgovde_nihai.json'):
    kontrol(f'{f} repoda', os.path.exists(f'{R}/{f}'))
yon = open(f'{R}/Yontemler.md').read()
for y in ('Y368', 'Y369', 'Y370', 'Y371'):
    kontrol(f'katalog {y} var', f'YÖNTEM {y}' in yon)

# ---- G) kampanya checkpoint (repo tarihsel temel + yerel ilerleme) ----
try:
    ck = open(f'{W}/repo/kampanya/v418_2c_ckpt_s0.jsonl').readlines()
    kontrol('kampanya checkpoint repoda (tarihsel temel)', len(ck) >= 51,
            f'{len(ck)} birim (repo)')
except FileNotFoundError:
    kontrol('kampanya checkpoint repoda (tarihsel temel)', False)
lok = open('/home/z/my-project/work/v393/v418_2c_ckpt_s0.jsonl').readlines()
kontrol('yerel tarama ilerlemesi ≥ 180 birim', len(lok) >= 180,
        f'{len(lok)} birim (yerel, kapanışta pushlanır)')

print(f'\n===== SONUÇ: {len(OK)} OK · {len(HATA)} HATA =====')
if HATA:
    print('HATALAR:', HATA)
    sys.exit(1)
sonuc_yol = '/home/z/my-project/work/v393/v427_8c_dogrulama.json'
json.dump({'ok': OK, 'hata': HATA, 'head': head[:7],
           'toplam': len(OK)}, open(sonuc_yol, 'w'), indent=1,
          ensure_ascii=False)
print('→', sonuc_yol)
shutil.rmtree(W, ignore_errors=True)
print('/tmp doğrulama klonu temizlendi')
