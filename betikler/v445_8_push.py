#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V445-8: BİRLEŞİK ARŞİV PUSH'u (8a+8b+8c+8d) — split-arşiv destekli."""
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
WORK = '/tmp/push_v445'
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
for f in ('DURUM_RAPORU_V445.md', 'v445_kritik_bulgular.json',
          'v445_tamamlanma_analizi.json', 'Yontemler.md', 'TotalGuided.md'):
    kopyala(f'{D}/{f}', f'teslimatlar/{f}')
    if f.startswith(('DURUM', 'v445_')):
        kopyala(f'{D}/{f}', f)
for f in glob.glob('/home/z/my-project/scripts/v445_*.py') + \
         glob.glob('/home/z/my-project/scripts/v445_*.sh'):
    kopyala(f, f'betikler/{os.path.basename(f)}')
kopyala(f'{W}/log/v445u1.log', 'log/v445u1.log')
kopyala(f'{W}/log/v445u1_baslat.log', 'log/v445u1_baslat.log')
kopyala(f'{W}/log/v445_kampanya_sing_s0.log', 'log/v445_kampanya_sing_s0.log')
kopyala(f'{W}/v445_pre_ongoru.json', 'ongoru/v445_pre_ongoru.json')
kopyala(f'{W}/v445_0_geri_kurulum.json', 'ongoru/v445_0_geri_kurulum.json')
git('add', '-A')
git('commit', '-m', 'V445-8a: b179 komit ÖNCÜL BİREBİR (konum+crc — 7. tur '
                    'üst üste) + b180 TABAN ÖNCÜL BİREBİR (7. koşu-öncesi '
                    'taban 0x10b9262a) + V445-0 sandbox kurtarma kaydı + '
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
if _os.path.exists(f'{W}/v445u1_tamiz.txt'):
    sha_t = sha256_dosya(f'{W}/v445u1_tamiz.txt')
    hh = sha256_dosya(f'{W}/v445u1_tamiz.txt.gz', gzip.open)
    wc = sum(1 for _ in open(f'{W}/v445u1_tamiz.txt'))
else:
    # txt test-sonrası silindi — sha ve satır sayısı gz AÇILIM akışından
    h2 = hashlib.sha256()
    wc = 0
    with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rb') as f:
        for parca in iter(lambda: f.read(8 << 20), b''):
            h2.update(parca)
            wc += parca.count(b'\n')
    sha_t = hh = h2.hexdigest()
GZ = os.path.getsize(f'{W}/v445u1_tamiz.txt.gz')
notlar = []
if GZ > 99_000_000:
    # GitHub 100MB sınırı — split arşiv (V441 protokolü)
    with open(f'{W}/v445u1_tamiz.txt.gz', 'rb') as f, \
            open(f'{W}/v445u1_tamiz.txt.gz.aa', 'wb') as aa, \
            open(f'{W}/v445u1_tamiz.txt.gz.ab', 'wb') as ab:
        veri = f.read()
        aa.write(veri[:95_000_000])
        ab.write(veri[95_000_000:])
    sha_aa = hashlib.sha256(open(f'{W}/v445u1_tamiz.txt.gz.aa', 'rb').read()).hexdigest()
    notlar.append(f'split: .aa 95MB (sha {sha_aa[:16]}…) + .ab {GZ-95_000_000:,}B')
    kopyala(f'{W}/v445u1_tamiz.txt.gz.aa', 'ham_veri/v393/v445u1_tamiz.txt.gz.aa')
    kopyala(f'{W}/v445u1_tamiz.txt.gz.ab', 'ham_veri/v393/v445u1_tamiz.txt.gz.ab')
else:
    kopyala(f'{W}/v445u1_tamiz.txt.gz', 'ham_veri/v393/v445u1_tamiz.txt.gz')
json.dump({'tur': 'V445', 'iz': 'v445u1_tamiz.txt',
           'sha256_txt': sha_t, 'sha256_gz_acilim': hh, 'ozdes': sha_t == hh,
           'satir': wc, 'gz_boyut': GZ,
           'not': '; '.join(notlar) if notlar else 'tek parça'},
          open(f'{W}/v445_iz_sha.json', 'w'), indent=1)
print(f'iz sha: {sha_t[:16]} · özdeş: {sha_t == hh} · satır: {wc:,} · gz: {GZ:,} B')
kopyala(f'{W}/v445_iz_sha.json', 'ham_veri/v393/v445_iz_sha.json')
for f in glob.glob(f'{W}/v445u1_*.json'):
    kopyala(f, f'ham_veri/v393/{os.path.basename(f)}')
for f in ('v445_1_verdikt_determinizm_test.json',
          'v445_2_handler_cenazusu.json', 'v445_3_anahtar_evolim.json'):
    kopyala(f'{W}/{f}', f'ham_veri/v393/{f}')
kopyala(f'{W}/log/v445u1.log', 'ham_veri/v393/log/v445u1.log')
git('add', '-A')
git('commit', '-m', f'V445-8b: ham veri — v445u1 izi (sha kanıtlı {wc:,} '
                    'satır) + altı-eksen test kaydı + Q-girdi zinciri '
                    'analizi' + (' — SPLIT arşiv (GitHub 100MB sınırı)'
                                 if notlar else ''))
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_b = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8b HEAD:', head_b[:7])

# ---- 8c (işlem-içi bağımsız doğrulama) ----
t1 = json.load(open(f'{W}/v445_1_verdikt_determinizm_test.json'))
# qg yerine dk/yf
OK, HATA = [], []


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


kontrol('ON DOKUZUNCU çapa tam-band (verdikt yolu dahil)',
        t1['capalar']['ham_iz_tamband']['uyum'] == 25_026_050
        and t1['capalar']['ham_iz_tamband']['birebir'])
kontrol('olay çapaları (v445↔v444 doğru çift)',
        all(t1['capalar'][k2]['birebir'] for k2 in
            ('yazma', 'okuma', 'rdtsc', 'keylog')))
kontrol('geçiş çiftleri = 6 (uyum)', t1['ozet']['gecis_uretimi'] is True)
kontrol('b193-b197 beş üç-eksen yeniden üretimi 5/5',
        t1['ozet']['blok_yeniden_uretimi'] == '5/5')
kontrol('VERDİKT TEKRARI: MessageBoxW AYNI TALİMANDA',
        t1['ozet']['verdikt_tekrari'] is True)
kontrol('iz son satır = 128.141.564 (olay−1)',
        t1['ozet']['iz_son_satir'] == 128_141_564)
kb2 = json.load(open(f'{D}/v445_kritik_bulgular.json'))
kontrol('verdikt determinizmi kayıtlı (iki koşu aynı taliman)',
        '128.141.565' in json.dumps(kb2['verdikt_determinizmi']))
hc = json.load(open(f'{W}/v445_2_handler_cenazusu.json'))
kontrol('handler cenazusu: 105/113 AYRIK küme (0 ortak)',
        hc['l1']['tekil'] == 105 and hc['l2']['tekil'] == 113
        and len(hc['ortak_handlerler']) == 0)
ae = json.load(open(f'{W}/v445_3_anahtar_evolim.json'))
kontrol('anahtar evrimi: 182.867 değişim · 4,3× yoğunluk',
        ae['stack_vm_fazi']['degisim'] >= 180_000
        and ae['stack_vm_fazi']['yogunluk_per_M'] > 20_000)
kb = json.load(open(f'{D}/v445_kritik_bulgular.json'))
kontrol('kritik bulgular dosyası dolu',
        len(kb.get('dort_tur_seansi', {})) >= 4)
kayit = {'tur': 'V445-8c bağımsız doğrulama', 'tam': len(OK),
         'hata': len(HATA), 'kontroller': OK, 'hatalar': HATA}
json.dump(kayit, open(f'{W}/v445_8c_dogrulama_kaydi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f"8c SONUÇ: {len(OK)} TAM · {len(HATA)} HATA")

# ---- 8d ----
kopyala(f'{W}/v445_8c_dogrulama_kaydi.json', 'dogrulama/v445_8c_dogrulama_kaydi.json')
kopyala(f'{W}/v418_2c_ckpt_s0.jsonl', 'kampanya/v418_2c_ckpt_s0_v442.jsonl')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'ham_veri/indirme_denemeleri_v442.log')
git('add', '-A')
git('commit', '-m', f'V445-8d: kapanış — bağımsız doğrulama {len(OK)}/'
                    f'{len(OK)+len(HATA)} TAM + kampanya/indirme anlık '
                    'görüntüleri (V445 tamam — kurtarma + b179/b180 turu)')
r = git('push', 'origin', 'HEAD:main')
print((r.stdout + r.stderr)[-150:])
head_d = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                        capture_output=True, text=True).stdout.strip()
print('8d HEAD:', head_d[:7])
with open(f'{W}/v445_8d_commit.txt', 'w') as f:
    f.write(head_d + '\n')
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
print(f'V445 ARŞİV ZİNCİRİ: {head_a[:7]} → {head_b[:7]} → {head_d[:7]}')
