#!/usr/bin/env python3
"""V482-6: VM'ye tools paketini kur — parcali fs.write + birlestir + dogrula.

Yerel: work/deploy.zip  (bin/ dlls/ bat/ icerigi)
VM   : C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools\\__dz\\pNNNN.bin
        -> copy /b -> deploy.zip -> SHA256 karsilastir -> Expand-Archive -> hash tum dosyalar
"""
import sys, os, json, base64, hashlib, zipfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
TOOLS = f'{KOK}\\tools'
DZ = f'{TOOLS}\\__dz'
KAYNAK = '/home/z/my-project/work'
ZIPL = f'{KAYNAK}/deploy.zip'

# ---------- 0. bat dosyalari ----------
BAT_YALIN = """@echo off
setlocal enableextensions
set KOK=%~dp0..
echo === ZBX V482 deney: YALIN kontrol grubu (kalkansiz, dogal davranis) ===
del /q "%KOK%\\logs\\*.log" 2>nul
start "" "%KOK%\\bin\\d3dx_host.exe"
echo host baslatildi — 5 sn isinma...
timeout /t 5 /nobreak >nul
"%KOK%\\bin\\zbx_inject.exe" --exe d3dx_host.exe --bekle 2000 "%KOK%\\dlls\\Singularity_final.UNPACKED.dll" "%KOK%\\dlls\\metin2-mobware-v3.UNPACKED.dll"
echo 40 sn gozlem...
timeout /t 40 /nobreak >nul
tasklist | findstr /i "d3dx_host"
echo === YALIN deney bitti — logs klasorune bak ===
"""

BAT_TAM = """@echo off
setlocal enableextensions
set KOK=%~dp0..
set ZBX_KALKAN=%KOK%\\dlls\\Singularity_final.UNPACKED.dll;%KOK%\\dlls\\metin2-mobware-v3.UNPACKED.dll
echo === ZBX V482 deney: KALKANLI grup (anti-kapanis + telemetri) ===
del /q "%KOK%\\logs\\*.log" 2>nul
start "" "%KOK%\\bin\\d3dx_host.exe"
echo host baslatildi — 5 sn isinma (ZBX_KALKAN env ile)...
timeout /t 5 /nobreak >nul
"%KOK%\\bin\\zbx_inject.exe" --exe d3dx_host.exe "%KOK%\\bin\\kalkan.dll"
echo kalkan yerlesti — hedefleri kalkan yukleyecek, 60 sn gozlem...
timeout /t 60 /nobreak >nul
tasklist | findstr /i "d3dx_host"
echo === KALKANLI deney bitti ===
"""

os.makedirs(f'{KAYNAK}/bat', exist_ok=True)
open(f'{KAYNAK}/bat/kosu_yalin.bat', 'w', newline='\r\n').write(BAT_YALIN)
open(f'{KAYNAK}/bat/kosu_tam.bat', 'w', newline='\r\n').write(BAT_TAM)

# ---------- 1. zip ----------
DOSYALAR = {
    'bin/d3dx_host.exe': f'{KAYNAK}/tools_bin/d3dx_host.exe',
    'bin/zbx_inject.exe': f'{KAYNAK}/tools_bin/zbx_inject.exe',
    'bin/kalkan.dll': f'{KAYNAK}/tools_bin/kalkan.dll',
    'dlls/Singularity_final.UNPACKED.dll': '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll',
    'dlls/metin2-mobware-v3.UNPACKED.dll': '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
    'dlls/Singularity.vmp.dll': '/home/z/my-project/work/binaries/Singularity.vmp.dll',
    'dlls/metin2-mobware-v3.dll': '/home/z/my-project/work/binaries/metin2-mobware-v3.dll',
    'bat/kosu_yalin.bat': f'{KAYNAK}/bat/kosu_yalin.bat',
    'bat/kosu_tam.bat': f'{KAYNAK}/bat/kosu_tam.bat',
}
if os.path.exists(ZIPL):
    os.remove(ZIPL) if False else None   # bir kez kurulan zip degismez (parca oz-devir uyumu)
