#!/usr/bin/env python3
"""V483-3: VM'de inject deneyleri — 3 faz.
  FAZ-1 YALIN : host + dogrudan Singularity+Mobware inject (kontrol grubu — crash var mi?)
  FAZ-2 TAM   : host + kalkan (A6 crash-guard + anti-kapanis) — kalkan hedefleri yukler
  FAZ-3 ETKILESIM (opsiyonel, faz-2 hayattaysa): INSERT tusu + shot + win.list
Tum loglar work/vm_logs/'a cekilir, ozet raporu basilir.
Kullanim: python3 v483_3_kosu.py [1|2|3|hepsi]
"""
import sys, os, base64, time, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
TOOLS = f'{KOK}\\tools'
LOGS = f'{TOOLS}\\logs'
CIKTI = '/home/z/my-project/work/vm_logs'
os.makedirs(CIKTI, exist_ok=True)

faz = sys.argv[1] if len(sys.argv) > 1 else 'hepsi'

k = Kopru(bekle=45)
k.ac()

def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

def bekle_sn(s):
    time.sleep(s)

def host_temizle():
    sh('taskkill /f /im d3dx_host.exe 2>nul')
    sh(f'del /q "{LOGS}\\*.log" "{LOGS}\\*.txt" 2>nul')
    bekle_sn(2)

def host_yasiyor():
    cik, _ = sh('tasklist /fi "imagename eq d3dx_host.exe" | findstr /i d3dx_host')
    return bool(cik.strip()), cik.strip()

def bat_baslat(bat, ciktiAd):
    """bat'i arka planda baslat (Start-Process, cikti dosyaya)"""
    cmd = ('powershell -NoProfile -Command "Start-Process -FilePath cmd.exe '
           f"-ArgumentList '/c','\"{TOOLS}\\\\bat\\\\{bat}\"' "
           f"-WindowStyle Hidden -RedirectStandardOutput '{LOGS}\\\\{ciktiAd}' "
           f"-RedirectStandardError '{LOGS}\\\\{ciktiAd}.err'\"")
    sh(cmd, 25)

def log_listesi():
    r = k.cagri('fs.ls', {'path': LOGS}, 20)
    return {e.get('name'): e.get('size', 0) for e in (r.get('ret', {}).get('entries') or [])}

def log_cek(ad, kaydet=None):
    """log dosyasini cek: once fs.read; buyukse powershell head+tail"""
    r = k.cagri('fs.read', {'path': f'{LOGS}\\{ad}'}, 30)
    b64 = r.get('ret', {}).get('b64')
    if b64:
        veri = base64.b64decode(b64).decode('utf-8', 'replace')
    else:
        boyut = log_listesi().get(ad, 0)
        if not boyut:
            return None
        bas, _ = sh(f'powershell -NoProfile -Command "Get-Content -LiteralPath \'{LOGS}\\{ad}\' -TotalCount 200"', 30)
        kuyruk, _ = sh(f'powershell -NoProfile -Command "Get-Content -LiteralPath \'{LOGS}\\{ad}\' -Tail 400"', 30)
        veri = bas + '\n...[ARA]...\n' + kuyruk
    if kaydet:
        open(f'{CIKTI}/{kaydet}', 'w').write(veri)
    return veri

def surec_dokumu(baslik):
    yasiyor, cik = host_yasiyor()
    print(f'[{baslik}] d3dx_host yasiyor: {yasiyor}')
    if yasiyor:
        cik2, _ = sh('tasklist /fi "imagename eq d3dx_host.exe" /fo csv /nh', 15)
        print(f'[{baslik}]', ' '.join(cik2.split()))
    return yasiyor

# ================= FAZ-1: YALIN =================
if faz in ('1', 'hepsi'):
    print('=' * 60)
    print('FAZ-1 YALIN — kalkansiz dogal davranis (kontrol grubu)')
    print('=' * 60)
    host_temizle()
    bat_baslat('kosu_yalin.bat', 'bat_yalin.txt')
    # bat: 5sn isinma + inject 2 dll (~10sn) + 40sn gozlem
    for nokta in (10, 25, 45, 60):
        time.sleep(10 if nokta == 10 else 15)
        y, _ = host_yasiyor()
        print(f'  +{nokta}sn: host={"HAYATTA" if y else "OLDU"}')
        if not y and nokta >= 25:
            break
    yasiyor = surec_dokumu('FAZ-1 sonuc')
    cik = log_cek('bat_yalin.txt', 'faz1_bat.txt')
    print('--- bat ciktisi (inject asama loglari) ---')
    print((cik or '(bos)')[:3000])
    host_loglari = [a for a in log_listesi() if a.startswith('host_')]
    for a in host_loglari:
        h = log_cek(a, f'faz1_{a}')
        print(f'--- {a} (ilk 1800) ---')
        print((h or '')[:1800])
    json.dump({'yasiyor': yasiyor}, open(f'{CIKTI}/faz1_sonuc.json', 'w'))

