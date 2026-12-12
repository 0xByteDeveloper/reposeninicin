#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · 9 — kal10: kalkan ÖNCE (cikis_guard=acik) → Singularity → izleyici.
VEH + A4 host-a önceden yerleşir; +0x75361 çöküşü İPTAL edilir; ExitProcess park edilir."""
import sys, os, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'

BAT = r"""@echo off
setlocal
set T=C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools
cd /d %T%
echo [%time%] temizlik
taskkill /f /im d3dx_host.exe >nul 2>&1
taskkill /f /im dump_host2.exe >nul 2>&1
del /q sdump_*.bin >nul 2>&1
del /q sdump_log_*.txt >nul 2>&1
del /q logs\host_*.log >nul 2>&1
del /q logs\kalkan_*.log >nul 2>&1
echo [%time%] d3dx_host baslat (6 sn isinma)
start "" bin\d3dx_host.exe
timeout /t 6 /nobreak >nul
echo [%time%] KALKAN ONCE (cikis_guard=acik)
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 3000 bin\kalkan.dll
echo [%time%] izleyici baslat
start "" bin\dump_host2.exe d3dx_host.exe Singularity kal10
echo [%time%] Singularity enjekte
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 3000 dlls\Singularity.vmp.dll
echo [%time%] 210 sn gozlem
timeout /t 210 /nobreak >nul
echo [%time%] izleyici logu:
type sdump_log_kal10.txt 2>nul
echo [%time%] snapshot listesi
dir /b sdump_*.bin 2>nul
tasklist | findstr /i "d3dx_host dump_host2"
echo [%time%] kalkan (kuyruk):
powershell -NoProfile -Command "Get-Content %T%\logs\kalkan_*.log -Tail 10"
echo BITTI
"""

os.makedirs('/home/z/my-project/work/bat486', exist_ok=True)
open('/home/z/my-project/work/bat486/deney_kal10.bat', 'w', newline='\r\n').write(BAT)

k = Kopru(bekle=300)
k.ac()
def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

# bat'ı VM'ye götür (parça)
ham = open('/home/z/my-project/work/bat486/deney_kal10.bat', 'rb').read()
for i, p in enumerate([ham]):
    r = k.cagri('fs.write', {'path': f'{KOK}\\bat\\deney_kal10.bat', 'b64': base64.b64encode(p).decode()}, 30)
    print('bat yaz:', r.get('ret', {}).get('bytes'))

print('--- deney kal10 başlıyor')
o5, _ = sh(f'cmd /c "{KOK}\\bat\\deney_kal10.bat"', 300)
print(o5[-3600:])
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
            open(f'/home/z/my-project/scripts/v486_sdumps/{n}', 'wb').write(b64mod.b64decode(b))
            print('[getirildi]', n, len(b64mod.b64decode(b)))
k2.kapat()
print('bitti')
