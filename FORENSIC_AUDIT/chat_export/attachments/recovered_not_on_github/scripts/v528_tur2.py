#!/usr/bin/env python3
"""v528_tur2 — V525 loader tezgah turu v2: xdotool (XTEST) tuş enjeksiyonu.
ENTER → 'Error at hooking API' diyaloğunu kapat; INSERT → ImGui menüsünü aç.
FB izleme: xvfb_fb_ss.py + beyaz/kırmızı/renkli metrikleri.
"""
import os, subprocess, sys, time, shutil
from PIL import Image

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
        print(f'[xkey] {k} rc={r.returncode} {r.stdout.strip()[:30]}{r.stderr.strip()[:80]}', flush=True)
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

def ana():
    kosum = subprocess.Popen(['bash', '/home/z/my-project/scripts/v528_loader_kos.sh'],
                             stdout=open(f'{KUR}/loader_kosu2.log', 'w'),
                             stderr=subprocess.STDOUT,
                             env=dict(os.environ, SURE='480'))
    t0 = time.time()
    n = 0
    enter_say = 0
    insert_say = 0
    zengin = 0
    try:
        while time.time() - t0 < 470:
            time.sleep(12)
            t = int(time.time() - t0)
            n += 1
            p = f'/tmp/v528t2_{n:02d}.png'
            if not fb(p):
                print(f'[t+{t}] fb alınamadı', flush=True)
                continue
            beyaz, kirmizi, renkli = metrik(p)
            canli = kosum.poll() is None
            print(f'[t+{t:3d}] beyaz={beyaz:.1f}% kirmizi={kirmizi} renkli={renkli} canli={canli}', flush=True)
            # diyalog imzası: küçük beyaz bölge + kırmızı X simgesi
            if 0.4 < beyaz < 6 and kirmizi >= 1 and enter_say < 4:
                print(f'[t+{t}] DIALOG → ENTER (#{enter_say+1})', flush=True)
                xkey('Return')
                enter_say += 1
                time.sleep(6)
                continue
            # menü toggle denemesi (unpack sonrası, süreç canlıyken)
            if t > 180 and insert_say == 0 and canli:
                print(f'[t+{t}] INSERT (menü toggle)', flush=True)
                xkey('Insert')
                insert_say += 1
                time.sleep(5)
                continue
            # zengin ekran (büyük beyaz panel = menü!)
            if beyaz > 7 or renkli > 40:
                zengin += 1
                shutil.copy(p, f'{KANIT}/v528_zengin_{zengin}.png')
                print(f'[t+{t}] ZENGİN EKRAN #{zengin} → kanıta kopyalandı', flush=True)
                if zengin >= 3:
                    break
        print(f'[tur-bitti] enter={enter_say} insert={insert_say} zengin={zengin} rc={kosum.poll()}', flush=True)
    finally:
        if kosum.poll() is None:
            kosum.terminate()
        # en kareler kanıta
        for i in range(1, n+1):
            p = f'/tmp/v528t2_{i:02d}.png'
            if os.path.exists(p):
                shutil.copy(p, f'{KANIT}/v528_fb_{i:02d}.png')

if __name__ == '__main__':
    ana()
