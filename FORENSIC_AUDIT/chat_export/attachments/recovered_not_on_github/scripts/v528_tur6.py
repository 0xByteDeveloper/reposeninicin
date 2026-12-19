#!/usr/bin/env python3
"""v528_tur6 — SAF /proc sürücüsü (gdbstub YOK).
Kanıtlanmış gerçekler:
  - qemu -R modunda konuk VA = konak VA → /proc/pid/mem erişir
  - ntdll stub'ları (PRIVATE r--p) → /proc pwrite COW ile yazar
  - KUSD 0x7FFE0300 (SHARED r--s tmpmap) → wineserver'ın fd'sinden dosyaya yaz
  - qemu V528e: PRIVATE r-- dosya eşlemeleri RWX maplenir → mhook stub yazabilir
  - TB bayatlığı zararsız: bayat TB = orijinal çalışan stub; mhook yazınca tazelenir
Akış: wineserver → loader → ntdll görünür görünmez 247 stub kanonikleştir +
mini-stub → FB izle → INSERT → zengin kare → kanıt.
"""
import os, subprocess, sys, time, shutil, struct
from collections import Counter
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
PENCERE = (0x7bcf0000, 0x7bd20000)
STUB_AD = 0x7FFE0300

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
    out = subprocess.run(['pgrep', '-f', 'qemu-i386.*metin2'],
                         capture_output=True, text=True).stdout.split()
    return [int(x) for x in out]

def ntdll_hazir(pid):
    try:
        for satir in open(f'/proc/{pid}/maps'):
            if 'i386-windows/ntdll.dll' in satir:
                return True
    except OSError:
        pass
    return False

def stublari_yamala(fd):
    """PENCERE'de BA imm FF D2 ara → imm'leri 0x7FFE0300 yap."""
    sonuc = []
    a = PENCERE[0]
    while a < PENCERE[1]:
        try:
            veri = os.pread(fd, 0x800, a)
        except OSError:
            veri = b''
        if veri:
            i = 0
            while True:
                i = veri.find(b'\xBA', i)
                if i < 0:
                    break
                if i + 7 <= len(veri) and veri[i+5:i+7] == b'\xFF\xD2':
                    imm = struct.unpack_from('<I', veri, i+1)[0]
                    if 0x7BC00000 <= imm < 0x7C000000:
                        sonuc.append((a + i, imm))
                i += 1
        a += 0x800
    if not sonuc:
        return 0, None
    dispatcher = Counter(imm for _, imm in sonuc).most_common(1)[0][0]
    n = 0
    for adres, imm in sonuc:
        if imm == dispatcher:
            os.pwrite(fd, struct.pack('<I', STUB_AD), adres + 1)
            n += 1
    return n, dispatcher

def mini_stub_yaz(dispatcher):
    """0x7FFE0300 (KUSD) — wineserver'ın tmpmap fd'sinden dosyaya yaz."""
    WS = subprocess.run(['pgrep', '-f', 'qemu-i386.*wineserver'],
                        capture_output=True, text=True).stdout.split()
    for ws in WS:
        ws = int(ws)
        try:
            adlar = os.listdir(f'/proc/{ws}/fd')
        except OSError:
            continue
        for f in adlar:
            try:
                hedef = os.readlink(f'/proc/{ws}/fd/{f}')
            except OSError:
                continue
            if 'tmpmap' in hedef:
                mini = b'\xBA' + struct.pack('<I', dispatcher) + b'\xFF\xE2'
                try:
                    fd = os.open(f'/proc/{ws}/fd/{f}', os.O_RDWR)
                    os.pwrite(fd, mini, 0x300)
                    geri = os.pread(fd, 7, 0x300)
                    os.close(fd)
                    if geri == mini:
                        print(f'  mini-stub @0x7FFE0300 ← tmpmap(fd {f}, ws {ws}) OK', flush=True)
                        return True
                except OSError:
                    continue
    return False

def ana():
    subprocess.run(['pkill', '-f', 'qemu-i386'], capture_output=True)
    time.sleep(1)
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
                     env=env, stdout=open(f'{KUR}/ws_t6.log', 'w'),
                     stderr=subprocess.STDOUT, start_new_session=True)
    time.sleep(3)
    kosum = subprocess.Popen(
        [Q, '-cpu', 'qemu32,-hypervisor', '-R', '0xC0000000', '-L', R,
         '-plugin', '/home/z/my-project/scripts/kozcpuid_v528.so',
         f'{R}/usr/lib/wine/wine.real', 'metin2-mobware-v3-loader.V525.exe'],
        cwd=MOB, env=env, stdout=open(f'{KUR}/ld_t6.log', 'w'),
        stderr=subprocess.STDOUT)
    t0 = time.time()
    kanca_tamam = False
    insert_say = 0
    zengin = 0
    n = 0
    try:
        while time.time() - t0 < 480:
            # ---- FAZ A: /proc kanca (0.5 sn yoklama) ----
            if not kanca_tamam:
                pids = loader_pid()
                if pids:
                    pid = pids[0]
                    if ntdll_hazir(pid):
                        fd = os.open(f'/proc/{pid}/mem', os.O_RDWR)
                        adet, dispatcher = stublari_yamala(fd)
                        if adet and dispatcher:
                            ok = mini_stub_yaz(dispatcher)
                            # doğrulama
                            v = os.pread(fd, 7, 0x7bcfbeb0)
                            v2 = os.pread(fd, 7, STUB_AD)
                            os.close(fd)
                            print(f'[t+{time.time()-t0:.0f}] KANCA: {adet} stub (disp 0x{dispatcher:08x}) '
                                  f'mini={ok} stubörnek={v.hex()} k0300={v2.hex()}', flush=True)
                            if adet:
                                kanca_tamam = True
                        else:
                            os.close(fd) if fd else None
                time.sleep(0.5)
                continue
            # ---- FAZ B: FB izleme ----
            time.sleep(8)
            t = int(time.time() - t0)
            n += 1
            p = f'/tmp/v528t6_{n:02d}.png'
            if fb(p):
                beyaz, kirmizi, renkli = metrik(p)
                canli = kosum.poll() is None
                print(f'[t+{t:3d}] beyaz={beyaz:.1f}% kirmizi={kirmizi} renkli={renkli} canli={canli}', flush=True)
                if t > 130 and insert_say == 0 and canli:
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
            p = f'/tmp/v528t6_{i:02d}.png'
            if os.path.exists(p):
                shutil.copy(p, f'{KANIT}/v528_fb_{i:02d}.png')

if __name__ == '__main__':
    ana()
