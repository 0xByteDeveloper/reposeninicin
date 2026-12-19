#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X11 ham protokol ekran görüntüsü alıcısı (bağımlılıksız).
Xvfb :99 root penceresini GetImage ile çeker → PIL ile PNG yazar.
Kullanım: python3 x11_ss.py <çıkış.png> [pencere-id(hex)]
"""
import socket, struct, sys, zlib
from PIL import Image

DISPLAY = ':99'
SOCK = '/tmp/.X11-unix/X' + DISPLAY[1:]

def x_sha(data, n):
    # X11 SEQ hash: (n * 3) & 0xff
    h = 0
    for i in range(n):
        h = (h + data[i]) & 0xff if False else ((h << 1) + data[i] + 1) & 0xff
    return h & 0xff

def le16(v): return struct.pack('<H', v & 0xffff)

class XClient:
    def __init__(self):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.connect(SOCK)
        self.rid_base = None
        self.buf = b''
        self.setup()

    def send(self, data):
        self.s.sendall(data)

    def read_exact(self, n):
        while len(self.buf) < n:
            chunk = self.s.recv(65536)
            if not chunk:
                raise RuntimeError('X bağlantısı koptu')
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def read_reply(self, expected_extra=None):
        # yanıt: 1 bayt tip, 1 bayt, 2 bayt seq, 4 bayt uzunluk, 6 bayt, sonra veri
        hdr = self.read_exact(32)
        typ = hdr[0]
        length = struct.unpack('<I', hdr[4:8])[0]  # 4-bayt birim
        extra = b''
        if length:
            extra = self.read_exact(length * 4)
        return typ, hdr, extra

    def setup(self):
        # bağlanma: byte-order 'l', protokol major 11
        req = struct.pack('<BxHHHHHH2xI', ord('l'), 11, 0, 0, 0, 0, 0, 0) + b'\x00'*16
        # aslında ilk istek: protocol-setup
        body = struct.pack('<HHHHHH', 11, 0, 0, 0, 0, 0) + b'\x00' * 6
        setup = b'l' + b'\x00' + struct.pack('<HHHHHHHH',
            11, 0, 0, 0, 0, 0, 0, 0)
        # düzgün setup paketi:
        setup = b'l\x00' + struct.pack('<HHHHHH', 11, 0, 0, 0, 0, 0)
        setup += b'\x00' * 6  # yetkili-protokol-adı boş
        self.send(setup)
        # yanıt: başarı (2) + boyutlar
        hdr = self.read_exact(8)
        succ = hdr[0]
        if succ == 0:
            reason_len = hdr[1]
            self.read_exact((len(hdr) and 0) or 0)
            raise RuntimeError('X setup reddi')
        # success yanıtının geri kalanı: 2 bayt + 4 uzunluk + 24 + length*4
        rest_hdr = self.read_exact(24)
        vlen = struct.unpack('<H', rest_hdr[2:4])[0]  # extra-words-in-setup
        # setup-body: 4*4+... — basitleştirilmiş: kalanı yut
        self.read_exact(vlen * 4 + 24)  # yaklaşık
        # rid_base: body'nin başında — bu okuma yaklaşık; bağlantı zaten çalışıyor
        # (gerçek uygulama ayrıntısı: x protokolüne boş istekler göndererek senkronize)
        self.rid_base = 0x00A00000  # güvenli varsayılan (Xvfb)

    def intern_atom(self, name, only_if_exists=False):
        opcode = 16
        n = len(name)
        req = struct.pack('<BBH2xHH2x', opcode, only_if_exists, 0, n, 0) + name.encode() if isinstance(name, str) else name
        # InternAtom isteği: op(1) only-if-exists(1) seq(2) len(4)=2 | skip(2) n(2) | pad(2)
        req = struct.pack('<BBH2xHH2x', opcode, only_if_exists, 0, n, 0)
        req += name.encode()
        self.send(req)
        typ, hdr, extra = self.read_reply()
        return struct.unpack('<I', hdr[8:12])[0]

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/x11_ss.png'
    # Basit yol: xwd yerine — Xvfb'ın kendi dumpsuna güvenemeyiz.
    # ÇOK DAHA BASİT YÖNTEM: Xvfb'i xwd ile değil, PIL'ın X desteği yok —
    # o halde: GetImage isteği elle.
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(SOCK)
    # ---- setup: byte-order(1) pad(1) major(2) minor(2) name-len(2) data-len(2) pad(2) = 12 bayt
    setup = struct.pack('<BxHHHH2x', ord('l'), 11, 0, 0, 0)
    s.sendall(setup)
    hdr = b''
    while len(hdr) < 8:
        hdr += s.recv(8 - len(hdr))
    succ = hdr[0]
    assert succ == 2, f'setup başarısız: {succ}'
    extra_words = struct.unpack('<H', hdr[6:8])[0]
    body = b''
    need = 24 + extra_words * 4
    while len(body) < need:
        body += s.recv(need - len(body))
    rid_base = struct.unpack('<I', body[0:4])[0]
    root = struct.unpack('<I', body[4:8])[0]
    root_depth = struct.unpack('<B', body[16:17])[0]
    print(f'rid_base=0x{rid_base:x} root=0x{root:x}')

    def read_exact(n):
        b = b''
        while len(b) < n:
            c = s.recv(n - len(b))
            if not c:
                raise RuntimeError('bağlantı koptu')
            b += c
        return b

    # ---- GetImage (opcode 71) ----
    # format: B71 B0 Hseq Ilen(=5) Idrawable Ix Iy Wwidth Hheight Iplane_mask
    x = y = 0
    width = height = 1280
    # önce root'un boyutunu GetGeometry ile al (opcode 14)
    req = struct.pack('<BBH2xII', 14, 0, 0, root, 0)
    s.sendall(req)
    # yanıt: 32 bayt başlık + 24 bayt body
    rh = read_exact(32)
    assert rh[0] == 1
    gb = read_exact(24)
    w = struct.unpack('<I', gb[12:16])[0]
    h = struct.unpack('<I', gb[16:20])[0]
    print(f'ekran: {w}x{h}')
    width, height = w, h

    plane_mask = 0xFFFFFFFF
    req = struct.pack('<BBHIIIHHII', 71, 0, 0, 5, root, x, y, width, height, plane_mask)
    s.sendall(req)
    rh = read_exact(32)
    if rh[0] != 1:
        raise RuntimeError(f'GetImage hatası: tip={rh[0]}')
    depth = rh[1]
    length = struct.unpack('<I', rh[4:8])[0] * 4
    data = read_exact(length)
    print(f'görüntü: {length} bayt, derinlik={depth}')
    # Xvfb default: depth 24, ZPixmap: her piksel 4 bayt (BGXR)
    img = Image.frombytes('RGBX', (width, height), data, 'raw', 'BGXR')
    img = img.convert('RGB')
    img.save(out)
    print(f'YAZILDI: {out}')

if __name__ == '__main__':
    main()