lokal_hash = {}
for ad, yol in DOSYALAR.items():
    lokal_hash[ad] = hashlib.sha256(open(yol, 'rb').read()).hexdigest()
if not os.path.exists(ZIPL):
    with zipfile.ZipFile(ZIPL, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for ad, yol in DOSYALAR.items():
            z.write(yol, ad)
    print('[zip] kuruldu')
else:
    print('[zip] mevcut kullaniliyor (oz-devir uyumu)')
zb = os.path.getsize(ZIPL)
print(f'[zip] {zb:,} bayt ({len(DOSYALAR)} dosya)')
zip_sha = hashlib.sha256(open(ZIPL, 'rb').read()).hexdigest()

k = Kopru(bekle=45)
k.ac()

def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

# ---------- 2. __dz klasoru (mevcut parcalara DOKUNMA) ----------
sh(f'md "{DZ}" 2>nul')

# ---------- 3. parca boyutu sinavi ----------
ham = open(ZIPL, 'rb').read()
PARCA = 131072   # sabit: 384/256KB duragan degil; 128KB stabil — oz-devir parca uyumu

# ---------- 4. parcalari yaz (oz-devir + yeniden deneme + yarim-parca) ----------
def yaz(path, veri, deneme=4):
    """fs.write + dogrulama; basarisizsa None"""
    for d in range(deneme):
        r = k.cagri('fs.write', {'path': path,
                                 'b64': base64.b64encode(veri).decode()}, 45)
        ret = r.get('ret', {})
        if ret.get('bytes') == len(veri):
            return True
        time.sleep(2 + d)
    return False

# mevcut parcalari listele (oz-devir)
r = k.cagri('fs.ls', {'path': DZ}, 20)
mevcut = {}
for e in (r.get('ret', {}).get('entries') or []):
    ad = e.get('name', '')
    taban = ad[:-4] if ad.endswith('.bin') else ''
    # yalnizca tam parcalar (p0024); yarimlar (p0024a/b) haric — taban tamamiyle rakam olmali
    if taban and taban[0] == 'p' and taban[1:].isdigit():
        mevcut[taban] = e.get('size', -1)

n = (zb + PARCA - 1) // PARCA
print(f'[deploy] {n} parca (parca={PARCA}, oz-devir: {len(mevcut)} var)')
t0 = time.time()
birlesim_list, hatali = [], []
for i in range(n):
    etiket = f'p{i:04d}'
    parca = ham[i * PARCA:(i + 1) * PARCA]
    if mevcut.get(etiket) == len(parca):
        birlesim_list.append(f'"{DZ}\\{etiket}.bin"')
        continue
    if yaz(f'{DZ}\\{etiket}.bin', parca):
        birlesim_list.append(f'"{DZ}\\{etiket}.bin"')
    else:
        print(f'  parca {i} tam boyutta basarisiz — yarimparca deneniyor')
        orta = len(parca) // 2
        okA = yaz(f'{DZ}\\{etiket}a.bin', parca[:orta])
        okB = yaz(f'{DZ}\\{etiket}b.bin', parca[orta:])
        if okA and okB:
            birlesim_list.append(f'"{DZ}\\{etiket}a.bin"+"{DZ}\\{etiket}b.bin"')
        else:
            hatali.append(i)
    if (i + 1) % 10 == 0:
        print(f'  {i+1}/{n} ({time.time()-t0:.0f}s)')
if hatali:
    print(f'!! yazilamayan parcalar: {hatali}'); k.kapat(); sys.exit(1)

# ---------- 5. birlestir + hash ----------
# cmd.exe 8191 karakter siniri: 304 parca yolu tek copy /b'ye sigmaz —
# 100'erli gruplar halinde SONUC dosyasina ekleme yapilir
hedef_zip = f'{DZ}\\deploy.zip'
sh(f'del /q "{hedef_zip}" 2>nul')
print(f'[birlestir] {len(birlesim_list)} parca, 100\'erli gruplarla')
basarili = True
grup = []
for i, p in enumerate(birlesim_list):
    grup.append(p)
    if len(grup) == 100 or i == len(birlesim_list) - 1:
        kaynak = '+'.join(grup) if i < 100 else f'"{hedef_zip}"+' + '+'.join(grup)
        cik, kod = sh(f'copy /b {kaynak} "{hedef_zip}" >nul', 120)
        if kod != 0:
            print(f'  birlestirme grubu HATA (kod={kod}) — grup sonunda: {grup[-1]}')
            basarili = False
        grup = []
cik, _ = sh(f'dir "{hedef_zip}"', 60)
print('[birlestir]', ' '.join(cik.split())[-90:])

cik, _ = sh(f'certutil -hashfile "{hedef_zip}" SHA256 | findstr /v "hash"', 60)
vm_zip_sha = cik.strip().splitlines()[0].strip().upper() if cik else '?'
lokal_up = zip_sha.upper()
print(f'[zip sha] lokal={lokal_up[:20]}... vm={vm_zip_sha[:20]}...')
tam_zip = vm_zip_sha.startswith(lokal_up[:24]) or lokal_up.startswith(vm_zip_sha[:24])
print(f'[zip sha] eslesti={tam_zip}')

# ---------- 6. ac + tum dosya hashleri ----------
# tar (bsdtar, Win10 1809+) hizli ve guvenilir; olmazsa Expand-Archive
cik, kod = sh(f'tar -xf "{hedef_zip}" -C "{TOOLS}"', 120)
if kod != 0:
    print('[tar] basarisiz — Expand-Archive deneniyor')
    sh(f'powershell -NoProfile -Command "Expand-Archive -Path \'{hedef_zip}\' -DestinationPath \'{TOOLS}\' -Force"', 120)

# temizlik YALNIZCA extract dogrulandiktan sonra (parcalar bir servettir)
cik, _ = sh(f'dir /b "{TOOLS}\\bin\\d3dx_host.exe" "{TOOLS}\\bin\\zbx_inject.exe" 2>&1', 30)
acildi = ('d3dx_host.exe' in cik) and ('zbx_inject.exe' in cik)
if acildi:
    sh(f'del /q "{DZ}\\*.bin" "{DZ}\\deploy.zip"')
    print('[temizlik] parcalar silindi (extract dogrulandi)')
else:
    print('!! EXTRACT BASARISIZ — parcalar KORUNDU, tekrar denenebilir')
cik, _ = sh(f'dir /b "{TOOLS}\\bin" "{TOOLS}\\dlls" "{TOOLS}\\bat" 2>&1', 30)
print('[acildi]', cik.strip()[:400])

rapor = {'zip': zb, 'parca': PARCA, 'parca_sayisi': n,
         'zip_sha_eslesti': bool(tam_zip), 'dosya_sha': {}}
for ad in DOSYALAR:
    vm_yol = f'{TOOLS}\\{ad.replace("/", chr(92))}'
    cik, _ = sh(f'certutil -hashfile "{vm_yol}" SHA256 | findstr /v "hash"', 45)
    vm_sha = cik.strip().splitlines()[0].strip().upper() if cik else '?'
    es = vm_sha.startswith(lokal_hash[ad][:24].upper())
    rapor['dosya_sha'][ad] = {'vm': vm_sha[:24], 'eslesti': bool(es)}
    print(f'  {ad}: {"OK" if es else "FARK " + vm_sha[:20]}')
k.kapat()

json.dump(rapor, open('/home/z/my-project/scripts/v482_6_deploy.json', 'w'), indent=1)
hata = [a for a, v in rapor['dosya_sha'].items() if not v['eslesti']]
print(f'\n=== DEPLOY {"TAMAM" if not hata and tam_zip else "SORUN: " + str(hata)} ===')
sys.exit(0 if not hata and tam_zip else 1)
