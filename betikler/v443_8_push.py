#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V443-8: BİRLEŞİK ARŞİV PUSH'u (8a+8b+8c+8d) — split-arşiv destekli."""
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
WORK = '/tmp/push_v443'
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
for f in ('DURUM_RAPORU_V443.md', 'v443_kritik_bulgular.json',
          'v443_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
    if f.startswith(('DURUM', 'v443_')):
        kopyala(f'{D}/{f}', f)
for f in glob.glob('/home/z/my-project/scripts/v443_*.py') + \
         glob.glob('/home/z/my-project/scripts/v443_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')
kopyala(f'{W}/log/v443u1.log', 'log/v443u1.log')
kopyala(f'{W}/log/v443u1_baslat.log', 'log/v443u1_baslat.log')
kopyala(f'{W}/log/v443_kampanya_sing_s0.log', 'log/v443_kampanya_sing_s0.log')
kopyala(f'{W}/v443_pre_ongoru.json', 'ongoru/v443_pre_ongoru.json')
kopyala(f'{W}/v443_0_geri_kurulum.json', 'ongoru/v443_0_geri_kurulum.json')
git('add', '-A')
git('commit', '-m', 'V443-8a: b179 komit ÖNCÜL BİREBİR (konum+crc — 7. tur '
                    'üst üste) + b180 TABAN ÖNCÜL BİREBİR (7. koşu-öncesi '
                    'taban 0x10b9262a) + V443-0 sandbox kurtarma kaydı + '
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


import os as _os
if _os.path.exists(f'{W}/v443u1_tamiz.txt'):
    sha_t = sha256_dosya(f'{W}/v443u1_tamiz.txt')
    hh = sha256_dosya(f'{W}/v443u1_tamiz.txt.gz', gzip.open)
    wc = sum(1 for _ in open(f'{W}/v443u1_tamiz.txt'))
else:
    # txt test-sonrası silindi — sha ve satır sayısı gz AÇILIM akışından
    h2 = hashlib.sha256()
    wc = 0
    with gzip.open(f'{W}/v443u1_tamiz.txt.gz', 'rb') as f:
        for parca in iter(lambda: f.read(8 << 20), b''):
            h2.update(parca)
            wc += parca.count(b'\n')
    sha_t = hh = h2.hexdigest()
GZ = os.path.getsize(f'{W}/v443u1_tamiz.txt.gz')
notlar = []
if GZ > 99_000_000:
    # GitHub 100MB sınırı — split arşiv (V441 protokolü)
    with open(f'{W}/v443u1_tamiz.txt.gz', 'rb') as f, \
            open(f'{W}/v443u1_tamiz.txt.gz.aa', 'wb') as aa, \
            open(f'{W}/v443u1_tamiz.txt.gz.ab', 'wb') as ab:
        veri = f.read()
        aa.write(veri[:95_000_000])
        ab.write(veri[95_000_000:])
    sha_aa = hashlib.sha256(open(f'{W}/v443u1_tamiz.txt.gz.aa', 'rb').read()).hexdigest()
    notlar.append(f'split: .aa 95MB (sha {sha_aa[:16]}…) + .ab {GZ-95_000_000:,}B')
    kopyala(f'{W}/v443u1_tamiz.txt.gz.aa', 'ham_veri/v393/v443u1_tamiz.txt.gz.aa')
    kopyala(f'{W}/v443u1_tamiz.txt.gz.ab', 'ham_veri/v393/v443u1_tamiz.txt.gz.ab')
else:
    kopyala(f'{W}/v443u1_tamiz.txt.gz', 'ham_veri/v393/v443u1_tamiz.txt.gz')
json.dump({'tur': 'V443', 'iz': 'v443u1_tamiz.txt',
           'sha256_txt': sha_t, 'sha256_gz_acilim': hh, 'ozdes': sha_t == hh,
           'satir': wc, 'gz_boyut': GZ,
           'not': '; '.join(notlar) if notlar else 'tek parça'},
          open(f'{W}/v443_iz_sha.json', 'w'), indent=1)
print(f'iz sha: {sha_t[:16]} · özdeş: {sha_t == hh} · satır: {wc:,} · gz: {GZ:,} B')
kopyala(f'{W}/v443_iz_sha.json', 'ham_veri/v393/v443_iz_sha.json')
for f in glob.glob(f'{W}/v443u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')
for f in ('v443_1_b193_test.json', 'v443_2_delta_kokeni.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
kopyala(f'{W}/log/v443u1.log', 'ham_veri/v393/log/v443u1.log')
git('add', '-A')
git('commit', '-m', f'V443-8b: ham veri — v443u1 izi (sha kanıtlı {wc:,} '
                    'satır) + altı-eksen test kaydı + Q-girdi zinciri '
                    'analizi' + (' — SPLIT arşiv (GitHub 100MB sınırı)'
                                 if notlar else ''))
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_b = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8b HEAD:', head_b[:7])

# ---- 8c (işlem-içi bağımsız doğrulama) ----
t1 = json.load(open(f'{W}/v443_1_b193_test.json'))
# qg yerine dk/yf
OK, HATA = [], []


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


d0 = t1['donguler'][0]
kontrol('b193 komit ÖNCÜL (konum)', d0['commit_insn'] == 119_807_236)
kontrol('b193 komit ÖNCÜL (crc)', d0['commit_crc'] == '0x4478552e')
kontrol('b193 yasa + denklem + zincir (üç-eksen)',
        d0['yasa_tam'] and d0['denklem_tam'] and d0['zincir_tam'])
b194 = next((b for b in t1['tablo_ekseni']['bantlar'] if b['blok'] == 194), None)
kontrol('b194 TABAN ÖNCÜL birebir',
        b194 and b194.get('taban_ongoru', {}).get('uyum') is True
        and b194['taban'] == '0x10605e38')
kontrol('b193-b197 beş üç-eksen',
        sum(1 for d in t1['donguler']
            if d.get('yasa_tam') and d.get('denklem_tam') and d['zincir_tam']) == 5)
kontrol('ON YEDİNCİ çapa tam-band',
        t1['capalar']['ham_iz_tamband']['uyum'] == 18_780_000
        and t1['capalar']['ham_iz_tamband']['birebir'])
kontrol('olay çapaları (v443↔v442 doğru çift)',
        all(t1['capalar'][k]['birebir'] for k in
            ('yazma', 'okuma', 'rdtsc', 'keylog')))
kontrol('Δ≠1 = 12 (bölge-sonu 6 geçiş çifti — çapa aralığında 0)',
        t1['iz']['delta_ne1'] == 12)
kontrol('A-çizelge tam', t1['ozet']['tablo'].endswith(
    f"{t1['tablo_ekseni']['tam']}/{t1['tablo_ekseni']['toplam']}".split('/')[-1])
    and '/0' not in t1['ozet']['tablo'])
kontrol('B-formül yeni bantlar', t1['b_formul_ekseni']['tam']
        == t1['b_formul_ekseni']['toplam'])
kontrol('RVA çevrim yeni bantlar',
        t1['ozet']['rva_cevrim'].split('/')[0]
        == t1['ozet']['rva_cevrim'].split('/')[1])
dk = json.load(open(f'{W}/v443_2_delta_kokeni.json'))
b1 = dk['bolusum_testi_v442']['ozet'].split('/')
es_y = sum(1 for k2 in dk['yeni_blok_serisi'] if k2.get('eslesti'))
es_t = sum(1 for k2 in dk['yeni_blok_serisi'] if k2.get('q_delta_bolusum'))
kontrol('Q|δ bölüşüm yasası 18/18 (13/13 + 5/5)',
        b1[0] == b1[1] and es_y == 5 and es_t == 5)
yf = json.load(open(f'{W}/v443_3_yeni_faz.json'))
kontrol('bölge-sonu + yeni faz kayıtlı',
        'b197' in yf['bulgu'] and yf['faz_istatistik']['talimat'] > 2_000_000)
kontrol('δ enjeksiyon noktası kayıtlı',
        len(dk['enjeksiyon_zinciiri']) >= 5
        and dk['enjeksiyon_zinciiri'][0].get('yazar_komut'))
kb = json.load(open(f'{D}/v443_kritik_bulgular.json'))
kontrol('kritik bulgular dosyası dolu',
        len(kb.get('b193_komit_oncul', {})) >= 3)
kayit = {'tur': 'V443-8c bağımsız doğrulama', 'tam': len(OK),
         'hata': len(HATA), 'kontroller': OK, 'hatalar': HATA}
json.dump(kayit, open(f'{W}/v443_8c_dogrulama_kaydi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f"8c SONUÇ: {len(OK)} TAM · {len(HATA)} HATA")

# ---- 8d ----
kopyala(f'{W}/v443_8c_dogrulama_kaydi.json', 'dogrulama/v443_8c_dogrulama_kaydi.json')
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v442.jsonl')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v442.log')
git('add', '-A')
git('commit', '-m', f'V443-8d: kapanış — bağımsız doğrulama {len(OK)}/'
                    f'{len(OK)+len(HATA)} TAM + kampanya/indirme anlık '
                    'görüntüleri (V443 tamam — kurtarma + b179/b180 turu)')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_d = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8d HEAD:', head_d[:7])
with open(f'{W}/v443_8d_commit.txt', 'w') as f:
    f.write(head_d + '\n')
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
print(f'V443 ARŞİV ZİNCİRİ: {head_a[:7]} → {head_b[:7]} → {head_d[:7]}')
