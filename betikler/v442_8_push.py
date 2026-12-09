#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V442-8: BİRLEŞİK ARŞİV PUSH'u (8a+8b+8c+8d) — split-arşiv destekli."""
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
WORK = '/tmp/push_v442'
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
for f in ('DURUM_RAPORU_V442.md', 'v442_kritik_bulgular.json',
          'v442_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
    if f.startswith(('DURUM', 'v442_')):
        kopyala(f'{D}/{f}', f)
for f in glob.glob('/home/z/my-project/scripts/v442_*.py') + \
         glob.glob('/home/z/my-project/scripts/v442_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')
kopyala(f'{W}/log/v442u1.log', 'log/v442u1.log')
kopyala(f'{W}/log/v442u1_baslat.log', 'log/v442u1_baslat.log')
kopyala(f'{W}/log/v442_kampanya_sing_s0.log', 'log/v442_kampanya_sing_s0.log')
kopyala(f'{W}/v442_pre_ongoru.json', 'ongoru/v442_pre_ongoru.json')
kopyala(f'{W}/v442_0_geri_kurulum.json', 'ongoru/v442_0_geri_kurulum.json')
git('add', '-A')
git('commit', '-m', 'V442-8a: b179 komit ÖNCÜL BİREBİR (konum+crc — 7. tur '
                    'üst üste) + b180 TABAN ÖNCÜL BİREBİR (7. koşu-öncesi '
                    'taban 0x10b9262a) + V442-0 sandbox kurtarma kaydı + '
                    'olay-çapası stale-çift düzeltmesi (v441↔v440 geriye '
                    'dönük 4/4 doğrulandı)')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_a = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8a HEAD:', head_a[:7])

# ---- 8b ----
def sha256_dosya(yol, acici=None):
    h = hashlib.sha256()
    if acici:
        with acici(yol, 'rb') as f:
            for parca in iter(lambda: f.read(8 << 20), b''):
                h.update(parca)
    else:
        with open(yol, 'rb') as f:
            for parca in iter(lambda: f.read(8 << 20), b''):
                h.update(parca)
    return h.hexdigest()


sha_t = sha256_dosya(f'{W}/v442u1_tamiz.txt')
hh = sha256_dosya(f'{W}/v442u1_tamiz.txt.gz', gzip.open)
wc = sum(1 for _ in open(f'{W}/v442u1_tamiz.txt'))
GZ = os.path.getsize(f'{W}/v442u1_tamiz.txt.gz')
notlar = []
if GZ > 99_000_000:
    # GitHub 100MB sınırı — split arşiv (V441 protokolü)
    with open(f'{W}/v442u1_tamiz.txt.gz', 'rb') as f, \
            open(f'{W}/v442u1_tamiz.txt.gz.aa', 'wb') as aa, \
            open(f'{W}/v442u1_tamiz.txt.gz.ab', 'wb') as ab:
        veri = f.read()
        aa.write(veri[:95_000_000])
        ab.write(veri[95_000_000:])
    sha_aa = hashlib.sha256(open(f'{W}/v442u1_tamiz.txt.gz.aa', 'rb').read()).hexdigest()
    notlar.append(f'split: .aa 95MB (sha {sha_aa[:16]}…) + .ab {GZ-95_000_000:,}B')
    kopyala(f'{W}/v442u1_tamiz.txt.gz.aa', 'ham_veri/v393/v442u1_tamiz.txt.gz.aa')
    kopyala(f'{W}/v442u1_tamiz.txt.gz.ab', 'ham_veri/v393/v442u1_tamiz.txt.gz.ab')
else:
    kopyala(f'{W}/v442u1_tamiz.txt.gz', 'ham_veri/v393/v442u1_tamiz.txt.gz')
json.dump({'tur': 'V442', 'iz': 'v442u1_tamiz.txt',
           'sha256_txt': sha_t, 'sha256_gz_acilim': hh, 'ozdes': sha_t == hh,
           'satir': wc, 'gz_boyut': GZ,
           'not': '; '.join(notlar) if notlar else 'tek parça'},
          open(f'{W}/v442_iz_sha.json', 'w'), indent=1)
print(f'iz sha: {sha_t[:16]} · özdeş: {sha_t == hh} · satır: {wc:,} · gz: {GZ:,} B')
kopyala(f'{W}/v442_iz_sha.json', 'ham_veri/v393/v442_iz_sha.json')
for f in glob.glob(f'{W}/v442u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')
for f in ('v442_1_b179_test.json', 'v442_2_q_girdi.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
kopyala(f'{W}/log/v442u1.log', 'ham_veri/v393/log/v442u1.log')
git('add', '-A')
git('commit', '-m', f'V442-8b: ham veri — v442u1 izi (sha kanıtlı {wc:,} '
                    'satır) + altı-eksen test kaydı + Q-girdi zinciri '
                    'analizi' + (' — SPLIT arşiv (GitHub 100MB sınırı)'
                                 if notlar else ''))
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_b = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8b HEAD:', head_b[:7])

# ---- 8c (işlem-içi bağımsız doğrulama) ----
t1 = json.load(open(f'{W}/v442_1_b179_test.json'))
qg = json.load(open(f'{W}/v442_2_q_girdi.json'))
OK, HATA = [], []


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


d0 = t1['donguler'][0]
kontrol('b179 komit ÖNCÜL (konum)', d0['commit_insn'] == 117_628_586)
kontrol('b179 komit ÖNCÜL (crc)', d0['commit_crc'] == '0x9279017b')
kontrol('b179 yasa + denklem + zincir (üç-eksen)',
        d0['yasa_tam'] and d0['denklem_tam'] and d0['zincir_tam'])
b180 = next((b for b in t1['tablo_ekseni']['bantlar'] if b['blok'] == 180), None)
kontrol('b180 TABAN ÖNCÜL birebir',
        b180 and b180.get('taban_ongoru', {}).get('uyum') is True
        and b180['taban'] == '0x10b9262a')
kontrol('b179-b180+ üç-eksen sayısı ≥ 2',
        sum(1 for d in t1['donguler']
            if d.get('yasa_tam') and d.get('denklem_tam') and d['zincir_tam']) >= 2)
kontrol('ON ALTINCI çapa tam-band',
        t1['capalar']['ham_iz_tamband']['uyum'] == 16_219_784
        and t1['capalar']['ham_iz_tamband']['birebir'])
kontrol('olay çapaları DÜZELTİLMİŞ çift (v442↔v441)',
        all(t1['capalar'][k]['birebir'] for k in
            ('yazma', 'okuma', 'rdtsc', 'keylog')))
kontrol('Δ≠1 = 0', t1['iz']['delta_ne1'] == 0)
kontrol('A-çizelge tam', t1['ozet']['tablo'].endswith(
    f"{t1['tablo_ekseni']['tam']}/{t1['tablo_ekseni']['toplam']}".split('/')[-1])
    and '/0' not in t1['ozet']['tablo'])
kontrol('B-formül yeni bantlar', t1['b_formul_ekseni']['tam']
        == t1['b_formul_ekseni']['toplam'])
kontrol('RVA çevrim yeni bantlar',
        t1['ozet']['rva_cevrim'].split('/')[0]
        == t1['ozet']['rva_cevrim'].split('/')[1])
kontrol('Q-girdi De Morgan serisi', '/' in qg['demorgan_seri']
        and qg['demorgan_seri'].split('/')[0]
        == qg['demorgan_seri'].split('/')[1])
kontrol('V443 malzemesi kayıtlı', t1.get('v443_ongoru') is not None)
kb = json.load(open(f'{D}/v442_kritik_bulgular.json'))
kontrol('kritik bulgular dosyası dolu',
        len(kb.get('b179_komit_oncul', {})) >= 3)
kayit = {'tur': 'V442-8c bağımsız doğrulama', 'tam': len(OK),
         'hata': len(HATA), 'kontroller': OK, 'hatalar': HATA}
json.dump(kayit, open(f'{W}/v442_8c_dogrulama_kaydi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f"8c SONUÇ: {len(OK)} TAM · {len(HATA)} HATA")

# ---- 8d ----
kopyala(f'{W}/v442_8c_dogrulama_kaydi.json', 'dogrulama/v442_8c_dogrulama_kaydi.json')
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v442.jsonl')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v442.log')
git('add', '-A')
git('commit', '-m', f'V442-8d: kapanış — bağımsız doğrulama {len(OK)}/'
                    f'{len(OK)+len(HATA)} TAM + kampanya/indirme anlık '
                    'görüntüleri (V442 tamam — kurtarma + b179/b180 turu)')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_d = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8d HEAD:', head_d[:7])
with open(f'{W}/v442_8d_commit.txt', 'w') as f:
    f.write(head_d + '\n')
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
print(f'V442 ARŞİV ZİNCİRİ: {head_a[:7]} → {head_b[:7]} → {head_d[:7]}')
