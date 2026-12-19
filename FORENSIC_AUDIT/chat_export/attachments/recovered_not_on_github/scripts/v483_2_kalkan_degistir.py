#!/usr/bin/env python3
"""V483-2: deploy sonrasi VM tools guncellemesi.
  1) yeni kalkan.dll (V482-b, A6 crash-guard) — 3 parca fs.write + copy /b + SHA256 dogrula
  2) kalkan.cfg yaz (mod=canli, kara_esik=3, hedef listesi)
  3) kosu_koruma.bat yaz (yalniz Singularity, tek-hedef izole deney)
Not: zip icindeki kalkan.dll eski surumdu; bu betik uzerine yazar.
"""
import sys, os, base64, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
TOOLS = f'{KOK}\\tools'
DZ = f'{TOOLS}\\__dz'
KALKAN = '/home/z/my-project/work/tools_bin/kalkan.dll'
KAL_Hedef = f'{TOOLS}\\bin\\kalkan.dll'

CFG = (
    "# kalkan.cfg — ZBX V483 (crash-guard ayarlari)\r\n"
    "mod=canli\r\n"
    "kara_esik=3\r\n"
    "# hedef listesi (ZBX_KALKAN env yoksa bu satir kullanilir)\r\n"
    f"{TOOLS}\\dlls\\Singularity_final.UNPACKED.dll;{TOOLS}\\dlls\\metin2-mobware-v3.UNPACKED.dll\r\n"
).replace(f'{TOOLS}', KOK + '\\tools')

BAT_KORUMA = """@echo off
setlocal enableextensions
set KOK=%~dp0..
set ZBX_KALKAN=%KOK%\\dlls\\Singularity_final.UNPACKED.dll
echo === ZBX V483 deney: KORUMALI tek-hedef (Singularity + kalkan A6 crash-guard) ===
del /q "%KOK%\\logs\\*.log" 2>nul
start "" "%KOK%\\bin\\d3dx_host.exe"
echo host baslatildi — 5 sn isinma...
timeout /t 5 /nobreak >nul
"%KOK%\\bin\\zbx_inject.exe" --exe d3dx_host.exe "%KOK%\\bin\\kalkan.dll"
echo kalkan yerlesti — hedefi kalkan yukleyecek, 90 sn gozlem...
timeout /t 90 /nobreak >nul
tasklist | findstr /i "d3dx_host"
echo === KORUMALI deney bitti ===
"""

BAT_TAM2 = """@echo off
setlocal enableextensions
set KOK=%~dp0..
set ZBX_KALKAN=%KOK%\\dlls\\Singularity_final.UNPACKED.dll;%KOK%\\dlls\\metin2-mobware-v3.UNPACKED.dll
echo === ZBX V483-c deney: KALKANLI V482-c (zaman asimli yukleyici + asilma tesisi) ===
del /q "%KOK%\\logs\\*.log" 2>nul
start "" "%KOK%\\bin\\d3dx_host.exe"
echo host baslatildi — 5 sn isinma (ZBX_KALKAN env ile)...
timeout /t 5 /nobreak >nul
"%KOK%\\bin\\zbx_inject.exe" --exe d3dx_host.exe "%KOK%\\bin\\kalkan.dll"
echo kalkan yerlesti — hedef basina 25 sn zaman asimi + 80 sn gozlem...
timeout /t 130 /nobreak >nul
tasklist | findstr /i "d3dx_host"
echo === KALKANLI V482-c deney bitti ===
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

# ---------- 1. kalkan.dll guncelle (3 parca) ----------
veri = open(KALKAN, 'rb').read()
sha = hashlib.sha256(veri).hexdigest().upper()
print(f'[kalkan] {len(veri):,} bayt, sha256={sha[:24]}...')
sh(f'md "{DZ}" 2>nul')
P = (len(veri) + 2) // 3
okhepsi = True
for i in range(3):
    parca = veri[i * P:(i + 1) * P]
    if not parca:
        continue
    ok = yaz(f'{DZ}\\k{i}.bin', parca)
    print(f'  k{i}: {len(parca):,} bayt {"OK" if ok else "HATA"}')
    okhepsi = okhepsi and ok
if not okhepsi:
    print('!! parca yazilamadi'); k.kapat(); sys.exit(1)

sh(f'del /q "{KAL_Hedef}" 2>nul')
cik, kod = sh(f'copy /b "{DZ}\\k0.bin"+"{DZ}\\k1.bin"+"{DZ}\\k2.bin" "{KAL_Hedef}" >nul', 60)
cik, _ = sh(f'certutil -hashfile "{KAL_Hedef}" SHA256 | findstr /v "hash"', 45)
vm_sha = cik.strip().splitlines()[0].strip().upper() if cik else '?'
eslesti = vm_sha.startswith(sha[:24])
print(f'[kalkan] vm sha={vm_sha[:24]}... eslesti={eslesti}')
if not eslesti:
    print('!! kalkan.dll hash uyusmadi'); k.kapat(); sys.exit(1)
sh(f'del /q "{DZ}\\k0.bin" "{DZ}\\k1.bin" "{DZ}\\k2.bin"')

# ---------- 2. kalkan.cfg ----------
ok = yaz(f'{TOOLS}\\kalkan.cfg', CFG.encode())
print(f'[cfg] kalkan.cfg yazildi={ok}')

# ---------- 3. kosu_koruma.bat + kosu_tam2.bat ----------
ok = yaz(f'{TOOLS}\\bat\\kosu_koruma.bat', BAT_KORUMA.encode())
print(f'[bat] kosu_koruma.bat yazildi={ok}')
ok2 = yaz(f'{TOOLS}\\bat\\kosu_tam2.bat', BAT_TAM2.encode())
print(f'[bat] kosu_tam2.bat yazildi={ok2}')

# dogrulama: cfg + bat icerigi oku geri
r = k.cagri('fs.read', {'path': f'{TOOLS}\\kalkan.cfg'}, 20)
geri = base64.b64decode(r.get('ret', {}).get('b64', '')).decode('utf-8', 'replace')
print('[cfg icerik]', geri.replace('\r\n', ' | ')[:200])

k.kapat()
print('=== KALKAN GUNCELLEME TAMAM ===' if eslesti and ok else '=== SORUN ===')
sys.exit(0 if eslesti and ok else 1)
