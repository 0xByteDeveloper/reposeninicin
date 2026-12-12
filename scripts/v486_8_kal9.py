#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · 8 — kal9: d3dx_host(D3D panel) + Singularity + kalkan(cikis_guard) + izleyici."""
import sys, os, time, base64, hashlib, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
DZ = f'{KOK}\\__dz'
YEREL = '/home/z/my-project/work'
ZIPL = f'{YEREL}/deploy486.zip'

BAT = r"""@echo off
setlocal
set T=C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools
cd /d %T%
powershell -NoProfile -Command "(Get-Content %T%\kalkan.cfg) -replace 'stealth=kapali','stealth=acik' -replace 'cikis_guard=kapali','cikis_guard=acik' | Set-Content %T%\kalkan.cfg"
powershell -NoProfile -Command "Add-Content %T%\kalkan.cfg 'cikis_guard=acik'"
type %T%\kalkan.cfg
echo [%time%] temizlik
taskkill /f /im d3dx_host.exe >nul 2>&1
taskkill /f /im dump_host2.exe >nul 2>&1
del /q sdump_*.bin >nul 2>&1
del /q sdump_log_*.txt >nul 2>&1
del /q logs\host_*.log >nul 2>&1
del /q logs\kalkan_*.log >nul 2>&1
echo [%time%] d3dx_host baslat (D3D9+D3D11 panel, 6 sn isinma)
start "" bin\d3dx_host.exe
timeout /t 6 /nobreak >nul
echo [%time%] Singularity enjekte (ONCE — VMP yuklemesini kalkan bozmasin)
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 3000 dlls\Singularity.vmp.dll
echo [%time%] 10 sn bekle (DllMain+init tamamlansin)
timeout /t 10 /nobreak >nul
echo [%time%] izleyici baslat
start "" bin\dump_host2.exe d3dx_host.exe Singularity kal9
echo [%time%] kalkan enjekte (cikis_guard=acik — sadece A4)
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 3000 bin\kalkan.dll
echo [%time%] 200 sn gozlem
timeout /t 200 /nobreak >nul
echo [%time%] izleyici logu:
type sdump_log_kal9.txt 2>nul
echo [%time%] snapshot listesi
dir /b sdump_*.bin 2>nul
tasklist | findstr /i "d3dx_host dump_host2"
echo [%time%] kalkan logu (kuyruk)
powershell -NoProfile -Command "Get-Content %T%\logs\kalkan_*.log -Tail 12"
echo [%time%] host logu (kuyruk)
powershell -NoProfile -Command "Get-Content %T%\logs\host_*.log -Tail 6"
echo BITTI
"""

os.makedirs(f'{YEREL}/bat486', exist_ok=True)
open(f'{YEREL}/bat486/deney_kal9.bat', 'w', newline='\r\n').write(BAT)

if os.path.exists(ZIPL):
    os.remove(ZIPL)
with zipfile.ZipFile(ZIPL, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(f'{YEREL}/tools_bin/kalkan.dll', 'bin/kalkan.dll')
    z.write(f'{YEREL}/tools_bin/dump_host2.exe', 'bin/dump_host2.exe')
    z.write(f'{YEREL}/bat486/deney_kal9.bat', 'bat/deney_kal9.bat')

ham = open(ZIPL, 'rb').read()
sha = hashlib.sha256(ham).hexdigest()
k = Kopru(bekle=280)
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

sh('taskkill /f /im d3dx_host.exe & taskkill /f /im dump_host2.exe', 20)
time.sleep(1)
PARCA = 100000
hs = [ham[i:i+PARCA] for i in range(0, len(ham), PARCA)]
tamam = all(yaz(f'{DZ}\\e486_{i:04d}.bin', p) for i, p in enumerate(hs))
print('parçalar:', 'OK' if tamam else 'YOK')
birlesim = ' + '.join(f'"{DZ}\\e486_{i:04d}.bin"' for i in range(len(hs)))
sh(f'copy /b {birlesim} "{DZ}\\deploy486.zip" /y', 40)
o2, _ = sh(f'certutil -hashfile "{DZ}\\deploy486.zip" SHA256', 30)
print('zip doğrulama:', 'OK' if sha[:32].lower() in o2.lower() else 'HATA ' + o2[:80])
sh(f'powershell -NoProfile -Command "Expand-Archive -Force \'{DZ}\\deploy486.zip\' \'{KOK}\\\'"', 60)
# kalkan.dll yerleşti mi?
lok = hashlib.sha256(open(f'{YEREL}/tools_bin/kalkan.dll', 'rb').read()).hexdigest()
ov, _ = sh(f'certutil -hashfile "{KOK}\\bin\\kalkan.dll" SHA256', 30)
print('kalkan yerleşti:', 'OK' if lok[:32].lower() in ov.lower() else 'HATA')

print('--- deney kal9 başlıyor')
o5, _ = sh(f'cmd /c "{KOK}\\bat\\deney_kal9.bat"', 285)
print(o5[-3500:])
k.kapat()

import base64 as b64mod
os.makedirs('/home/z/my-project/scripts/v486_sdumps', exist_ok=True)
k2 = Kopru(bekle=120); k2.ac()
r2 = k2.cagri('fs.ls', {'path': KOK}, 20)
for e2 in (r2.get('ret', {}).get('entries') or []):
    n = e2.get('name', '')
    if n.startswith('sdump_'):
        rr = k2.cagri('fs.read', {'path': f'{KOK}\\{n}'}, 60)
        b = rr.get('ret', {}).get('b64')
        if b:
            veri = b64mod.b64decode(b)
            open(f'/home/z/my-project/scripts/v486_sdumps/{n}', 'wb').write(veri)
            print('[getirildi]', n, len(veri))
k2.kapat()
print('bitti')
