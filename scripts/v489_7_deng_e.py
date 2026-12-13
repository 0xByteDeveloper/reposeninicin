#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V489 · 7 — DENGE: kalkan (anında havuz dökümü) deploy + koşu + kanıt getirme.
havuz_son=1C2000 → tablo bölgesi (0x17A000-0x1C2000, 288KB) — hızlı getirme.
Sonra: Mobware deneyi (kancalar=kapali)."""
import sys, os, time, base64, hashlib, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
DZ = f'{KOK}\\__dz'
YEREL = '/home/z/my-project/work'
KANIT = '/home/z/my-project/scripts/v489_kanit'
os.makedirs(KANIT, exist_ok=True)

ZIPL = f'{YEREL}/deploy489e.zip'
if os.path.exists(ZIPL): os.remove(ZIPL)
with zipfile.ZipFile(ZIPL, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(f'{YEREL}/tools_bin/kalkan_v489.dll', 'bin/kalkan489.dll')
ham = open(ZIPL, 'rb').read()
sha = hashlib.sha256(ham).hexdigest()
print(f"deploy489e.zip: {len(ham)} bayt sha={sha[:16]}")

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

sh('taskkill /f /im d3dx_host.exe & taskkill /f /im dump_host2.exe & taskkill /f /im zbx_inject.exe', 20)
time.sleep(1)
PARCA = 100000
hs = [ham[i:i+PARCA] for i in range(0, len(ham), PARCA)]
for i, p in enumerate(hs):
    assert yaz(f'{DZ}\\e489e_{i:04d}.bin', p), f"parça {i}"
birlesim = ' + '.join(f'"{DZ}\\e489e_{i:04d}.bin"' for i in range(len(hs)))
sh(f'copy /b {birlesim} "{DZ}\\deploy489e.zip" /y', 40)
o, _ = sh(f'certutil -hashfile "{DZ}\\deploy489e.zip" SHA256', 30)
print('zip doğrulama:', 'OK' if sha[:32].lower() in o.lower() else 'HATA')
sh(f'powershell -NoProfile -Command "Expand-Archive -Force \'{DZ}\\deploy489e.zip\' \'{KOK}\\\'"', 90)
lok = hashlib.sha256(open(f'{YEREL}/tools_bin/kalkan_v489.dll','rb').read()).hexdigest()
ov, _ = sh(f'certutil -hashfile "{KOK}\\bin\\kalkan489.dll" SHA256', 30)
print('kalkan489 yerleşti:', 'OK' if lok[:32].lower() in ov.lower() else 'HATA')

# cfg: teshis modu (VMP proble dokunma!) + havuz tablo bölgesi + anında döküm
CFG = (
    "stealth=acik\r\n"
    "cikis_guard=acik\r\n"
    "genel_koruma=acik\r\n"
    "guvenli_okuma=kapali\r\n"
    "hedef_yukle=kapali\r\n"
    "kara_esik=9999\r\n"
    "mod=teshis\r\n"
    "bahce_bas=400000\r\n"
    "bahce_son=1630000\r\n"
    "eip_ms=250\r\n"
    "imgui_ms=3000\r\n"
    "havuz_ms=3000\r\n"
    "havuz_bas=17A000\r\n"
    "havuz_son=1C2000\r\n"
    "wow64_kapi=acik\r\n"
    f"{KOK}\\dlls\\Singularity.vmp.dll\r\n"
)
r = k.cagri('fs.write', {'path': f'{KOK}\\kalkan.cfg', 'b64': base64.b64encode(CFG.encode()).decode()}, 20)
print('cfg:', (r.get('ret') or {}).get('bytes') == len(CFG))

BAT = ('@echo off\r\nsetlocal\r\nset T=' + KOK + '\r\ncd /d %T%\r\n'
'taskkill /f /im d3dx_host.exe >nul 2>&1\r\ndel /q logs\\kalkan_*.log >nul 2>&1\r\n'
'del /q logs\\imgui_pencere.txt >nul 2>&1\r\ndel /q logs\\kalkan_taradi.txt >nul 2>&1\r\n'
'del /q havuz_*.bin >nul 2>&1\r\ndel /q sdump_v489e_*.bin >nul 2>&1\r\n'
'start "" bin\\d3dx_host.exe\r\n'
'bin\\zbx_inject.exe --exe d3dx_host.exe --bekle 10000 bin\\kalkan489.dll\r\n'
'powershell -NoProfile -Command "Start-Sleep -s 6"\r\n'
'start "" bin\\dump_host2.exe d3dx_host.exe Singularity v489e\r\n'
'bin\\zbx_inject.exe --exe d3dx_host.exe --bekle 8000 dlls\\Singularity.vmp.dll\r\n'
'powershell -NoProfile -Command "Start-Sleep -s 45"\r\n'
'tasklist | findstr /i "d3dx_host dump_host2"\r\n'
'powershell -NoProfile -Command "Get-Content %T%\\logs\\kalkan_*.log | Select-String \'A13|A12|A15|A16|EIP|CRASH|GUARD|DURUM\' | Select-Object -First 40"\r\n'
'dir /b havuz_*.bin sdump_v489e_*.bin 2>nul\r\necho BITTI\r\n')
r2 = k.cagri('fs.write', {'path': f'{KOK}\\bat\\deney_v489e.bat', 'b64': base64.b64encode(BAT.encode()).decode()}, 20)
print('bat:', (r2.get('ret') or {}).get('bytes') == len(BAT))
o, _ = sh(f'cmd /c "{KOK}\\bat\\deney_v489e.bat"', 200)
open(f'{KANIT}/deney_v489e_cikti.txt','w').write(o)
print(o[-1500:])
k.kapat()
print('--- kanıt getirme ---')
k2 = Kopru(bekle=180); k2.ac()
import base64 as b64m
def getir(n, yol_pc, yol_yerel, limit_yok=False):
    rr = k2.cagri('fs.read', {'path': yol_pc}, 90)
    b = (rr.get('ret') or {}).get('b64')
    if b:
        veri = b64m.b64decode(b)
        open(yol_yerel, 'wb').write(veri)
        print(f'[getirildi] {n}: {len(veri)} bayt')
        return veri
    print(f'[YOK] {n}')
    return None
# kalkan logları
r3 = k2.cagri('fs.ls', {'path': f'{KOK}\\logs'}, 30)
for e3 in (r3.get('ret') or {}).get('entries') or []:
    n = e3.get('name', '')
    if n.startswith('kalkan_') or n == 'imgui_pencere.txt' or n == 'kalkan_taradi.txt':
        getir(n, f'{KOK}\\logs\\{n}', f'{KANIT}/{n}')
# havuz dosyaları (tablo bölgesi ~288KB)
r4 = k2.cagri('fs.ls', {'path': KOK}, 30)
for e4 in (r4.get('ret') or {}).get('entries') or []:
    n = e4.get('name', '')
    if n.startswith('havuz_') or n.startswith('sdump_v489e'):
        getir(n, f'{KOK}\\{n}', f'{KANIT}/{n}')
# süreç durumu
r5 = k2.cagri('sh', {'cmd': 'tasklist | findstr /i "d3dx_host dump_host2"'}, 15)
print('SUREC:', ((r5.get('ret') or {}).get('out') or 'ÖLDÜ').strip())
k2.kapat()
