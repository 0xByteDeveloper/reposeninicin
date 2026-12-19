#!/usr/bin/env python3
# Kapsamlı: c (256) × faz (8) × tüm stringler → sözlük kelimesi vuruşları
import json
strings = [(va, bytes.fromhex(h)) for va, h in json.load(open('/home/z/my-project/scripts/temiz_strings.json'))]
CYCLE = bytes([0x32,0x16,0x14,0x06,0x22,0x26,0x34,0x36])

SOZLUK = ["Aim","Hack","Speed","Damage","Wait","Move","Attack","Clones","Players","Player",
"Mobs","Mob","Radar","Visual","General","Farming","Config","Menu","Level","Name","Key",
"Wall","Zone","Force","Knock","Knockback","Extrapolate","Clone","Mode","Rotation","Auto",
"Position","HWID","Discord","Presence","Detected","Main","Spectator","Health","Armor",
"Weapon","Gold","Exp","Rank","Distance","Bot","Singularity","Token","Auth","Enable",
"Disable","Color","Alpha","Size","Style","Value","Default","Custom","Fill","Outline",
"Corner","Gradient","Rainbow","Pulse","Smooth","Frame","Timer","Delay","Latency","Limit",
"Range","Clamp","Percent","Pixel","Screen","Window","Bind","Hotkey","Toggle","Hold",
"Scope","Recoil","Spread","Silent","Trigger","Target","Point","Safe","Danger","Exploit",
"Skin","Knife","Glove","Model","World","Entity","Studio","Material","Texture","Shader",
"Icon","Bar","Graph","List","Item","Index","Row","Column","Section","Category","Page",
"Title","Header","Left","Right","Center","Top","Bottom","White","Black","Red","Green",
"Blue","Yellow","Purple","Orange","Pink","Cyan","Gray","Light","Dark","Flat","Solid",
"Vertical","Horizontal","Circle","Square","Round","Sharp","Soft","Infinite","Online",
"Offline","Active","Inverted","Reversed","Normal","Flipped","Yang","Fish","Teleport",
"Warp","Zoom","Range","One","Hit","Shot","Kill","Crit","Magic","Skill","Pet","Mount",
"Upgrade","Enchant","Bonus","Drop","Loot","Pick","Shop","Trade","Stash","Inventory",
"Guild","Party","Dungeon","Map","Town","Field","Boss","Quest","NPC","GM","Admin","Ban",
"VAC","Curl","HTTP","URL","Login","Password","User","Session","Update","Build","Version"]

def coz(bs, faz, c):
    return bytes(b ^ CYCLE[(i + faz) % 8] ^ c for i, b in enumerate(bs))

# tarama: (c, faz) çifti başına toplam sözlük vuruş uzunluğu
buluntu = []
for c in range(256):
    for faz in range(8):
        hits = 0
        for va, bs in strings:
            d = coz(bs, faz, c)
            try:
                t = d.decode('ascii')
            except Exception:
                # ascii değilse kısmi tara
                t = ''.join(chr(b) if 32 <= b < 127 else '\x00' for b in d)
            for w in SOZLUK:
                if w in t:
                    hits += len(w)
        buluntu.append((hits, c, faz))
buluntu.sort(reverse=True)
print("en iyi 12 (c, faz):")
for h, c, f in buluntu[:12]:
    print(f"  c={c:02x} faz={f}: vuruş={h}")
# en iyi kombinasyonun örnek çözümleri
h, c, f = buluntu[0]
print(f"\n=== c={hex(c)} faz={f} örnekleri ===")
n = 0
for va, bs in strings:
    d = coz(bs, f, c)
    t = ''.join(chr(b) if 32 <= b < 127 else '.' for b in d)
    if any(w in t for w in SOZLUK):
        print(f"  {hex(va)}: {t}")
        n += 1
        if n >= 25: break
