#!/usr/bin/env python3
# Global ikame kısıt-çözücü: tüm desen-uyumlu adaylar → maksimum tutarlı bijection
import json, struct, re, sys
sys.setrecursionlimit(10000)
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
            pool_off = j + 2
            tables.append((i, offs, pool_off))
            i = pool_off + offs[-1] + 4
            continue
    i += 1
kelimeler = []
for sig, offs, pool in tables:
    blob = dd[pool:pool+offs[-1]]
    va = DATA_VA + pool
    for parca in blob.split(b'\x01'):
        if 2 <= len(parca) <= 30:
            kelimeler.append((va, parca)); va += len(parca)+1

# SÖZLÜK: .rdata + Metin2-cheat + İngilizce menü + SSD/HWID
SOZL = set()
for m in re.finditer(rb'[\x20-\x7e]{3,}', data[0xaa4e00:0xaa6000]):
    s = m.group().decode()
    if re.search(r'[A-Za-z]{2}', s) and '%' not in s and '?' not in s:
        SOZL.add(s)
SOZL |= {"Aim","Bot","Box","Key","Off","Esp","Glow","Chams","Radar","Menu","Name","Level",
"Wall Hack","No Safe Zone","Every Player Attackable","Change Knockback Force","Knockback Force",
"Wait Damage","Wait Damage Mobs","Wait Damage Stones","Wait Damage Players","Wait Damage Delay",
"Wait Damage Distance","Move Speed","Attack Speed","Combo Hack","Extrapolate",
"Extrapolate Set Rotation","Clone Mode","Clones","Clone Extrapolation Factor",
"Clone Rotation Factor","Auto Move","Set Position","Generate New HWID","Spoof Discord Presence",
"Players Detected","Main Menu","General","Farming","Visuals","Players","Mobs","Config",
"Radar","TeleportPopup","Mythic","KINGSTON","SAMSUNG","WESTERNDIGITAL","SEAGATE","CRUCIAL",
"INTEL","SANDISK","ADATA","TOSHIBA","PNY","TRANSCEND","CORSAIR","MICRON","HITACHI","WD_BLACK",
"TEAMGROUP","LEXAR","SKHYNIX","DESKTOP-","metin2_map_c1","Authentication","Hack","Damage",
"Speed","Clone","Auto","Position","HWID","Discord","Presence","Detected","Spectator","Health",
"Armor","Weapon","Gold","Exp","Rank","Distance","Token","Enable","Disable","Color","Alpha",
"Size","Style","Value","Default","Custom","Bind","Hotkey","Scope","Recoil","Spread","Silent",
"Trigger","Target","Safe","Exploit","Skin","Knife","Model","World","Icon","White","Black",
"Red","Green","Blue","Gray","Yang","Teleport","Warp","Zoom","Hit","Shot","Kill","Crit",
"Magic","Skill","Pet","Boss","Quest","Map","Town","Login","User","Update","Version","One",
"Two","Three","On","In","At","To","Of","Is","It","Be","As","Or","If","No","So","We","He",
"Do","Go","My","Me","Up","Us","No","New","Old","All","Any","Bad","Big","Can","Day","End",
"Far","Few","Get","Had","Has","Her","Him","His","How","Its","Job","Key","Let","Lot","Man",
"Net","Now","Own","Pay","Per","Put","Raw","Say","See","Set","She","Tab","Tax","Ten","Tip",
"Top","Try","Use","Via","Way","Web","Win","Yes","Yet","You","Zoo","Add","Age","Aim","Air",
"Ali","Art","Ask","Bag","Ban","Bar","Bat","Bay","Bed","Bet","Bid","Bit","Box","Boy","Bus",
"Buy","Cap","Car","Cat","Cup","Cut","Dad","Den","Did","Dig","Dim","Dip","Dog","Dot","Dry",
"Duo","Ear","Eat","Ego","Era","Eve","Eye","Fan","Fat","Fax","Fee","Few","Fig","Fit","Fix",
"Fly","Fog","For","Fox","Fun","Gas","Gun","Gym","Had","Ham","Has","Hat","Her","Hid","Him",
"Hit","Hog","Hot","How","Ice","Ill","Ink","Inn","Ion","Ivy","Jam","Jar","Jaw","Jet","Job",
"Jog","Joy","Key","Kid","Kin","Kit","Lab","Lad","Lag","Law","Lay","Leg","Let","Lie","Lip",
"Lit","Log","Lot","Low","Mad","Man","Map","Mat","May","Men","Met","Mid","Mix","Mob","Mod",
"Mop","Mud","Mug","Nap","Net","Nil","Nod","Nor","Not","Now","Nun","Nut","Oak","Oar","Oat",
"Odd","One","Opt","Orb","Ore","Our","Out","Owe","Owl","Own","Pad","Pal","Pan","Pap","Par",
"Pat","Pay","Pea","Pen","Per","Pet","Pew","Pie","Pig","Pin","Pit","Pop","Pot","Pow","Pro",
"Pub","Pug","Pun","Pup","Put","Rag","Ran","Rap","Rat","Raw","Ray","Red","Rib","Rid","Rig",
"Rim","Rip","Rob","Rod","Rot","Row","Rub","Rug","Run","Rut","Rye","Sac","Sad","Sag","Sal",
"Sat","Saw","Say","Sea","Set","She","Shy","Sin","Sip","Sir","Sit","Six","Sky","Sly","Sob",
"Sod","Son","Sow","Soy","Spa","Spy","Sty","Sub","Sue","Sum","Sun","Tab","TagTan","Tea",
"Ten","The","Tie","Tip","Toe","Tom","Ton","Too","Top","Tot","Toy","Try","Tub","Two",
"Urge","Use","Van","Vat","Vex","Via","Vie","Vim","War","Was","Wax","Way","Web","Wed","Wee",
"Wet","Who","Why","Wig","Win","Wit","Woe","Wok","Won","Wow","Wry","Yak","Yam","Yap","Yaw",
"Yes","Yet","You","Zag","Zap","Zen","Zig","Zip","Zoo","Game","Chat","Item","Drop","Shop",
"Guild","Party","Stats","Timer","Clock","Frame","Scale","Point","Level","Floor","Grade",
"Vnum","Dmg","Def","Hp","Sp","Mp","Exp","Pct","Sec","Min","Max","Len","Idx","Tmp","Src",
"Dst","Fnt","Bld","Ver","Cfg","Dir","Ext","Img","Rpt","Env","Arg","Ctx","Ptr","Cmd","Api"}

