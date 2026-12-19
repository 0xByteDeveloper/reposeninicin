#!/usr/bin/env python3
"""V484-3: ANA MENU TESTI — orijinal Mobware + stealth kalkan + FL-esnek host.
1) eski surecleri kapat  2) V484 host+kalkan deploy  3) kalkan.cfg (orijinal DLL)
4) host baslat -> kalkan inject -> bekle  5) F12 once/sonra ekran + imgui.ini + loglar
"""
import sys, os, json, base64, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
BIN = f'{KOK}\\tools\\bin'
DLLS = f'{KOK}\\tools\\dlls'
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

def yaz(path, veri, etiket=''):
    for d in range(4):
        r = k.cagri('fs.write', {'path': path,
                                 'b64': base64.b64encode(veri).decode()}, 45)
        ok = r.get('ret', {}).get('bytes') == len(veri)
        if not ok:
            print(f'  [yaz-hata {etiket}] deneme={d} ret={str(r.get("ret", r))[:120]}')
        if ok:
            return True
        time.sleep(2 + d)
    return False

def deploy(lokal, hedef):
    ham = open(lokal, 'rb').read()
    sha = hashlib.sha256(ham).hexdigest().upper()
    sh(f'del /q "{hedef}" 2>nul')
    n = (len(ham) + PARCA - 1) // PARCA
    etiket = os.path.basename(lokal).split('.')[0][:6]   # LINUX yolundan al (hedef ters-baksilasilidir)
    for i in range(n):
        if not yaz(f'{DZ}\\{etiket}{i:03d}.bin', ham[i * PARCA:(i + 1) * PARCA], etiket):
            print(f'!! parca {i} yazilamadi ({etiket})')
            return None
    birlesim = '+'.join(f'{DZ}\\{etiket}{i:03d}.bin' for i in range(n))
    sh(f'copy /b {birlesim} "{hedef}" >nul', 60)
    sh(f'del /q {DZ}\\{etiket}*.bin')
    cik, _ = sh(f'certutil -hashfile "{hedef}" SHA256 | findstr /v "hash"', 45)
    vm_sha = cik.strip().splitlines()[0].strip().upper() if cik.strip() else '?'
    ok = vm_sha == sha
    print(f'[deploy] {os.path.basename(hedef)}: {len(ham):,} B eslesti={ok}')
    return ok

# ---------- 0) temizlik ----------
print(sh('taskkill /f /im dx11_guicontrol.exe /im d3dx_host.exe 2>&1')[0].strip())
sh(f'del /q "{LOGS}\\*.log" 2>nul')

# ---------- 1) V484 binaryleri ----------
ok1 = deploy('/home/z/my-project/work/tools_bin/d3dx_host.exe', f'{BIN}\\d3dx_host.exe')
ok2 = deploy('/home/z/my-project/work/tools_bin/kalkan.dll', f'{BIN}\\kalkan.dll')
if not (ok1 and ok2):
    print('!! deploy hatasi'); k.kapat(); sys.exit(1)

# ---------- 2) kalkan.cfg: ORIJINAL DLL (file-corrupted cozumu) ----------
CFG = ('mod=canli\r\n'
       'stealth=acik\r\n'
       'kara_esik=3\r\n'
       f'{DLLS}\\metin2-mobware-v3.dll\r\n')
yaz(f'{KOK}\\tools\\kalkan.cfg', CFG.encode('ascii'))
cik, _ = sh(f'type "{KOK}\\tools\\kalkan.cfg"')
print('[cfg]', ' | '.join(cik.strip().splitlines()))

# orijinal DLL hash kontrolu (yerel kopya ile)
lok_orij = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
sha_lok = hashlib.sha256(open(lok_orij, 'rb').read()).hexdigest().upper()
cik, _ = sh(f'certutil -hashfile "{DLLS}\\metin2-mobware-v3.dll" SHA256 | findstr /v "hash"', 45)
vm_sha = cik.strip().splitlines()[0].strip().upper() if cik.strip() else '?'
print(f'[orijinal dll] eslesti={vm_sha == sha_lok}')

