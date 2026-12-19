#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X11 XTEST ham protokol tuş/klik enjektörü.
Kullanım: python3 xtest_key.py <X-keycode> [basılı-saniye]
Örnekler: F12=96, INSERT=118, F11=95, HOME=110 (evdev+8)
"""
import socket, struct, sys, time

SOCK = '/tmp/.X11-unix/X99'

def read_exact(s, n):
    b = b''
    while len(b) < n:
        c = s.recv(n - len(b))
        if not c:
            raise RuntimeError('X koptu')
        b += c
    return b

def main():
    keycode = int(sys.argv[1]) if len(sys.argv) > 1 else 96
    hold = float(sys.argv[2]) if len(sys.argv) > 2 else 0.15
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(SOCK)
    s.sendall(struct.pack('<BxHHHH2x', ord('l'), 11, 0, 0, 0))
    hdr = read_exact(s, 8)
    # Xvfb bazen durum baytını 1 gönderir ama yanıt başarı gövdesidir — umursama
    extra = struct.unpack('<H', hdr[6:8])[0]
    read_exact(s, extra * 4)  # 24 baytlık sabit kısım bunun İÇİNDE

    seq = 0
    def send_recv(payload):
        nonlocal seq
        seq = (seq + 1) & 0xffff
        s.sendall(payload)
        rh = read_exact(s, 32)
        ln = struct.unpack('<I', rh[4:8])[0]
        if ln:
            read_exact(s, ln * 4)
        assert rh[0] == 1, f'yanıt tip {rh[0]}'
        return rh

    # QueryExtension("XTEST") — istek: op(1) pad(1) seq(2) LEN(4, 4-bayt birim!) n(2) d(2) pad(2) + isim
    name = b'XTEST'
    pad = (4 - len(name) % 4) % 4
    toplam = 12 + len(name) + pad          # 4'in katı olmalı
    kelime = toplam // 4
    req = struct.pack('<BBHIHH', 98, 0, seq, kelime, len(name), 0) + name + b'\x00' * pad
    rh = send_recv(req)
    present = rh[8]
    major = rh[9]
    assert present, 'XTEST yok'
    print(f'XTEST major opcode = {major}')

    def fake_key(code, down):
        # XTestFakeKeyEvent: major, sub=2, seq, LEN=2, keycode(4), is_down(4), delay(4)
        send_recv(struct.pack('<BBHIIII', major, 2, seq, 5, code, 1 if down else 0, 0))

    print(f'tuş {keycode}: bas...')
    fake_key(keycode, True)
    time.sleep(hold)
    fake_key(keycode, False)
    print('bırakıldı.')

if __name__ == '__main__':
    main()
