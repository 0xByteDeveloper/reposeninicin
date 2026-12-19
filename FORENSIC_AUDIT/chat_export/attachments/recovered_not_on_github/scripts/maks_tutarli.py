#!/usr/bin/env python3
# SSD/HWID adaylarıyla maksimum tutarlı bijection araması (backtracking)
import json, struct, re
from collections import Counter, defaultdict

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll','rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
dd = data[DATA_RAW:DATA_RAW+0x400000]
def u16(o): return struct.unpack_from('<H', dd, o)[0]
tables = []
i = 0
while i < len(dd) - 8:
    if dd[i] == 0x01 and dd[i+2] == 0x00:
        j = i + 3; offs = []
        while j + 2 < len(dd):
            v = u16(j)
            if v == 0: break
            if not (0 < v < 0x400 and (not offs or v > offs[-1])): break
            offs.append(v); j += 2
        if len(offs) >= 2 and j + 2 < len(dd) and u16(j) == 0:
            tables.append((i, offs, j+2))
            i = j + 2 + offs[-1] + 4
            continue
    i += 1
kelimeler = []
for sig, offs, pool in tables:
    blob = dd[pool:pool+offs[-1]]
    va = DATA_VA + pool
    for parca in blob.split(b'\x01'):
        if 2 <= len(parca) <= 32:
            kelimeler.append((va, parca)); va += len(parca)+1
wcnt = Counter(w for _, w in kelimeler)

# .rdata SSD/HWID tam listesi
SSD = """KINGSTON SAMSUNG WESTERNDIGITAL SEAGATE CRUCIAL INTEL SANDISK ADATA TOSHIBA PNY
TRANSCEND CORSAIR MICRON HITACHI WD_BLACK TEAMGROUP LEXAR SKHYNIX DESKTOP-
SV300S37A120G 850EVO120G BX500240G ST2000DM008 MX500500G 660P512G 870QVO1TB
NV1M2NVMe500GB SU800512GB SN7501TB XPGSX8200PRO512G P1NVMe500GB CS900120GB
X400256GB EX9201TB Blue3D500GB Rocket1TB EX2Ultra2TB SN5701TB IronWolf6TB
SKHYNIXP31M2 RedNAS8TB XLR88TB T5Portable1TB 970EVOPlus1TB CT500P5SSD8
HITACHI3TB Black2TB GX2SSD1TB""".split()
# + menü terimleri (Metin2)
MENU = """Aim Bot Box Key Off Esp Glow Chams Radar Menu Name Level Wall Hack No Safe Zone
Every Player Attackable Change Knockback Force Knockback Wait Damage Mobs Stones
Players Delay Distance Move Speed Attack Combo Extrapolate Set Rotation Clone Mode
Clones Factor Auto Position Generate New HWID Spoof Discord Presence Detected Main
General Farming Visuals Config TeleportPopup Mythic Authentication Token Enabled
Disabled Color Alpha Size Style Value Default Custom Bind Hotkey Scope Recoil
Spread Silent Trigger Target Safe Exploit Skin Knife Model World Icon White Black
Red Green Blue Gray Yang Teleport Warp Zoom Hit Shot Kill Crit Magic Skill Pet
Boss Quest Map Town Login User Update Version One Two""".split()
SOZL = set(SSD) | set(MENU)

def desen(bs):
    gor = {}; out = []
    for b in bs:
        if b not in gor: gor[b] = len(gor)
        out.append(gor[b])
    return tuple(out)

# tüm desen-uyumlu (kelime, aday) çiftleri
ciftler = []
for w in wcnt:
    if len(w) < 4: continue
    d = desen(w)
    for s in SOZL:
        sb = s.encode()
        if len(sb) == len(w) and desen(sb) == d:
            ciftler.append((w, s))
print(f"uyumlu çift: {len(ciftler)}")

# backtracking: maksimum ağırlıklı tutarlı atama
# ağırlık = kelime sıklığı × uzunluk
ciftler.sort(key=lambda c: -(wcnt[c[0]] * len(c[0])))

import random
en_iyi = (0, None)
for deneme in range(300):
    harita, rmap, secim, skor = {}, {}, [], 0
    havuz = ciftler[:]
    if deneme:
        random.shuffle(havuz)
        havuz.sort(key=lambda c: -(wcnt[c[0]] * len(c[0])) * (1 + random.random()))
    for w, s in havuz:
        ok = True
        for b, ch0 in zip(w, s.encode()):
            ch = chr(ch0)
            if (b in harita and harita[b] != ch) or (ch in rmap and rmap[ch] != b):
                ok = False; break
        if ok:
            for b, ch0 in zip(w, s.encode()):
                harita[b] = chr(ch0); rmap[chr(ch0)] = b
            secim.append((w, s)); skor += wcnt[w] * len(w)
    if skor > en_iyi[0]:
        en_iyi = (skor, list(secim), dict(harita))
        print(f"[deneme {deneme}] skor={skor}, eşleşme={len(secim)}, harita={len(en_iyi[2])}")

skor, secim, harita = en_iyi
print(f"\nen iyi skor: {skor}")
for w, s in secim:
    print(f"  {w.hex(' ')} = \"{s}\"  ({wcnt[w]}x)")
print("\nharita:")
for b in sorted(harita):
    print(f"  {b:02x} -> '{harita[b]}'")
json.dump({f"{b:02x}": c for b, c in harita.items()}, open('/home/z/my-project/scripts/harita2.json','w'))
