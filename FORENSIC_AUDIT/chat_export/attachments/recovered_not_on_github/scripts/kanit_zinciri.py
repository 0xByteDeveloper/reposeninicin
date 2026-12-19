#!/usr/bin/env python3
"""V483-k ana deneysel zincir: Mobware inject'li canli host uzerinde
menu kanit zinciri:
  A) fps gozle (kanca kurulumu = fps dususu)
  B) menu kapali: F1 -> host log 'TUS F1' BEKLENIR
  C) F12 (menu ac) -> fps degisimi
  D) menu acik: F1 -> log GELMEMELI (ImGui WndProc kancasi yutuyor)
  E) F12 (menu kapat) + F1 -> log geri
"""
import sys, time, base64
sys.path.insert(0, '/home/z/my-project/scripts')
from zbx import Kopru

LOG = r"C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\logs\host_756.log"
HWND = "0x00200360"

k = Kopru(bekle=120)
k.ac()

def log_cek():
    r = k.cagri('fs.read', {"path": LOG}, timeout=45)
    return base64.b64decode(r['ret']['b64']).decode('utf-8', 'replace')

def fps(icerik):
    kalp = [s for s in icerik.splitlines() if 'KALP' in s]
    if not kalp: return None
    try: return int(kalp[-1].split('fps~')[1].split()[0])
    except Exception: return None

def tus_logu(icerik):
    return [s[12:90] for s in icerik.splitlines() if 'TUS ' in s]

def tus_bas(t):
    r = k.cagri('input.keys', {"hwnd": HWND, "keys": t}, timeout=25)
    return r.get('ret', {}).get('sent')

try:
    # A) kanca kuruluyor mu — 50 sn izle
    print("[A] kanca kurulum izlemesi (50 sn)...")
    b0 = time.time(); i0 = log_cek()
    while time.time() - b0 < 50:
        time.sleep(10)
        i1 = log_cek()
        f = fps(i1)
        print(f"  fps={f}")
        if f is not None and fps(i0) is not None and f < fps(i0) - 15:
            print("  >>> KANCA KURULDU (fps belirgin dustu)")
            break
        i0 = i1
    # B) menu kapali: F1
    tus_bas("{F1}")
    time.sleep(2.5)
    iB = log_cek()
    print(f"[B] menu kapali F1 -> TUS loglari: {tus_logu(iB)[-3:]}")
    # C) F12 menu ac
    tus_bas("{F12}")
    time.sleep(4)
    iC = log_cek()
    print(f"[C] F12 sonrasi fps={fps(iC)}")
    # D) menu acik: F1
    tus_bas("{F1}")
    time.sleep(2.5)
    iD = log_cek()
    print(f"[D] menu acik F1 -> TUS loglari: {tus_logu(iD)[-3:]}")
    # E) F12 kapat + F1
    tus_bas("{F12}")
    time.sleep(4)
    tus_bas("{F1}")
    time.sleep(2.5)
    iE = log_cek()
    print(f"[E] menu kapatildi + F1 -> TUS loglari: {tus_logu(iE)[-3:]}")
    print(f"[E] son fps={fps(iE)}")
finally:
    k.kapat()
