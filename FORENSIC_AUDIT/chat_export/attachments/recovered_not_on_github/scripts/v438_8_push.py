#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V438-8: BİRLEŞİK ARŞİV PUSH'u (8a+8b+8c+8d)."""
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
WORK = '/tmp/push_v438'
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
for f in ('DURUM_RAPORU_V438.md', 'v438_kritik_bulgular.json',
          'v438_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
    if f.startswith(('DURUM', 'v438_')):
        kopyala(f'{D}/{f}', f)
for f in glob.glob('/home/z/my-project/scripts/v438_*.py') + \
         glob.glob('/home/z/my-project/scripts/v438_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')
kopyala(f'{W}/log/v438u1.log', 'log/v438u1.log')
kopyala(f'{W}/log/v438u1_baslat.log', 'log/v438u1_baslat.log')
kopyala(f'{W}/v438_pre_ongoru.json', 'ongoru/v438_pre_ongoru.json')
git('add', '-A')
git('commit', '-m', 'V438-8a: b155 komit ÖNCÜL birebir (üst üste 4. tur) + '
                    'b156 TABAN ÖNCÜL BİREBİR (3. koşu-öncesi taban) + '
                    'b157/b158 üç-eksen (yasa 158/158 · denklem 78/78 · zincir '
                    '48/48) + b159 zinciri YENİ REKOR gövde 75.852 + on '
                    'ikinci çapa 8,86M tam-band + p/q soy ağacı: P⊥Q · '
                    '~w=P+Q aritmetik bölüşüm + A-çizelge 27/27 + ÖNCÜL 4/4 '
                    '+ Y409-Y411')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_a = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8a HEAD:', head_a[:7])

# ---- 8b ----
sha_t = hashlib.sha256(open(f'{W}/v438u1_tamiz.txt', 'rb').read()).hexdigest()
hh = hashlib.sha256(gzip.open(f'{W}/v438u1_tamiz.txt.gz', 'rb').read()).hexdigest()
wc = sum(1 for _ in open(f'{W}/v438u1_tamiz.txt'))
json.dump({'tur': 'V438', 'iz': 'v438u1_tamiz.txt',
           'sha256_txt': sha_t, 'sha256_gz_acilim': hh, 'ozdes': sha_t == hh,
           'satir': wc},
          open(f'{W}/v438_iz_sha.json', 'w'), indent=1)
print(f'iz sha: {sha_t[:16]} · özdeş: {sha_t == hh} · satır: {wc:,}')
kopyala(f'{W}/v438u1_tamiz.txt.gz', 'ham_veri/v393/v438u1_tamiz.txt.gz')
kopyala(f'{W}/v438_iz_sha.json', 'ham_veri/v393/v438_iz_sha.json')
for f in glob.glob(f'{W}/v438u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')
for f in ('v438_1_b155_test.json', 'v438_2_pq_soy.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
kopyala(f'{W}/log/v438u1.log', 'ham_veri/v393/log/v438u1.log')
git('add', '-A')
git('commit', '-m', 'V438-8b: ham veri — v438u1 izi (sha kanıtlı 10.130.000 '
                    'satır, txt-gz özdeş) + altı-eksen test kaydı + p/q soy '
                    'ağacı analizi')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_b = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8b HEAD:', head_b[:7])

# ---- 8c (işlem-içi bağımsız doğrulama) ----
t1 = json.load(open(f'{W}/v438_1_b155_test.json'))
soy = json.load(open(f'{W}/v438_2_pq_soy.json'))
OK, HATA = [], []


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


d0 = t1['donguler'][0]
kontrol('b155 komit denklem', d0['commit_insn'] == 109_758_173 + 16 * 20_249 + 5)
kontrol('b155 yasa', d0['yasa_tam'] is True)
kontrol('b155 crc ÖNCÜL', d0['commit_crc'] == '0xb6985e30')
b156 = next((b for b in t1['tablo_ekseni']['bantlar'] if b['blok'] == 156), None)
kontrol('b156 TABAN ÖNCÜL birebir',
        b156 and b156.get('taban_ongoru', {}).get('uyum') is True
        and b156['taban'] == '0x105a7866')
kontrol('b155-b158 dört üç-eksen',
        sum(1 for d in t1['donguler']
            if d.get('yasa_tam') and d.get('denklem_tam') and d['zincir_tam']) == 4)
kontrol('b159 rekor gövde + zincir',
        t1['donguler'][-1]['boyut'] == 75_852
        and t1['donguler'][-1]['zincir_tam'] is True)
kontrol('on ikinci çapa 8.860.000 tam-band',
        t1['capalar']['ham_iz_tamband']['uyum'] == 8_860_000
        and t1['capalar']['ham_iz_tamband']['birebir'])
kontrol('Δ≠1 = 0', t1['iz']['delta_ne1'] == 0)
kontrol('A-çizelge 27/27', t1['ozet']['tablo'] == 'A-çizelge: 27/27')
kontrol('B-formül 8/8', t1['ozet']['b_formul'] == 'üst birleştirme: 8/8')
kontrol('RVA çevrim 4/4', t1['ozet']['rva_cevrim'] == '4/4')
kontrol('p/q De Morgan 4/4 (v438u1 bantları)',
        all(k['demorgan_uyum'] for k in soy['bantlar'])
        and len(soy['bantlar']) == 4)
kb = json.load(open(f'{D}/v438_kritik_bulgular.json'))
kontrol('P⊥Q + ~w=P+Q yasası kayıtlı',
        'P ⊥ Q' in kb['pq_soy_agaci']['yasa_1_ayrisma']
        and 'P + Q' in kb['pq_soy_agaci']['yasa_2_aritmetik'])
kontrol('b160 TABAN öngörüsü kayıtlı (0x106b09bd)',
        kb['v438_ongorusu_v439']['b160_taban'].startswith('0x106b09bd'))
v439 = t1.get('v439_ongoru', {})
kontrol('V439 malzemesi: b159 denklem + b160 TABAN + B kaynağı',
        v439.get('b_komit_denklem', {}).get('komit_insn') == 112_110_862
        and v439.get('TABAN_sonraki_ongoru') == '0x106b09bd'
        and v439.get('B_sonraki_kaynak') is not None)
kayit = {'tur': 'V438-8c bağımsız doğrulama', 'tam': len(OK),
         'hata': len(HATA), 'kontroller': OK, 'hatalar': HATA}
json.dump(kayit, open(f'{W}/v438_8c_dogrulama_kaydi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f"8c SONUÇ: {len(OK)} TAM · {len(HATA)} HATA")

# ---- 8d ----
kopyala(f'{W}/v438_8c_dogrulama_kaydi.json', 'dogrulama/v438_8c_dogrulama_kaydi.json')
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v438.jsonl')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v438.log')
git('add', '-A')
git('commit', '-m', f'V438-8d: kapanış — bağımsız doğrulama {len(OK)}/'
                    f'{len(OK)+len(HATA)} TAM + kampanya/indirme anlık '
                    'görüntüleri (dört-tur seansının 1/4ü tamam — V438)')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_d = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8d HEAD:', head_d[:7])
with open(f'{W}/v438_8d_commit.txt', 'w') as f:
    f.write(head_d + '\n')
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
print(f'V438 ARŞİV ZİNCİRİ: {head_a[:7]} → {head_b[:7]} → {head_d[:7]}')
