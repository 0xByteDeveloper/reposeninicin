#!/usr/bin/env python3
"""V484-5: KARAR VERICI DENETIM DENEYI — CIFTSIZ (kalkansiz) orijinal Mobware.
V483'te 36 dk stabil kosan kombinasyonun V484b host (canli D3D11 cihaz) uzerinde
tekrari: kalkan/VEH YOK. Sonuc:
  (a) stabil + crash firtinasi YOK -> VEH Themida tetikliyordu (kalkan yeniden tasarlanir)
  (b) crash firtinasi + olum -> D3D11 cihazi Mobware init'ini ilerletiyor (oyun gerekiyor)
"""
import sys, os, json, base64, hashlib, time, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
BIN = f'{KOK}\\tools\\bin'
LOGS = f'{KOK}\\tools\\logs'

k = Kopru(bekle=45)
k.ac()

def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

def yaz(path, veri):
    for d in range(4):
        r = k.cagri('fs.write', {'path': path, 'b64': base64.b64encode(veri).decode()}, 45)
        if r.get('ret', {}).get('bytes') == len(veri):
            return True
        time.sleep(2 + d)
    return False

# host V484b zaten kurulu (16:14 derlemesi) — sadece kontrol
cik, _ = sh(f'certutil -hashfile "{BIN}\\d3dx_host.exe" SHA256 | findstr /v "hash"')
print('[host sha]', cik.strip().splitlines()[0][:24] if cik.strip() else '?')

BAT = ('@echo off\r\n'
       'setlocal enableextensions\r\n'
       'set KOK=%~dp0..\r\n'
       'taskkill /f /im d3dx_host.exe >nul 2>&1\r\n'
       'del /q "%KOK%\\logs\\*.log" >nul 2>&1\r\n'
       'del /q "%KOK%\\imgui.ini" >nul 2>&1\r\n'
       'start "" "%KOK%\\bin\\d3dx_host.exe"\r\n'
       'echo host baslatildi - 8 sn isinma\r\n'
       'timeout /t 8 /nobreak >nul\r\n'
       'echo === BARE INJECT (kalkansiz, ORIJINAL DLL) ===\r\n'
       '"%KOK%\\bin\\zbx_inject.exe" --exe d3dx_host.exe "%KOK%\\dlls\\metin2-mobware-v3.dll"\r\n'
       'echo inject cikti ustte - 75 sn gozlem\r\n'
       'timeout /t 75 /nobreak >nul\r\n'
       'tasklist | findstr /i "d3dx_host"\r\n'
       'echo === PENCERELER ===\r\n'
       '"%KOK%\\bin\\zbx_pencere.exe" --list | findstr /i "ZBXHOST mobware Hata"\r\n'
       'echo === BITTI ===\r\n')
yaz(f'{KOK}\\tools\\bat\\kosu_v484_bare.bat', BAT.encode('ascii'))
cik, kod = sh(f'cmd /c "{KOK}\\tools\\bat\\kosu_v484_bare.bat"', 180)
print('=== BAT CIKTISI ===')
print(cik[:2500])

time.sleep(2)
cik, _ = sh(f'dir /b /o-d "{LOGS}"')
host_log = next((a for a in cik.split() if a.startswith('host_') and a.endswith('.log')), None)
print('[host log]', host_log)
if host_log:
    cik, _ = sh(f'findstr /i "ASAMA-2c ASAMA-3b ASAMA-4 VEH-ZIRHI" "{LOGS}\\{host_log}"')
    print('[init]', cik.strip()[:600])
    cik, _ = sh(f'findstr /i "KALP TUS" "{LOGS}\\{host_log}"')
    satirlar = [s for s in cik.splitlines() if s.strip()]
    print(f'[KALP/TUS satir sayisi] {len(satirlar)}')
    print('\n'.join(satirlar[-10:]))

cik, _ = sh('tasklist | findstr /i "d3dx_host"')
yasiyor = 'd3dx_host' in cik
print(f'[host canli] {yasiyor}')

def shot(ad):
    for d in range(3):
        r = k.cagri('shot', {}, 45)
        b64 = r.get('ret', {}).get('png') or r.get('ret', {}).get('b64') or r.get('ret', {}).get('img')
        if b64:
            veri = base64.b64decode(b64)
            yol = f'/home/z/my-project/scripts/v484_bare_{ad}.png'
            open(yol, 'wb').write(veri)
            print(f'[shot] {ad} ({len(veri):,} B)')
            return yol
        time.sleep(3)
    return None

if yasiyor:
    # host pencerelerini bul
    cik, _ = sh(f'"{BIN}\\zbx_pencere.exe" --list | findstr /i "ZBXHOST"')
    print('[host pencereleri]', cik.strip())
    hucre = re.findall(r'hwnd=([0-9A-Fa-f]{8})', cik)
    shot('once')
    for hw in hucre:
        r = k.cagri('input.keys', {'hwnd': '0x' + hw, 'keys': '{F12}'}, 25)
        print(f'[F12 -> 0x{hw}]', json.dumps(r.get('ret', r), ensure_ascii=False)[:100])
        time.sleep(1.5)
    time.sleep(6)
    shot('f12')
    # fps degisimi?
    cik, _ = sh(f'findstr /i "KALP TUS" "{LOGS}\\{host_log}"')
    satirlar = [s for s in cik.splitlines() if 'KALP' in s or 'TUS' in s]
    print('=== F12 SONRASI SON 12 ===')
    print('\n'.join(satirlar[-12:]))
    cik, _ = sh(f'dir /s /b "{KOK}\\imgui.ini" "{BIN}\\imgui.ini" 2>&1')
    print('[imgui.ini]', ' '.join(cik.split())[:150])

k.kapat()
print('=== BARE DENETIM DENESI TAMAM ===')
