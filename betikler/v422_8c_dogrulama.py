#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V422-8c: bağımsız doğrulama — temiz klon + split iz bütünlüğü +
kaynak-taraflı tamlık (Y336) + öngörü/kanıt içerik spotları."""
import glob
import gzip
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/reposeninicin.git"
W = '/tmp/dogrulama_v422'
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
kontrol('HEAD = 34842bc (ham push)', head.startswith('34842bc'))
print(subprocess.run(['git', 'log', '--oneline', '-3'], capture_output=True,
                     text=True, cwd=R).stdout)

tum = subprocess.run(['git', 'ls-tree', '-r', '--name-only', 'HEAD'],
                     capture_output=True, text=True, cwd=R).stdout.splitlines()

# 1) 16M iz split parçaları + bütünlük
p1 = f'{R}/ham_veri/v393/v422t9_tamiz.p1.txt.gz'
p2 = f'{R}/ham_veri/v393/v422t9_tamiz.p2.txt.gz'
kontrol('iz p1+p2 mevcut', os.path.exists(p1) and os.path.exists(p2))
n1 = n2 = 0
with gzip.open(p1, 'rb') as f:
    for _ in f:
        n1 += 1
with gzip.open(p2, 'rb') as f:
    for _ in f:
        n2 += 1
kontrol('p1 = 8.000.000 satır', n1 == 8_000_000, str(n1))
kontrol('p2 = 7.999.999 satır', n2 == 7_999_999, str(n2))
# p1 baş/son + p2 baş spot (kaynakla karşılaştır)
with gzip.open(p1, 'rt') as f:
    p1_ilk = f.readline().strip()
    for p1_son in f:
        pass
with gzip.open(p2, 'rt') as f:
    p2_ilk = f.readline().strip()
    for p2_son in f:
        pass
kaynak = open('/home/z/my-project/work/v393/v422t9_tamiz.txt', 'rb')
k1 = kaynak.readline().strip()
kaynak.seek(0)
son_satir = None
for son in kaynak:
    son_satir = son.strip()
kaynak.close()
kontrol('p1 ilk satır = kaynak ilk satır', p1_ilk == k1.decode(),
        p1_ilk[:60])
kontrol('p2 son satır = kaynak son satır',
        p2_son.strip() == son_satir.decode().strip(), p2_son[:60])
# p1 son satır = kaynağın 8.000.000. satırı
with open('/home/z/my-project/work/v393/v422t9_tamiz.txt', 'rb') as f:
    for i, line in enumerate(f, 1):
        if i == 8_000_000:
            k8m = line.strip()
            break
kontrol('p1 son satır = kaynak #8M satırı',
        p1_son.strip() == k8m.decode().strip())

# 2) RING notu + olay günlükleri
kontrol('RING_NOTU.md mevcut',
        'ham_veri/v393/v422t9_RING_NOTU.md' in tum)
for f in ('v422t9_olay_yazma.json', 'v422t9_ozet.json'):
    kontrol(f'olay günlüğü: {f}', f'ham_veri/v393/{f}' in tum)

# 3) ana teslimatlar + Y337-Y342
for f in ('DURUM_RAPORU_V422.md', 'v422_kritik_bulgular.json',
          'v422_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kontrol(f'ana teslimat: {f}', os.path.exists(f'{R}/{f}'))
y = open(f'{R}/Yontemler.md', encoding='utf-8').read()
eksik_y = [f'Y{i}' for i in range(337, 343) if f'Y{i}' not in y]
kontrol('Yontemler Y337-Y342', not eksik_y, f'eksik: {eksik_y}' if eksik_y else 'tamam')

# 4) kaynak-taraflı tamlık (Y336): yerel v422 çıktıları arşivde mi?
K = '/home/z/my-project/work/v393'
kaynaklar = ([os.path.basename(p) for p in glob.glob(f'{K}/v422*')]
             + [os.path.basename(p) for p in glob.glob(f'{K}/log/v422*.log')])
# push kendi logu push sırasında oluşur — kapanış push'unda arşivlenir
kaynaklar = [k for k in kaynaklar if k != 'v422_8b_push.log']
eksik = []
for ad in sorted(set(kaynaklar)):
    if ad == 'v422t9_tamiz.txt':       # split p1/p2 olarak arşivli
        continue
    adaylar = [f'ham_veri/v393/{ad}', f'ham_veri/v393/{ad}.gz',
               f'ham_veri/v393/log/{ad}', f'ham_veri/v393/log/{ad}.gz',
               f'v393_ciktilar/{ad}', f'v393_ciktilar/log/{ad}']
    if not any(a in tum for a in adaylar):
        eksik.append(ad)
kontrol('kaynak tamlığı: her v422 çıktısı arşivde', not eksik,
        f'eksik: {eksik}' if eksik else f'{len(set(kaynaklar))} dosyanın tamamı (iz split hariç)')

# 5) içerik spotları
import json
kb = json.load(open(f'{R}/v422_kritik_bulgular.json'))
kontrol('bölge-29 öngörü geçti kaydı',
        '0x3032dad5' in json.dumps(kb))
b30 = json.load(open(f'{R}/v393_ciktilar/v422_3b_bolge30_63.json'))
kontrol('bölge 30-65: 36/36 kanıt', b30['deger_kanitli'] == 36)
b66 = json.load(open(f'{R}/v393_ciktilar/v422_bolge66_ongoru.json'))
kontrol('bölge-66 öngörüsü kayıtlı', b66['crc_ongoru'] == '0x9d6e2a6d')
ta = json.load(open(f'{R}/v422_tamamlanma_analizi.json'))
kontrol('tamamlanma GENEL 80,8', ta['genel']['v422'] == 80.8)

# 6) kampanya ckpt'ler güncel
for s in (0, 1):
    kontrol(f'kampanya ckpt s{s}',
            os.path.exists(f'{R}/ham_veri/v393/v418_2c_ckpt_s{s}.jsonl'))

print()
print(f'SONUÇ: {len(OK)} OK · {len(HATA)} HATA')
if HATA:
    print('HATALAR:', HATA)
    sys.exit(1)
print('BAĞIMSIZ DOĞRULAMA TAMAM — çatlak yok')