def desen(bs):
    gor = {}; out = []
    for b in bs:
        if b not in gor: gor[b] = len(gor)
        out.append(gor[b])
    return tuple(out)

# adaylar: kelime → [sözlük adayları]
aday = defaultdict(list)
for va, w in kelimeler:
    if len(w) < 3: continue
    d = desen(w)
    for s in SOZL:
        sb = s.encode()
        if len(sb) == len(w) and desen(sb) == d:
            aday[w].append(s)
    if not aday[w]:
        del aday[w]
print(f"adaylı kelime: {len(aday)}/{len(kelimeler)}")

# ağırlık: kelime tekrar sayısı × uzunluk (nadir desenler daha değerli)
wcnt = Counter(w for _, w in kelimeler)

# aç gözlü tutarlılık: en kısıtlı kelimeden başla (aday sayısı az, uzunluk fazla)
harita = {}   # cipher→char
rharita = {}  # char→cipher
def uyumlu(w, s):
    for b, ch in zip(w, s.encode()):
        if b in harita and harita[b] != ch: return False
        if ch in rharita and rharita[ch] != b: return False
    # çelişki: aynı kelime içinde aynı bayt farklı harfe
    return True
def uygula(w, s):
    for b, ch in zip(w, s.encode()):
        harita[b] = chr(ch); rharita[chr(ch)] = b

# sıralama: aday az + uzun + sık
sirali = sorted(aday.keys(), key=lambda w: (len(aday[w]), -len(w)*wcnt[w]))
cozum_say = 0
for w in sirali:
    olurlu = [s for s in aday[w] if uyumlu(w, s)]
    if len(olurlu) == 1:
        uygula(w, olurlu[0]); cozum_say += 1
    elif len(olurlu) == 0:
        pass
print(f"tek-olanlar uygulandı: {cozum_say}, harita boyutu: {len(harita)}")
print("\nharita:")
for b in sorted(harita):
    print(f"  {b:02x} → '{harita[b]}'")
json.dump({f"{b:02x}": c for b, c in harita.items()}, open('/home/z/my-project/scripts/kismi_harita.json','w'))
