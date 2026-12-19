#!/usr/bin/env python3
"""V484 teslimat: csrss dialogunu kapat + kanit dosyalarini indir."""
import sys, os, json, base64, re, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = r'C:\Users\Admib\Desktop\zbx4_yeni_kopru'
LOGS = KOK + r'\tools\logs'
HEDEF = '/home/z/my-project/download/v484_kanit'
os.makedirs(HEDEF, exist_ok=True)

DOSYALAR = [
    (LOGS + r'\kalkan_4816.log', 'v484_kalkan4816_V485_stealth_2iptal_sessiz_cikis.log'),
    (LOGS + r'\kalkan_744.log', 'v484_kalkan744_V484_crash_firtinasi_3kurtarma.log'),
    (LOGS + r'\host_4816.log', 'v484_host4816_d3d11cihaz_OK_swapchain_cpp_kurtarma.log'),
    (LOGS + r'\host_2672.log', 'v484_host2672_bare_d3d11acik_1sn_olum.log'),
    (LOGS + r'\host_4196.log', 'v484_host4196_bare_d3d0_yenisurucu_olum.log'),
    (KOK + r'\dxdiag_yeni.txt', 'v484_dxdiag_yeni_surucu_9_17_11_5.txt'),
    (r'C:\dx11_alive.txt', 'v484_dx11_probe_x64_ImGui_3_kare.txt'),
    (KOK + r'\tools\kalkan.cfg', 'v484_kalkan_cfg.txt'),
    (LOGS + r'\inject_3104.log', 'v484_inject_3104.log'),
]

k = Kopru(bekle=90)
k.ac()
def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

# 1) csrss dialogunu kapat (guncel hwnd bul -> WM_CLOSE)
cik, _ = sh(KOK.replace('\\', '\\\\') and
            r'"%s\tools\bin\zbx_pencere.exe" --list | findstr /i "UNPACKED"' % KOK)
print('[dialog pencereleri]', cik.strip()[:200])
hw = re.search(r'hwnd=([0-9A-Fa-f]{8})', cik)
if hw:
    hexad = hw.group(1)
    cik2, _ = sh(r'"%s\tools\bin\zbx_pencere.exe" --post 0x%s 0x10 0 0' % (KOK, hexad))
    print('[WM_CLOSE 0x%s]' % hexad, cik2.strip()[:120])
    time.sleep(2)
    cik3, _ = sh(r'"%s\tools\bin\zbx_pencere.exe" --list | findstr /i "UNPACKED"' % KOK)
    print('[hala var mi]', cik3.strip()[:120] or 'KAPANDI')

# 2) kanit dosyalari
for kaynak, ad in DOSYALAR:
    r = k.cagri('fs.read', {'path': kaynak}, timeout=60)
    b64 = r.get('ret', {}).get('b64')
    if not b64:
        print(f'[YOK] {ad}')
        continue
    veri = base64.b64decode(b64)
    open(os.path.join(HEDEF, ad), 'wb').write(veri)
    print(f'[OK] {ad}: {len(veri):,} bayt')
k.kapat()

# 3) yerel kanitlar (screenshotlar + binaryler) kopyala
import shutil
YEREL = [
    ('/home/z/my-project/scripts/v484_shot_dx11probe.png', 'v484_kanit_dx11_imgui_panel_ekranda.png'),
    ('/home/z/my-project/scripts/v484_final_f12_once.png', 'v484_final_f12_once.png'),
    ('/home/z/my-project/scripts/v484_final_f12_sonra.png', 'v484_final_f12_sonra.png'),
    ('/home/z/my-project/work/tools_bin/kalkan.dll', 'bin_kalkan_V485.dll'),
    ('/home/z/my-project/work/tools_bin/d3dx_host.exe', 'bin_d3dx_host_V484b.exe'),
]
for kaynak, ad in YEREL:
    if os.path.exists(kaynak):
        shutil.copy(kaynak, os.path.join(HEDEF, ad))
        print(f'[KOPIA] {ad}')
print('=== KANIT ARSIVI HAZIR ===')
