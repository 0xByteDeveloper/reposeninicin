#!/usr/bin/env python3
"""v528_tur4 — gdbstub kanca-yamalı SON loader turu.
Akış:
  1) wineserver başlat (temiz, danssız)
  2) loader'ı -g tcp:4321 ile başlat (gdbstub → konuk belleğine erişim)
  3) gdb bağlan → konuk devam → 1 sn yoklamayla ntdll stublarını kanonik forma yamala → ayrıl
  4) FB izle: diyalog → ENTER (yama tuttuysa GELMEMELİ); t>150 → INSERT (menü)
  5) zengin kare → kanıt + VLM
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

spec = importlib.util.spec_from_file_location('gk', '/home/z/my-project/scripts/v528_gdb_kanca.py')
gk = importlib.util.module_from_spec(spec); spec.loader.exec_module(gk)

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

def ana():
    subprocess.run(['pkill', '-f', 'qemu-i386'], capture_output=True)
    time.sleep(1)
    # wineserver (temiz başlangıç)
    env = dict(os.environ,
               WINEPREFIX=P3, WINEARCH='win32', DISPLAY=':99',
               XAUTHORITY='/tmp/xvfb_auth', WINELOADERNOEXEC='1',
               WINEDLLOVERRIDES='mscoree,mshtml=', LIBGL_ALWAYS_SOFTWARE='1',
               GALLIUM_DRIVER='llvmpipe',
               QEMU_CHAIN_GATE=f'{R}/bin/zincir.sh',
               QEMU_CHAIN_LOG=f'{W}/kur/zincir_ld.log',
               QEMU_ET_DYN_BASE='0x70000000',
               KOZ_CPUID_LOG='/tmp/koz_cpuid_v528.log',
               KOZ_RWX_RDONLY='1',
               WINEDEBUG='+loaddll')
    subprocess.Popen([Q, '-L', R, f'{R}/usr/lib/wine/wineserver', '-d'],
                     stdout=open(f'{KUR}/ws_t4.log', 'w'), stderr=subprocess.STDOUT,
                     start_new_session=True)
    time.sleep(3)
    # loader (gdbstub ile)
    kosum = subprocess.Popen(
        [Q, '-cpu', 'qemu32,-hypervisor', '-R', '0xC0000000', '-L', R,
         '-plugin', '/home/z/my-project/scripts/kozcpuid_v528.so',
         '-g', '4321,suspend=n',
         f'{R}/usr/lib/wine/wine.real', 'metin2-mobware-v3-loader.V525.exe'],
        cwd=MOB, env=env, stdout=open(f'{KUR}/ld_t4.log', 'w'),
        stderr=subprocess.STDOUT)
    t0 = time.time()
    kanca_tamam = False
    gdb = None
    enter_say = 0
    insert_say = 0
    zengin = 0
    n = 0
    try:
        while time.time() - t0 < 500:
            # ---- FAZ A: gdb bağlan + kanca yaması ----
            if not kanca_tamam:
                try:
                    gdb = gk.Gdb()
                    gdb.komut(b'qSupported:multiprocess+')
                    gdb.devam()
                except Exception as e:
                    print(f'[t+{time.time()-t0:.0f}] gdb bekleniyor: {e}', flush=True)
                    time.sleep(2)
                    continue
                for deneme in range(1, 70):
                    time.sleep(1.0)
                    gdb.durdur()
                    try:
                        if gk.kanca_yamala(gdb, deneme):
                            kanca_tamam = True
                            break
                    except Exception as e:
                        print(f'  [d{deneme}] {e}', flush=True)
                    try:
                        gdb.devam()
                    except Exception:
                        pass
                try:
                    if kanca_tamam:
                        gdb.ayri()
                        print(f'[t+{time.time()-t0:.0f}] KANCA OTURDU + AYRILDI', flush=True)
                    else:
                        gdb.ayri()
                        print('!! kanca penceresi kaçtı — yamasız devam', flush=True)
                except Exception:
                    pass
                if not kanca_tamam:
                    continue
            # ---- FAZ B: izleme ----
            time.sleep(8)
            t = int(time.time() - t0)
            n += 1
            p = f'/tmp/v528t4_{n:02d}.png'
            if fb(p):
                beyaz, kirmizi, renkli = metrik(p)
                canli = kosum.poll() is None
                print(f'[t+{t:3d}] beyaz={beyaz:.1f}% kirmizi={kirmizi} renkli={renkli} canli={canli}', flush=True)
                if 0.4 < beyaz < 6 and kirmizi >= 1 and enter_say < 3:
                    print(f'[t+{t}] DIALOG → ENTER', flush=True)
                    xkey('Return')
                    enter_say += 1
                    continue
                if t > 140 and insert_say == 0 and canli:
                    print(f'[t+{t}] INSERT (menü toggle)', flush=True)
                    xkey('Insert')
                    insert_say += 1
                    time.sleep(4)
                    continue
                if beyaz > 7 or renkli > 40:
                    zengin += 1
                    shutil.copy(p, f'{KANIT}/v528_zengin_{zengin}.png')
                    print(f'[t+{t}] ZENGİN EKRAN #{zengin}!', flush=True)
                    if zengin >= 3:
                        break
        print(f'[SON] kanca={kanca_tamam} enter={enter_say} insert={insert_say} zengin={zengin} rc={kosum.poll()}', flush=True)
    finally:
        if kosum.poll() is None:
            kosum.terminate()
        for i in range(1, n+1):
            p = f'/tmp/v528t4_{i:02d}.png'
            if os.path.exists(p):
                shutil.copy(p, f'{KANIT}/v528_fb_{i:02d}.png')

if __name__ == '__main__':
    ana()