# ================= FAZ-2: TAM (kalkanli) =================
if faz in ('2', 'hepsi'):
    print()
    print('=' * 60)
    print('FAZ-2 TAM — kalkan: A6 crash-guard + anti-kapanis + telemetri')
    print('=' * 60)
    host_temizle()
    bat_baslat('kosu_tam.bat', 'bat_tam.txt')
    # bat: 5sn isinma + kalkan inject + kalkan hedefleri yukler + 60sn gozlem
    for nokta in (10, 25, 45, 65, 80):
        time.sleep(10 if nokta == 10 else 15)
        y, _ = host_yasiyor()
        print(f'  +{nokta}sn: host={"HAYATTA" if y else "OLDU"}')
        if not y and nokta >= 25:
            break
    yasiyor = surec_dokumu('FAZ-2 sonuc')
    cik = log_cek('bat_tam.txt', 'faz2_bat.txt')
    print('--- bat ciktisi ---')
    print((cik or '(bos)')[:2000])
    kalkanlar = sorted(a for a in log_listesi() if a.startswith('kalkan_'))
    print('kalkan loglari:', kalkanlar)
    for a in kalkanlar:
        h = log_cek(a, f'faz2_{a}')
        if h:
            open(f'{CIKTI}/faz2_{a}', 'w').write(h)
            print(f'--- {a}: {len(h)} karakter cekildi (raporda analiz) ---')
    json.dump({'yasiyor': yasiyor}, open(f'{CIKTI}/faz2_sonuc.json', 'w'))

# ================= FAZ-3: ETKILESIM =================
if faz in ('3', 'hepsi'):
    print()
    print('=' * 60)
    print('FAZ-3 ETKILESIM — INSERT tusu + pencere envanteri + ekran goruntusu')
    print('=' * 60)
    yasiyor, _ = host_yasiyor()
    if not yasiyor:
        print('host olu — faz-3 atlandi (once faz-2 kalkanli koşulmali)')
    else:
        r = k.cagri('win.list', {'filter': 'ZBX'}, 25)
        pencereler = r.get('ret', {}).get('windows') or r.get('ret', [])
        print('ZBX pencereleri:', json.dumps(pencereler, ensure_ascii=False)[:600])
        # INSERT gonder — Singularity menuleri genelde INSERT ile acilir
        for h in (pencereler if isinstance(pencereler, list) else []):
            hw = h.get('hwnd') if isinstance(h, dict) else None
            if hw:
                rk = k.cagri('input.keys', {'hwnd': str(hw), 'keys': '{INSERT}'}, 20)
                print(f'INSERT -> hwnd={hw}: {json.dumps(rk.get("ret", rk))[:120]}')
                bekle_sn(2)
        bekle_sn(5)
        # ekran goruntusu
        r = k.cagri('shot', {}, 40)
        b64 = r.get('ret', {}).get('png') or r.get('ret', {}).get('b64') or r.get('ret', {}).get('img')
        if b64:
            veri = base64.b64decode(b64)
            dosya = f'{CIKTI}/faz3_ekran.png'
            open(dosya, 'wb').write(veri)
            print(f'ekran goruntusu: {dosya} ({len(veri):,} bayt)')
        else:
            print('shot donusu:', json.dumps(r.get('ret', r), ensure_ascii=False)[:300])
        # yeni pencereler (menu acildi mi?)
        r = k.cagri('win.list', {'filter': ''}, 30)
        tum = r.get('ret', {}).get('windows') or []
        yeni = [w for w in tum if isinstance(w, dict) and
                ('ZBX' in str(w.get('title', '')) or 'd3dx' in str(w.get('title', '')).lower()
                 or 'sing' in str(w.get('title', '')).lower() or 'mobware' in str(w.get('title', '')).lower())]
        print('ilgili pencereler:', json.dumps(yeni, ensure_ascii=False)[:800])

k.kapat()
print()
print('=== KOSU BETIGI TAMAM — loglar:', CIKTI, '===')
