#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V460-0: KAMPANYA KURTARMA — 10 Ara geri-dönüşümü (V456'dakinden sert:

Kayıplar (sandbox geri-dönüşümü — süreçler + git remote dahil):
  work/binaries/ (4 DLL) · v414s3_* (SING tam iz üçlüsü) ·
  v416_2a_sing_yuruyus.json · v416_2c_sing_etki_haritasi.json ·
  work/v393/log/ · v418_2c_ckpt_s1.jsonl (6 birim) · v455_1/2 analizleri ·
  work/.gh_token.
KURTULAN: v418_2c_ckpt_s0.jsonl (426 birim!) · sing_runtime_dump.bin ·
  v436u1_* (MOB izleri) · betikler (265) · download raporları.

Geri yükleme (kaynak: /tmp/kurtarma/repo — blobless klon, HEAD=70fe3a0):
  1) v427u2 üçlüsü (tamiz.gz 13,6MB + keylog + olay_okuma) → v433_0
     ile v414s3 birebir regen (motor-içi 3 assert + sha çaprazı);
  2) v416_2a_sing_yuruyus.json + v416_2c_sing_etki_haritasi.json
     (v416/cikti/);
  3) 4 DLL (PARTIAL_REVERSED/) — UNPACKED sha a5f7a7bf… (V449-0 kaydı);
  4) orijinal v414s3 .gz (HEAD, V418-6a) → determinizm kanıtı #8.
Çıktı: work/v393/v460_0_kampanya_kurtarma.json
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
KAYIT = {'tur': 'V460-0 kampanya kurtarma', 'kaynak_HEAD': None,
         'kopyalar': {}, 'sha_kontrol': {}, 'hata': []}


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


KAYIT['kaynak_HEAD'] = subprocess.run(
    ['git', 'rev-parse', '--short', 'HEAD'], cwd=R,
    capture_output=True, text=True).stdout.strip()
print(f"Kaynak HEAD: {KAYIT['kaynak_HEAD']} (zincir 70fe3a0 doğrulaması)")

print('1) v427u2 üçlüsü (regen girdisi)')
gitshow('HEAD:ham_veri/v393/v427u2_tamiz.txt.gz', f'{W}/v427u2_tamiz.txt.gz')
gitshow('HEAD:ham_veri/v393/v427u2_keylog.json', f'{W}/v427u2_keylog.json')
gitshow('HEAD:ham_veri/v393/v427u2_olay_okuma.json',
        f'{W}/v427u2_olay_okuma.json')

print('2) v416 yürüyüş + etki haritası (v417_2a bağımlılığı)')
gitshow('HEAD:v416/cikti/v416_2a_sing_yuruyus.json',
        f'{W}/v416_2a_sing_yuruyus.json')
gitshow('HEAD:v416/cikti/v416_2c_sing_etki_haritasi.json',
        f'{W}/v416_2c_sing_etki_haritasi.json')

print('3) 4 DLL (PARTIAL_REVERSED)')
gitshow('HEAD:PARTIAL_REVERSED/Singularity_final.UNPACKED.dll',
        f'{B}/Singularity_final.UNPACKED.dll')
gitshow('HEAD:PARTIAL_REVERSED/metin2-mobware-v3.UNPACKED.dll',
        f'{B}/metin2-mobware-v3.UNPACKED.dll')
gitshow('HEAD:PARTIAL_REVERSED/orijinal/Singularity_final.dll',
        f'{B}/Singularity_final.dll')
gitshow('HEAD:PARTIAL_REVERSED/orijinal/metin2-mobware-v3.dll',
        f'{B}/metin2-mobware-v3.dll')

print('4) orijinal v414s3 .gz arşivi (HEAD, V418-6a) — determinizm #8 için')
gitshow('HEAD:ham_veri/v393/v414s3_keylog.json.gz',
        f'{W}/v414s3_keylog.json.ORJ.gz')
gitshow('HEAD:ham_veri/v393/v414s3_olay_okuma.json.gz',
        f'{W}/v414s3_olay_okuma.json.ORJ.gz')

print('5) UNPACKED DLL sha — V449-0 kaydı (a5f7a7bf…)')
h = sha256(f'{B}/Singularity_final.UNPACKED.dll')
KAYIT['sha_kontrol']['Singularity_final.UNPACKED.dll'] = {
    'sha': h[:16] + '…',
    'beklenen': 'a5f7a7bf…',
    'dogru': h.startswith('a5f7a7bf')}
print(f'  UNPACKED dll: {"TAM" if h.startswith("a5f7a7bf") else "FARKLI!"}')

print('6) v433_0 ile v414s3 regen (motor-içi 3 assert çalışır)')
r = subprocess.run(['python3', '/home/z/my-project/scripts/v433_0_gerikurulum.py'],
                   capture_output=True, text=True)
print(r.stdout[-1800:])
if r.returncode != 0:
    KAYIT['hata'].append(f'v433_0 fail: {r.stderr[-400:]}')

print('7) regen sha çaprazı — V433 kayıtları (c7b759c8… c218600b… 96858844…)')
BEKLENEN = {
    'v414s3_tamiz.txt': 'c7b759c8d0649239e629d891db09becc138ac8e088187a8743ebf756c3835676',
    'v414s3_keylog.json': 'c218600b9b713d9f035e5e66a7b67d9f3b060924f8009a831e17e6b2c54c57b2',
    'v414s3_olay_okuma.json': '9685884483eaf116c38e4814dff888491f8abd4a6c1fbbced76e0c0803232721',
}
for ad, bek in BEKLENEN.items():
    yol = f'{W}/{ad}'
    if not os.path.exists(yol):
        KAYIT['hata'].append(f'{ad} üretilmedi')
        continue
    h = sha256(yol)
    KAYIT['sha_kontrol'][ad] = {'sha': h, 'beklenen': bek, 'dogru': h == bek}
    print(f'  {ad}: {"TAM" if h == bek else "FARKLI!"}')
    if h != bek:
        KAYIT['hata'].append(f'{ad} sha uyuşmaz')

print('8) DETERMİNİZM KANITI #8: regen == V418-6a orijinal .gz açılımı')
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

print('9) ckpt_s0 durumu (kurtulan)')
n = sum(1 for _ in open(f'{W}/v418_2c_ckpt_s0.jsonl'))
KAYIT['ckpt_s0_birim'] = n
print(f'  ckpt_s0: {n} birim (kurtarıldı, 427. birimden devam)')

os.makedirs(f'{W}/log', exist_ok=True)
KAYIT['toplam_kopya'] = len(KAYIT['kopyalar'])
KAYIT['eksik_sayi'] = len(KAYIT['hata'])
KAYIT['sure_sn'] = round(time.time() - t0, 1)
json.dump(KAYIT, open(f'{W}/v460_0_kampanya_kurtarma.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"\nKURTARMA: {KAYIT['toplam_kopya']} kopya · {KAYIT['eksik_sayi']} hata · "
      f'{KAYIT["sure_sn"]} sn')
for e in KAYIT['hata']:
    print('  HATA:', e)
