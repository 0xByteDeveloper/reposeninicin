#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V495 — MOBWARE menü formunun ImGui-sadık statik yeniden inşası (render).
VERİ KAYNAĞI (gerçek, ikili):
  .rdata 0x1011EBD8..0x1011ECEB  → menü etiketi stringleri (10+6+6+2+6 adet)
  .data  0x10150000..0x10150160  → menü tanım tablosu (işaretçiler + varsayılanlar +
                                    renk floatları: 0.561/0.522/0.929 violet, 0.259/0.529/0.961 mavi)
Widget hükümleri V493 §2 + bu tur dword dökümü ile birebir.
Çıktı: download/v495_kanit/mobware_menu_formu.png
"""
from PIL import Image, ImageDraw, ImageFont

FONT = '/home/z/my-project/work/imgui_god/god_editor/Bin/fonts/DejaVuSans.ttf'
OUT = '/home/z/my-project/download/v495_kanit/mobware_menu_formu.png'

# ---- DLL'in kendi renk verilerinden (0x10150004.., 0x10150084..) ----
VIOLET = (143, 133, 237)      # 0.561, 0.522, 0.929
BLUE   = (66, 135, 245)       # 0.259, 0.529, 0.961
BGWIN  = (16, 16, 16)         # imgui WindowBg ~ (0.06,0.06,0.06)
FRAME  = (41, 41, 41)         # FrameBg ~ (0.16,0.16,0.16)
FRAMEB = (86, 86, 86)         # kenar
TXT    = (217, 217, 217)
TXTD   = (152, 152, 152)
HDRBG  = (61, 61, 61)         # collapsing header

W, H = 460, 1060
img = Image.new('RGB', (W, H), (26, 26, 32))
d = ImageDraw.Draw(img)
f13 = ImageFont.truetype(FONT, 13)
f12 = ImageFont.truetype(FONT, 12)
f15 = ImageFont.truetype(FONT, 15)

def tri(x, y, r=5, down=False, c=TXT):
    if down: d.polygon([(x, y), (x + r, y), (x + r / 2, y + r)], fill=c)
    else:    d.polygon([(x, y), (x, y + r), (x + r / 2, y + r / 2)], fill=c)

# ---------------- menü penceresi ----------------
wx, wy, ww, wh = 40, 36, 380, 920
d.rounded_rectangle([wx, wy, wx + ww, wy + wh], radius=6, fill=BGWIN, outline=(74, 74, 74), width=1)

# başlık çubuğu (DLL'in kendi vurgu rengiyle — violet)
d.rounded_rectangle([wx, wy, wx + ww, wy + 26], radius=6, fill=VIOLET)
d.rectangle([wx, wy + 16, wx + ww, wy + 26], fill=VIOLET)   # alt köşeleri karele
d.text((wx + 10, wy + 5), 'MobWare v3', font=f15, fill=(255, 255, 255))
d.text((wx + 300, wy + 6), '_', font=f13, fill=(255, 255, 255))

y = wy + 26 + 10

def header(t):
    global y
    d.rectangle([wx + 8, y, wx + ww - 8, y + 22], fill=HDRBG)
    tri(wx + 14, y + 8, 6, True)
    d.text((wx + 26, y + 4), t, font=f13, fill=TXT)
    y += 30

def checkbox(label, checked=False):
    global y
    d.rectangle([wx + 16, y + 2, wx + 16 + 15, y + 2 + 15], fill=FRAME, outline=FRAMEB, width=1)
    if checked:
        d.line([(wx + 19, y + 9), (wx + 22, y + 13), (wx + 28, y + 4)], fill=(255, 255, 255), width=2)
    d.text((wx + 40, y + 2), label, font=f13, fill=TXT)
    y += 24

def slider(label, val, wfrac=0.62):
    global y
    d.text((wx + 16, y), label, font=f13, fill=TXT)
    y += 18
    sx, sw, sh = wx + 16, int((ww - 32)), 19
    d.rounded_rectangle([sx, y, sx + sw, y + sh], radius=4, fill=FRAME, outline=FRAMEB, width=1)
    fw = int(sw * wfrac)
    d.rounded_rectangle([sx, y, sx + fw, y + sh], radius=4, fill=BLUE)
    d.ellipse([sx + fw - 7, y + 2, sx + fw + 7, y + sh - 2], fill=(242, 242, 242))
    vt = str(val)
    tw = d.textlength(vt, font=f12)
    d.text((sx + sw - tw - 8, y + 3), vt, font=f12, fill=(255, 255, 255))
    y += 27

def sep():
    global y
    d.line([(wx + 10, y), (wx + ww - 10, y)], fill=(58, 58, 58), width=1)
    y += 10

# ---- içerik: gerçek tablo sırası (10'lu blok → Radius + Show) ----
header('Radius')
slider('WaitHack Radius', 500, 0.50)
slider('Detector Radius', 300, 0.30)
slider('Exploit Radius', 500, 0.50)

header('Show')
for lab in ['Show Npc', 'Show Ores', 'Show Stones', 'Show Bosses',
            'Show Portals', 'Show Players', 'Show Monsters']:
    checkbox(lab)

header('Hit / Misc')
for lab in ['Hit Mobs', 'Hit Stones', 'Hit Players', 'Mob Filter',
            'Safe Damage', 'Skip Paths']:
    checkbox(lab)
sep()
checkbox('Wait'); checkbox('Bow')

header('Skills')
for lab in ['Skill 1', 'Skill 2', 'Skill 3', 'Skill 4', 'Skill 5', 'Skill 6']:
    checkbox(lab)

# ---- pencere altı kaynak şeridi (menünün DIŞINDA — açıklama) ----
d.text((wx, wy + wh + 12), 'Statik yeniden inşa — ImGui-sadık sunum', font=f12, fill=(170, 170, 180))
d.text((wx, wy + wh + 28),
       'Veri: metin2-mobware-v3.UNPACKED.dll .rdata 0x1011EBD8..0x1011ECEB + .data 0x10150000..0x10150160',
       font=f12, fill=(140, 140, 150))
d.text((wx, wy + wh + 44),
       'Widget hükümleri: Radius=slider (500/300 varsayılan bitişik kanıtlı), Show/Hit/Skill/Wait/Bow=checkbox',
       font=f12, fill=(140, 140, 150))
d.text((wx, wy + wh + 60),
       'Renkler DLL-in verisinden (0.561/0.522/0.929 violet, 0.259/0.529/0.961 mavi)',
       font=f12, fill=(140, 140, 150))

img.save(OUT)
print('yazildi:', OUT, img.size)
