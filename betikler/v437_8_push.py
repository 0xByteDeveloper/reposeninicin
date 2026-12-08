#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V437-8: BİRLEŞİK ARŞİV PUSH'u (8a+8b+8c+8d)."""
import glob
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v437'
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

# ---- 8a ----
for f in ('DURUM_RAPORU_V437.md', 'v437_kritik_bulgular.json',
          'v437_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
    if f.startswith(('DURUM', 'v437_')):
        kopyala(f'{D}/{f}', f)
for f in glob.glob('/home/z/my-project/scripts/v437_*.py') + \
         glob.glob('/home/z/my-project/scripts/v437_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')
kopyala(f'{W}/log/v437u1.log', 'log/v437u1.log')
kopyala(f'{W}/log/v437u1_baslat.log', 'log/v437u1_baslat.log')
kopyala(f'{W}/v437_pre_ongoru.json', 'ongoru/v437_pre_ongoru.json')
git('add', '-A')
git('commit', '-m', 'V437-8a: b151 komit ÖNCÜL birebir (üst üste 3. tur) + '
                    'b152 TABAN ÖNCÜL BİREBİR (2. koşu-öncesi taban) + '
                    'b153/b154 üç-eksen (yasa 154/154 · denklem 74/74 · zincir '
                    '43/43) + b155 zinciri + on birinci çapa 7,75M tam-band + '
                    'w kökü = ~(p|q) De Morgan (üretici-işçi birleşimi) + '
                    'A-çizelge 23/23 + ÖNCÜL 4/4 + Y408')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_a = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8a HEAD:', head_a[:7])

# ---- 8b ----
sha_t = hashlib.sha256(open(f'{W}/v437u1_tamiz.txt', 'rb').read()).hexdigest()
hh = hashlib.sha256(gzip.open(f'{W}/v437u1_tamiz.txt.gz', 'rb').read()).hexdigest()
wc = sum(1 for _ in open(f'{W}/v437u1_tamiz.txt'))
json.dump({'tur': 'V437', 'iz': 'v437u1_tamiz.txt',
           'sha256_txt': sha_t, 'sha256_gz_acilim': hh, 'ozdes': sha_t == hh,
           'satir': wc},
          open(f'{W}/v437_iz_sha.json', 'w'), indent=1)
print(f'iz sha: {sha_t[:16]} · özdeş: {sha_t == hh} · satır: {wc:,}')
kopyala(f'{W}/v437u1_tamiz.txt.gz', 'ham_veri/v393/v437u1_tamiz.txt.gz')
kopyala(f'{W}/v437_iz_sha.json', 'ham_veri/v393/v437_iz_sha.json')
for f in glob.glob(f'{W}/v437u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')
for f in ('v437_1_b151_test.json', 'v437_2_w_koku.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
kopyala(f'{W}/log/v437u1.log', 'ham_veri/v393/log/v437u1.log')
git('add', '-A')
git('commit', '-m', 'V437-8b: ham veri — v437u1 izi (sha kanıtlı 8.860.000 '
                    'satır, txt-gz özdeş) + altı-eksen test kaydı + w-kökü '
                    'üretim analizi')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_b = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8b HEAD:', head_b[:7])

# ---- 8c (işlem-içi bağımsız doğrulama) ----
t1 = json.load(open(f'{W}/v437_1_b151_test.json'))
OK, HATA = [], []


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


d0 = t1['donguler'][0]
kontrol('b151 komit denklem', d0['commit_insn'] == 108_657_265 + 16 * 9_669 + 5)
kontrol('b151 yasa', d0['yasa_tam'] is True)
kontrol('b151 crc ÖNCÜL', d0['commit_crc'] == '0x1b7443bd')
b152 = next((b for b in t1['tablo_ekseni']['bantlar'] if b['blok'] == 152), None)
kontrol('b152 TABAN ÖNCÜL birebir',
        b152 and b152.get('taban_ongoru', {}).get('uyum') is True
        and b152['taban'] == '0x10bb228d')
kontrol('b151-b154 dört üç-eksen',
        sum(1 for d in t1['donguler']
            if d.get('yasa_tam') and d.get('denklem_tam') and d['zincir_tam']) == 4)
kontrol('on birinci çapa 7.750.000 tam-band',
        t1['capalar']['ham_iz_tamband']['uyum'] == 7_750_000
        and t1['capalar']['ham_iz_tamband']['birebir'])
kontrol('Δ≠1 = 0', t1['iz']['delta_ne1'] == 0)
kontrol('A-çizelge 23/23', t1['ozet']['tablo'] == 'A-çizelge: 23/23')
kontrol('B-formül 8/8', t1['ozet']['b_formul'] == 'üst birleştirme: 8/8')
kontrol('RVA çevrim 3/3', t1['ozet']['rva_cevrim'] == '3/3')
kb = json.load(open(f'{D}/v437_kritik_bulgular.json'))
kontrol('w-kökü De Morgan kaydı', kb['w_koku_uretimi']['kesif'].startswith('w = ~(p'))
kontrol('b156 TABAN öngörüsü kayıtlı (0x105a7866)',
        kb['v437_ongorusu_v438']['b156_taban'].startswith('0x105a7866'))
kayit = {'tur': 'V437-8c bağımsız doğrulama', 'tam': len(OK),
         'hata': len(HATA), 'kontroller': OK, 'hatalar': HATA}
json.dump(kayit, open(f'{W}/v437_8c_dogrulama_kaydi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f"8c SONUÇ: {len(OK)} TAM · {len(HATA)} HATA")

# ---- 8d ----
kopyala(f'{W}/v437_8c_dogrulama_kaydi.json', 'dogrulama/v437_8c_dogrulama_kaydi.json')
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v437.jsonl')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v437.log')
git('add', '-A')
git('commit', '-m', f'V437-8d: kapanış — bağımsız doğrulama {len(OK)}/'
                    f'{len(OK)+len(HATA)} TAM + kampanya/indirme anlık '
                    'görüntüleri + üç-tur seansı (V435+V436+V437) tamam')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_d = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8d HEAD:', head_d[:7])
with open(f'{W}/v437_8d_commit.txt', 'w') as f:
    f.write(head_d + '\n')
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
print(f'V437 ARŞİV ZİNCİRİ: {head_a[:7]} → {head_b[:7]} → {head_d[:7]}')
