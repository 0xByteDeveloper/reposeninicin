#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V485-11: deney kal8 — D3D9 host (d3dx_host) + kalkan + Singularity + harici izleyici."""
import sys, os, time, base64, hashlib, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
DZ = f'{KOK}\\__dz'
YEREL = '/home/z/my-project/work'
ZIPL = f'{YEREL}/deploy485c.zip'

BAT = r"""@echo off
setlocal
set T=C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools
cd /d %T%
powershell -NoProfile -Command "(Get-Content %T%\kalkan.cfg) -replace 'kara_esik=.','kara_esik=9999' -replace 'stealth=kapali','stealth=acik' | Set-Content %T%\kalkan.cfg"
echo [%time%] temizlik
taskkill /f /im d3dx_host.exe >nul 2>&1
taskkill /f /im dump_host2.exe >nul 2>&1
del /q sdump_*.bin >nul 2>&1
del /q logs\host_*.log >nul 2>&1
del /q logs\kalkan_*.log >nul 2>&1
echo [%time%] d3dx_host baslat (5 sn isinma)
start "" bin\d3dx_host.exe
timeout /t 5 /nobreak >nul
echo [%time%] kalkan enjekte
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 3000 bin\kalkan.dll
echo [%time%] Singularity enjekte
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 3000 dlls\Singularity.vmp.dll
echo [%time%] izleyici baslat
start "" bin\dump_host2.exe d3dx_host.exe Singularity kal8
echo [%time%] 190 sn gozlem
timeout /t 190 /nobreak >nul
echo [%time%] izleyici logu:
type sdump_log_kal8.txt 2>nul
echo [%time%] snapshot listesi
dir /b sdump_*.bin 2>nul
tasklist | findstr /i "d3dx_host dump_host2"
echo [%time%] host logu (kuyruk)
powershell -NoProfile -Command "Get-Content %T%\logs\host_*.log -Tail 5"
echo BITTI
"""

os.makedirs(f'{YEREL}/bat485', exist_ok=True)
open(f'{YEREL}/bat485/deney_v485.bat', 'w', newline='\r\n').write(BAT)

if os.path.exists(ZIPL):
    os.remove(ZIPL)
with zipfile.ZipFile(ZIPL, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(f'{YEREL}/tools_bin/dump_host2.exe', 'bin/dump_host2.exe')
    z.write(f'{YEREL}/bat485/deney_v485.bat', 'bat/deney_v485.bat')

ham = open(ZIPL, 'rb').read()
sha = hashlib.sha256(ham).hexdigest()
k = Kopru(bekle=230)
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
tamam = all(yaz(f'{DZ}\\e485d_{i:04d}.bin', p) for i, p in enumerate(hs))
print('parçalar:', 'OK' if tamam else 'YOK')
birlesim = ' + '.join(f'"{DZ}\\e485d_{i:04d}.bin"' for i in range(len(hs)))
sh(f'copy /b {birlesim} "{DZ}\\deploy485c.zip" /y', 40)
o2, _ = sh(f'certutil -hashfile "{DZ}\\deploy485c.zip" SHA256', 30)
print('zip doğrulama:', 'OK' if sha[:32].lower() in o2.lower() else 'HATA')
sh('taskkill /f /im dump_host2.exe', 15)
time.sleep(1)
sh(f'powershell -NoProfile -Command "Expand-Archive -Force \'{DZ}\\deploy485c.zip\' \'{KOK}\\\'"', 60)
print('genişlet OK')

print('--- deney kal8 başlıyor')
o5, _ = sh(f'cmd /c "{KOK}\\bat\\deney_v485.bat"', 235)
print(o5[-3000:])
k.kapat()

import base64 as b64mod
os.makedirs('/home/z/my-project/scripts/v485_sdumps', exist_ok=True)
k2 = Kopru(bekle=120); k2.ac()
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
