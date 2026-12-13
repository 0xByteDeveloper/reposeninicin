#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V489 · 3 — DENGA (SINGULARITY): kalkan V489 (A9-A14) deploy + koşu + gerçek
tuş enjeksiyonu + form ekran görüntüleri + kanıt getirme.

x2: menü görüntüleme (gerçek SendInput — GetAsyncKeyState için PostMessage yetmez)
x3: A10 tam ölüm-parkı + A11 EIP izleyici + A14 bahçe [0x400000,0x1630000)
x1: A13 havuz delta/tam dökümü (S-kutusu verisi) + A12 form listesi (imgui_pencere.txt)"""
import sys, os, time, base64, hashlib, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
DZ = f'{KOK}\\__dz'
YEREL = '/home/z/my-project/work'
KANIT = '/home/z/my-project/scripts/v489_kanit'
os.makedirs(KANIT, exist_ok=True)

# ---------- deploy paketi ----------
ZIPL = f'{YEREL}/deploy489.zip'
if os.path.exists(ZIPL): os.remove(ZIPL)
with zipfile.ZipFile(ZIPL, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(f'{YEREL}/tools_bin/kalkan_v489.dll', 'bin/kalkan489.dll')
ham = open(ZIPL, 'rb').read()
sha = hashlib.sha256(ham).hexdigest()
print(f"deploy489.zip: {len(ham)} bayt sha={sha[:16]}")

k = Kopru(bekle=300); k.ac()
def sh(cmd, bekle=30):
    r = k.cagri('sh', {"cmd": cmd}, bekle)
    return (r.get('ret') or {}).get('out', ''), (r.get('ret') or {}).get('exit', -1)
def yaz(path, veri, deneme=5):
    for d in range(deneme):
        r = k.cagri('fs.write', {'path': path, 'b64': base64.b64encode(veri).decode()}, 45)
        if (r.get('ret') or {}).get('bytes') == len(veri): return True
        time.sleep(3)
    return False

sh('taskkill /f /im d3dx_host.exe & taskkill /f /im dump_host2.exe', 20)
time.sleep(1)
PARCA = 100000
hs = [ham[i:i+PARCA] for i in range(0, len(ham), PARCA)]
for i, p in enumerate(hs):
    assert yaz(f'{DZ}\\e489_{i:04d}.bin', p), f"parça {i} yazılamadı"
birlesim = ' + '.join(f'"{DZ}\\e489_{i:04d}.bin"' for i in range(len(hs)))
sh(f'copy /b {birlesim} "{DZ}\\deploy489.zip" /y', 40)
o, _ = sh(f'certutil -hashfile "{DZ}\\deploy489.zip" SHA256', 30)
print('zip doğrulama:', 'OK' if sha[:32].lower() in o.lower() else 'HATA')
sh(f'powershell -NoProfile -Command "Expand-Archive -Force \'{DZ}\\deploy489.zip\' \'{KOK}\\\'"', 90)
lok = hashlib.sha256(open(f'{YEREL}/tools_bin/kalkan_v489.dll','rb').read()).hexdigest()
ov, _ = sh(f'certutil -hashfile "{KOK}\\bin\\kalkan489.dll" SHA256', 30)
print('kalkan489 yerleşti:', 'OK' if lok[:32].lower() in ov.lower() else 'HATA')

# ---------- kalkan.cfg (V489) ----------
CFG = (
    "stealth=acik\r\n"
    "cikis_guard=acik\r\n"
    "genel_koruma=acik\r\n"
    "guvenli_okuma=acik\r\n"
    "hedef_yukle=kapali\r\n"
    "kara_esik=9999\r\n"
    "mod=canli\r\n"
    "bahce_bas=400000\r\n"
    "bahce_son=1630000\r\n"
    "eip_ms=250\r\n"
    "imgui_ms=5000\r\n"
    "havuz_ms=5000\r\n"
    "havuz_bas=17A000\r\n"
    "havuz_son=766000\r\n"
    "wow64_kapi=acik\r\n"
    f"{KOK}\\dlls\\Singularity.vmp.dll\r\n"
)
r = k.cagri('fs.write', {'path': f'{KOK}\\kalkan.cfg', 'b64': base64.b64encode(CFG.encode()).decode()}, 20)
print('cfg yazıldı:', (r.get('ret') or {}).get('bytes') == len(CFG))

# ---------- deney bat ----------
BAT = r"""@echo off
setlocal
set T=C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools
cd /d %T%
echo [%time%] temizlik + kanit temizligi
taskkill /f /im d3dx_host.exe >nul 2>&1
taskkill /f /im dump_host2.exe >nul 2>&1
taskkill /f /im zbx_inject.exe >nul 2>&1
del /q sdump_v489a_*.bin >nul 2>&1
del /q sdump_log_v489a.txt >nul 2>&1
del /q havuz_delta_*.bin >nul 2>&1
del /q havuz_tam_*.bin >nul 2>&1
del /q logs\host_*.log >nul 2>&1
del /q logs\kalkan_*.log >nul 2>&1
del /q logs\imgui_pencere.txt >nul 2>&1
del /q logs\kalkan_taradi.txt >nul 2>&1
echo [%time%] d3dx_host baslat — kalkan HEMEN arkasindan (D3D9 bolge isgalinden ONCE bahce dikmek icin)
start "" bin\d3dx_host.exe
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 10000 bin\kalkan489.dll
powershell -NoProfile -Command "Start-Sleep -s 6"
echo [%time%] izleyici (aile bolgesi sdump)
start "" bin\dump_host2.exe d3dx_host.exe Singularity v489a
echo [%time%] Singularity enjekte
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 5000 dlls\Singularity.vmp.dll
echo [%time%] 90 sn bekle (bahce bulunmasi + men insasi + havuz cozulumu)
powershell -NoProfile -Command "Start-Sleep -s 90"
echo [%time%] surec durumu
tasklist | findstr /i "d3dx_host dump_host2"
echo [%time%] KALKAN KANIT SATIRLARI (A9/A14/A15/A12/A13/EIP/GUARD)
powershell -NoProfile -Command "Get-Content %T%\logs\kalkan_*.log | Select-String 'BANNER|A9|A14|A15|A12|A13|EIP|GUARD|KANCA|STEALTH|A5' | Select-Object -First 60"
echo [%time%] CRASH/IPTAL satirlari
powershell -NoProfile -Command "Get-Content %T%\logs\kalkan_*.log | Select-String 'CRASH|IPTAL|GEC' | Select-Object -First 25"
echo [%time%] havuz/imgui dosyalari
dir /b havuz_*.bin logs\imgui_pencere.txt logs\kalkan_taradi.txt 2>nul
echo [%time%] host kuyrugu
powershell -NoProfile -Command "Get-Content %T%\logs\host_*.log -Tail 6"
echo BITTI
"""
os.makedirs(f'{YEREL}/bat489', exist_ok=True)
open(f'{YEREL}/bat489/deney_v489a.bat', 'w', newline='\r\n').write(BAT)
yaz(f'{KOK}\\bat\\deney_v489a.bat', open(f'{YEREL}/bat489/deney_v489a.bat','rb').read())

# ---------- koş (3.5 dk) ----------
print('--- deney v489a başlıyor')
o5, _ = sh(f'cmd /c "{KOK}\\bat\\deney_v489a.bat"', 420)
print(o5[-4000:])
open(f'{KANIT}/deney_v489a_bat_cikti.txt','w').write(o5)
k.kapat()
print('V489a bat aşaması bitti — süreç durumu kontrol ediliyor')
