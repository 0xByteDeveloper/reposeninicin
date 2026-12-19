#!/usr/bin/env python3
"""V484-4 FINAL: typedef-duzeltmeli host + orijinal Mobware + stealth kalkan.
Bat uzerinden: host start -> zbx_inject kalkan -> 40 sn gozlem -> pencere envanteri.
Sonra: host/kalkan loglari + F12 once/sonra shot + piksel fark analizi.
"""
import sys, os, json, base64, hashlib, time, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
BIN = f'{KOK}\\tools\\bin'
LOGS = f'{KOK}\\tools\\logs'
DZ = f'{KOK}\\tools\\__dz'
PARCA = 131072
CIKTI = '/home/z/my-project/scripts'

k = Kopru(bekle=45)
k.ac()

def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    ret = r.get('ret', {})
    return ret.get('out', ''), ret.get('exit', -1)

def yaz(path, veri):
    for d in range(4):
        r = k.cagri('fs.write', {'path': path,
                                 'b64': base64.b64encode(veri).decode()}, 45)
        if r.get('ret', {}).get('bytes') == len(veri):
            return True
        time.sleep(2 + d)
    return False

# ---------- 1) host V484 deploy ----------
sh('taskkill /f /im d3dx_host.exe >nul 2>&1')
time.sleep(2)
ham = open('/home/z/my-project/work/tools_bin/d3dx_host.exe', 'rb').read()
sha = hashlib.sha256(ham).hexdigest().upper()
n = (len(ham) + PARCA - 1) // PARCA
sh(f'del /q "{BIN}\\d3dx_host.exe" "{DZ}\\d3dx_h*.bin" 2>nul')
for i in range(n):
    yaz(f'{DZ}\\d3dx_h{i:03d}.bin', ham[i * PARCA:(i + 1) * PARCA])
birlesim = '+'.join(f'{DZ}\\d3dx_h{i:03d}.bin' for i in range(n))
sh(f'copy /b {birlesim} "{BIN}\\d3dx_host.exe" >nul', 60)
sh(f'del /q "{DZ}\\d3dx_h*.bin"')
cik, _ = sh(f'certutil -hashfile "{BIN}\\d3dx_host.exe" SHA256 | findstr /v "hash"', 45)
vm_sha = cik.strip().splitlines()[0].strip().upper() if cik.strip() else '?'
print(f'[deploy host V484] eslesti={vm_sha == sha}')
if vm_sha != sha:
    k.kapat(); sys.exit(1)

# ---------- 2) bat yaz + calistir ----------
BAT = ('@echo off\r\n'
       'setlocal enableextensions\r\n'
       'set KOK=%~dp0..\r\n'
       'taskkill /f /im d3dx_host.exe >nul 2>&1\r\n'
       'del /q "%KOK%\\logs\\*.log" >nul 2>&1\r\n'
       'del /q "%KOK%\\imgui.ini" >nul 2>&1\r\n'
       'start "" "%KOK%\\bin\\d3dx_host.exe"\r\n'
       'echo host baslatildi - 8 sn isinma\r\n'
       'timeout /t 8 /nobreak >nul\r\n'
       '"%KOK%\\bin\\zbx_inject.exe" --exe d3dx_host.exe "%KOK%\\bin\\kalkan.dll"\r\n'
       'echo inject cikti ustte - 40 sn gozlem\r\n'
       'timeout /t 40 /nobreak >nul\r\n'
       'tasklist | findstr /i "d3dx_host"\r\n'
       'echo === PENCERE ENVANTERI ===\r\n'
       '"%KOK%\\bin\\zbx_pencere.exe" --list\r\n'
       'echo === V484 KOSU BITTI ===\r\n')
yaz(f'{KOK}\\tools\\bat\\kosu_v484.bat', BAT.encode('ascii'))
cik, kod = sh(f'cmd /c "{KOK}\\tools\\bat\\kosu_v484.bat"', 150)
print('=== BAT CIKTISI ===')
print(cik[:4000])

