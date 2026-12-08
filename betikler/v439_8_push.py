#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V439-8: BİRLEŞİK ARŞİV PUSH'u (8a+8b+8c+8d)."""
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
WORK = '/tmp/push_v439'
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
for f in ('DURUM_RAPORU_V439.md', 'v439_kritik_bulgular.json',
          'v439_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
    if f.startswith(('DURUM', 'v439_')):
        kopyala(f'{D}/{f}', f)
for f in glob.glob('/home/z/my-project/scripts/v439_*.py') + \
         glob.glob('/home/z/my-project/scripts/v439_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')
kopyala(f'{W}/log/v439u1.log', 'log/v439u1.log')
kopyala(f'{W}/log/v439u1_baslat.log', 'log/v439u1_baslat.log')
kopyala(f'{W}/v439_pre_ongoru.json', 'ongoru/v439_pre_ongoru.json')
git('add', '-A')
git('commit', '-m', 'V439-8a: b159 komit ÖNCÜL birebir (üst üste 5. tur) + '
                    'b160 TABAN ÖNCÜL BİREBİR (4. koşu-öncesi taban) + '
                    'b161 üç-eksen (yasa 161/161 · denklem 81/81 · zincir '
                    '52/52) + b162 zinciri İKİNCİ rekor gövde 86.512 + on '
                    'üçüncü çapa 10,13M tam-band + p/q yasaları 8/8 seri + '
                    'A-çizelge 30/30 + ÖNCÜL 3/3 + Y412-Y413')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_a = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8a HEAD:', head_a[:7])

# ---- 8b ----
sha_t = hashlib.sha256(open(f'{W}/v439u1_tamiz.txt', 'rb').read()).hexdigest()
hh = hashlib.sha256(gzip.open(f'{W}/v439u1_tamiz.txt.gz', 'rb').read()).hexdigest()
wc = sum(1 for _ in open(f'{W}/v439u1_tamiz.txt'))
json.dump({'tur': 'V439', 'iz': 'v439u1_tamiz.txt',
           'sha256_txt': sha_t, 'sha256_gz_acilim': hh, 'ozdes': sha_t == hh,
           'satir': wc},
          open(f'{W}/v439_iz_sha.json', 'w'), indent=1)
print(f'iz sha: {sha_t[:16]} · özdeş: {sha_t == hh} · satır: {wc:,}')
kopyala(f'{W}/v439u1_tamiz.txt.gz', 'ham_veri/v393/v439u1_tamiz.txt.gz')
kopyala(f'{W}/v439_iz_sha.json', 'ham_veri/v393/v439_iz_sha.json')
for f in glob.glob(f'{W}/v439u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')
for f in ('v439_1_b159_test.json', 'v439_2_pq_sinif.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
kopyala(f'{W}/log/v439u1.log', 'ham_veri/v393/log/v439u1.log')
git('add', '-A')
git('commit', '-m', 'V439-8b: ham veri — v439u1 izi (sha kanıtlı 12.420.000 '
                    'satır, txt-gz özdeş) + altı-eksen test kaydı + p/q '
                    'sınıflandırma analizi')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_b = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8b HEAD:', head_b[:7])

# ---- 8c (işlem-içi bağımsız doğrulama) ----
t1 = json.load(open(f'{W}/v439_1_b159_test.json'))
soy = json.load(open(f'{W}/v439_2_pq_sinif.json'))
OK, HATA = [], []


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


d0 = t1['donguler'][0]
kontrol('b159 komit denklem', d0['commit_insn'] == 110_897_225 + 16 * 75_852 + 5)
kontrol('b159 yasa', d0['yasa_tam'] is True)
kontrol('b159 crc ÖNCÜL', d0['commit_crc'] == '0x06b4bc93')
b160 = next((b for b in t1['tablo_ekseni']['bantlar'] if b['blok'] == 160), None)
kontrol('b160 TABAN ÖNCÜL birebir',
        b160 and b160.get('taban_ongoru', {}).get('uyum') is True
        and b160['taban'] == '0x106b09bd')
kontrol('b159-b161 üç üç-eksen',
        sum(1 for d in t1['donguler']
            if d.get('yasa_tam') and d.get('denklem_tam') and d['zincir_tam']) == 3)
kontrol('b162 rekor gövde + zincir',
        t1['donguler'][-1]['boyut'] == 86_512
        and t1['donguler'][-1]['zincir_tam'] is True)
kontrol('on üçüncü çapa 10.130.000 tam-band',
        t1['capalar']['ham_iz_tamband']['uyum'] == 10_130_000
        and t1['capalar']['ham_iz_tamband']['birebir'])
kontrol('Δ≠1 = 0', t1['iz']['delta_ne1'] == 0)
kontrol('A-çizelge 30/30', t1['ozet']['tablo'] == 'A-çizelge: 30/30')
kontrol('B-formül 8/8', t1['ozet']['b_formul'] == 'üst birleştirme: 8/8')
kontrol('RVA çevrim 3/3', t1['ozet']['rva_cevrim'] == '3/3')
kontrol('p/q yasaları 8/8 seri',
        soy['yasalar']['seri_dogrulama'] == '8/8')
kb = json.load(open(f'{D}/v439_kritik_bulgular.json'))
kontrol('p/q seri + Q köken kayıtlı',
        '8/8' in kb['pq_yasalari_seri']['ayriklik_ve_aritmetik']
        and '7/7' in kb['pq_yasalari_seri']['sahneleme_ofseti'])
kontrol('b163 TABAN öngörüsü kayıtlı (0x10bdf3a0)',
        kb['v439_ongorusu_v440']['b163_taban'].startswith('0x10bdf3a0'))
v440 = t1.get('v440_ongoru', {})
kontrol('V440 malzemesi: b162 denklem + b163 TABAN + B kaynağı',
        v440.get('b_komit_denklem', {}).get('komit_insn') == 114_292_335
        and v440.get('TABAN_sonraki_ongoru') == '0x10bdf3a0'
        and v440.get('B_sonraki_kaynak') is not None)
kayit = {'tur': 'V439-8c bağımsız doğrulama', 'tam': len(OK),
         'hata': len(HATA), 'kontroller': OK, 'hatalar': HATA}
json.dump(kayit, open(f'{W}/v439_8c_dogrulama_kaydi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f"8c SONUÇ: {len(OK)} TAM · {len(HATA)} HATA")

# ---- 8d ----
kopyala(f'{W}/v439_8c_dogrulama_kaydi.json', 'dogrulama/v439_8c_dogrulama_kaydi.json')
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v439.jsonl')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v439.log')
git('add', '-A')
git('commit', '-m', f'V439-8d: kapanış — bağımsız doğrulama {len(OK)}/'
                    f'{len(OK)+len(HATA)} TAM + kampanya/indirme anlık '
                    'görüntüleri (dört-tur seansının 2/4ü tamam — V439)')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_d = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8d HEAD:', head_d[:7])
with open(f'{W}/v439_8d_commit.txt', 'w') as f:
    f.write(head_d + '\n')
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
print(f'V439 ARŞİV ZİNCİRİ: {head_a[:7]} → {head_b[:7]} → {head_d[:7]}')