# ---------- 3) host baslat + kalkan inject ----------
sh(f'start "" "{BIN}\\d3dx_host.exe"')
print('[host] baslatildi — 8 sn init (D3D9 + D3D11-FLEX + D3DX isinma)')
time.sleep(8)
cik, kod = sh(f'"{BIN}\\zbx_inject.exe" --exe d3dx_host.exe "{BIN}\\kalkan.dll"', 90)
print('[inject]', cik.strip()[-500:])

# ---------- 4) gozlem ----------
time.sleep(35)
cik, _ = sh('tasklist | findstr /i "d3dx_host"')
yasiyor = 'd3dx_host' in cik
print(f'[host yasiyor] {yasiyor}  {cik.strip()[:80]}')

# kalkan + host loglari
cik, _ = sh(f'dir /b /o-d "{LOGS}"')
print('[loglar]', ' '.join(cik.split())[:200])
kalkan_log = None
host_log = None
for ad in cik.split():
    if ad.startswith('kalkan_') and ad.endswith('.log'):
        kalkan_log = ad; break
for ad in cik.split():
    if ad.startswith('host_') and ad.endswith('.log'):
        host_log = ad; break
rapor = {'host_yasiyor': yasiyor, 'kalkan_log': kalkan_log, 'host_log': host_log}
if kalkan_log:
    cik, _ = sh(f'type "{LOGS}\\{kalkan_log}"')
    print('=== KALKAN LOG ==='); print(cik[:3000]); rapor['kalkan_icerik'] = cik
if host_log:
    cik, _ = sh(f'type "{LOGS}\\{host_log}"')
    print('=== HOST LOG (ilk 1500) ==='); print(cik[:1500]); rapor['host_icerik'] = cik

# imgui.ini arama (Mobware ImGui init kaniti)
cik, _ = sh(f'dir /s /b "{KOK}\\imgui.ini" "{BIN}\\imgui.ini" "%USERPROFILE%\\imgui.ini" C:\\mobware_mt2 2>&1')
print('[imgui.ini]', ' '.join(cik.split())[:200])

# ---------- 5) F12 once/sonra ekran ----------
def shot(ad):
    r = k.cagri('shot', {}, 40)
    b64 = r.get('ret', {}).get('png') or r.get('ret', {}).get('b64') or r.get('ret', {}).get('img')
    if b64:
        veri = base64.b64decode(b64)
        yol = f'{CIKTI}/v484_{ad}.png'
        open(yol, 'wb').write(veri)
        print(f'[shot] {ad}: {yol} ({len(veri):,} B)')
        return yol
    print(f'[shot] {ad}: YOK', json.dumps(r.get('ret', r), ensure_ascii=False)[:150])
    return None

r = k.cagri('win.list', {'filter': 'ZBX'}, 25)
pencereler = r.get('ret', {}).get('windows') or []
print('[ZBX pencereleri]', json.dumps(pencereler, ensure_ascii=False)[:400])
rapor['pencereler'] = pencereler

shot('menu_once')
# F12 gonder (host penceresine)
for h in (pencereler if isinstance(pencereler, list) else []):
    hw = h.get('hwnd') if isinstance(h, dict) else None
    if hw:
        rk = k.cagri('input.keys', {'hwnd': str(hw), 'keys': '{F12}'}, 20)
        print('[F12 ->]', hw, json.dumps(rk.get('ret', rk), ensure_ascii=False)[:120])
        break
time.sleep(4)
shot('menu_sonra')

json.dump(rapor, open(f'{CIKTI}/v484_3_menu.json', 'w'), indent=1, ensure_ascii=False)
k.kapat()
print('=== MENU TESTI TAMAM ===')
