#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V488 · 17 — NİHAİ ZİNCİR (x2 + x3):
A) Singularity: host → kalkan488 (HWBP YOK — VMP anti-debug'dan kaçın) → Singularity
   → 30sn → F12/INSERT/HOME tuşları → her adımda ekran görüntüsü + süreç-durumu kanıtı (x3)
B) Mobware: TEMİZ host (kalkansız — Themida!) → Mobware → tuşlar → ekran görüntüleri
Not: loglar fs.read(base64) ile okunur (sh/Get-Content güvenilmez)."""
import sys, os, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
KANIT = '/home/z/my-project/scripts/v488_sdumps'
os.makedirs(KANIT, exist_ok=True)

k = Kopru(bekle=240); k.ac()
def sh(cmd, bekle=40):
    r = k.cagri('sh', {"cmd": cmd}, bekle)
    return (r.get('ret') or {}).get('out', '')
def fsread(path, lokal=None):
    r = k.cagri('fs.read', {'path': path}, 60)
    b = (r.get('ret') or {}).get('b64')
    if not b: return None
    veri = base64.b64decode(b)
    if lokal: open(lokal, 'wb').write(veri)
    return veri
def shot(ad):
    r = k.cagri('shot', {'name': f'v488_{ad}'}, 40)
    b = (r.get('ret') or {}).get('b64')
    if b:
        veri = base64.b64decode(b)
        open(f'{KANIT}/ss_{ad}.png', 'wb').write(veri)
        print(f'[ss] {ad}: {len(veri)}B')
        return True
    print(f'[ss] {ad}: HATA')
    return False
def tus(vk, bekle=3):
    ps = ("$s='[DllImport(\"user32.dll\")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);"
          " [DllImport(\"user32.dll\")] public static extern IntPtr FindWindowW(string c, string t);';"
          " Add-Type -MemberDefinition $s -Name U -Namespace W;"
          f" $h=[W.U]::FindWindowW($null,'{HOST_TITLE}');"
          f" if($h -ne [IntPtr]::Zero){{ [W.U]::PostMessage($h,0x100,[IntPtr]{vk},[IntPtr]0);"
          f" [W.U]::PostMessage($h,0x101,[IntPtr]{vk},[IntPtr]0); Write-Host 'OK' }} else {{ Write-Host 'HWND0' }}")
    o = sh(f'powershell -NoProfile -Command "{ps}"', 20)
    print(f'   tus 0x{vk:X} → {o.strip()[-20:]}')
    time.sleep(bekle)

# ============ A) SINGULARITY ============
print("========== A) SINGULARITY ==========")
sh('taskkill /f /im d3dx_host.exe & taskkill /f /im dump_host2.exe', 15)
time.sleep(2)
sh('del /q ' + KOK.replace('\\', '\\\\') + '\\logs\\kalkan_*.log 2>nul', 10)

# cfg: HWBP YOK (tarayici_rva yok) — anti-debug güvenli
CFG = ("stealth=acik\r\ncikis_guard=acik\r\ngenel_koruma=acik\r\nguvenli_okuma=acik\r\n"
       "hedef_yukle=kapali\r\nkara_esik=9999\r\nmod=canli\r\n"
       + KOK + "\\dlls\\Singularity.vmp.dll\r\n")
r = k.cagri('fs.write', {'path': f'{KOK}\\kalkan.cfg', 'b64': base64.b64encode(CFG.encode()).decode()}, 20)
print('cfg (HWBP kapali):', (r.get('ret') or {}).get('bytes') == len(CFG))

sh(f'start "" /D {KOK} {KOK}\\bin\\d3dx_host.exe')
time.sleep(8)
# gerçek pencere başlığını bul
o = sh(f'{KOK}\\bin\\zbx_pencere.exe --list', 20)
print("pencere listesi (ilk 500):", o[:500])
HOST_TITLE = 'ZBX D3DX HOST [D3D9]'
for satir in o.split('\n'):
    if 'D3DX' in satir or 'HOST' in satir:
        # başlık formatına göre ayıkla
        import re
        m = re.search(r'\[(.+?)\]', satir)
        if m: HOST_TITLE = m.group(1)
print("kullanılacak başlık:", HOST_TITLE)

print("--- kalkan488 (V487c-dengi, HWBP yok)")
print(sh(f'{KOK}\\bin\\zbx_inject.exe --exe d3dx_host.exe --bekle 5000 {KOK}\\bin\\kalkan488.dll', 40)[:300])
time.sleep(4)
# kalkan logu kanıtı
pidler = sh(f'powershell -NoProfile -Command "(Get-Process d3dx_host).Id"').strip()
print("host pid:", pidler)
log = fsread(f'{KOK}\\logs\\kalkan_{pidler}.log', f'{KANIT}/kalkan_sing.log')
if log: print(f"kalkan log: {len(log)}B — banner:", log.decode(errors='replace')[:120].replace(chr(10), ' | '))

print("--- Singularity enjekte")
print(sh(f'{KOK}\\bin\\zbx_inject.exe --exe d3dx_host.exe --bekle 8000 {KOK}\\dlls\\Singularity.vmp.dll', 60)[:300])
print("--- 30 sn init beklemesi")
time.sleep(30)
print("süreç (x3 kanıtı — canlı mı?):", sh('tasklist | findstr /i d3dx_host').strip())
shot('sing_bos')          # menü kapalı durum

print("--- F12 (menü açma tuşu)")
tus(0x7B); shot('sing_f12')
print("--- INSERT")
tus(0x2D); shot('sing_insert')
print("--- HOME")
tus(0x24); shot('sing_home')
print("--- F12 tekrar (kapat/aç)")
tus(0x7B); shot('sing_f12b')
print("süreç hâlâ canlı mı:", sh('tasklist | findstr /i d3dx_host').strip())

# kalkan logu tekrar (CRASH/GUARD satırları = x3 kanıtı)
log = fsread(f'{KOK}\\logs\\kalkan_{pidler}.log', f'{KANIT}/kalkan_sing_son.log')
if log:
    metin = log.decode(errors='replace')
    print(f"kalkan log sonunda: {len(meten) if False else len(metin)}B")
    kritik = [s for s in metin.split('\n') if 'CRASH' in s or 'GUARD' in s or 'IPTAL' in s or 'NtTerminate' in s]
    print(f"CRASH/GUARD satırı: {len(kritik)}")
    for s in kritik[:8]: print("   ", s[:150])

# ============ B) MOBWARE (TEMİZ HOST — kalkansız) ============
print("\n========== B) MOBWARE (temiz host) ==========")
sh('taskkill /f /im d3dx_host.exe', 15)
time.sleep(2)
sh(f'start "" /D {KOK} {KOK}\\bin\\d3dx_host.exe')
time.sleep(8)
HOST_TITLE = 'ZBX D3DX HOST [D3D9]'
print("--- Mobware enjekte (kalkansız)")
print(sh(f'{KOK}\\bin\\zbx_inject.exe --exe d3dx_host.exe --bekle 8000 {KOK}\\dlls\\metin2-mobware-v3.dll', 90)[:400])
print("--- 20 sn beklemek")
time.sleep(20)
print("süreç:", sh('tasklist | findstr /i d3dx_host').strip())
shot('mob_bos')
for ad, vk in [('f12', 0x7B), ('insert', 0x2D), ('home', 0x24), ('end', 0x23), ('f11', 0x7A), ('f10', 0x79)]:
    tus(vk, bekle=4)
    shot(f'mob_{ad}')
print("süreç sonu:", sh('tasklist | findstr /i d3dx_host').strip())
# host logu
pidler = sh('powershell -NoProfile -Command "(Get-Process d3dx_host -ErrorAction SilentlyContinue).Id"').strip()
if pidler:
    log = fsread(f'{KOK}\\logs\\host_{pidler}.log', f'{KANIT}/host_mob.log')
    if log: print(f"host log: {len(log)}B")

k.kapat()
print("\nV488 nihai zincir bitti")
