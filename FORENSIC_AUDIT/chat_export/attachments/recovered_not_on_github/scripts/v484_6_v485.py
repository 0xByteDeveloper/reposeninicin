#!/usr/bin/env python3
"""V484-6: KALKAN V485 (exec-dogrulamali IPTAL) + orijinal Mobware + D3D11 cihazli host.
120 sn gozlem: host yasiyor mu? IPTAL zinciri kirildi mi? F12 menu tepkisi?
"""
import sys, os, json, base64, hashlib, time, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
BIN = f'{KOK}\\tools\\bin'
LOGS = f'{KOK}\\tools\\logs'
DZ = f'{KOK}\\tools\\__dz'
PARCA = 131072

k = Kopru(bekle=45)
k.ac()
def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)
def yaz(path, veri):
    for d in range(4):
        r = k.cagri('fs.write', {'path': path, 'b64': base64.b64encode(veri).decode()}, 45)
        if r.get('ret', {}).get('bytes') == len(veri): return True
        time.sleep(2+d)
    return False

# kalkan V485 deploy
ham = open('/home/z/my-project/work/tools_bin/kalkan.dll', 'rb').read()
sha = hashlib.sha256(ham).hexdigest().upper()
n = (len(ham) + PARCA - 1) // PARCA
sh(f'del /q "{BIN}\\kalkan.dll" "{DZ}\\kalkan*.bin" 2>nul')
for i in range(n):
    yaz(f'{DZ}\\kalkan{i:03d}.bin', ham[i * PARCA:(i + 1) * PARCA])
birlesim = '+'.join(f'{DZ}\\kalkan{i:03d}.bin' for i in range(n))
sh(f'copy /b {birlesim} "{BIN}\\kalkan.dll" >nul', 60)
sh(f'del /q "{DZ}\\kalkan*.bin"')
cik, _ = sh(f'certutil -hashfile "{BIN}\\kalkan.dll" SHA256 | findstr /v "hash"', 45)
vm_sha = cik.strip().splitlines()[0].strip().upper() if cik.strip() else '?'
print(f'[kalkan V485 deploy] eslesti={vm_sha == sha}')
if vm_sha != sha:
    k.kapat(); sys.exit(1)

BAT = ('@echo off\r\n'
       'setlocal enableextensions\r\n'
       'set KOK=%~dp0..\r\n'
       'taskkill /f /im d3dx_host.exe >nul 2>&1\r\n'
       'del /q "%KOK%\\logs\\*.log" >nul 2>&1\r\n'
       'start "" "%KOK%\\bin\\d3dx_host.exe"\r\n'
       'timeout /t 8 /nobreak >nul\r\n'
       'echo === V485 KALKANLI KOSU (orijinal DLL, stealth+exec-dogrulama) ===\r\n'
       '"%KOK%\\bin\\zbx_inject.exe" --exe d3dx_host.exe "%KOK%\\bin\\kalkan.dll"\r\n'
       'timeout /t 120 /nobreak >nul\r\n'
       'tasklist | findstr /i "d3dx_host"\r\n'
       '"%KOK%\\bin\\zbx_pencere.exe" --list | findstr /i "ZBXHOST"\r\n'
       'echo === BITTI ===\r\n')
yaz(f'{KOK}\\tools\\bat\\kosu_v485.bat', BAT.encode('ascii'))
cik, kod = sh(f'cmd /c "{KOK}\\tools\\bat\\kosu_v485.bat"', 220)
print('=== BAT (son 800) ===')
print(cik[-800:])

time.sleep(2)
cik, _ = sh(f'dir /b /o-d "{LOGS}"')
host_log = next((a for a in cik.split() if a.startswith('host_') and a.endswith('.log')), None)
kalkan_log = next((a for a in cik.split() if a.startswith('kalkan_') and a.endswith('.log')), None)
print(f'[loglar] host={host_log} kalkan={kalkan_log}')
cik, _ = sh('tasklist | findstr /i "d3dx_host"')
yasiyor = 'd3dx_host' in cik
print(f'[HOST CANLI] {yasiyor}')

if kalkan_log:
    cik, _ = sh(f'findstr /i "BANNER STEALTH A6 ref0 KILIT CRASH IPTAL DURUM ALARM KARA" "{LOGS}\\{kalkan_log}"')
    satirlar = cik.splitlines()
    iptal = sum(1 for s in satirlar if 'IPTAL' in s and 'calismadan' in s)
    crash = sum(1 for s in satirlar if s.startswith('') and 'CRASH kod' in s)
    print(f'[kalkan] CRASH={crash} IPTAL={iptal}')
    print('[kalkan son 12]')
    print('\n'.join(satirlar[-12:]))
if host_log:
    cik, _ = sh(f'findstr /i "KALP TUS" "{LOGS}\\{host_log}"')
    satirlar = [s for s in cik.splitlines() if s.strip()]
    print(f'[host KALP satiri] {len(satirlar)}')
    print('\n'.join(satirlar[-8:]))

def shot(ad):
    for d in range(3):
        r = k.cagri('shot', {}, 45)
        b64 = r.get('ret', {}).get('png') or r.get('ret', {}).get('b64') or r.get('ret', {}).get('img')
        if b64:
            veri = base64.b64decode(b64)
            yol = f'/home/z/my-project/scripts/v485_{ad}.png'
            open(yol, 'wb').write(veri)
            print(f'[shot] {ad} ({len(veri):,} B)')
            return yol
        time.sleep(3)
    return None

if yasiyor:
    cik, _ = sh(f'"{BIN}\\zbx_pencere.exe" --list | findstr /i "ZBXHOST"')
    hucre = re.findall(r'hwnd=([0-9A-Fa-f]{8})', cik)
    print('[host pencereleri]', hucre)
    shot('once')
    for hw in hucre:
        r = k.cagri('input.keys', {'hwnd': '0x' + hw, 'keys': '{F12}'}, 25)
        print(f'[F12 -> 0x{hw}]', json.dumps(r.get('ret', r), ensure_ascii=False)[:100])
        time.sleep(1.5)
    time.sleep(6)
    shot('f12')
    if host_log:
        cik, _ = sh(f'findstr /i "KALP TUS" "{LOGS}\\{host_log}"')
        satirlar = [s for s in cik.splitlines() if s.strip()]
        print('=== F12 SONRASI SON 10 ===')
        print('\n'.join(satirlar[-10:]))
    cik, _ = sh(f'dir /s /b "{KOK}\\imgui.ini" "{BIN}\\imgui.ini" 2>&1')
    print('[imgui.ini]', ' '.join(cik.split())[:150])

json.dump({'host_yasiyor': yasiyor}, open('/home/z/my-project/scripts/v484_6_v485.json', 'w'))
k.kapat()
print('=== V485 TEST TAMAM ===')
