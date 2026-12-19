#!/usr/bin/env python3
"""v528_tur7 — UNPACKED loader + v528_kanaca2 (giriş-form stub'ları)
otomatik ERKEN yama (0.5 sn yoklama) + FB izleme + INSERT + kanıt.
"""
import os, subprocess, sys, time, shutil, importlib.util
from PIL import Image

KUR = '/home/z/my-project/work/kur'
KANIT = '/home/z/my-project/download/v528_kanit'
os.makedirs(KANIT, exist_ok=True)
HOSTX = '/home/z/my-project/work/hostx'
W = '/home/z/my-project/work'
R = W + '/w32root'
Q = W + '/qemu-10.0.13/build-koz/qemu-i386'
P3 = W + '/w32prefix3'
MOB = P3 + '/dosdevices/c:/mobware'
XENV = dict(os.environ, DISPLAY=':99', XAUTHORITY='/tmp/xvfb_auth',
            LD_LIBRARY_PATH=f'{HOSTX}/usr/lib/x86_64-linux-gnu')
XDOTOOL = f'{HOSTX}/usr/bin/xdotool'

spec = importlib.util.spec_from_file_location('k2', '/home/z/my-project/scripts/v528_kanaca2.py')
k2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(k2)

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
    ornek = [px[x, y] for y in range(0, 800, 8) for x in range(0, 1280, 8)]
    beyaz = 100*sum(1 for p in ornek if p >= (240, 240, 240))/len(ornek)
    kirmizi = sum(1 for p in ornek if p[0] > 150 and p[1] < 110 and p[2] < 110)
    renkli = sum(1 for p in ornek if abs(p[0]-p[1]) > 25 or abs(p[1]-p[2]) > 25)
    return beyaz, kirmizi, renkli

def loader_pid():
    # qemu, konuk exe adına comm'u DEĞİŞTİRİR — ayırt edici işaret: -cpu qemu32,-hypervisor
    out = subprocess.run(['pgrep', '-f', 'qemu32,-hypervisor'],
                         capture_output=True, text=True).stdout.split()
    pids = []
    for p in out:
        try:
            cmd = open(f'/proc/{p}/cmdline').read()
            if 'metin2' in cmd and 'wineserver' not in cmd:
                pids.append(int(p))
        except OSError:
            pass
    return pids

def ana():
    subprocess.run(['pkill', '-f', 'qemu-i386'], capture_output=True)
    time.sleep(1)
    env = dict(os.environ,
               WINEPREFIX=P3, WINEARCH='win32', DISPLAY=':99',
               XAUTHORITY='/tmp/xvfb_auth', WINELOADERNOEXEC='1',
               WINEDLLOVERRIDES='mscoree,mshtml=', LIBGL_ALWAYS_SOFTWARE='1',
               GALLIUM_DRIVER='llvmpipe',
               QEMU_CHAIN_GATE=f'{R}/bin/zincir.sh',
               QEMU_CHAIN_LOG=f'{W}/kur/zincir_t7.log',
               QEMU_ET_DYN_BASE='0x70000000',
               KOZ_RWX_RDONLY='1',
               WINEDEBUG='-all')
    subprocess.Popen([Q, '-L', R, f'{R}/usr/lib/wine/wineserver', '-d'],
                     env=env, stdout=open(f'{KUR}/ws_t7.log', 'w'),
                     stderr=subprocess.STDOUT, start_new_session=True)
    time.sleep(3)
    kosum = subprocess.Popen(
        [Q, '-cpu', 'qemu32,-hypervisor', '-R', '0xC0000000', '-L', R,
         f'{R}/usr/lib/wine/wine.real', 'metin2-mobware-v3-loader.UNPACKED.exe'],
        cwd=MOB, env=env, stdout=open(f'{KUR}/ld_t7.log', 'w'),
        stderr=subprocess.STDOUT)
    t0 = time.time()
    kanca_tamam = False
    insert_say = 0
    zengin = 0
    n = 0
    try:
        while time.time() - t0 < 420:
            # ---- FAZ A: erken yama (0.4 sn yoklama) ----
            if not kanca_tamam:
                pids = loader_pid()
                if pids:
                    fd = None
                    try:
                        pid = pids[0]
                        bolge = k2.maps_oku(pid)
                        if bolge:
                            fd = os.open(f'/proc/{pid}/mem', os.O_RDWR)
                            yamalar = k2.tara_ve_yamala(fd, bolge[0], bolge[1])
                            if yamalar:
                                n2 = k2.uygulama(fd, yamalar)
                                ok = k2.gecit_yaz()
                                kanca_tamam = n2 == len(yamalar) and ok
                                print(f'[t+{time.time()-t0:.0f}] KANCA2: {n2}/{len(yamalar)} stub, geçit={ok}', flush=True)
                    except Exception as e:
                        pass
                    finally:
                        if fd is not None:
                            try:
                                os.close(fd)
                            except OSError:
                                pass
                time.sleep(0.4)
                continue
            # ---- FAZ B: FB izleme ----
            time.sleep(8)
            t = int(time.time() - t0)
            n += 1
            p = f'/tmp/v528t7_{n:02d}.png'
            if fb(p):
                beyaz, kirmizi, renkli = metrik(p)
                canli = kosum.poll() is None
                print(f'[t+{t:3d}] beyaz={beyaz:.1f}% kirmizi={kirmizi} renkli={renkli} canli={canli}', flush=True)
                if t > 90 and insert_say == 0 and canli:
                    print(f'[t+{t}] INSERT (menü toggle)', flush=True)
                    xkey('Insert')
                    insert_say += 1
                    time.sleep(4)
                    continue
                if beyaz > 6 or renkli > 35:
                    zengin += 1
                    shutil.copy(p, f'{KANIT}/v528_zengin_{zengin}.png')
                    print(f'[t+{t}] ZENGİN EKRAN #{zengin}!', flush=True)
                    if zengin >= 3:
                        break
        print(f'[SON] kanca={kanca_tamam} insert={insert_say} zengin={zengin} rc={kosum.poll()}', flush=True)
    finally:
        if kosum.poll() is None:
            kosum.terminate()
        for i in range(1, n+1):
            p = f'/tmp/v528t7_{i:02d}.png'
            if os.path.exists(p):
                shutil.copy(p, f'{KANIT}/v528_fb_{i:02d}.png')

if __name__ == '__main__':
    ana()
