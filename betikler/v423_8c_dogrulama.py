#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-8c: bağımsız doğrulama — temiz klon + split iz bütünlüğü +
kaynak-taraflı tamlık (Y336) + içerik spotları."""
import glob
import gzip
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/reposeninicin.git"
W = '/tmp/dogrulama_v423'
OK, HATA = [], []


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


if os.path.exists(W):
    shutil.rmtree(W)
os.makedirs(W)
r = subprocess.run(['git', 'clone', URL, 'repo'], cwd=W, capture_output=True, text=True)
if not os.path.exists(f'{W}/repo/.git'):
    print('KLON HATA:', r.stderr[-300:])
    sys.exit(1)
R = f'{W}/repo'
head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True,
                      cwd=R).stdout.strip()
print('KLON OK, HEAD:', head[:7])
kontrol('HEAD = e5d9112 (ham push)', head.startswith('e5d9112'))
print(subprocess.run(['git', 'log', '--oneline', '-3'], capture_output=True,
                     text=True, cwd=R).stdout)

# 1) 32M iz split parçaları + bütünlük
print('1) 32M iz split:')
beklenen = [8_000_000, 8_000_000, 8_000_000, 7_999_999]
toplam = 0
for i in range(4):
    p = f'{R}/ham_veri/v393/v423u1_tamiz.p{i+1}.txt.gz'
    if not os.path.exists(p):
        kontrol(f'parça p{i+1} mevcut', False)
        continue
    n = 0
    with gzip.open(p, 'rb') as f:
        for _ in f:
            n += 1
    toplam += n
    kontrol(f'p{i+1} satır {n:,} = {beklenen[i]:,}', n == beklenen[i])
kontrol('toplam satır 31.999.999', toplam == 31_999_999)
# ilk/son satır spot: p1 ilk = #1, p4 son = #31999999
with gzip.open(f'{R}/ham_veri/v393/v423u1_tamiz.p1.txt.gz', 'rb') as f:
    ilk = f.readline().split()
with gzip.open(f'{R}/ham_veri/v393/v423u1_tamiz.p4.txt.gz', 'rb') as f:
    for son in f:
        pass
son = son.split()
kontrol('p1 ilk satır #1', ilk[0] == b'1')
kontrol('p4 son satır #31.999.999', son[0] == b'31999999')

# 2) olay günlükleri + dump-notu + payload örneği
print('2) olay günlükleri / notlar / payload:')
for f in ('v423u1_olay_yazma.json', 'v423u1_olay_okuma.json.gz',
          'v423u1_keylog.json.gz', 'v423u1_olay_ring.txt.gz',
          'v423u1_son_okuma.json.gz', 'v423u1_son_yazma.json.gz',
          'v423u1_sayfa_okuma.json', 'v423u1_sayfa_yazma.json',
          'v423u1_blob_sira.json', 'v423u1_olay_yigin.bin',
          'v423u1_ozet.json', 'v423u1_api_insn.json', 'v423u1_rdtsc.json',
          'v423u1_DUMP_NOTU.md', 'v423_3c_payload_ornek.bin'):
    kontrol(f'{f}', os.path.exists(f'{R}/ham_veri/v393/{f}'))
# yazma günlüğü 60.000 (dump-cap notuyla)
with open(f'{R}/ham_veri/v393/v423u1_olay_yazma.json') as f:
    yy = json.load(f)
kontrol('olay_yazma 60.000 (dump-cap — notuyla)', len(yy) == 60_000)

# 3) kaynak-taraflı tamlık: V423 analiz çıktıları + rapor + katalog + betik
print('3) kaynak-taraflı tamlık:')
kaynak = sorted(os.path.basename(p) for p in
                glob.glob('/home/z/my-project/work/v393/v423_*.json'))
eksik = []
for f in kaynak:
    if not os.path.exists(f'{R}/v393_ciktilar/{f}'):
        eksik.append(f)
kontrol(f'analiz JSON {len(kaynak)} dosya (eksik {len(eksik)})',
        not eksik, ' '.join(eksik[:3]))
for f in ('DURUM_RAPORU_V423.md', 'v423_kritik_bulgular.json',
          'v423_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kontrol(f'kök: {f}', os.path.exists(f'{R}/{f}'))
betik_kaynak = sorted(os.path.basename(p) for p in
                      glob.glob('/home/z/my-project/scripts/v423_*'))
eksik_b = [f for f in betik_kaynak
           if not os.path.exists(f'{R}/betikler/{f}')
           and f != 'v423_8c_dogrulama.py']  # 8d kapanışta eklenir
kontrol(f'betik {len(betik_kaynak)} dosya (eksik {len(eksik_b)})',
        not eksik_b, ' '.join(eksik_b[:3]))
# kampanya + ağ
for f in ('kampanya/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s1.jsonl',
          'ag/indirme_denemeleri.log'):
    kontrol(f'{f}', os.path.exists(f'{R}/{f}'))

# 4) içerik spotları (ana kanıtlar arşivde mi)
print('4) içerik spotları:')
kb = json.load(open(f'{R}/v423_kritik_bulgular.json'))
kontrol('Y343 birebir 7.999.999', '7,999,999/7,999,999' in
        json.dumps(kb['Y343_MOB_0_16M_UCTAN_UCA'], ensure_ascii=False))
kontrol('Y344 üçlü 0x9d6e2a6d', '0x9d6e2a6d' in
        json.dumps(kb['Y344_BÖLGE_66_ÜÇLÜ_TEST'], ensure_ascii=False))
e1e = json.load(open(f'{R}/v393_ciktilar/v423_1e_statik_kanit_85_100.json'))
kontrol('1e statik kanıt 35/35',
        len(e1e) == 35 and all(s['eslesti'] for s in e1e))
e1d = json.load(open(f'{R}/v393_ciktilar/v423_1d_mob_bolge84.json'))
kontrol('1d iz-sonu kontrol ECX eşleşti',
        e1d['iz_son_kontrol_31999984']['ecx'] == '0x86faf975')
b3c = json.load(open(f'{R}/v393_ciktilar/v423_3c_payload_cikarim.json'))
kontrol('3c payload 0 fark (düzeltme sonrası)',
        b3c['statikten_farkli'] == 0)
s4b = json.load(open(f'{R}/v393_ciktilar/v423_4b_sing_isaretci_disasm.json'))
kontrol('SING 662/662 kod-girişi',
        s4b['tamamen_gecerli'] == 662 and s4b['hedef_sayisi'] == 662)
ta = json.load(open(f'{R}/v423_tamamlanma_analizi.json'))
kontrol('tamamlanma GENEL 82.0', ta['genel']['v423'] == 82.0)
# katalogda V423 dersleri
yont = open(f'{R}/Yontemler.md').read()
kontrol('Yontemler Y343-Y351 girisleri',
        all(f'YÖNTEM Y{n}' in yont for n in range(343, 352)))
kontrol('TotalGuided V423 bölümü', '## V423' in
        open(f'{R}/TotalGuided.md').read())
# raporda geri çekme belgeli
rap = open(f'{R}/DURUM_RAPORU_V423.md').read()
rap_duz = ' '.join(rap.split())
kontrol('rapor: geri çekme (Y350) belgeli',
        'GERİ ÇEKİLDİ' in rap_duz or 'geri çekildi' in rap_duz)

print(f'\n===== DOĞRULAMA: {len(OK)} ✓ / {len(HATA)} ✗ =====')
for h in HATA:
    print('  HATA:', h)
sys.exit(1 if HATA else 0)