# ---------- 3) log analizi ----------
time.sleep(3)
cik, _ = sh(f'dir /b /o-d "{LOGS}"')
loglar = cik.split()
host_log = next((a for a in loglar if a.startswith('host_') and a.endswith('.log')), None)
kalkan_log = next((a for a in loglar if a.startswith('kalkan_') and a.endswith('.log')), None)
print(f'[loglar] host={host_log} kalkan={kalkan_log}')
rapor = {'host_log': host_log, 'kalkan_log': kalkan_log}
if host_log:
    cik, _ = sh(f'findstr /i "V484 ASAMA-2 D3D11CreateDevice ACILDI TAM OK duzey SWAPCHAIN swap CIHAZ" "{LOGS}\\{host_log}"')
    print('=== HOST D3D11 ==='); print(cik[:1500])
    cik, _ = sh(f'powershell -NoProfile -Command "Get-Content \'{LOGS}\\{host_log}\' -Tail 6"')
    print('=== HOST SON 6 SATIR ==='); print(cik)
    rapor['host_d3d11'] = cik
    cik2, _ = sh(f'type "{LOGS}\\{host_log}"')
    rapor['host_tam'] = cik2
if kalkan_log:
    cik, _ = sh(f'type "{LOGS}\\{kalkan_log}"')
    print('=== KALKAN LOG ==='); print(cik[:2500])
    rapor['kalkan_tam'] = cik

# imgui.ini
cik, _ = sh(f'dir /s /b "{KOK}\\imgui.ini" "{BIN}\\imgui.ini" 2>&1')
print('[imgui.ini]', ' '.join(cik.split())[:150])

# ---------- 4) F12 once/sonra ----------
cik, _ = sh(f'"{BIN}\\zbx_pencere.exe" --list')
print('=== PENCERELER ==='); print(cik[:2000])
hostlar = re.findall(r'hwnd=([0-9A-Fa-f]{8}) pid=(\d+).*?class="([^"]*)"\s+title="([^"]*)"', cik)
print('[host pencereleri]', hostlar[:8])

def shot(ad):
    for deneme in range(3):
        r = k.cagri('shot', {}, 45)
        b64 = r.get('ret', {}).get('png') or r.get('ret', {}).get('b64') or r.get('ret', {}).get('img')
        if b64:
            veri = base64.b64decode(b64)
            yol = f'{CIKTI}/v484_final_{ad}.png'
            open(yol, 'wb').write(veri)
            print(f'[shot] {ad}: {yol} ({len(veri):,} B)')
            return yol
        time.sleep(3)
    print(f'[shot] {ad}: YOK')
    return None

shot1 = shot('f12_once')
# host pencerelerini bul (class ZBXHOST* veya title ZBX D3DX HOST)
hedefler = [h for h in hostlar if h[2].upper().startswith('ZBXHOST') or 'ZBX D3DX HOST' in (h[3] or '')]
print('[F12 hedefleri]', hedefler)
for hw, pid, cls, title in (hedefler or hostlar[:1]):
    rk = k.cagri('input.keys', {'hwnd': '0x' + hw, 'keys': '{F12}'}, 25)
    print(f'[F12 -> 0x{hw} cls={cls}]', json.dumps(rk.get('ret', rk), ensure_ascii=False)[:150])
    time.sleep(1)
time.sleep(5)
shot2 = shot('f12_sonra')
rapor['shot_once'] = shot1
rapor['shot_sonra'] = shot2
rapor['pencereler'] = hostlar

# fps karsilastirma (menu aciksa yuk artar)
if host_log:
    cik, _ = sh(f'findstr /i "KALP TUS" "{LOGS}\\{host_log}"')
    satirlar = [s for s in cik.splitlines() if s.strip()]
    print('=== HOST KALP SON 12 SATIR (F12 sonrasi) ===')
    print('\n'.join(satirlar[-12:]))

json.dump(rapor, open(f'{CIKTI}/v484_4_final.json', 'w'), indent=1, ensure_ascii=False, default=str)
k.kapat()
print('=== FINAL TEST TAMAM ===')
