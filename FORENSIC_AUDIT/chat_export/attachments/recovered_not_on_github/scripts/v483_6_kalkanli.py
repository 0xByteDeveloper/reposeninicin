#!/usr/bin/env python3
"""V483-6: kalkan V482-c ile kalkanli deney (kosu_tam2.bat) —
asilma tesisi + uzun gozlem + log cekme."""
import sys, os, time, base64, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
TOOLS = f'{KOK}\\tools'
LOGS = f'{TOOLS}\\logs'
CIKTI = '/home/z/my-project/work/vm_logs'
os.makedirs(CIKTI, exist_ok=True)

k = Kopru(bekle=45)
k.ac()

def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

def log_listesi():
    r = k.cagri('fs.ls', {'path': LOGS}, 20)
    return {e.get('name'): e.get('size', 0) for e in (r.get('ret', {}).get('entries') or [])}

def log_cek(ad, kaydet):
    r = k.cagri('fs.read', {'path': f'{LOGS}\\{ad}'}, 40)
    b64 = r.get('ret', {}).get('b64')
    if b64:
        veri = base64.b64decode(b64).decode('utf-8', 'replace')
        open(f'{CIKTI}/{kaydet}', 'w').write(veri)
        return veri
    return None

# temizle + baslat
sh('taskkill /f /im d3dx_host.exe 2>nul')
time.sleep(1)
sh(f'del /q "{LOGS}\\*.log" "{LOGS}\\*.txt" 2>nul')
cmd = ('powershell -NoProfile -Command "Start-Process -FilePath cmd.exe '
       f"-ArgumentList '/c','\"{TOOLS}\\\\bat\\\\kosu_tam2.bat\"' "
       f"-WindowStyle Hidden -RedirectStandardOutput '{LOGS}\\\\bat_tam2.txt' "
       f"-RedirectStandardError '{LOGS}\\\\bat_tam2.err'\"")
sh(cmd, 25)
print('kosu_tam2.bat baslatildi — 150 sn gozlem (2x25 sn zaman asimi + kalan)')

for nokta in range(15, 160, 15):
    time.sleep(15)
    y, _ = sh('tasklist /fi "imagename eq d3dx_host.exe" | findstr /i d3dx')
    boyutlar = {a: b for a, b in log_listesi().items() if a.startswith('kalkan_') or a.startswith('host_')}
    print(f'  +{nokta}sn host={"HAYATTA" if y.strip() else "OLDU"} loglar={boyutlar}')
    if not y.strip() and nokta >= 30:
        break

# loglari cek
for ad, boyut in log_listesi().items():
    if ad.startswith(('kalkan_', 'host_', 'bat_tam2')):
        v = log_cek(ad, f'faz2c_{ad}')
        print(f'[cekildi] {ad}: {len(v) if v else 0} karakter')

# kalkan logunu ozetle goster
kalkanlar = sorted(a for a in log_listesi() if a.startswith('kalkan_') and a.endswith('.log'))
if kalkanlar:
    v = log_cek(kalkanlar[-1], f'faz2c_{kalkanlar[-1]}')
    print()
    print('=' * 70)
    print(f'KALKAN LOG ({kalkanlar[-1]}) — tam icerik:')
    print('=' * 70)
    print(v[:12000] if v else '(bos)')

k.kapat()
print()
print('=== FAZ-2c TAMAM ===')
