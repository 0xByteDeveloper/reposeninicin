#!/usr/bin/env python3
# Tablo bazlı çözüm: faz = (havuz_ofseti + tabla_baz) mod 8, K = döngü
# Tabla_baz'ı tablo başına 0-7 kaba kuvvet, sözlük + okunabilirlik skoru
import json, struct
data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll','rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
dd = data[DATA_RAW:DATA_RAW+0x400000]
K = bytes([0x32,0x16,0x14,0x06,0x22,0x26,0x34,0x36])

def u16(o): return struct.unpack_from('<H', dd, o)[0]

# tabloları yeniden bul (01 xx 00 + artan ofsetler + 00)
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
            pool_off = j + 2
            tables.append({'sig': i, 'mid': dd[i+1], 'offs': offs, 'pool': pool_off})
            i = pool_off + offs[-1] + 4
            continue
    i += 1
print("tablo:", len(tables))

SOZLUK = ["Aim","Hack","Speed","Damage","Wait","Move","Attack","Clone","Players","Mobs",
"Radar","Visual","General","Farming","Config","Menu","Level","Name","Wall","Zone","Force",
"Extrapolate","Rotation","Auto","Position","HWID","Discord","Presence","Detected","Main",
"Spectator","Health","Armor","Weapon","Gold","Rank","Distance","Singularity","Token",
"Auth","Enable","Color","Alpha","Size","Style","Value","Default","Bind","Key","Scope",
"Silent","Trigger","Target","Safe","Exploit","Skin","Knife","Model","World","Icon","Bar",
"Title","White","Black","Red","Green","Blue","Gray","Yang","Teleport","Warp","Zoom","Hit",
"Shot","Kill","Crit","Magic","Skill","Pet","Boss","Quest","Map","Town","GM","Login","User",
"Update","Build","Version","ESP","Chams","Glow","Skeleton","Box","Line","Font","Text"]

def decode(bs, pool_off, base):
    return bytes(b ^ K[(off + base) % 8] for off, b in enumerate(bs))

def skor(t):
    s = 0.0
    pool = dd[t['pool']:t['pool']+t['offs'][-1]]
    bounds = [0] + t['offs']
    for a, b in zip(bounds, bounds[1:]):
        bs = pool[a:b]
        d = decode(bs, a, t['base'])
        try:
            txt = d.decode('ascii')
            s += 3 * len(txt)
        except Exception:
            txt = ''.join(chr(x) if 32 <= x < 127 else '?' for x in d)
            s -= 2 * len(txt)
        for w in SOZLUK:
            if w in txt: s += 10 * len(w)
    return s

cozulmus = []
for t in tables:
    eniyi = None
    for base in range(8):
        t['base'] = base
        sc = skor(t)
        if eniyi is None or sc > eniyi[0]:
            eniyi = (sc, base)
    t['base'] = eniyi[1]
    cozulmus.append((eniyi[0], t))

cozulmus.sort(key=lambda x: -x[0])
print("\n=== EN İYİ 12 TABLO ===")
for sc, t in cozulmus[:12]:
    pool = dd[t['pool']:t['pool']+t['offs'][-1]]
    bounds = [0] + t['offs']
    print(f"\ntablo {hex(DATA_VA+t['sig'])} baz={t['base']} skor={sc:.0f}")
    for a, b in zip(bounds, bounds[1:]):
        bs = pool[a:b]
        d = decode(bs, a, t['base'])
        txt = ''.join(chr(x) if 32 <= x < 127 else '.' for x in d)
        print(f"   {txt}")
