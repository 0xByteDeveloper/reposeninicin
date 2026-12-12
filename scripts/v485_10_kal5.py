#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V485-10: deney kal5 — stealth=acik kalkan (VEH-only) + iplik-yüklemeli dump_host."""
import sys, os, time, base64, hashlib, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
DZ = f'{KOK}\\__dz'
YEREL = '/home/z/my-project/work'
ZIPL = f'{YEREL}/deploy485b.zip'

BAT = r"""@echo off
setlocal
set T=C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools
cd /d %T%
powershell -NoProfile -Command "(Get-Content %T%\kalkan.cfg) -replace 'stealth=kapali','stealth=acik' -replace 'kara_esik=.','kara_esik=9999' | Set-Content %T%\kalkan.cfg"
echo [%time%] cfg:
type %T%\kalkan.cfg
echo [%time%] temizlik
taskkill /f /im dump_host.exe >nul 2>&1
taskkill /f /im dump_host2.exe >nul 2>&1
del /q sdump_*.bin >nul 2>&1
del /q dl_*.txt >nul 2>&1
echo [%time%] yukleyici (iplik-yukleme, --gecik 6000)
start "" bin\dump_host.exe --gecik 6000 dlls\Singularity.vmp.dll kal7
echo [%time%] kalkan (VEH-only, stealth=acik)
bin\zbx_inject.exe --exe dump_host.exe --bekle 3000 bin\kalkan.dll
echo [%time%] 135 sn gozlem
timeout /t 135 /nobreak >nul
echo [%time%] dl log:
type dl_kal7.txt 2>nul
echo [%time%] snapshot listesi
dir /b sdump_*.bin 2>nul
tasklist | findstr /i dump_host
echo BITTI
"""

os.makedirs(f'{YEREL}/bat485', exist_ok=True)
open(f'{YEREL}/bat485/deney_v485.bat', 'w', newline='\r\n').write(BAT)

if os.path.exists(ZIPL):
    os.remove(ZIPL)
with zipfile.ZipFile(ZIPL, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(f'{YEREL}/tools_bin/dump_host.exe', 'bin/dump_host.exe')
    z.write(f'{YEREL}/tools_bin/dump_host2.exe', 'bin/dump_host2.exe')
    z.write(f'{YEREL}/bat485/deney_v485.bat', 'bat/deney_v485.bat')

ham = open(ZIPL, 'rb').read()
sha = hashlib.sha256(ham).hexdigest()
print(f'deploy485b.zip: {len(ham):,}B sha={sha[:16]}')

k = Kopru(bekle=170)
k.ac()
def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

def yaz(path, veri, deneme=5):
    for d in range(deneme):
        r = k.cagri('fs.write', {'path': path, 'b64': base64.b64encode(veri).decode()}, 45)
        if r.get('ret', {}).get('bytes') == len(veri):
            return True
        time.sleep(3)
    return False

PARCA = 100000
hs = [ham[i:i+PARCA] for i in range(0, len(ham), PARCA)]
tamam = all(yaz(f'{DZ}\\e485c_{i:04d}.bin', p) for i, p in enumerate(hs))
print('parçalar:', 'OK' if tamam else 'YOK')
birlesim = ' + '.join(f'"{DZ}\\e485c_{i:04d}.bin"' for i in range(len(hs)))
sh(f'copy /b {birlesim} "{DZ}\\deploy485b.zip" /y', 40)
o2, _ = sh(f'certutil -hashfile "{DZ}\\deploy485b.zip" SHA256', 30)
print('zip doğrulama:', 'OK' if sha[:32].lower() in o2.lower() else 'HATA ' + o2[:80])
if sha[:32].lower() not in o2.lower():
    k.kapat(); sys.exit(1)
sh('taskkill /f /im dump_host.exe & taskkill /f /im dump_host2.exe', 20)
time.sleep(2)
o3, _ = sh(f'powershell -NoProfile -Command "Expand-Archive -Force \'{DZ}\\deploy485b.zip\' \'{KOK}\\\'"', 60)
print('genişlet:', o3.strip()[:120] or 'OK')
lok = hashlib.sha256(open(f'{YEREL}/tools_bin/dump_host.exe','rb').read()).hexdigest()
ov, _ = sh(f'certutil -hashfile "{KOK}\\bin\\dump_host.exe" SHA256', 30)
print('yeni dump_host yerleşti:', 'OK' if lok[:32].lower() in ov.lower() else 'HATA — eski sürüm duruyor')

print('--- deney kal7 başlıyor')
o5, _ = sh(f'cmd /c "{KOK}\\bat\\deney_v485.bat"', 175)
print(o5[-2500:])
k.kapat()

import base64 as b64mod
os.makedirs('/home/z/my-project/scripts/v485_sdumps', exist_ok=True)
k2 = Kopru(bekle=90); k2.ac()
r2 = k2.cagri('fs.ls', {'path': KOK}, 20)
for e2 in (r2.get('ret', {}).get('entries') or []):
    n = e2.get('name', '')
    if n.startswith('sdump_') or n.startswith('dl_'):
        rr = k2.cagri('fs.read', {'path': f'{KOK}\\{n}'}, 60)
        b = rr.get('ret', {}).get('b64')
        if b:
            veri = b64mod.b64decode(b)
            open(f'/home/z/my-project/scripts/v485_sdumps/{n}', 'wb').write(veri)
            print('[getirildi]', n, len(veri))
k2.kapat()
print('bitti')
