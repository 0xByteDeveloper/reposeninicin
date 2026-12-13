#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V489 · 9 — DENF (MOBWARE): kancalar=kapali (Themida temiz mod — hiç bayt yaması),
VEH + A11/A12/A13 aktif. 60 sn sonra GERÇEK tuşlar (win.focus + input.keys) ve
her tuştan sonra ekran görüntüsü → menü/form görüntüleme denemesi."""
import sys, os, time, base64, hashlib, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
DZ = f'{KOK}\\__dz'
YEREL = '/home/z/my-project/work'
KANIT = '/home/z/my-project/scripts/v489_kanit'
os.makedirs(KANIT, exist_ok=True)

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

# cfg: kancalar=kapali → HİÇBİR inline kanca (Themida temiz), VEH crash-guard + tarayıcılar
CFG = (
    "kancalar=kapali\r\n"
    "genel_koruma=acik\r\n"
    "guvenli_okuma=acik\r\n"
    "hedef_yukle=kapali\r\n"
    "kara_esik=9999\r\n"
    "mod=canli\r\n"
    "bahce=kapali\r\n"
    "eip_ms=250\r\n"
    "imgui_ms=3000\r\n"
    "havuz_ms=3000\r\n"
    "havuz_bas=133000\r\n"
    "havuz_son=154000\r\n"
    "wow64_kapi=kapali\r\n"
    f"{KOK}\\dlls\\metin2-mobware-v3.dll\r\n"
)
r = k.cagri('fs.write', {'path': f'{KOK}\\kalkan.cfg', 'b64': base64.b64encode(CFG.encode()).decode()}, 20)
print('cfg (Mobware temiz mod):', (r.get('ret') or {}).get('bytes') == len(CFG))

BAT = ('@echo off\r\nsetlocal\r\nset T=' + KOK + '\r\ncd /d %T%\r\n'
'taskkill /f /im d3dx_host.exe >nul 2>&1\r\ndel /q logs\\kalkan_*.log >nul 2>&1\r\n'
'del /q logs\\imgui_pencere.txt >nul 2>&1\r\ndel /q havuz_*.bin >nul 2>&1\r\n'
'echo [%time%] host baslat\r\nstart "" bin\\d3dx_host.exe\r\n'
'bin\\zbx_inject.exe --exe d3dx_host.exe --bekle 10000 bin\\kalkan489.dll\r\n'
'powershell -NoProfile -Command "Start-Sleep -s 6"\r\n'
'echo [%time%] MOBWARE enjekte (kancalar=kapali — Themida temiz mod)\r\n'
'bin\\zbx_inject.exe --exe d3dx_host.exe --bekle 12000 dlls\\metin2-mobware-v3.dll\r\n'
'echo [%time%] 75 sn bekle\r\n'
'powershell -NoProfile -Command "Start-Sleep -s 75"\r\n'
'tasklist | findstr /i "d3dx_host dump_host2"\r\n'
'powershell -NoProfile -Command "Get-Content %T%\\logs\\kalkan_*.log | Select-String \'BANNER|A5|A12|A13|EIP|CRASH|IPTAL|GUARD|DURUM|KANCA\' | Select-Object -First 40"\r\n'
'dir /b havuz_*.bin 2>nul\r\necho BITTI\r\n')
r2 = k.cagri('fs.write', {'path': f'{KOK}\\bat\\deney_v489f.bat', 'b64': base64.b64encode(BAT.encode()).decode()}, 20)
print('bat:', (r2.get('ret') or {}).get('bytes') == len(BAT))
o, _ = sh(f'cmd /c "{KOK}\\bat\\deney_v489f.bat"', 180)
open(f'{KANIT}/deney_v489f_cikti.txt','w').write(o)
print(o[-800:])
k.kapat()

# ---- tuş + ekran görüntüsü fazı ----
k2 = Kopru(bekle=200); k2.ac()
r = k2.cagri('sh', {'cmd': 'tasklist | findstr /i "d3dx_host"'}, 15)
canli = 'd3dx_host' in ((r.get('ret') or {}).get('out') or '')
print('MOBWARE HOST DURUMU:', 'CANLI' if canli else 'ÖLDÜ')

if canli:
    # pencereyi odakla + gerçek tuşlar + SS
    rl = k2.cagri('win.list', {'filter': 'ZBX'}, 20)
    hwnd = None
    for w in (rl.get('ret') or {}).get('pencere' if False else 'windows') or (rl.get('ret') or {}).get('list') or []:
        t = str(w.get('title', '') or w.get('baslik', ''))
        if 'ZBX D3DX HOST' in t:
            hwnd = w.get('hwnd'); break
    if hwnd is None:
        # ham dene
        hwnd = None
        print('pencere listesi:', str(rl.get('ret'))[:200])
    for ad, tus in [('bos', None), ('insert', '{INSERT}'), ('f12', '{F12}'), ('f11', '{F11}'), ('home', '{HOME}'), ('end', '{END}'), ('f10', '{F10}')]:
        if tus:
            if hwnd:
                k2.cagri('input.keys', {'hwnd': str(hwnd), 'keys': tus}, 20)
            else:
                k2.cagri('input.keys', {'keys': tus}, 20)
            time.sleep(4)
        rr = k2.cagri('shot', {'name': f'mob489f_{ad}'}, 30)
        b = (rr.get('ret') or {}).get('b64')
        if b:
            veri = base64.b64decode(b)
            open(f'{KANIT}/ss_mob489f_{ad}.png', 'wb').write(veri)
            print(f'[ss] mob489f_{ad}: {len(veri)} bayt')
else:
    print('süreç öldü — ekran görüntüsü yok (dürüst sonuç)')
    rr = k2.cagri('shot', {'name': 'mob489f_son'}, 30)
    b = (rr.get('ret') or {}).get('b64')
    if b:
        open(f'{KANIT}/ss_mob489f_son.png', 'wb').write(base64.b64decode(b))
        print('[ss] son durum alındı')
# kanıt getirme
r3 = k2.cagri('fs.ls', {'path': f'{KOK}\\logs'}, 30)
for e3 in (r3.get('ret') or {}).get('entries') or []:
    n = e3.get('name', '')
    if n.startswith('kalkan_') or n == 'imgui_pencere.txt':
        rr = k2.cagri('fs.read', {'path': f'{KOK}\\logs\\{n}'}, 60)
        b = (rr.get('ret') or {}).get('b64')
        if b:
            open(f'{KANIT}/{n}', 'wb').write(base64.b64decode(b))
            print('[getirildi]', n)
r4 = k2.cagri('fs.ls', {'path': KOK}, 30)
for e4 in (r4.get('ret') or {}).get('entries') or []:
    n = e4.get('name', '')
    if n.startswith('havuz_'):
        rr = k2.cagri('fs.read', {'path': f'{KOK}\\{n}'}, 60)
        b = (rr.get('ret') or {}).get('b64')
        if b:
            open(f'{KANIT}/{n}', 'wb').write(base64.b64decode(b))
            print('[getirildi]', n)
k2.kapat()
print('V489f bitti')
