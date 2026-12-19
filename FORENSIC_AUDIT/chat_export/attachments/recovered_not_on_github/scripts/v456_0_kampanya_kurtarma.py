#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V456-0: KAMPANYA KURTARMA — 9 Ara 16:14 geri-dönüşümünün kayıpları.

Kayıplar (bu geri-dönüşüm bir öncekinden sertti):
  work/binaries/ (Singularity_final.UNPACKED.dll dahil 4 DLL) ·
  work/v393/v414s3_* (SING tam iz + keylog + olay_okuma) ·
  v416_2a_sing_yuruyus.json · v416_2c_sing_etki_haritasi.json ·
  work/v393/log/ · v418_2c_ckpt_s1.jsonl (shard-1 sıfırdan) ·
  v455_1/2 analiz JSON'ları.
  KURTULAN: v418_2c_ckpt_s0.jsonl (426 birim!) · sing_runtime_dump.bin ·
  v436u1_* (MOB izleri).

Geri yükleme (kaynak: /tmp/kurtarma/repo — blobless klon, HEAD=f2907b2):
  1) v427u2 üçlüsü (7083b30) → v433_0 ile v414s3 birebir regen
     (V433'ün sha kayıtlarıyla çapraz: c7b759c8… / c218600b… / 96858844…);
  2) v416_2a_sing_yuruyus.json + v416_2c_sing_etki_haritasi.json (3d57709);
  3) Singularity_final.UNPACKED.dll (HEAD) — sha a5f7a7bf… (V449-0 kaydı);
  4) orijinal v414s3_keylog/olay_okuma .gz (HEAD, V418-6a push'u) →
     regen ile BİREBİR karşılaştırma = determinizm kanıtı #7.
Çıktı: work/v393/v456_0_kampanya_kurtarma.json
"""
import gzip
import hashlib
import json
import os
import subprocess
import time

R = '/tmp/kurtarma/repo'
W = '/home/z/my-project/work/v393'
B = '/home/z/my-project/work/binaries'
t0 = time.time()
KAYIT = {'tur': 'V456-0 kampanya kurtarma', 'kaynak_HEAD': None, 'kopyalar': {},
         'sha_kontrol': {}, 'hata': []}


def sha256(yol):
    h = hashlib.sha256()
    with open(yol, 'rb') as f:
        for blok in iter(lambda: f.read(1 << 20), b''):
            h.update(blok)
    return h.hexdigest()


def gitshow(commit_path, hedef):
    src = f'{commit_path}'
    r = subprocess.run(['git', 'show', src], cwd=R, stdout=subprocess.PIPE)
    if r.returncode != 0 or not r.stdout:
        KAYIT['hata'].append(f'git show fail: {src}')
        return False
    os.makedirs(os.path.dirname(hedef), exist_ok=True)
    with open(hedef, 'wb') as f:
        f.write(r.stdout)
    KAYIT['kopyalar'][hedef] = len(r.stdout)
    print(f'  + {os.path.relpath(hedef, "/home/z/my-project")} '
          f'({len(r.stdout):,} B)')
    return True


head = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=R,
                      capture_output=True, text=True).stdout.strip()
KAYIT['kaynak_HEAD'] = head
print(f'kaynak HEAD: {head} (beklenen f2907b2 — V455-8)')
assert head == 'f2907b2', 'HEAD zinciri beklenenden farklı — DUR'

print('1) v427u2 üçlüsü (7083b30)')
for ad in ('v427u2_tamiz.txt.gz', 'v427u2_keylog.json',
           'v427u2_olay_okuma.json'):
    gitshow(f'7083b30:ham_veri/v393/{ad}', f'{W}/{ad}')

print('2) v416 çıkıtları (3d57709 == HEAD)')
gitshow('HEAD:v416/cikti/v416_2a_sing_yuruyus.json',
        f'{W}/v416_2a_sing_yuruyus.json')
gitshow('HEAD:v416/cikti/v416_2c_sing_etki_haritasi.json',
        f'{W}/v416_2c_sing_etki_haritasi.json')

print('3) UNPACKED DLL (HEAD) — sha a5f7a7bf… ile')
gitshow('HEAD:PARTIAL_REVERSED/Singularity_final.UNPACKED.dll',
        f'{B}/Singularity_final.UNPACKED.dll')
h = sha256(f'{B}/Singularity_final.UNPACKED.dll')
beklenen = 'a5f7a7bf8e3cfc741ac06b88698b8ea325388e01d9cfd6f5070a78391732a05f'
KAYIT['sha_kontrol']['UNPACKED_dll'] = {'sha': h, 'beklenen': beklenen,
                                        'dogru': h == beklenen}
print(f'  DLL sha: {"TAM" if h == beklenen else "FARKLI!"}')
if h != beklenen:
    KAYIT['hata'].append('UNPACKED dll sha uyuşmaz')

print('4) orijinal v414s3 .gz arşivi (HEAD, V418-6a)')
gitshow('HEAD:ham_veri/v393/v414s3_keylog.json.gz',
        f'{W}/v414s3_keylog.json.ORJ.gz')
gitshow('HEAD:ham_veri/v393/v414s3_olay_okuma.json.gz',
        f'{W}/v414s3_olay_okuma.json.ORJ.gz')

print('5) v433_0 ile v414s3 regen (tamiz bandı + keylog + olay_okuma)')
r = subprocess.run(['python3', '/home/z/my-project/scripts/v433_0_gerikurulum.py'],
                   capture_output=True, text=True)
print(r.stdout[-1500:])
if r.returncode != 0:
    KAYIT['hata'].append(f'v433_0 fail: {r.stderr[-300:]}')

print('6) regen sha çaprazı — V433 kayıtları (c7b759c8… c218600b… 96858844…)')
BEKLENEN = {
    'v414s3_tamiz.txt': 'c7b759c8d0649239e629d891db09becc138ac8e088187a8743ebf756c3835676',
    'v414s3_keylog.json': 'c218600b9b713d9f035e5e66a7b67d9f3b060924f8009a831e17e6b2c54c57b2',
    'v414s3_olay_okuma.json': '9685884483eaf116c38e4814dff888491f8abd4a6c1fbbced76e0c0803232721',
}
for ad, bek in BEKLENEN.items():
    h = sha256(f'{W}/{ad}')
    KAYIT['sha_kontrol'][ad] = {'sha': h, 'beklenen': bek, 'dogru': h == bek}
    print(f'  {ad}: {"TAM" if h == bek else "FARKLI!"}')
    if h != bek:
        KAYIT['hata'].append(f'{ad} sha uyuşmaz')

print('7) determinizm kanıtı #7: regen == V418-6a orijinal .gz açılımı')
for ad in ('v414s3_keylog.json', 'v414s3_olay_okuma.json'):
    orj = f'{W}/{ad}.ORJ.gz'
    if not os.path.exists(orj):
        continue
    with gzip.open(orj, 'rb') as f:
        eski = hashlib.sha256(f.read()).hexdigest()
    yeni = sha256(f'{W}/{ad}')
    KAYIT['sha_kontrol'][f'{ad}_regen_vs_orj'] = {
        'orj_gz_acilim': eski, 'regen': yeni, 'birebir': eski == yeni}
    print(f'  {ad}: {"BİREBİR" if eski == yeni else "FARKLI!"}')
    if eski != yeni:
        KAYIT['hata'].append(f'{ad}: regen != orijinal')

os.makedirs(f'{W}/log', exist_ok=True)
KAYIT['toplam_kopya'] = len(KAYIT['kopyalar'])
KAYIT['eksik_sayi'] = len(KAYIT['hata'])
KAYIT['sure_sn'] = round(time.time() - t0, 1)
json.dump(KAYIT, open(f'{W}/v456_0_kampanya_kurtarma.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"\nKURTARMA: {KAYIT['toplam_kopya']} kopya · {KAYIT['eksik_sayi']} hata · "
      f'{KAYIT["sure_sn"]} sn')
for e in KAYIT['hata']:
    print('  HATA:', e)
