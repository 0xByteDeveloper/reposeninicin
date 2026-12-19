#!/usr/bin/env python3
"""V483-7: kalkan V482-e yukle + SOLO deney bats (Singularity tek / Mobware tek).
DllMain cagri gorunurlugu acildi — asilma oncesi ne cagirdigini gorecegiz."""
import sys, os, base64, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
TOOLS = f'{KOK}\\tools'
DZ = f'{TOOLS}\\__dz'
LOGS = f'{TOOLS}\\logs'

def bat(hedef_ad, gozlem, etiket):
    return f"""@echo off
setlocal enableextensions
set KOK=%~dp0..
set ZBX_KALKAN=%KOK%\\dlls\\{hedef_ad}
echo === ZBX V483-e SOLO deney: {etiket} + kalkan V482-e ===
del /q "%KOK%\\logs\\*.log" 2>nul
start "" "%KOK%\\bin\\d3dx_host.exe"
echo host baslatildi — 5 sn isinma...
timeout /t 5 /nobreak >nul
"%KOK%\\bin\\zbx_inject.exe" --exe d3dx_host.exe "%KOK%\\bin\\kalkan.dll"
echo kalkan yerlesti — hedef yukleniyor (25 sn zaman asimi) + {gozlem} sn gozlem...
timeout /t {gozlem + 35} /nobreak >nul
tasklist | findstr /i "d3dx_host"
echo === SOLO deney bitti ===
"""

k = Kopru(bekle=45)
k.ac()

def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

def yaz(path, veri, deneme=4):
    for d in range(deneme):
        r = k.cagri('fs.write', {'path': path,
                                 'b64': base64.b64encode(veri).decode()}, 45)
        if r.get('ret', {}).get('bytes') == len(veri):
            return True
        time.sleep(2 + d)
    return False

# 0) host'u kapat
sh('taskkill /f /im d3dx_host.exe 2>nul')

# 1) kalkan V482-e
veri = open('/home/z/my-project/work/tools_bin/kalkan.dll', 'rb').read()
sha = hashlib.sha256(veri).hexdigest().upper()
sh(f'md "{DZ}" 2>nul')
P = (len(veri) + 2) // 3
okler = [yaz(f'{DZ}\\k{i}.bin', veri[i * P:(i + 1) * P]) for i in range(3)]
print('[kalkan-e] parcalar:', okler)
sh(f'del /q "{TOOLS}\\bin\\kalkan.dll" 2>nul')
sh(f'copy /b "{DZ}\\k0.bin"+"{DZ}\\k1.bin"+"{DZ}\\k2.bin" "{TOOLS}\\bin\\kalkan.dll" >nul', 60)
cik, _ = sh(f'certutil -hashfile "{TOOLS}\\bin\\kalkan.dll" SHA256 | findstr /v "hash"', 45)
vm_sha = cik.strip().splitlines()[0].strip().upper() if cik else '?'
print('[kalkan-e] eslesti:', vm_sha.startswith(sha[:24]))
sh(f'del /q "{DZ}\\k?.bin"')

# 2) solo bats
yaz(f'{TOOLS}\\bat\\kosu_sing.bat', bat('Singularity_final.UNPACKED.dll', 60, 'Singularity SOLO').encode())
yaz(f'{TOOLS}\\bat\\kosu_mobware.bat', bat('metin2-mobware-v3.UNPACKED.dll', 60, 'Mobware SOLO').encode())
yaz(f'{TOOLS}\\bat\\kosu_vmp.bat', bat('Singularity.vmp.dll;C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools\\dlls\\metin2-mobware-v3.dll', 60, 'VMP ORIJINALLERI (paketli)').encode())
print('[bat] solo bats yazildi')

k.kapat()
print('=== HAZIR ===')
