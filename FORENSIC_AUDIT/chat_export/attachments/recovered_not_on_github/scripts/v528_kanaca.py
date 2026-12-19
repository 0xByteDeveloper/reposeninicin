#!/usr/bin/env python3
"""v528_kanaca — wine syscall stub'larını mhook/EasyHook kanonik formuna çevir.
Sorun (V499/V528 kanıtlı): wine 32-bit ntdll stub'ı
    mov eax,<id> ; mov edx,<dispatcher> ; call edx ; ret N
kanca motoru (mhook/EasyHook) Windows kanonik formunu arar:
    mov eax,<id> ; mov edx,0x7FFE0300 ; call edx ; ret N
Çözüm (V499'un fs:[0xC0] çöküşünden farklı — geri-yol SAĞLAM):
  1) 'BA <imm32> FF D2' (mov edx,imm; call edx) örneğindeki imm → 0x7FFE0300
  2) wine'in KUSER_SHARED_DATA sayfasındaki 0x7FFE0300'a mini-stub:
     mov edx,<gerçek dispatcher>; jmp edx  (7B — yığın aynen korunur)
Erişim: /proc/<pid>/mem + os.pwrite (koruma aşılır, FOLL_FORCE).
NOT: qemu -R modunda konuk VA = konak VA (rezervasyon konak 0'dan başlar).
"""
import argparse, os, struct, subprocess, sys, time
from collections import Counter

PENCERE = (0x7BC00000, 0x7C000000)   # wine-ntdll tarama penceresi
STUB_AD = 0x7FFE0300

def pidler(kalip):
    out = subprocess.run(['pgrep', '-f', kalip], capture_output=True, text=True).stdout.split()
    return [int(x) for x in out]

def maps_oku(pid):
    bolgeler = []
    for satir in open(f'/proc/{pid}/maps'):
        parca = satir.split()
        if len(parca) < 2:
            continue
        rng, perms = parca[0], parca[1]
        yol = parca[5] if len(parca) > 5 else ''
        bas, son = [int(x, 16) for x in rng.split('-')]
        bolgeler.append((bas, son, perms, yol))
    return bolgeler

def tara(fd, bolgeler):
    """'BA imm32 FF D2' + imm pencere içinde → [(adres, imm)]"""
    sonuc = []
    for bas, son, perms, yol in bolgeler:
        if not (PENCERE[0] <= bas < PENCERE[1]):
            continue
        if 'r' not in perms:
            continue
        uzun = min(son, PENCERE[1]) - bas
        if uzun <= 0 or uzun > 0x400000:
            continue
        try:
            veri = os.pread(fd, uzun, bas)
        except OSError:
            continue
        i = 0
        while True:
            i = veri.find(b'\xBA', i)
            if i < 0:
                break
            if i + 7 <= uzun and veri[i+5:i+7] == b'\xFF\xD2':
                imm = struct.unpack_from('<I', veri, i+1)[0]
                if PENCERE[0] <= imm < PENCERE[1]:
                    sonuc.append((bas + i, imm))
            i += 1
    return sonuc

def kanca_yamala(pid, deneme=1):
    sessiz = deneme == 0
    def P(s):
        if not sessiz:
            print(s, flush=True)
    fd = os.open(f'/proc/{pid}/mem', os.O_RDWR)
    try:
        bolgeler = maps_oku(pid)
        ntdll = [b for b in bolgeler if 'ntdll' in b[3]]
        kusd = [b for b in bolgeler if b[0] <= STUB_AD < b[1]]
        P(f'  [d{deneme}] ntdll-bölge={len(ntdll)} KUSD-0x7FFE0000={len(kusd)} toplam={len(bolgeler)}')
        adaylar = tara(fd, bolgeler)
        if not adaylar:
            return False
        P(f'  kanca adayları: {len(adaylar)}')
        dispatcher = Counter(imm for _, imm in adaylar).most_common(1)[0][0]
        P(f'  dispatcher: 0x{dispatcher:08x}')
        if not kusd:
            P('  !! 0x7FFE0000 sayfası yok — mini-stub yazılamaz')
            return False
        # 1) tüm imm'ler → 0x7FFE0300
        n = 0
        for adres, imm in adaylar:
            if imm == dispatcher:
                os.pwrite(fd, struct.pack('<I', STUB_AD), adres + 1)
                n += 1
        mini = b'\xBA' + struct.pack('<I', dispatcher) + b'\xFF\xE2'
        os.pwrite(fd, mini, STUB_AD)
        geri = os.pread(fd, 7, STUB_AD)
        ok1 = geri == mini
        ornek_ad = adaylar[0][0]
        geri2 = os.pread(fd, 7, ornek_ad)
        ok2 = geri2[1:5] == struct.pack('<I', STUB_AD)
        P(f'  YAMALANDI: {n} stub; mini-stub ok={ok1} örnek ok={ok2}')
        return ok1 and ok2
    finally:
        os.close(fd)

def ana():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pid', type=int, default=0)
    ap.add_argument('--bekle', dest='bekle', type=float, default=60)
    ap.add_argument('--kalip', default='wine.real')
    args = ap.parse_args()

    if args.pid:
        ok = kanca_yamala(args.pid)
        print('SONUC:', 'TAMAM' if ok else 'BASARISIZ')
        return 0 if ok else 1
    t0 = time.time()
    deneme = 0
    while time.time() - t0 < args.bekle:
        pids = pidler(args.kalip)
        if pids:
            time.sleep(4)
            for pid in pids:
                deneme += 1
                try:
                    if kanca_yamala(pid, deneme):
                        print(f'SONUC: TAMAM (pid {pid})')
                        return 0
                except Exception as e:
                    print(f'  hata pid {pid}: {e}', flush=True)
        time.sleep(2)
    print('SONUC: SURE_ASIMI')
    return 1

if __name__ == '__main__':
    sys.exit(ana())
