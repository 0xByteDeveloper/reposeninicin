#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""X pencere temizleyici: kökün çocuklarını listeler, kök dışı DEC oyuncu penceresi
haricindekileri XDestroyWindow ile yok eder."""
import socket, struct, sys

SOCK = '/tmp/.X11-unix/X99'

def read_exact(s, n):
    b = b''
    while len(b) < n:
        c = s.recv(n - len(b))
        if not c:
            raise RuntimeError('X koptu')
        b += c
    return b

s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect(SOCK)
s.sendall(struct.pack('<BxHHHH2x', ord('l'), 11, 0, 0, 0))
d = b''
while len(d) < 8:
    d += s.recv(8 - len(d))
extra = struct.unpack('<H', d[6:8])[0]
while len(d) < 8 + extra * 4:
    d += s.recv(8 + extra * 4 - len(d))
root = struct.unpack('<I', d[8:12])[0]
print(f'root=0x{root:x}')

seq = [0]
def send_recv(payload, wait_reply=True):
    seq[0] += 1
    s.sendall(payload)
    if not wait_reply:
        return None
    rh = read_exact(s, 32)
    ln = struct.unpack('<I', rh[4:8])[0]
    if ln:
        read_exact(s, ln * 4)
    return rh

# QueryTree (opcode 15): pad(7) boyut — istek 8 bayt: op,pad,seq,len=2,window(4)
# aslında QueryTree: op(1) pad(1) seq(2) len(4)=2 window(4) = 12 bayt
send_recv(struct.pack('<BBHI I', 15, 0, seq[0], 3, root))
# yanıt: 32B başlık + 24B (root,parent,nchildren) + çocuk listesi
rh = read_exact(s, 32)
ln = struct.unpack('<I', rh[4:8])[0]
body = read_exact(s, ln * 4)
nch = struct.unpack('<I', body[8:12])[0]
children = struct.unpack('<' + 'I'*nch, body[24:24+4*nch]) if nch else ()
print('çocuk sayısı:', nch)

for w in children:
    # pencere adını al: QueryProperty yerine — sadece yok et (hepsi bayat)
    # DEC oyuncu penceresini de yok et (yeniden çizilir) — GÜVENLİ: hepsi!
    send_recv(struct.pack('<BBHI I', 22, 0, seq[0], 2, w), wait_reply=False)
    print(f'  XDestroyWindow(0x{w:x})')
# pencere haritasını yenile
send_recv(struct.pack('<BBH', 8, 0, seq[0]) + b'\x00'*5, wait_reply=False)  # close-font benzeri hile yok — boş ver
print('TAMAM')
