#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V487 · 7 — Zincir-c: kalkan V487c (kayıt dökümü + IPTAL sınırı) + sabit-taban
host (0x400000, bahçe 0x40224B) + F12/INSERT/HOME TUŞ GÖNDERİMİ.

Kritik yeni fikir: menü '! F12 To Open/Close Menu' ile AÇILIYOR — panelde kimse
tuşa basmıyordu! WM_KEYDOWN F12/INSERT/HOME gönderimi → menü inşası → havuz
decryptor tetiklenir (umut).
"""
import sys, os, time, base64, hashlib, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
DZ = f'{KOK}\\__dz'
YEREL = '/home/z/my-project/work'
ZIPL = f'{YEREL}/deploy487c.zip'
KANIT = '/home/z/my-project/scripts/v487_sdumps'

BAT = r"""@echo off
setlocal
set T=C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools
cd /d %T%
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
echo [%time%] temizlik
taskkill /f /im d3dx_host.exe >nul 2>&1
taskkill /f /im dump_host2.exe >nul 2>&1
del /q sdump_v487f_*.bin >nul 2>&1
del /q sdump_log_v487f.txt >nul 2>&1
del /q logs\host_*.log >nul 2>&1
del /q logs\kalkan_*.log >nul 2>&1
echo [%time%] d3dx_host (sabit taban 0x400000 + bahce) — 8 sn isinma
start "" bin\d3dx_host.exe
timeout /t 8 /nobreak >nul
powershell -NoProfile -Command "Get-Content %T%\logs\host_*.log | Select-String 'IMZA'"
echo [%time%] KALKAN V487c ONCE (kayit dokumu + IPTAL siniri + cikis-guard)
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 3000 bin\kalkan.dll
echo [%time%] izleyici baslat
start "" bin\dump_host2.exe d3dx_host.exe Singularity v487f
echo [%time%] Singularity enjekte
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 5000 dlls\Singularity.vmp.dll
echo [%time%] 20 sn bekle (init)
timeout /t 20 /nobreak >nul
echo [%time%] F12 GONDER (menu acma tusi!)
powershell -NoProfile -Command "$s='[DllImport(\"user32.dll\")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l); [DllImport(\"user32.dll\")] public static extern IntPtr FindWindowW(string c, string t);'; Add-Type -MemberDefinition $s -Name U -Namespace W; $h=[W.U]::FindWindowW($null,'ZBX D3DX HOST [D3D9]'); Write-Host ('hwnd='+$h); [W.U]::PostMessage($h,0x100,[IntPtr]0x7B,[IntPtr]0); Start-Sleep -m 300; [W.U]::PostMessage($h,0x101,[IntPtr]0x7B,[IntPtr]0)"
echo [%time%] 25 sn bekle
timeout /t 25 /nobreak >nul
echo [%time%] F12 + INSERT + HOME (ikinci tur)
powershell -NoProfile -Command "$s='[DllImport(\"user32.dll\")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l); [DllImport(\"user32.dll\")] public static extern IntPtr FindWindowW(string c, string t);'; Add-Type -MemberDefinition $s -Name U -Namespace W; $h=[W.U]::FindWindowW($null,'ZBX D3DX HOST [D3D9]'); [W.U]::PostMessage($h,0x100,[IntPtr]0x7B,[IntPtr]0); [W.U]::PostMessage($h,0x101,[IntPtr]0x7B,[IntPtr]0); [W.U]::PostMessage($h,0x100,[IntPtr]0x2D,[IntPtr]0); [W.U]::PostMessage($h,0x101,[IntPtr]0x2D,[IntPtr]0); [W.U]::PostMessage($h,0x100,[IntPtr]0x24,[IntPtr]0); [W.U]::PostMessage($h,0x101,[IntPtr]0x24,[IntPtr]0); Write-Host 'tuşlar gitti'"
echo [%time%] 60 sn bekle
timeout /t 60 /nobreak >nul
echo [%time%] F12 (ucuncu tur)
powershell -NoProfile -Command "$s='[DllImport(\"user32.dll\")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l); [DllImport(\"user32.dll\")] public static extern IntPtr FindWindowW(string c, string t);'; Add-Type -MemberDefinition $s -Name U -Namespace W; $h=[W.U]::FindWindowW($null,'ZBX D3DX HOST [D3D9]'); [W.U]::PostMessage($h,0x100,[IntPtr]0x7B,[IntPtr]0); [W.U]::PostMessage($h,0x101,[IntPtr]0x7B,[IntPtr]0); Write-Host 'F12 gitti'"
echo [%time%] 190 sn gozlem (toplam ~300 sn)
timeout /t 190 /nobreak >nul
echo [%time%] izleyici logu:
type sdump_log_v487f.txt 2>nul
echo [%time%] snapshot listesi
dir /b sdump_v487f_*.bin 2>nul
echo [%time%] surec durumu
tasklist | findstr /i "d3dx_host dump_host2"
echo [%time%] kalkan (CRASH kayitlari dahil, ilk 50 kritik satir)
powershell -NoProfile -Command "Get-Content %T%\logs\kalkan_*.log | Select-String 'CRASH|IPTAL|GEC|SAYFA|GUARD|SINIR' | Select-Object -First 50"
echo [%time%] host kuyruk 8
powershell -NoProfile -Command "Get-Content %T%\logs\host_*.log -Tail 8"
echo BITTI
"""

os.makedirs(f'{YEREL}/bat487c', exist_ok=True)
open(f'{YEREL}/bat487c/deney_v487f.bat', 'w', newline='\r\n').write(BAT)

if os.path.exists(ZIPL):
    os.remove(ZIPL)
with zipfile.ZipFile(ZIPL, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(f'{YEREL}/tools_bin/kalkan_v487c.dll', 'bin/kalkan.dll')
    z.write(f'{YEREL}/tools_bin/d3dx_host_v487f.exe', 'bin/d3dx_host.exe')
    z.write(f'{YEREL}/tools_bin/dump_host2_v487.exe', 'bin/dump_host2.exe')
    z.write(f'{YEREL}/bat487c/deney_v487f.bat', 'bat/deney_v487f.bat')

ham = open(ZIPL, 'rb').read()
sha = hashlib.sha256(ham).hexdigest()
k = Kopru(bekle=280)
k.ac()
def sh(cmd, bekle=30):
    r = k.cagri('sh', {"cmd": cmd}, bekle)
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
tamam = all(yaz(f'{DZ}\\e487c_{i:04d}.bin', p) for i, p in enumerate(hs))
print('parçalar:', 'OK' if tamam else 'YOK')
birlesim = ' + '.join(f'"{DZ}\\e487c_{i:04d}.bin"' for i in range(len(hs)))
sh(f'copy /b {birlesim} "{DZ}\\deploy487c.zip" /y', 40)
o2, _ = sh(f'certutil -hashfile "{DZ}\\deploy487c.zip" SHA256', 30)
print('zip doğrulama:', 'OK' if sha[:32].lower() in o2.lower() else 'HATA')
sh('taskkill /f /im d3dx_host.exe & taskkill /f /im dump_host2.exe', 20)
time.sleep(1)
sh(f'powershell -NoProfile -Command "Expand-Archive -Force \'{DZ}\\deploy487c.zip\' \'{KOK}\\\'"', 90)
for ad, yerel in [('kalkan.dll', 'kalkan_v487c.dll'), ('d3dx_host.exe', 'd3dx_host_v487f.exe'),
                  ('dump_host2.exe', 'dump_host2_v487.exe')]:
    lok = hashlib.sha256(open(f'{YEREL}/tools_bin/{yerel}', 'rb').read()).hexdigest()
    ov, _ = sh(f'certutil -hashfile "{KOK}\\bin\\{ad}" SHA256', 30)
    print(f'{ad} yerleşti:', 'OK' if lok[:32].lower() in ov.lower() else 'HATA')

print('--- deney v487f başlıyor')
o5, _ = sh(f'cmd /c "{KOK}\\bat\\deney_v487f.bat"', 480)
print(o5[-6500:])
k.kapat()

import base64 as b64mod
k2 = Kopru(bekle=150); k2.ac()
r2 = k2.cagri('fs.ls', {'path': KOK}, 30)
for e2 in (r2.get('ret', {}).get('entries') or []):
    n = e2.get('name', '')
    if n.startswith('sdump_v487f'):
        rr = k2.cagri('fs.read', {'path': f'{KOK}\\{n}'}, 60)
        b = rr.get('ret', {}).get('b64')
        if b:
            veri = b64mod.b64decode(b)
            open(f'{KANIT}/{n}', 'wb').write(veri)
            print('[getirildi]', n, len(veri))
r3 = k2.cagri('fs.ls', {'path': f'{KOK}\\logs'}, 30)
for e3 in (r3.get('ret', {}).get('entries') or []):
    n = e3.get('name', '')
    if n.startswith('kalkan_') or n.startswith('host_'):
        rr = k2.cagri('fs.read', {'path': f'{KOK}\\logs\\{n}'}, 60)
        b = rr.get('ret', {}).get('b64')
        if b:
            open(f'{KANIT}/{n}', 'wb').write(b64mod.b64decode(b))
            print('[getirildi]', n, len(b64mod.b64decode(b)))
k2.kapat()
print('bitti')
