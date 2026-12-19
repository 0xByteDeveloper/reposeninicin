#!/usr/bin/env python3
# Kesin global-ikame çözücü: desen + sözlük + kısıt yayılımı
import json, re
from collections import defaultdict

strings = [(va, bytes.fromhex(h)) for va, h in json.load(open('/home/z/my-project/scripts/temiz_strings.json'))]

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
blob = data[0xaa4e00:0xaa6000]
sozluk = set()
for m in re.finditer(rb'[\x20-\x7e]{3,}', blob):
    s = m.group().decode()
    if re.search(r'[A-Za-z]{3}', s):
        sozluk.add(s)
# ek adaylar (Metin2 cheat terimleri + SSD + varyantlar)
sozluk |= {"Wall Hack","No Safe Zone","Every Player Attackable","Change Knockback Force",
"Knockback Force","Wait Damage","Wait Damage Mobs","Wait Damage Stones","Wait Damage Players",
"Wait Damage Delay","Wait Damage Distance","Move Speed","Attack Speed","Combo Hack",
"Extrapolate","Extrapolate Set Rotation","Clone Mode","Clones","Clone Extrapolation Factor",
"Clone Rotation Factor","Auto Move","Set Position","Generate New HWID","Spoof Discord Presence",
"Name","Level","Menu Key","Players Detected","Main Menu","General","Farming","Visuals",
"Players","Mobs","Config","Radar","TeleportPopup","Mythic","KINGSTON","SAMSUNG",
"WESTERNDIGITAL","SEAGATE","CRUCIAL","INTEL","SANDISK","ADATA","TOSHIBA","PNY","TRANSCEND",
"CORSAIR","MICRON","HITACHI","WD_BLACK","TEAMGROUP","LEXAR","SKHYNIX","DESKTOP-",
"metin2_map_c1","Authentication","Authentication Successful","Authentication Failed",
"Enter your token:","Singularity (Beta)","Invalid token.","Error in validation response: ",
"Press a key...","Click to bind key","Bound: ","Bound: Unknown","Welcome ",
"Map Change: %s -> %s","Logging in...","Selecting character...","Loading game...",
"GM %s detected, warping fast af","Player %s detected, warping"}

def desen(bs):
    gor = {}; out = []
    for b in bs:
        if b not in gor: gor[b] = len(gor)
        out.append(gor[b])
    return tuple(out)

# 1) tam-uzunluk desen eşleşmesi — tek adaylı olanlar = altın kısıtlar
tek_es = []
for va, cs in sorted(strings, key=lambda t: -len(t[1])):
    d = desen(cs)
    adaylar = [w for w in sozluk if len(w) == len(cs) and desen(w.encode()) == d]
    if len(adaylar) == 1:
        tek_es.append((va, cs, adaylar[0]))
    elif len(adaylar) > 1:
        tek_es.append((va, cs, adaylar))
print("tek-adaylı tam eşleşmeler:")
harita = {}  # cipher bayt → harf
oy = defaultdict(lambda: defaultdict(int))
for item in tek_es:
    va, cs, w = item
    if isinstance(w, str):
        print(f"  {hex(va)} ({len(cs)}B) = \"{w}\"")
        for b, ch in zip(cs, w.encode()):
            oy[b][ch] += 1
print("\nkesin harita adayları:")
for b in sorted(oy):
    top = sorted(oy[b].items(), key=lambda kv: -kv[1])
    if len(top) == 1 or top[0][1] > top[1][1] * 2:
        print(f"  {b:02x} → '{chr(top[0][0])}' (oy {top[0][1]})")
    else:
        print(f"  {b:02x} → ÇAKIŞIK {[(chr(k),v) for k,v in top[:3]]}")
json.dump({f"{b:02x}": {chr(k): v for k, v in d.items()} for b, d in oy.items()},
          open('/home/z/my-project/scripts/harita_oy.json', 'w'))
