#!/usr/bin/env python3
"""Menü tuşu taramasi: aday tuşlari bas, fps tepkisini izle.
Menü AÇIK = render yuku = dusuk fps; KAPALI = 62 fps."""
import sys, time, base64
sys.path.insert(0, '/home/z/my-project/scripts')
from zbx import Kopru

LOG = r"C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\logs\host_2396.log"
HWND = "0x1C02E2"
ADAYLAR = ["{F1}", "{F2}", "{F11}", "{F12}", "{HOME}", "{END}", "{DELETE}", "{INSERT}"]

k = Kopru(bekle=120)
k.ac()

def fps_oku():
    r = k.cagri('fs.read', {"path": LOG}, timeout=45)
    icerik = base64.b64decode(r['ret']['b64']).decode('utf-8', 'replace')
    kalp = [s for s in icerik.splitlines() if 'KALP' in s]
    if not kalp:
        return None, None
    son = kalp[-1]
    try:
        fps = int(son.split('fps~')[1].split()[0])
    except Exception:
        fps = None
    return fps, son[12:20]

try:
    fps0, ts0 = fps_oku()
    print(f"baslangic fps={fps0}")
    for tus in ADAYLAR:
        r = k.cagri('input.keys', {"hwnd": HWND, "keys": tus}, timeout=25)
        time.sleep(4.5)
        fps, ts = fps_oku()
        isaret = "  <<< DEGISIM!" if (fps0 and fps and abs(fps - fps0) > 15) else ""
        print(f"{tus:>10} -> fps={fps} ({ts}){isaret}")
        if fps is not None:
            fps0 = fps
finally:
    k.kapat()
