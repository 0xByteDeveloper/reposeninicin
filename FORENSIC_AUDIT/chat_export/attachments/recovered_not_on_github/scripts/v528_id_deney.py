#!/usr/bin/env python3
"""v528_id_deney — NtQueryAttributesFile stub id'sini Windows adaylarıyla dene.
Her deneme: dosyaya yaz → koş → diyalog metnini /proc'tan oku.
Kazanç: diyalog yok ya da FARKLI API adı → o id doğru!
"""
import os, struct, subprocess, time, sys

YOL = '/home/z/my-project/work/w32root/usr/lib/i386-linux-gnu/wine/i386-windows/ntdll.dll'
W = '/home/z/my-project/work'
R = W + '/w32root'
Q = W + '/qemu-10.0.13/build-koz/qemu-i386'
P3 = W + '/w32prefix3'
MOB = P3 + '/dosdevices/c:/mobware'

ADAYLAR = [0xd4, 0xd9, 0xc1, 0x91, 0x63, 0x7a, 0x8b, 0x59]
STUB_OFF = 0xc5b0    # id=0x7D olan stub (NtQueryAttributesFile)

def id_yazir(aday):
    data = bytearray(open(YOL, 'rb').read())
    struct.pack_into('<I', data, STUB_OFF + 1, aday)
    open(YOL, 'wb').write(bytes(data))

def temizle():
    subprocess.run(['pkill', '-f', 'qemu-i386'], capture_output=True)
    time.sleep(1)

def kosu(sure=55):
    env = dict(os.environ,
               WINEPREFIX=P3, WINEARCH='win32', DISPLAY=':99',
               XAUTHORITY='/tmp/xvfb_auth', WINELOADERNOEXEC='1',
               WINEDLLOVERRIDES='mscoree,mshtml=',
               QEMU_CHAIN_GATE=f'{R}/bin/zincir.sh',
               QEMU_ET_DYN_BASE='0x70000000', KOZ_RWX_RDONLY='1',
               WINEDEBUG='-all')
    subprocess.run(['pkill', '-f', 'qemu.*wineserver'], capture_output=True)
    time.sleep(1)
    subprocess.Popen([Q, '-L', R, f'{R}/usr/lib/wine/wineserver', '-d'],
                     env=env, stdout=open('/tmp/ws_id.log', 'w'),
                     stderr=subprocess.STDOUT, start_new_session=True)
    time.sleep(3)
    subprocess.Popen(
        [Q, '-cpu', 'qemu32,-hypervisor', '-R', '0xC0000000', '-L', R,
         f'{R}/usr/lib/wine/wine.real', 'metin2-mobware-v3-loader.UNPACKED.exe'],
        cwd=MOB, env=env, stdout=open('/tmp/ld_id.log', 'w'),
        stderr=subprocess.STDOUT, start_new_session=True)

def loader_pid():
    out = subprocess.run(['pgrep', '-f', 'qemu32,-hypervisor'],
                         capture_output=True, text=True).stdout.split()
    for p in out:
        try:
            cmd = open(f'/proc/{p}/cmdline').read()
            if 'metin2' in cmd and 'wineserver' not in cmd:
                return int(p)
        except OSError:
            pass
    return None

def mesaj_oku():
    pid = loader_pid()
    if not pid:
        return None
    try:
        fd = os.open(f'/proc/{pid}/mem', os.O_RDONLY)
    except OSError:
        return None
    hedef = 'Error at hooking API'.encode('utf-16-le')
    bul = None
    try:
        for pg in range(20):
            ad = 0x31f000 + pg * 0x1000
            try:
                veri = os.pread(fd, 0x1000, ad)
            except OSError:
                break
            i = veri.find(hedef)
            if i >= 0:
                bul = veri[i:i+900].decode('utf-16-le', errors='ignore')
                break
    finally:
        os.close(fd)
    return bul

def ana():
    for aday in ADAYLAR:
        print(f'=== ADAY 0x{aday:x} ===', flush=True)
        id_yazir(aday)
        temizle()
        kosu()
        time.sleep(50)
        m = mesaj_oku()
        if m is None:
            print('  diyalog metni YOK — belki GEÇTİ?!', flush=True)
            time.sleep(15)
            m2 = mesaj_oku()
            print(f'  15sn sonra: {"hâlâ yok" if m2 is None else m2[:90]!r}', flush=True)
            if m2 is None:
                print(f'  *** 0x{aday:x} KAZANDI — diyalog yok! ***', flush=True)
                return aday
            m = m2
        api = ''
        if 'NtQueryAttributesFile' in m:
            api = 'NtQueryAttributesFile (AYNI — reddedildi)'
        else:
            print(f'  YENİ MESAJ: {m[:180]!r}', flush=True)
            print(f'  *** 0x{aday:x} ile API DEĞİŞTİ — id DOĞRU! ***', flush=True)
            return aday
        print(f'  reddedildi: {api}', flush=True)
    print('tüm adaylar reddedildi')
    return None

if __name__ == '__main__':
    r = ana()
    print('SONUÇ:', hex(r) if r else 'YOK')
