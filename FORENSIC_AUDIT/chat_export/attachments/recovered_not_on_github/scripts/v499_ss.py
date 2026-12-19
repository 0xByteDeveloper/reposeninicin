#!/usr/bin/env python3
"""V499 — Xvfb ekran görüntüsü (python-xlib ile). Kullanım:
   python3 v499_ss.py <cikti.png> [bekle_sn]
"""
import sys, time
from Xlib import display as xdisp
from PIL import Image

def ss(yol, bekle=0):
    if bekle:
        time.sleep(bekle)
    d = xdisp.Display(':99')
    r = d.screen().root
    g = r.get_geometry()
    w, h = g.width, g.height
    raw = r.get_image(0, 0, w, h, format=2, plane_mask=0xFFFFFF)   # ZPixmap
    img = Image.frombytes('RGBX', (w, h), raw.data)
    img = img.convert('RGB')
    img.save(yol, 'PNG')
    print(f'kayıt: {yol} ({w}x{h})')

if __name__ == '__main__':
    ss(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0)
