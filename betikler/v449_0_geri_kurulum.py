#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V449-0: SANDBOX GERİ-DÖNÜŞÜM KURTARMASI (9 Ara 12:22 geri-dönüşümü).

Kayıplar (work/ altı): work/binaries/ (4 DLL) · work/.gh_token (yeniden
yazıldı) · work/v393 v437-v448 ara çıktıları (v436-öncesi dosyalar +
v418_2c ckpt 387 satır + sing_runtime_dump.bin KURTULDU).

Geri yükleme (kaynak: /tmp/kurtarma/repo — 362c269'a kadar tam klon):
  1) 4 DLL → work/binaries/ (sha256 kaydıyla)
  2) v445u1 iz split (.aa/.ab) → birleştir + sha + satır doğrulaması
     (beklenen: 9db0edf9… 25.026.050 satır — V445-8b kaydı)
  3) v445u1 olay JSON'ları (olay_yazma kritik: V449-2 tur yazım analizi)
  4) v448 ara çıktıları (tur_veri_akisi, degisken_cekirdek, yuruyus_dispatch,
     v448s1 oku-pencere) → V448 raporu + V449 girdisi
  5) emülatör çekirdeği sha çaprazı (yerel kopya == DEEPSCAN arşiv kopyası mı)
"""
import glob
import gzip
import hashlib
import json
import os
import shutil
import time

R = '/tmp/kurtarma/repo'
P = '/home/z/my-project'
W = f'{P}/work/v393'
t0 = time.time()
KAYIT = {'tur': 'V449-0 geri kurulum', 'kaynak_commit': '362c269',
         'kopyalar': {}, 'sha_check': {}, 'eksik': []}


def sha256(yol):
    return hashlib.sha256(open(yol, 'rb').read()).hexdigest()


def kopyala(src, dst):
    if not os.path.exists(src):
        KAYIT['eksik'].append(src)
        print(f'  EKSİK: {src}')
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    KAYIT['kopyalar'][dst] = sha256(src)[:16]
    print(f'  + {os.path.relpath(dst, P)} ({os.path.getsize(src):,} B)')
    return True


print('1) DLL ikili dosyaları')
for rel, ad in (('PARTIAL_REVERSED/orijinal/metin2-mobware-v3.dll',
                 'metin2-mobware-v3.dll'),
                ('PARTIAL_REVERSED/metin2-mobware-v3.UNPACKED.dll',
                 'metin2-mobware-v3.UNPACKED.dll'),
                ('PARTIAL_REVERSED/orijinal/Singularity_final.dll',
                 'Singularity_final.dll'),
                ('PARTIAL_REVERSED/Singularity_final.UNPACKED.dll',
                 'Singularity_final.UNPACKED.dll')):
    kopyala(f'{R}/{rel}', f'{P}/work/binaries/{ad}')
    KAYIT[f'sha_{ad}'] = sha256(f'{P}/work/binaries/{ad}')

print('2) v445u1 iz birleştirme + sha doğrulama')
gz = f'{W}/v445u1_tamiz.txt.gz'
BEKLENEN_SHA = '9db0edf9716186a92f679d2d6c1f46010dad1966c3f425ceb51b52b06bb83f4f'
BEKLENEN_SATIR = 25026050
with open(gz, 'wb') as cik:
    for parca in (f'{R}/ham_veri/v393/v445u1_tamiz.txt.gz.aa',
                  f'{R}/ham_veri/v393/v445u1_tamiz.txt.gz.ab'):
        with open(parca, 'rb') as p:
            shutil.copyfileobj(p, cik, 1024 * 1024)
h = sha256(gz)
n = sum(1 for _ in gzip.open(gz, 'rt', errors='replace'))
ok = (h == BEKLENEN_SHA) and (n == BEKLENEN_SATIR)
KAYIT['sha_check']['v445u1'] = {
    'sha256_gz': h, 'beklenen': BEKLENEN_SHA, 'sha_dogru': h == BEKLENEN_SHA,
    'satir': n, 'satir_dogru': n == BEKLENEN_SATIR}
print(f'  v445u1: {os.path.getsize(gz):,} B · sha '
      f'{"TAM" if h == BEKLENEN_SHA else "FARKLI!"} · satır {n:,} '
      f'{"TAM" if n == BEKLENEN_SATIR else "FARKLI!"}')
if not ok:
    KAYIT['eksik'].append('v445u1: sha/satır uyuşmazlığı — DUR')

print('3) v445u1 olay JSON\'ları')
for ad in ('v445u1_olay_yazma.json', 'v445u1_olay_okuma.json',
           'v445u1_keylog.json', 'v445u1_api_insn.json',
           'v445u1_snap_idx.json', 'v445u1_rdtsc.json', 'v445u1_ozet.json',
           'v445u1_blob_sira.json', 'v445u1_canli.json',
           'v445u1_sayfa_okuma.json', 'v445u1_son_okuma.json',
           'v445u1_son_yazma.json'):
    kopyala(f'{R}/ham_veri/v393/{ad}', f'{W}/{ad}')

print('4) v448 ara çıktıları (V448 raporu + V449 girdisi)')
for ad in ('v448_1_tur_veri_akisi.json', 'v448_1b_tur_degisken_cekirdek.json',
           'v448_2_yuruyus_dispatch.json', 'v448s1_oku_pencere.json',
           'v448s1_ozet.json', 'v448_8c_dogrulama.json',
           'v448_8d_kapanis.json'):
    kopyala(f'{R}/ham_veri/v393/{ad}', f'{W}/{ad}')

print('5) emülatör çekirdeği sha çaprazı (yerel == arşiv?)')
for f in ('v373_diff.py', 'v369_gercek_dunya.py', 'v372_ntdll_win7.py',
          'v372_istisna.py', 'v367_kzincir.py', 'v367b_fake_modules.py'):
    yerel = f'{P}/scripts/{f}'
    arsiv = f'{R}/DEEPSCAN/emulator/{f}'
    if os.path.exists(yerel) and os.path.exists(arsiv):
        ayni = sha256(yerel) == sha256(arsiv)
        KAYIT['sha_check'][f] = 'yerel==arsiv' if ayni else 'FARKLI — arşiv kopyalanır'
        if not ayni:
            kopyala(arsiv, yerel)
        print(f'  {f}: {"özdeş" if ayni else "FARKLI → arşivden düzeltildi"}')
    else:
        kopyala(arsiv, yerel)

print('6) yerelde kurtulan varlıkların teyidi')
for ad in ('v418_2c_ckpt_s0.jsonl', 'sing_runtime_dump.bin'):
    yol = f'{W}/{ad}'
    if os.path.exists(yol):
        KAYIT['kurtulan'] = KAYIT.get('kurtulan', {})
        KAYIT['kurtulan'][ad] = {'boyut': os.path.getsize(yol),
                                 'sha256': sha256(yol)[:16]}
        print(f'  ~ {ad} yerinde ({os.path.getsize(yol):,} B)')

KAYIT['toplam_kopya'] = len(KAYIT['kopyalar'])
KAYIT['eksik_sayi'] = len(KAYIT['eksik'])
KAYIT['sure_sn'] = round(time.time() - t0, 1)
json.dump(KAYIT, open(f'{W}/v449_0_geri_kurulum.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"\nGERİ KURULUM: {KAYIT['toplam_kopya']} kopya · "
      f"{KAYIT['eksik_sayi']} eksik · {KAYIT['sure_sn']} sn")
if KAYIT['eksik']:
    for e in KAYIT['eksik']:
        print('  HATA:', e)
