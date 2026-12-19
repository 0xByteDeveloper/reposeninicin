#!/usr/bin/env python3
"""v528_tur3 — SON SÜRÜCÜ: kanca-yamalı V525 loader turu.
Akış:
  1) loader'ı (KOZ_STUB_PAGE'li yamalı qemu altında) başlat
  2) wine süreci ntdll'i yükleyince kancaları kanonik forma çevir (v528_kanaca)
  3) FB'yi izle: diyalog (BEYAZ% + kırmızı) → ENTER; t>150 → INSERT (menü)
  4) zengin kare → kanıt + VLM
"""
import os, subprocess, sys, time, shutil, importlib.util
from PIL import Image

# kanca modülünü süreç-içi al (subprocess gecikmesi yok — pencere ~5 sn)
spec = importlib.util.spec_from_file_location('kanca', '/home/z/my-project/scripts/v528_kanaca.py')
kanca = importlib.util.module_from_spec(spec); spec.loader.exec_module(kanca)

KUR = '/home/z/my-project/work/kur'
KANIT = '/home/z/my-project/download/v528_kanit'
os.makedirs(KANIT, exist_ok=True)
HOSTX = '/home/z/my-project/work/hostx'
XENV = dict(os.environ, DISPLAY=':99', XAUTHORITY='/tmp/xvfb_auth',
            LD_LIBRARY_PATH=f'{HOSTX}/usr/lib/x86_64-linux-gnu')
XDOTOOL = f'{HOSTX}/usr/bin/xdotool'

def xkey(k):
    try:
        r = subprocess.run([XDOTOOL, 'key', k], env=XENV,
                           capture_output=True, text=True, timeout=15)
        print(f'[xkey] {k} rc={r.returncode}', flush=True)
    except Exception as e:
        print(f'[xkey] {k} HATA {e}', flush=True)

def fb(yol):
    try:
        subprocess.run(['python3', '/home/z/my-project/scripts/xvfb_fb_ss.py', yol],
                       capture_output=True, text=True, timeout=30)
    except Exception:
        pass
    return os.path.exists(yol) and os.path.getsize(yol) > 3000

def metrik(yol):
    img = Image.open(yol).convert('RGB')
    px = img.load()
    w, h = img.size
    ornek = [px[x, y] for y in range(0, h, 8) for x in range(0, w, 8)]
    beyaz = 100*sum(1 for p in ornek if p >= (240, 240, 240))/len(ornek)
    kirmizi = sum(1 for p in ornek if p[0] > 150 and p[1] < 110 and p[2] < 110)
    renkli = sum(1 for p in ornek if abs(p[0]-p[1]) > 25 or abs(p[1]-p[2]) > 25)
    return beyaz, kirmizi, renkli

def qemu_loader_pid():
    out = subprocess.run(['pgrep', '-f', 'wine.real metin2-mobware'],
                        capture_output=True, text=True).stdout.split()
    return [int(x) for x in out]

def ana():
    # 0) temizlik
    subprocess.run(['pkill', '-f', 'qemu.*wineserver'], capture_output=True)
    subprocess.run(['pkill', '-f', 'wine.real metin2'], capture_output=True)
    time.sleep(1)

    kosum = subprocess.Popen(['bash', '/home/z/my-project/scripts/v528_loader_kos.sh'],
                             stdout=open(f'{KUR}/loader_kosu3.log', 'w'),
                             stderr=subprocess.STDOUT,
                             env=dict(os.environ, SURE='480'))
    t0 = time.time()
    kanca_tamam = False
    enter_say = 0
    insert_say = 0
    zengin = 0
    n = 0
    try:
        while time.time() - t0 < 500:
            # --- FAZ A: kanca yaması — ntdll görünür görünmez (1 sn yoklama) ---
            if not kanca_tamam:
                try:
                    pids = kanca.pidler('wine.real metin2')
                    for pid in pids:
                        if kanca.kanca_yamala(pid, 0):
                            kanca_tamam = True
                            print(f'[t+{time.time()-t0:.0f}] KANCA YAMASI OTURDU (pid {pid})', flush=True)
                            break
                except Exception as e:
                    pass
            bekle = 10 if kanca_tamam else 1.0
            time.sleep(bekle)
            t = int(time.time() - t0)
            # --- FB izleme (kanca oturduktan sonra yoğun; öncesi seyrek) ---
            if not (kanca_tamam or (t % 10) < 2):
                continue
            n += 1
            p = f'/tmp/v528t3_{n:02d}.png'
            if fb(p):
                beyaz, kirmizi, renkli = metrik(p)
                canli = kosum.poll() is None
                print(f'[t+{t:3d}] beyaz={beyaz:.1f}% kirmizi={kirmizi} renkli={renkli} canli={canli} kanca={kanca_tamam}', flush=True)
                # diyalog: küçük beyaz + kırmızı X
                if 0.4 < beyaz < 6 and kirmizi >= 1 and enter_say < 4:
                    print(f'[t+{t}] DIALOG → ENTER', flush=True)
                    xkey('Return')
                    enter_say += 1
                    time.sleep(6)
                    continue
                # menü toggle
                if t > 150 and insert_say == 0 and canli and kanca_tamam:
                    print(f'[t+{t}] INSERT (menü toggle)', flush=True)
                    xkey('Insert')
                    insert_say += 1
                    time.sleep(5)
                    continue
                if beyaz > 7 or renkli > 40:
                    zengin += 1
                    shutil.copy(p, f'{KANIT}/v528_zengin_{zengin}.png')
                    print(f'[t+{t}] ZENGİN EKRAN #{zengin}!', flush=True)
                    if zengin >= 3:
                        break
            else:
                if t % 10 == 0:
                    print(f'[t+{t}] fb-alınamadı', flush=True)
        print(f'[SON] enter={enter_say} insert={insert_say} zengin={zengin} rc={kosum.poll()} kanca={kanca_tamam}', flush=True)
    finally:
        if kosum.poll() is None:
            kosum.terminate()
        for i in range(1, n+1):
            p = f'/tmp/v528t3_{i:02d}.png'
            if os.path.exists(p):
                shutil.copy(p, f'{KANIT}/v528_fb_{i:02d}.png')

if __name__ == '__main__':
    ana()
