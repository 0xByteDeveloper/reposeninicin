#!/usr/bin/env python3
"""v528_kanaca2 — wine 10'un GERÇEK (giriş-tablolu) syscall stub'larını
Windows kanonik WOW64 formuna çevir.

RELAY kanıtıyla kesinleşen gerçek stub formu:
    8B FF 55 8B EC 5D 68 <imm32> B8 <entry32> 50 FF 50 04 C2 <n16>
    = mov edi,edi; push ebp; mov ebp,esp; pop ebp; push imm32;
      mov eax,<entry>; push eax; call [eax+4]; ret n
(mhook/EasyHook tarzı kanca motorlar Windows'un kanonik formunu ister:
    mov eax, X; mov edx, 0x7FFE0300; call edx; ret n)

YAMA (işlevi KORUR):
    B8 <entry32> BA 00 03 FE 7F FF D2 C2 <n16>  (15B; orijinal 23B'nin içinde)
    → eax = entry taşınır; call edx → 0x7FFE0300'deki geçit.

GEÇİT @0x7FFE0300 (6B): 50 FF 60 04 58 C3
    push eax; call [eax+4]; pop eax; ret
    → orijinal 'push eax; call [eax+4]' çağrı zincirinin birebir taklidi.
"""
import os, struct, subprocess, sys, time

PENCERE = (0x7BC00000, 0x7BE00000)
STUB_AD = 0x7FFE0300

def maps_oku(pid):
    for satir in open(f'/proc/{pid}/maps'):
        par = satir.split()
        if len(par) >= 2 and 'i386-windows/ntdll.dll' in satir:
            bas, son = [int(x, 16) for x in par[0].split('-')]
            return bas, son
    return None

def tara_ve_yamala(fd, alt, ust):
    """B8 <e32> 50 FF 50 04 C2 <n16> formunu B8 <e32> BA 0003FE7F FF D2 C2 <n16>'ya çevir."""
    yamalar = []
    a = alt
    while a < ust:
        try:
            veri = os.pread(fd, 0x1000, a)
        except OSError:
            a += 0x1000
            continue
        if not veri:
            a += 0x1000
            continue
        i = 0
        while True:
            i = veri.find(b'\x50\xFF\x50\x04\xC2', i)
            if i < 0:
                break
            if i >= 5:
                e_adr = a + i - 5
                if veri[i-5] == 0xB8:
                    e32 = struct.unpack_from('<I', veri, i-4)[0]
                    n16 = struct.unpack_from('<H', veri, i+5)[0]
                    yamalar.append((e_adr, e32, n16))
            i += 1
        a += 0x1000
    return yamalar

def uygulama(fd, yamalar):
    n = 0
    for e_adr, e32, n16 in yamalar:
        yeni = b'\xB8' + struct.pack('<I', e32) + b'\xBA\x00\x03\xFE\x7F\xFF\xD2\xC2' + struct.pack('<H', n16)
        try:
            os.pwrite(fd, yeni, e_adr)
            n += 1
        except OSError:
            pass
    return n

def gecit_yaz():
    """0x7FFE0300: push eax; call [eax+4]; pop eax; ret  — tmpmap üzerinden."""
    gecit = b'\x50\xFF\x60\x04\x58\xC3'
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
                try:
                    fd = os.open(f'/proc/{ws}/fd/{f}', os.O_RDWR)
                    os.pwrite(fd, gecit, 0x300)
                    geri = os.pread(fd, 6, 0x300)
                    os.close(fd)
                    if geri == gecit:
                        return True
                except OSError:
                    continue
    return False

def ana():
    pid = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if pid is None:
        out = subprocess.run(['pgrep', '-f', 'qemu-i386.*(metin2|UNPACKED)'],
                             capture_output=True, text=True).stdout.split()
        if not out:
            print('süreç yok')
            return 1
        pid = int(out[0])
    bolge = maps_oku(pid)
    print(f'pid={pid} ntdll-bölge={bolge and hex(bolge[0])}-{bolge and hex(bolge[1])}')
    if not bolge:
        return 1
    fd = os.open(f'/proc/{pid}/mem', os.O_RDWR)
    yamalar = tara_ve_yamala(fd, bolge[0], bolge[1])
    print(f'giriş-form stub sayısı: {len(yamalar)}')
    for e_adr, e32, n16 in yamalar[:6]:
        print(f'  @0x{e_adr:08x}: entry=0x{e32:08x} ret=0x{n16:x}')
    if not yamalar:
        os.close(fd)
        return 1
    n = uygulama(fd, yamalar)
    ok = gecit_yaz()
    print(f'YAMALANDI: {n}/{len(yamalar)} stub; geçit={ok}')
    # doğrulama: ilk yamanın baytları
    e_adr = yamalar[0][0]
    print('doğrulama:', os.pread(fd, 15, e_adr).hex())
    os.close(fd)
    print('SONUC:', 'TAMAM' if n == len(yamalar) and ok else 'KISMİ')
    return 0

if __name__ == '__main__':
    sys.exit(ana())
