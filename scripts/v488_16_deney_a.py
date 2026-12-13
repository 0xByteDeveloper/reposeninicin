#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 16 — DENEGA: kalkan V488 (A7 tarayıcı-HWBP + A8 otomatik bahçe) deploy
+ Singularity zinciri + F12 + ekran görüntüleri.
x2: pmenu ekran görüntüsü · x3: NtTerminate park (cikis_guard) korunuyor."""
import sys, os, time, base64, hashlib, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
DZ = f'{KOK}\\__dz'
YEREL = '/home/z/my-project/work'
KANIT = '/home/z/my-project/scripts/v488_sdumps'
os.makedirs(KANIT, exist_ok=True)

# ---------- deploy paketi ----------
ZIPL = f'{YEREL}/deploy488.zip'
if os.path.exists(ZIPL): os.remove(ZIPL)
with zipfile.ZipFile(ZIPL, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(f'{YEREL}/tools_bin/kalkan_v488.dll', 'bin/kalkan488.dll')
ham = open(ZIPL, 'rb').read()
sha = hashlib.sha256(ham).hexdigest()
print(f"deploy488.zip: {len(ham)} bayt sha={sha[:16]}")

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
    assert yaz(f'{DZ}\\e488_{i:04d}.bin', p), f"parça {i} yazılamadı"
birlesim = ' + '.join(f'"{DZ}\\e488_{i:04d}.bin"' for i in range(len(hs)))
sh(f'copy /b {birlesim} "{DZ}\\deploy488.zip" /y', 40)
o, _ = sh(f'certutil -hashfile "{DZ}\\deploy488.zip" SHA256', 30)
print('zip doğrulama:', 'OK' if sha[:32].lower() in o.lower() else 'HATA')
sh(f'powershell -NoProfile -Command "Expand-Archive -Force \'{DZ}\\deploy488.zip\' \'{KOK}\\\'"', 90)
lok = hashlib.sha256(open(f'{YEREL}/tools_bin/kalkan_v488.dll','rb').read()).hexdigest()
ov, _ = sh(f'certutil -hashfile "{KOK}\\bin\\kalkan488.dll" SHA256', 30)
print('kalkan488 yerleşti:', 'OK' if lok[:32].lower() in ov.lower() else 'HATA')

# ---------- kalkan.cfg ----------
CFG = (
    "stealth=acik\r\n"
    "cikis_guard=acik\r\n"
    "genel_koruma=acik\r\n"
    "guvenli_okuma=acik\r\n"
    "hedef_yukle=kapali\r\n"
    "kara_esik=9999\r\n"
    "tarayici_rva=5cda0\r\n"
    "mod=canli\r\n"
    f"{KOK}\\dlls\\Singularity.vmp.dll\r\n"
)
r = k.cagri('fs.write', {'path': f'{KOK}\\kalkan.cfg', 'b64': base64.b64encode(CFG.encode()).decode()}, 20)
print('cfg yazıldı:', (r.get('ret') or {}).get('bytes') == len(CFG))

# ---------- deney bat ----------
BAT = r"""@echo off
setlocal
set T=C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools
cd /d %T%
echo [%time%] temizlik
taskkill /f /im d3dx_host.exe >nul 2>&1
taskkill /f /im dump_host2.exe >nul 2>&1
del /q sdump_v488a_*.bin >nul 2>&1
del /q sdump_log_v488a.txt >nul 2>&1
del /q logs\host_*.log >nul 2>&1
del /q logs\kalkan_*.log >nul 2>&1
echo [%time%] d3dx_host baslat
start "" bin\d3dx_host_v487f.exe
timeout /t 8 /nobreak >nul
echo [%time%] KALKAN V488 (A7 tarayici-HWBP izleyici + cikis_guard)
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 3000 bin\kalkan488.dll
echo [%time%] izleyici
start "" bin\dump_host2.exe d3dx_host.exe Singularity v488a
echo [%time%] Singularity enjekte
bin\zbx_inject.exe --exe d3dx_host.exe --bekle 5000 dlls\Singularity.vmp.dll
echo [%time%] 20 sn bekle (init + A7 ilk vuruslar)
timeout /t 20 /nobreak >nul
echo [%time%] F12 GONDER
powershell -NoProfile -Command "$s='[DllImport(\"user32.dll\")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l); [DllImport(\"user32.dll\")] public static extern IntPtr FindWindowW(string c, string t);'; Add-Type -MemberDefinition $s -Name U -Namespace W; $h=[W.U]::FindWindowW($null,'ZBX D3DX HOST [D3D9]'); Write-Host ('hwnd='+$h); [W.U]::PostMessage($h,0x100,[IntPtr]0x7B,[IntPtr]0); Start-Sleep -m 300; [W.U]::PostMessage($h,0x101,[IntPtr]0x7B,[IntPtr]0)"
timeout /t 10 /nobreak >nul
echo [%time%] INSERT
powershell -NoProfile -Command "$s='[DllImport(\"user32.dll\")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l); [DllImport(\"user32.dll\")] public static extern IntPtr FindWindowW(string c, string t);'; Add-Type -MemberDefinition $s -Name U -Namespace W; $h=[W.U]::FindWindowW($null,'ZBX D3DX HOST [D3D9]'); [W.U]::PostMessage($h,0x100,[IntPtr]0x2D,[IntPtr]0); [W.U]::PostMessage($h,0x101,[IntPtr]0x2D,[IntPtr]0)"
timeout /t 10 /nobreak >nul
echo [%time%] F12 tekrar + HOME
powershell -NoProfile -Command "$s='[DllImport(\"user32.dll\")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l); [DllImport(\"user32.dll\")] public static extern IntPtr FindWindowW(string c, string t);'; Add-Type -MemberDefinition $s -Name U -Namespace W; $h=[W.U]::FindWindowW($null,'ZBX D3DX HOST [D3D9]'); [W.U]::PostMessage($h,0x100,[IntPtr]0x7B,[IntPtr]0); [W.U]::PostMessage($h,0x101,[IntPtr]0x7B,[IntPtr]0); [W.U]::PostMessage($h,0x100,[IntPtr]0x24,[IntPtr]0); [W.U]::PostMessage($h,0x101,[IntPtr]0x24,[IntPtr]0)"
timeout /t 120 /nobreak >nul
echo [%time%] surec durumu
tasklist | findstr /i "d3dx_host dump_host2"
echo [%time%] A7 TARAYICI satirlari
powershell -NoProfile -Command "Get-Content %T%\logs\kalkan_*.log | Select-String 'A7|A8|TARAYICI|BAHCE' | Select-Object -First 40"
echo [%time%] CRASH/GUARD satirlari
powershell -NoProfile -Command "Get-Content %T%\logs\kalkan_*.log | Select-String 'CRASH|IPTAL|GEC|GUARD' | Select-Object -First 30"
echo [%time%] host kuyruk
powershell -NoProfile -Command "Get-Content %T%\logs\host_*.log -Tail 8"
echo [%time%] izleyici snapshot listesi
dir /b sdump_v488a_*.bin 2>nul
echo BITTI
"""
os.makedirs(f'{YEREL}/bat488', exist_ok=True)
open(f'{YEREL}/bat488/deney_v488a.bat', 'w', newline='\r\n').write(BAT)
yaz(f'{KOK}\\bat\\deney_v488a.bat', open(f'{YEREL}/bat488/deney_v488a.bat','rb').read())

# ---------- koş ----------
print('--- deney v488a başlıyor (3 dk)')
o5, _ = sh(f'cmd /c "{KOK}\\bat\\deney_v488a.bat"', 420)
print(o5[-5000:])
k.kapat()

# ---------- kanıt getir + ekran görüntüleri ----------
k2 = Kopru(bekle=150); k2.ac()
import base64 as b64
r2 = k2.cagri('fs.ls', {'path': KOK}, 30)
for e2 in (r2.get('ret') or {}).get('entries') or []:
    n = e2.get('name', '')
    if n.startswith('sdump_v488a'):
        rr = k2.cagri('fs.read', {'path': f'{KOK}\\{n}'}, 60)
        b = (rr.get('ret') or {}).get('b64')
        if b:
            veri = b64.b64decode(b)
            open(f'{KANIT}/{n}', 'wb').write(veri)
            print('[getirildi]', n, len(veri))
r3 = k2.cagri('fs.ls', {'path': f'{KOK}\\logs'}, 30)
for e3 in (r3.get('ret') or {}).get('entries') or []:
    n = e3.get('name', '')
    if n.startswith('kalkan_') or n.startswith('host_'):
        rr = k2.cagri('fs.read', {'path': f'{KOK}\\logs\\{n}'}, 60)
        b = (rr.get('ret') or {}).get('b64')
        if b:
            veri = b64.b64decode(b)
            open(f'{KANIT}/{n}', 'wb').write(veri)
            print('[getirildi]', n, len(veri))

# ekran görüntüleri: deney sonrası + tuş dizileri
zaman = time.strftime('%H%M%S')
for ad, tus in [('sonrasi', None), ('f12b', 0x7B), ('insertb', 0x2D), ('homeb', 0x24), ('f11b', 0x7A), ('endb', 0x23)]:
    if tus:
        ps = (f"$s='[DllImport(\"user32.dll\")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);"
              f" [DllImport(\"user32.dll\")] public static extern IntPtr FindWindowW(string c, string t);';"
              f" Add-Type -MemberDefinition $s -Name U -Namespace W; $h=[W.U]::FindWindowW($null,'ZBX D3DX HOST [D3D9]');"
              f" [W.U]::PostMessage($h,0x100,[IntPtr]{tus},[IntPtr]0); [W.U]::PostMessage($h,0x101,[IntPtr]{tus},[IntPtr]0)")
        k2.cagri('sh', {"cmd": f'powershell -NoProfile -Command "{ps}"'}, 15)
        time.sleep(3)
    r = k2.cagri('shot', {'name': f'v488a_{ad}'}, 30)
    b = (r.get('ret') or {}).get('b64')
    if b:
        veri = b64.b64decode(b)
        open(f'{KANIT}/ss_v488a_{ad}.png', 'wb').write(veri)
        print(f'[ss] v488a_{ad}: {len(veri)} bayt')
k2.kapat()
print('V488a bitti')
