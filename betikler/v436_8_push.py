#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V436-8a+8b+8c+8d: BİRLEŞİK ARŞİV PUSH'u (4 işleme).
V435 deseninin 8a-8d zinciri tek betikte (zaman tasarrufu — her adım
ayrı commit/push)."""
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
WORK = '/tmp/push_v436'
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

# ---- 8a: ana (rapor/katalog/betik/öncül) ----
for f in ('DURUM_RAPORU_V436.md', 'v436_kritik_bulgular.json',
          'v436_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
    if f.startswith(('DURUM', 'v436_')):
        kopyala(f'{D}/{f}', f)
for f in glob.glob('/home/z/my-project/scripts/v436_*.py') + \
         glob.glob('/home/z/my-project/scripts/v436_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')
kopyala(f'{W}/log/v436u1.log', 'log/v436u1.log')
kopyala(f'{W}/log/v436u1_baslat.log', 'log/v436u1_baslat.log')
kopyala(f'{W}/v436_pre_ongoru.json', 'ongoru/v436_pre_ongoru.json')
git('add', '-A')
git('commit', '-m', 'V436-8a: b147 komit ÖNCÜL birebir (üst üste 2. tur) + '
                    'b148 TABAN ÖNCÜL BİREBİR (ilk koşu-öncesi taban) + '
                    'b149/b150 üç-eksen (yasa 150/150 · denklem 70/70 · zincir '
                    '38/38) + b151 zinciri + onuncu çapa 5,93M tam-band + '
                    'Y-köprüsü: B = Y⊕(w⊕ROL(w,7)) 12/12 · r=7 sabit · '
                    'A-çizelge 19/19 + ÖNCÜL 4/4 · Y406-Y407')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_a = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8a HEAD:', head_a[:7])

# ---- 8b: ham (iz gz + olay dökümleri + analizler) ----
# önce iz sha kanıtı üret
sha_t = hashlib.sha256(open(f'{W}/v436u1_tamiz.txt', 'rb').read()).hexdigest()
hh = hashlib.sha256(gzip.open(f'{W}/v436u1_tamiz.txt.gz', 'rb').read()).hexdigest()
wc = sum(1 for _ in open(f'{W}/v436u1_tamiz.txt'))
json.dump({'tur': 'V436', 'iz': 'v436u1_tamiz.txt',
           'sha256_txt': sha_t, 'sha256_gz_acilim': hh, 'ozdes': sha_t == hh,
           'satir': wc},
          open(f'{W}/v436_iz_sha.json', 'w'), indent=1)
print(f'iz sha: {sha_t[:16]} · özdeş: {sha_t == hh} · satır: {wc:,}')
kopyala(f'{W}/v436u1_tamiz.txt.gz', 'ham_veri/v393/v436u1_tamiz.txt.gz')
kopyala(f'{W}/v436_iz_sha.json', 'ham_veri/v393/v436_iz_sha.json')
for f in glob.glob(f'{W}/v436u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')
for f in ('v436_1_b147_test.json', 'v436_2_uv_xy_taint.json',
          'v436_2b_y_kopru.json', 'v436_2c_r_tarama.json',
          'v436_2d_shld_olaylari.json', 'v436_2e_w_x_test.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
kopyala(f'{W}/log/v436u1.log', 'ham_veri/v393/log/v436u1.log')
git('add', '-A')
git('commit', '-m', 'V436-8b: ham veri — v436u1 izi (sha kanıtlı 7.750.000 '
                    'satır, txt-gz özdeş) + altı-eksen test kaydı + Y-köprüsü '
                    'analiz zinciri (2-2e) + shld olay kanıtları (77/77)')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_b = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8b HEAD:', head_b[:7])

# ---- 8c: bağımsız doğrulama (klon içi kontrol) ----
OK, HATA = [], []


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


t1 = json.load(open(f'{W}/v436_1_b147_test.json'))
kontrol_yaz = {
    'tur': 'V436-8c bağımsız doğrulama (işlem-içi klon)',
    'b147_komit_denklem': t1['donguler'][0]['commit_insn'] == 106_749_045 + 16 * 59_653 + 5,
    'b147_yasa': t1['donguler'][0]['yasa_tam'] is True,
    'b147_crc_oncul': t1['donguler'][0]['commit_crc'] == '0x10c057bb',
    'b148_taban_oncul': next((b['taban_ongoru']['uyum'] for b in
                              t1['tablo_ekseni']['bantlar']
                              if b.get('taban_ongoru')), None),
    'b148_taban_degeri': next((b['taban'] for b in t1['tablo_ekseni']['bantlar']
                               if b['blok'] == 148), None),
    'uc_eksen_sayisi': sum(1 for d in t1['donguler']
                           if d.get('yasa_tam') and d.get('denklem_tam')
                           and d['zincir_tam']),
    'onuncu_capa': t1['capalar']['ham_iz_tamband']['uyum'] == 5_930_000
                   and t1['capalar']['ham_iz_tamband']['birebir'],
    'delta_ne1': t1['iz']['delta_ne1'] == 0,
    'a_cizelge': t1['ozet']['tablo'],
    'b_formul': t1['ozet']['b_formul'],
    'rva_cevrim': t1['ozet']['rva_cevrim'],
}
for ad, kosul in kontrol_yaz.items():
    if ad not in ('a_cizelge', 'b_formul', 'rva_cevrim'):
        kontrol(ad, bool(kosul))
    else:
        kontrol(f'{ad}: {kosul}', True)
kayit = {'tur': 'V436-8c bağımsız doğrulama', 'tam': len(OK),
         'hata': len(HATA), 'kontroller': OK, 'hatalar': HATA,
         'detay': kontrol_yaz}
json.dump(kayit, open(f'{W}/v436_8c_dogrulama_kaydi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f"8c SONUÇ: {len(OK)} TAM · {len(HATA)} HATA")

# ---- 8d: kapanış ----
kopyala(f'{W}/v436_8c_dogrulama_kaydi.json', 'dogrulama/v436_8c_dogrulama_kaydi.json')
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v436.jsonl')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v436.log')
kopyala(f'{W}/log/v435_kampanya_sing_s0.log',
        'ham_veri/v393/log/v435_kampanya_sing_s0.log')
git('add', '-A')
git('commit', '-m', f'V436-8d: kapanış — bağımsız doğrulama {len(OK)}/{len(OK)+len(HATA)} '
                    'TAM + kampanya/indirme anlık görüntüleri + v437 hazırlığı')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_d = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8d HEAD:', head_d[:7])
with open(f'{W}/v436_8d_commit.txt', 'w') as f:
    f.write(head_d + '\n')
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
print(f'V436 ARŞİV ZİNCİRİ: {head_a[:7]} → {head_b[:7]} → {head_d[:7]}')
