#!/usr/bin/env python3
"""v528_gdb_kanca — qemu gdbstub üzerinden konuk-bellek kanca yaması.
-R (reserved_va) modunda konuk VA'lar qemu iç sayfa tablosunda: /proc yetişmez.
gdbstub 'm'/'M' paketleri konuk VA'ları doğrudan çözer + yazmalar TB
invalidasyonunu doğru tetikler.

Kancabilim (V499/V528): wine 32-bit ntdll stub'ı
    mov eax,<id> ; mov edx,<dispatcher> ; call edx ; ret N
mhook/EasyHook kanonik Windows formunu ister:
    mov edx, 0x7FFE0300 ; call edx
Yama: imm32 → 0x7FFE0300 + 0x7FFE0300'a 'mov edx,<dispatcher>; jmp edx'
mini-stub'u (geri-yol sağlam — V499'un fs:[0xC0] çöküşü bunu eksikti).
"""
import socket, struct, sys, time
from collections import Counter

PENCERE = (0x7BCF0000, 0x7BD20000)   # daralt: ntdll syscall-stub bölgesi
STUB_AD = 0x7FFE0300
BLOK = 0x800   # 2KB okuma boyutu (64KB paketler sessiz düşüyor)

class Gdb:
    def __init__(self, host='127.0.0.1', port=4321, timeout=10):
        self.s = socket.create_connection((host, port), timeout=timeout)
        self.s.settimeout(timeout)
        self.buf = b''
        self.ack = True  # qemu ack modu

    def _gonder(self, veri):
        cs = sum(veri) & 0xff
        paket = b'$' + veri + b'#' + b'%02x' % cs
        self.s.sendall(paket)

    def _oku_bayt(self):
        while True:
            if self.buf:
                b = self.buf[:1]
                self.buf = self.buf[1:]
                return b
            chunk = self.s.recv(65536)
            if not chunk:
                raise RuntimeError('gdb bağlantısı koptu')
            self.buf += chunk

    def komut(self, veri, bekle=6.0, deneme=0):
        self._gonder(veri)
        t0 = time.time()
        while time.time() - t0 < bekle:
            b = self._oku_bayt()
            if b in (b'+', b'-'):
                if b == b'-':
                    if deneme < 3:
                        return self.komut(veri, bekle, deneme + 1)
                    raise RuntimeError('gdb NACK x3: %r' % veri)
                continue
            # paket başı
            if b != b'$':
                continue
            gövde = b''
            while True:
                c = self._oku_bayt()
                if c == b'#':
                    # sağlama 2 haneyi yut
                    try:
                        self._oku_bayt(); self._oku_bayt()
                    except Exception:
                        pass
                    if self.ack:
                        self.s.sendall(b'+')
                    return gövde
                gövde += c
        raise TimeoutError('gdb yanıt yok: %r' % veri)

    def oku(self, adres, uzunluk):
        r = self.komut(b'm%x,%x' % (adres, uzunluk))
        if r.startswith(b'E'):
            return None
        try:
            return bytes.fromhex(r.decode())
        except ValueError:
            return None

    def yaz(self, adres, veri):
        r = self.komut(b'M%x,%x:%s' % (adres, len(veri), veri.hex().encode()))
        return r == b'OK'

    def devam(self):
        self.ack = False
        try:
            self.s.settimeout(0.6)
            self._gonder(b'c')
            time.sleep(0.3)
        finally:
            self.s.settimeout(10)
            self.ack = True

    def durdur(self):
        self.s.sendall(b'\x03')  # interrupt
        time.sleep(0.4)
        # stop-paketini bekle + fazlaysa hepsini yut
        try:
            self.s.settimeout(1.5)
            while True:
                b = self._oku_bayt()
                if b == b'$':
                    gövde = b''
                    while True:
                        c = self._oku_bayt()
                        if c == b'#':
                            try:
                                self._oku_bayt(); self._oku_bayt()
                            except Exception:
                                pass
                            self.s.sendall(b'+')
                            if gövde.startswith(b'T') or gövde.startswith(b'S'):
                                return gövde
                            continue
                        gövde += c
        except (TimeoutError, socket.timeout):
            return b''

    def ayri(self):
        self.komut(b'D')

def tara(gdb, alt, ust):
    """PENCERE içinde 'BA imm32 FF D2' ara (BLOK boyutuyla — 64KB düşer)."""
    sonuc = []
    a = alt
    while a < ust:
        try:
            veri = gdb.oku(a, min(BLOK, ust - a))
        except Exception:
            veri = None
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
        a += BLOK
    return sonuc

def b8_iz(gdb, alt, ust):
    """'B8 0D 00 00 00' (mov eax, 0xD) izleri — NtQueryAttributesFile stub tanısı."""
    bul = []
    a = alt
    while a < ust:
        try:
            veri = gdb.oku(a, min(BLOK, ust - a))
        except Exception:
            veri = None
        if veri:
            i = 0
            while True:
                i = veri.find(b'\xB8\x0D\x00\x00\x00', i)
                if i < 0:
                    break
                bul.append(a + i)
                i += 5
        a += BLOK
    return bul

def kanca_yamala(gdb, deneme=1):
    # ntdll hazır mı?
    if gdb.oku(0x7BC00000, 8) is None:
        return False
    # 0x7FFE0000 sayfası konukta var mı?
    if gdb.oku(0x7FFE0300, 4) is None:
        print('  !! 0x7FFE0000 sayfası KONUKTA yok', flush=True)
        return False
    adaylar = tara(gdb, *PENCERE)
    if not adaylar:
        iz = b8_iz(gdb, *PENCERE)
        if iz:
            print(f'  [d{deneme}] BA-desen yok; B8-0D izleri: {[hex(x) for x in iz[:6]]}', flush=True)
        return False
    dispatcher = Counter(imm for _, imm in adaylar).most_common(1)[0][0]
    print(f'  aday={len(adaylar)} dispatcher=0x{dispatcher:08x}', flush=True)
    n = 0
    for adres, imm in adaylar:
        if imm == dispatcher:
            if gdb.yaz(adres + 1, struct.pack('<I', STUB_AD)):
                n += 1
    mini = b'\xBA' + struct.pack('<I', dispatcher) + b'\xFF\xE2'
    ok1 = gdb.yaz(STUB_AD, mini)
    geri = gdb.oku(STUB_AD, 7)
    print(f'  YAMALANDI: {n} stub; mini-stub yaz={ok1} geri={geri.hex() if geri else None}', flush=True)
    return ok1 and geri == mini

def ana():
    gdb = Gdb()
    print('[gdb] bağlandı', flush=True)
    gdb.komut(b'qSupported:multiprocess+')
    # çalıştır
    gdb.devam()
    # yokla: ntdll + yamala
    for deneme in range(1, 90):
        time.sleep(1.0)
        gdb.durdur()
        try:
            if kanca_yamala(gdb, deneme):
                gdb.ayri()
                print('SONUC: TAMAM — ayrıldı, konuk devam ediyor', flush=True)
                return 0
        except (TimeoutError, socket.timeout, RuntimeError) as e:
            print(f'  [d{deneme}] hata: {e}', flush=True)
        try:
            gdb.devam()
        except Exception:
            pass
    print('SONUC: SURE_ASIMI')
    return 1

if __name__ == '__main__':
    sys.exit(ana())
