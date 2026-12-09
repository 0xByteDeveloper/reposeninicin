#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V442-0: SANDBOX GERİ-DÖNÜŞÜM KURTARMASI (V433-0 protokolünün V442 uyarlaması).

Sandbox geri-dönüşümü (8 Ara 23:22) şu kayıplara yol açtı:
  - work/binaries/ (4 DLL) — GitHub arşivinde PARTIAL_REVERSED/ altında
  - scripts/v373_diff.py + 5 bağımlılık modülü — DEEPSCAN/emulator/ (V429 kopyası)
  - scripts/v430-v435 + v416-v418 kampanya scriptleri — betikler/, v416/, v417/
  - work/.gh_token — kullanıcı tarafından yeniden sağlandı (yazdırılmaz)
  - SING kampanya bağımlılıkları: v414s3_* (v433_0_gerikurulum ile yeniden)
  - download/TotalGuided.md — repo kökü

Bu betik kurtarmayı yapar + sha256 kaydı tutar (V442-8c doğrulaması için).
KAYNAK: /tmp/kurtarma/repo (github.com/0xByteDeveloper/reposeninicin tam klon).
"""
import hashlib
import json
import os
import shutil
import time

R = '/tmp/kurtarma/repo'
P = '/home/z/my-project'
S = f'{P}/scripts'
W = f'{P}/work/v393'
t0 = time.time()
KAYIT = {'tur': 'V442-0 geri kurulum', 'kaynak': 'reposeninicin tam klon',
         'kopyalar': {}, 'eksik': []}


def kopyala(src, dst, zorla=False):
    if not os.path.exists(src):
        KAYIT['eksik'].append(src)
        print(f'  EKSİK: {src}')
        return False
    if os.path.exists(dst) and not zorla:
        boyut_esit = os.path.getsize(src) == os.path.getsize(dst)
        if boyut_esit:
            KAYIT['kopyalar'][dst] = 'zaten-yerinde'
            return True
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    h = hashlib.sha256(open(src, 'rb').read()).hexdigest()
    KAYIT['kopyalar'][dst] = h
    print(f'  + {os.path.relpath(dst, P)} ({os.path.getsize(src):,} B)')
    return True


print('1) DLL ikili dosyaları (work/binaries/)')
kopyala(f'{R}/PARTIAL_REVERSED/orijinal/metin2-mobware-v3.dll',
        f'{P}/work/binaries/metin2-mobware-v3.dll')
kopyala(f'{R}/PARTIAL_REVERSED/metin2-mobware-v3.UNPACKED.dll',
        f'{P}/work/binaries/metin2-mobware-v3.UNPACKED.dll')
kopyala(f'{R}/PARTIAL_REVERSED/orijinal/Singularity_final.dll',
        f'{P}/work/binaries/Singularity_final.dll')
kopyala(f'{R}/PARTIAL_REVERSED/Singularity_final.UNPACKED.dll',
        f'{P}/work/binaries/Singularity_final.UNPACKED.dll')

print('2) Emülatör çekirdeği (DEEPSCAN/emulator — V429 arşiv kopyası)')
for f in ('v373_diff.py', 'v369_gercek_dunya.py', 'v372_ntdll_win7.py',
          'v372_istisna.py', 'v367_kzincir.py', 'v367b_fake_modules.py'):
    kopyala(f'{R}/DEEPSCAN/emulator/{f}', f'{S}/{f}')

print('3) SING kampanya zinciri (v418_2c → v417_2a → v416_2b → v414s3)')
kopyala(f'{R}/betikler/v418_2c_sing_ucbayt.py', f'{S}/v418_2c_sing_ucbayt.py')
kopyala(f'{R}/v417/v417_2a_sing_tekbayt.py', f'{S}/v417_2a_sing_tekbayt.py')
kopyala(f'{R}/v416/v416_2b_sing_motoru.py', f'{S}/v416_2b_sing_motoru.py')
kopyala(f'{R}/v416/cikti/v416_2c_sing_etki_haritasi.json',
        f'{W}/v416_2c_sing_etki_haritasi.json')
kopyala(f'{R}/betikler/v433_0_gerikurulum.py', f'{S}/v433_0_gerikurulum.py')

print('4) v427u2 kaynak izleri (v414s3 geri kurulumu için)')
for f in ('v427u2_tamiz.txt.gz', 'v427u2_keylog.json',
          'v427u2_olay_okuma.json'):
    kopyala(f'{R}/ham_veri/v393/{f}', f'{W}/{f}')

print('5) v430-v435 betikleri + araçlar (tarihsel süreklilik)')
import glob
for f in sorted(glob.glob(f'{R}/betikler/v43[0-5]_*.py') +
                glob.glob(f'{R}/betikler/v43[0-5]_*.sh')):
    kopyala(f, f"{S}/{os.path.basename(f)}")
kopyala(f'{R}/araclar/yandex_indir.py', f'{S}/yandex_indir.py')

print('6) Teslimat tamamlayıcısı')
kopyala(f'{R}/TotalGuided.md', f'{P}/download/TotalGuided.md')

# v373_diff.py sürüm kimliği (V429 arşiv kopyası — yerel kayıp öncesi son arşiv)
h = hashlib.sha256(open(f'{S}/v373_diff.py', 'rb').read()).hexdigest()
KAYIT['v373_diff_sha256'] = h
KAYIT['v373_diff_kaynak'] = 'DEEPSCAN/emulator (commit ca6a885 / V429-8b)'
print(f"v373_diff.py sha256: {h[:16]}…")

# DLL bütünlük çaprazları (PARTIAL_REVERSED = tek kaynak, iki konumda aynı)
for ad in ('metin2-mobware-v3.dll', 'metin2-mobware-v3.UNPACKED.dll'):
    b = hashlib.sha256(open(f'{P}/work/binaries/{ad}', 'rb').read()).hexdigest()
    KAYIT[f'sha_{ad}'] = b
    print(f'{ad}: {b[:16]}…')

KAYIT['eksik_sayi'] = len(KAYIT['eksik'])
KAYIT['sure_sn'] = round(time.time() - t0, 1)
json.dump(KAYIT, open(f'{W}/v442_0_geri_kurulum.json', 'w'),
          indent=1, ensure_ascii=False)
print(f"\nGERİ KURULUM: {len(KAYIT['kopyalar'])} dosya · "
      f"{KAYIT['eksik_sayi']} eksik · {KAYIT['sure_sn']} sn")
print('NOT: v414s3_* dosyaları v433_0_gerikurulum.py ile SONRAKI adımda '
      'yeniden üretilir (determinizm temelli).')
