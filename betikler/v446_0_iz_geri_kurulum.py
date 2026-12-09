#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V446-0: İZ GERİ KURTARMASI (sandbox geri-dönüşümü sonrası).

V442-V445 koşularının ham izleri + analitik çıktıları GitHub arşivinden
(3f78f07) work/v393'e geri yüklenir:
  - v442u1 / v443u1 / v444u1 / v445u1 tam-iz (split .aa/.ab → birleşik .gz)
    → sha256 kayıtlarıyla birebir doğrulanır (v442/443/445_iz_sha.json);
  - keylog / olay_okuma / olay_yazma / blob_sira / api_insn / snap_idx /
    rdtsc / canli JSON'ları;
  - v442-v445 analiz çıktıları (b179/b193 test, q_girdi, delta_kokeni,
    iki_imlec, verdikt, handler_cenazusu, anahtar_evolim);
  - v444u1 iz sha kaydı arşivde ayrı dosya ise onu da.

Kanıt disiplini: birleşen .gz'nin sha256'sı ARŞİV KAYDIYLA karşılaştırılır;
fark varsa DUR. (V445 raporu: iz sha'ları özdeş — iki koşu aynı talimanda.)
"""
import gzip
import hashlib
import json
import os
import shutil
import time

R = '/tmp/kurtarma/repo/ham_veri/v393'
W = '/home/z/my-project/work/v393'
KAYIT = {'tur': 'V446-0 iz geri kurtarma', 'restored': {}, 'sha_check': {},
         'hata': []}
t0 = time.time()

# --- 1) split izleri birleştir + sha doğrula --------------------------------
IZLER = [
    ('v442u1', '63406cfc7c5ce96f21fa27980c4b12190f87d77ec1c5677ec7b2c595c81f0a47', 18780000),
    ('v443u1', '6e0ed5c591e05117ece9a041e6a4b33d93be2a211722aab87e8b1bc7d208f272', 21700000),
    ('v445u1', '9db0edf9716186a92f679d2d6c1f46010dad1966c3f425ceb51b52b06bb83f4f', 25026050),
]
for tag, beklenen_sha, beklenen_satir in IZLER:
    aa, ab = f'{R}/{tag}_tamiz.txt.gz.aa', f'{R}/{tag}_tamiz.txt.gz.ab'
    if not os.path.exists(aa):
        KAYIT['hata'].append(f'{tag}: .aa yok')
        continue
    gz = f'{W}/{tag}_tamiz.txt.gz'
    with open(gz, 'wb') as cik:
        for parca in (aa, ab):
            if os.path.exists(parca):
                with open(parca, 'rb') as p:
                    shutil.copyfileobj(p, cik, 1024 * 1024)
    h = hashlib.sha256(open(gz, 'rb').read()).hexdigest()
    ok = (h == beklenen_sha)
    KAYIT['sha_check'][tag] = {'sha256_gz': h, 'beklenen': beklenen_sha,
                               'dogru': ok}
    # satır sayısı (gz açılımı — akıştan say, dosyaya yazmadan)
    n = 0
    with gzip.open(gz, 'rt', errors='replace') as f:
        for _ in f:
            n += 1
    KAYIT['sha_check'][tag]['satir'] = n
    KAYIT['sha_check'][tag]['satir_dogru'] = (n == beklenen_satir)
    KAYIT['restored'][gz] = os.path.getsize(gz)
    print(f'{tag}: gz {os.path.getsize(gz):,} B · sha {"TAM" if ok else "FARKLI!"}'
          f' · satır {n:,} {"TAM" if n == beklenen_satir else "FARKLI!"}')
    if not (ok and n == beklenen_satir):
        KAYIT['hata'].append(f'{tag}: sha/satır uyuşmazlığı')

# v444u1 — iz sha kaydı v444'e özel ayrı dosya mı diye bak
v444_sha_dosya = None
for aday in (f'{R}/v444_iz_sha.json', f'{R}/v444u1_iz_sha.json'):
    if os.path.exists(aday):
        v444_sha_dosya = aday
        break
if v444_sha_dosya:
    kay = json.load(open(v444_sha_dosya))
    beklenen = kay.get('sha256_txt') or kay.get('sha256_gz_acilim')
    gz = f'{W}/v444u1_tamiz.txt.gz'
    with open(gz, 'wb') as cik:
        for parca in (f'{R}/v444u1_tamiz.txt.gz.aa', f'{R}/v444u1_tamiz.txt.gz.ab'):
            if os.path.exists(parca):
                with open(parca, 'rb') as p:
                    shutil.copyfileobj(p, cik, 1024 * 1024)
    h = hashlib.sha256(open(gz, 'rb').read()).hexdigest()
    n = sum(1 for _ in gzip.open(gz, 'rt', errors='replace'))
    ok = (h == beklenen and n == kay.get('satir', -1))
    KAYIT['sha_check']['v444u1'] = {'sha256_gz': h, 'beklenen': beklenen,
                                    'satir': n, 'dogru': ok}
    KAYIT['restored'][gz] = os.path.getsize(gz)
    print(f"v444u1: gz {os.path.getsize(gz):,} B · sha {'TAM' if ok else 'FARKLI!'}"
          f" · satır {n:,}")
else:
    # kayıt yoksa yine de birleştir (boyut kontrolü ile)
    gz = f'{W}/v444u1_tamiz.txt.gz'
    with open(gz, 'wb') as cik:
        for parca in (f'{R}/v444u1_tamiz.txt.gz.aa', f'{R}/v444u1_tamiz.txt.gz.ab'):
            if os.path.exists(parca):
                with open(parca, 'rb') as p:
                    shutil.copyfileobj(p, cik, 1024 * 1024)
    n = sum(1 for _ in gzip.open(gz, 'rt', errors='replace'))
    KAYIT['sha_check']['v444u1'] = {'satir': n, 'sha_kaydi': 'arşivde yok — satır sayısı V444 raporu (25.026.050) ile'}
    KAYIT['restored'][gz] = os.path.getsize(gz)
    print(f'v444u1: gz {os.path.getsize(gz):,} B · satır {n:,} (sha kaydı ayrı değil)')

# --- 2) küçük JSON'lar -------------------------------------------------------
import glob
adlar = []
for pat in ('v44[2-5]u1_*.json', 'v44[2-5]_*.json'):
    adlar += glob.glob(f'{R}/{pat}')
for src in sorted(set(adlar)):
    ad = os.path.basename(src)
    if '_tamiz' in ad:
        continue
    dst = f'{W}/{ad}'
    shutil.copy2(src, dst)
    KAYIT['restored'][dst] = os.path.getsize(src)
print(f"küçük JSON: {len(set(adlar))} dosya")

KAYIT['toplam_dosya'] = len(KAYIT['restored'])
KAYIT['hata_sayisi'] = len(KAYIT['hata'])
KAYIT['sure_sn'] = round(time.time() - t0, 1)
json.dump(KAYIT, open(f'{W}/v446_0_iz_geri_kurulum.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"\nİZ GERİ KURTARMA: {KAYIT['toplam_dosya']} dosya · "
      f"{KAYIT['hata_sayisi']} hata · {KAYIT['sure_sn']} sn")
if KAYIT['hata']:
    for e in KAYIT['hata']:
        print('  HATA:', e)
