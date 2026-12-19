#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V487 · 5 — Zincir: d3dx_host (D3D9 + İMZA BAHÇESİ) + kalkan V487 (sertleştirilmiş)
+ Singularity + dump_host2 (9 anlık görüntü) + Event1000 retrospektifi.

Emirler (kullanıcı): "metin2 yerine dll e ait d3dx sürümünde panel" (D3DX9_43 → D3D9 ✓),
"sürecin yaşamasını engelleyenleri kontrol altına al" (kalkan FIX1-5 + imza bahçesi).

Zincir: host (bahçe kurulu) → kalkan-ÖNCE (isim+genel koruma, güvenli-okuma,
cikis_guard) → izleyici → Singularity → 240 sn gözlem → kanıt toplama.
"""
import sys, os, time, base64, hashlib, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
DZ = f'{KOK}\\__dz'
YEREL = '/home/z/my-project/work'
ZIPL = f'{YEREL}/deploy487b.zip'
KANIT = '/home/z/my-project/scripts/v487_sdumps'
os.makedirs(KANIT, exist_ok=True)

BAT = r"""@echo off
setlocal
set T=C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools
cd /d %T%
echo [%time%] === SINGULARITY BUTUNLUK (kullanicinin sorusu: binary degisiyor mu) ===
certutil -hashfile dlls\Singularity.vmp.dll SHA256
echo [%time%] === kalkan.cfg V487 ===
(
echo stealth=acik
echo cikis_guard=acik
echo genel_koruma=acik
echo guvenli_okuma=acik
echo hedef_yukle=kapali
echo kara_esik=9999
echo mod=canli
echo C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\dlls\Singularity.vmp.dll
) > kalkan.cfg
type kalkan.cfg
echo [%time%] temizlik
taskkill /f /im d3dx_host.exe >nul 2>&1
taskkill /f /im dump_host2.exe >nul 2>&1
del /q sdump_*.bin >nul 2>&1
del /q sdump_log_*.txt >nul 2>&1
del /q logs\host_*.log >nul 2>&1
del /q logs\kalkan_*.log >nul 2>&1
echo [%time%] d3dx_host V487 baslat (D3D9 panel + IMZA BAHCESI, 8 sn isinma)
start "" bin\d3dx_host.exe
timeout /t 8 /nobreak >nul
echo [%time%] host log (bahce kuruldu mu):
powershell -NoProfile -Command "Get-Content %T%\logs\host_*.log | Select-String 'IMZA'"
echo [%time%] KALKAN ONCE (V487: isim+genel koruma, guvenli-okuma, cikis-guard)
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 3000 bin\kalkan.dll
echo [%time%] izleyici baslat (9 anlik goruntu)
start "" bin\dump_host2.exe d3dx_host.exe Singularity v487b
echo [%time%] Singularity enjekte (dlls\Singularity.vmp.dll — ORIJINAL, degistirilmemis)
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 5000 dlls\Singularity.vmp.dll
echo [%time%] 240 sn gozlem
timeout /t 240 /nobreak >nul
echo [%time%] izleyici logu:
type sdump_log_v487b.txt 2>nul
echo [%time%] snapshot listesi
dir /b sdump_*.bin 2>nul
echo [%time%] surec durumu
tasklist | findstr /i "d3dx_host dump_host2"
echo [%time%] kalkan logu (kuyruk 60)
powershell -NoProfile -Command "Get-Content %T%\logs\kalkan_*.log -Tail 60"
echo [%time%] host logu (kuyruk 15)
powershell -NoProfile -Command "Get-Content %T%\logs\host_*.log -Tail 15"
echo [%time%] === Event1000/1001 (d3dx_host cokusleri — kal8/9/10 retrospektifi dahil) ===
wevtutil qe Application /q:"*[System[(EventID=1000 or EventID=1001)]]" /c:8 /rd:true /f:text 2>nul
echo BITTI
"""

os.makedirs(f'{YEREL}/bat487b', exist_ok=True)
open(f'{YEREL}/bat487b/deney_v487b.bat', 'w', newline='\r\n').write(BAT)

# paket: kalkan_v487.dll → bin\kalkan.dll, d3dx_host v487, dump_host2 v487, bat
if os.path.exists(ZIPL):
    os.remove(ZIPL)
with zipfile.ZipFile(ZIPL, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(f'{YEREL}/tools_bin/kalkan_v487.dll', 'bin/kalkan.dll')
    z.write(f'{YEREL}/tools_bin/d3dx_host_v487.exe', 'bin/d3dx_host.exe')
    z.write(f'{YEREL}/tools_bin/dump_host2_v487.exe', 'bin/dump_host2.exe')
    z.write(f'{YEREL}/bat487b/deney_v487b.bat', 'bat/deney_v487b.bat')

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
tamam = all(yaz(f'{DZ}\\e487b_{i:04d}.bin', p) for i, p in enumerate(hs))
print('parçalar:', 'OK' if tamam else 'YOK')
birlesim = ' + '.join(f'"{DZ}\\e487b_{i:04d}.bin"' for i in range(len(hs)))
sh(f'copy /b {birlesim} "{DZ}\\deploy487b.zip" /y', 40)
o2, _ = sh(f'certutil -hashfile "{DZ}\\deploy487b.zip" SHA256', 30)
print('zip doğrulama:', 'OK' if sha[:32].lower() in o2.lower() else 'HATA ' + o2[:80])
# eski exe kilitli olabilir: temizle sonra aç
sh('taskkill /f /im d3dx_host.exe & taskkill /f /im dump_host2.exe', 20)
time.sleep(1)
sh(f'powershell -NoProfile -Command "Expand-Archive -Force \'{DZ}\\deploy487b.zip\' \'{KOK}\\\'"', 90)
for ad, yerel in [('kalkan.dll', 'kalkan_v487.dll'), ('d3dx_host.exe', 'd3dx_host_v487.exe'),
                  ('dump_host2.exe', 'dump_host2_v487.exe')]:
    lok = hashlib.sha256(open(f'{YEREL}/tools_bin/{yerel}', 'rb').read()).hexdigest()
    ov, _ = sh(f'certutil -hashfile "{KOK}\\bin\\{ad}" SHA256', 30)
    print(f'{ad} yerleşti:', 'OK' if lok[:32].lower() in ov.lower() else 'HATA')

print('--- deney v487 başlıyor')
o5, _ = sh(f'cmd /c "{KOK}\\bat\\deney_v487b.bat"', 420)
print(o5[-7000:])
k.kapat()

# kanıt dosyalarını çek
import base64 as b64mod
k2 = Kopru(bekle=150); k2.ac()
r2 = k2.cagri('fs.ls', {'path': KOK}, 30)
for e2 in (r2.get('ret', {}).get('entries') or []):
    n = e2.get('name', '')
    if n.startswith('sdump_') or n == 'kalkan.cfg':
        rr = k2.cagri('fs.read', {'path': f'{KOK}\\{n}'}, 60)
        b = rr.get('ret', {}).get('b64')
        if b:
            veri = b64mod.b64decode(b)
            open(f'{KANIT}/{n}', 'wb').write(veri)
            print('[getirildi]', n, len(veri))
for e3 in (k2.cagri('fs.ls', {'path': f'{KOK}\\logs'}, 30).get('ret', {}).get('entries') or []):
    n = e3.get('name', '')
    if n.startswith('kalkan_') or n.startswith('host_'):
        rr = k2.cagri('fs.read', {'path': f'{KOK}\\logs\\{n}'}, 60)
        b = rr.get('ret', {}).get('b64')
        if b:
            veri = b64mod.b64decode(b)
            open(f'{KANIT}/{n}', 'wb').write(veri)
            print('[getirildi]', n, len(veri))
k2.kapat()
print('bitti')
