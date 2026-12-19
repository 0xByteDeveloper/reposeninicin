#!/usr/bin/env python3
"""v528_tur — V525 loader tezgah turu: koşum + izleme + tuş enjeksiyonu.
X yardımcısı: ham X protokolü (cookie'li setup) + XTEST FakeInput
(Enter: hata diyaloğunu kapat; Insert: menüyü aç).
FB izleme: beyaz-oran + kırmızı piksel + benzersiz renk (menü tespiti).
"""
import socket, struct, binascii, subprocess, sys, time, os
from PIL import Image

SOCK = '/tmp/.X11-unix/X99'
KUR = '/home/z/my-project/work/kur'
PID = 0

class XHelper:
    def __init__(self):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.settimeout(10)
        self.s.connect(SOCK)
        cookie = binascii.unhexlify(open('/tmp/xvfb_auth', 'rb').read().hex()[-32:])
        name = b'MIT-MAGIC-COOKIE-1'
        setup = b'l\x00' + struct.pack('<HHHH', 11, 0, len(name), len(cookie)) + b'\x00\x00' + name + cookie
        setup += b'\x00' * ((4 - len(setup) % 4) % 4)
        self.s.sendall(setup)
        hdr = self._recv_exact(8)
        assert hdr[0] == 2, f'setup fail: {hdr[0]}'
        extra = struct.unpack('<H', hdr[6:8])[0]
        body = self._recv_exact(24 + extra * 4)
        self.rid_base = struct.unpack('<I', body[0:4])[0]
        self.root = struct.unpack('<I', body[4:8])[0]
        print(f'[X] baglandi: rid=0x{self.rid_base:x} root=0x{self.root:x}', flush=True)

    def _recv_exact(self, n):
        b = b''
        while len(b) < n:
            c = self.s.recv(n - len(b))
            if not c:
                raise RuntimeError('baglanti koptu')
            b += c
        return b

    def new_rid(self):
        self.rid_base += 1
        return self.rid_base

    def query_extension(self, ad):
        n = len(ad)
        req = struct.pack('<BBH2xHH2x', 98, 0, 2, n, 0) + ad.encode()
        self.s.sendall(req)
        hdr = self._recv_exact(32)
        assert hdr[0] == 1
        ex = self._recv_exact(8)
        present = ex[0]
        major = ex[3]
        return (present, major)

    def query_tree(self, win):
        req = struct.pack('<BBHI', 15, 0, 2, win)
        self.s.sendall(req)
        hdr = self._recv_exact(32)
        assert hdr[0] == 1, f'querytree fail tip={hdr[0]}'
        ex = self._recv_exact(24)
        n = struct.unpack('<H', ex[16:18])[0]
        kids = []
        if n:
            data = self._recv_exact(n * 4)
            for i in range(n):
                kids.append(struct.unpack_from('<I', data, i * 4)[0])
        return kids

    def set_input_focus(self, win):
        req = struct.pack('<BBHI B3x', 42, 0, 2, win, 1)
        self.s.sendall(req)

    def fake_key(self, keycode, press=True):
        evtype = 2 if press else 3   # KeyPress / KeyRelease
        req = struct.pack('<BBH2x B B 2x I I 8x'.replace(' ', ''), 0, 2, 6, evtype, keycode, 0, 0)
        req = bytearray(req)
        req[0] = self.xtest_major
        self.s.sendall(bytes(req))

    def keypress_birlesik(self, keycode):
        self.fake_key(keycode, True)
        time.sleep(0.06)
        self.fake_key(keycode, False)
        time.sleep(0.25)

    def xtest_hazir(self):
        present, major = self.query_extension('XTEST')
        self.xtest_major = major
        print(f'[X] XTEST present={present} major={major}', flush=True)
        return present

def fb_analiz(yol):
    img = Image.open(yol).convert('RGB')
    px = img.load()
    w, h = img.size
    ornek = [px[x, y] for y in range(0, h, 8) for x in range(0, w, 8)]
    beyaz = sum(1 for p in ornek if p >= (240, 240, 240))
    kirmizi = sum(1 for p in ornek if p[0] > 150 and p[1] < 110 and p[2] < 110)
    renkli = sum(1 for p in ornek if abs(p[0]-p[1]) > 25 or abs(p[1]-p[2]) > 25)
    return 100 * beyaz / len(ornek), kirmizi, renkli

def ss(yol):
    r = subprocess.run(['python3', '/home/z/my-project/scripts/xvfb_fb_ss.py', yol],
                       capture_output=True, text=True)
    return os.path.exists(yol)

def ana():
    xh = XHelper()
    xh.xtest_hazir()
    print('[tur] V525 loader kosumu baslatiliyor...', flush=True)
    kosum = subprocess.Popen(['bash', '/home/z/my-project/scripts/v528_loader_kos.sh'],
                             stdout=open(f'{KUR}/loader_kosu2.log', 'w'),
                             stderr=subprocess.STDOUT)
    global PID
    t0 = time.time()
    ss_sayac = 0
    kararlar = []
    diyalog_kapatildi = 0
    insert_gonderildi = 0
    try:
        while time.time() - t0 < 400:
            bekle = 12
            time.sleep(bekle)
            t = int(time.time() - t0)
            ss_sayac += 1
            p = f'/tmp/v528_tur{ss_sayac:02d}.png'
            if not ss(p):
                continue
            beyaz, kirmizi, renkli = fb_analiz(p)
            print(f'[t+{t:3d}] beyaz={beyaz:.1f}% kirmizi={kirmizi} renkli={renkli}', flush=True)
            # hata diyaloğu: küçük beyaz + kırmızı X (erken faz: t<240)
            if t < 230 and beyaz > 1.0 and kirmizi >= 1 and diyalog_kapatildi < 3:
                print(f'[t+{t}] hata diyaloğu → ENTER', flush=True)
                xh.keypress_birlesik(36)  # Return
                diyalog_kapatildi += 1
                kararlar.append(f't+{t}: ENTER (diyalog kapatma #{diyalog_kapatildi})')
            # menü fazı: t>200, ekran dolgusuz ama süreç canlı → INSERT dene (menü toggle)
            if t > 200 and insert_gonderildi == 0 and kosum.poll() is None:
                print(f'[t+{t}] INSERT denemesi (menü toggle)', flush=True)
                xh.keypress_birlesik(118)  # Insert
                insert_gonderildi = 1
                kararlar.append(f't+{t}: INSERT')
                time.sleep(4)
                continue
            # parlak büyük panel (menü açıldı) → çok ss al
            if beyaz > 8 or renkli > 30:
                print(f'[t+{t}] ZENGİN EKRAN tespit edildi!', flush=True)
                kararlar.append(f't+{t}: zengin ekran')
    finally:
        kosum.poll()
        print('[tur] koşum durumu:', kosum.poll(), flush=True)
        try:
            kosum.terminate()
        except Exception:
            pass
        print('KARARLAR:', kararlar, flush=True)

if __name__ == '__main__':
    ana()
