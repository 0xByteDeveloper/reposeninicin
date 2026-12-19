#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V490 · 0 — KORPUS İNŞASI (S-kırımı için İngilizce 4-gram modeli).

Kaynaklar:
  1) Mobware runtime delta (1554 string — decryptor'ın yazdığı plaintext'ler)
  2) Unpacked Mobware DLL .data/.rdata plaintext stringleri
  3) El yazımı menü-terim cümleleri (domain takviyesi)
Çıktı: scripts/v490_korpus.txt + scripts/v490_korpus_4gram.npy (pickle)
"""
import re, json, pickle
from collections import Counter

BUTUN = []

# --- 1) Mobware runtime delta ---
d = open('/home/z/my-project/scripts/v489_kanit/havuz_delta_1816.bin', 'rb').read()
for m in re.finditer(rb'[ -~]{5,}', d):
    BUTUN.append(m.group().decode('ascii'))
print('delta string:', len(BUTUN))

# --- 2) Unpacked Mobware DLL plaintext stringleri ---
dll = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
for m in re.finditer(rb'[ -~]{5,}', dll):
    s = m.group().decode('ascii')
    # DLL içindeki İngilizce-erimli stringler (font tabloları da dahil — dil modeli)
    BUTUN.append(s)
print('dll sonrası toplam:', len(BUTUN))

# --- 3) el yazımı domain metni ---
EL = """
Aimbot Speed Hack Player Monster Distance Wallhack ESP Box Line Menu Form Save Load Config
Aimbot Target Locked Fov Distance Prediction Smooth Time On Off Enable Disabled Active Passive
Movement Speed Attack Speed Cooldown Pickup Fishing Bot Pet Level EXP Yang Gold Money Range Radius
Angle Height Width Color Green Red Blue White Black Yellow Pink Purple Name Value Text Title Key
Button Check Slider Combo Tab Page Main Settings Language English Turkish German Version Author
Update Date Time Server Channel Character Status Window Game Render Overlay Direct3D Directx
Engine Hook Offset Pattern Scan Address Module Process Thread Find Write Read Memory Virtual
Protect Allocate Free Close Open Create Delete Destroy Begin End Start Stop Pause Resume Reset
Refresh Apply Cancel Accept Reject Yes No True False None All Any Each Every Some General Visuals
Misc Options Attack Defense Critical Damage Health Mana Stamina Fatigue Potion Auto Potion
Percent Scale Opacity Thickness Margin Padding Border Shadow Corner Radius Style Theme Font Size
Bold Italic Underline Strikethrough Alignment Left Right Center Top Bottom Absolute Relative
Visible Hidden Flag State Type Kind Class Instance Object Pointer Handle Field Record Element
Index Count Total Sum Min Max Average Median Error Warning Info Success Failed Loaded Unloaded
Connected Disconnected Online Offline Ready Busy Timeout Retry Ignore Skip Next Previous First
Last Header Footer Body Label Description Detail Summary Expand Collapse Toggle Select Deselect
Filter Search Sort Group Order Ascending Descending Current Default Custom Preset Profile Save
Load Import Export Copy Paste Cut Undo Redo Clear Reset Restore Backup Restore Point Snapshot
Visuals Players Monsters Npcs Pets Items Drops Objects Effects Animations Camera World Screen
Coordinate Position Rotation Scale Matrix Vector Normal Vertex Pixel Shader Texture Blend Alpha
Beta Gamma Delta Omega Sigma Lambda Theta Epsilon Zeta Eta Kappa Mu Nu Xi Rho Tau Phi Chi Psi
warning error info debug trace verbose quiet silent notice alert critical fatal exception
invalid valid null pointer reference value object array string integer float double boolean char
byte word dword qword short long unsigned signed static global local extern import export
this that there here where when what which whose whom how why because while until unless since
although though however therefore thus hence moreover furthermore nevertheless nonetheless
the and for you are was were has have had not but all can will just should would could about
from they with there this that have been more home other such then they what only into does than
said each she how their its now find may which they them these those while when where because
%s %d %f %u %x %c %.0f %.1f %.2f %.3f %5d %-5s %+d %lu %llu %02d %04d %08x %%
metin2 metin Metin2 game client server connect disconnect packet send receive socket port
"""
BUTUN.append(EL)
print('el sonrası:', len(BUTUN))

# --- 4-gram modeli ---
KORPUS = '\n'.join(BUTUN).encode()
print('korpus bayt:', len(KORPUS))
c4 = Counter()
for i in range(len(KORPUS) - 3):
    c4[KORPUS[i:i+4]] += 1
c2 = Counter()
for i in range(len(KORPUS) - 1):
    c2[KORPUS[i:i+2]] += 1
c1 = Counter(KORPUS)
print('4-gram cinsi:', len(c4), '  2-gram:', len(c2))

with open('/home/z/my-project/scripts/v490_korpus_model.pkl', 'wb') as f:
    pickle.dump({'c4': dict(c4), 'c2': dict(c2), 'c1': dict(c1)}, f)
with open('/home/z/my-project/scripts/v490_korpus.txt', 'w') as f:
    f.write(KORPUS.decode('ascii', errors='replace'))
print('en sık 20 karakter:', [chr(k) for k,_ in c1.most_common(20)])
