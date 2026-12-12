#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V485 · model kararı: (A) .reloc → aile bölgesine kod referansı var mı (çözücü yolu);
(B) F-ikame modeli testi — çapaların RAW desenleri bölgede tekrarlıyor mu;
(C) ntdll/DESKTOP- sayfalarının RAW dökümü (F desenleri için)."""
import struct, re, json

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])
e_lfanew = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, e_lfanew+6)[0]
optsz = struct.unpack_from('<H', data, e_lfanew+20)[0]
secs = []
for k in range(nsec):
    off = e_lfanew + 24 + optsz + 40*k
    ad = data[off:off+8].rstrip(b'\x00').decode(errors='replace')
    vsz, va, rsz, raw = struct.unpack_from('<IIII', data, off+8)
    secs.append((ad, va, vsz, raw, rsz))
def va2raw(va):
    for ad, sva, vsz, raw, rsz in secs:
        if sva <= va < sva+vsz: return raw + (va-sva)
    return None
def raw2va(raw):
    for ad, sva, vsz, r, rsz in secs:
        if r <= raw < r+rsz: return sva + (raw-r)
    return None
def hangi_bolum_va(va):
    for ad, sva, vsz, raw, rsz in secs:
        if sva <= va < sva+vsz: return ad
    return '?'

# --- (A) .reloc çözümleme ---
reloc_raw = next(r for ad, va, vsz, r, rsz in secs if ad == '.reloc' for r in [r])
reloc = data[reloc_raw:reloc_raw+0x608]
AILE_BAS, AILE_SON = 0x1017a000, 0x10187000
fixups = []
p = 0
while p < len(reloc) - 8:
    sayfa, blok = struct.unpack_from('<II', reloc, p)
    if blok == 0: break
    for q in range(p+8, p+blok, 2):
        giris = struct.unpack_from('<H', reloc, q)[0]
        tip = giris >> 12
        if tip in (3, 10) and giris & 0xfff:
            fixups.append(sayfa + (giris & 0xfff))
    p += blok
aile_fix = sorted(f for f in fixups if AILE_BAS <= f < AILE_SON)
print(f"[A] .reloc toplam fixup: {len(fixups)} · aile bölgesine olan: {len(aile_fix)}")
for f in aile_fix[:40]:
    # bu 4B adres .text/.fyb* içinde geçiyor mu (kod referansı)
    desen = struct.pack('<I', f)
    yerler = []
    for ad, sva, vsz, raw, rsz in secs:
        if ad in ('.reloc', '.rsrc'): continue
        bol = data[raw:raw+rsz]
        m = bol.find(desen)
        if m >= 0: yerler.append(f"{ad}@{hex(raw2va(raw+m))}")
    print(f"    fixup VA={hex(f)} ({hangi_bolum_va(f)}) — kod içinde: {yerler[:3] or 'YOK'}")

# --- (B) F-ikame testi ---
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
DVA, DRAW = 0x1017a000, 0xaade00
bolge = data[DRAW:DRAW+0xd000]   # aile bölgesi ham
def l2raw_of(va, f):
    """(va, faz) → o fazda l2'de S-görüntüsü veren RAW baytlar = pool ⊕ CYCLE sonra tekrar ⊕ CYCLE = pool... F deseni = S-görüntüsünün RAW hali"""
    return None
# F testi: 'Name' l2 @0x1017f3e4 faz0 pos0 = 26 10 3f 07 → F deseni RAW = l2 ⊕ CYCLE[pos%8]
# pos=0: 26⊕32=14, 10⊕16=06, 3f⊕14=2b, 07⊕06=01
F_name = bytes([0x26^CYCLE[0], 0x10^CYCLE[1], 0x3f^CYCLE[2], 0x07^CYCLE[3]])
F_mobs = bytes([0x09^CYCLE[0], 0x37^CYCLE[1], 0x13^CYCLE[2], 0x03^CYCLE[3]])
print(f"\n[B] F('Name') ham desen: {F_name.hex(' ')} — bölgede {bolge.count(F_name)} kez")
print(f"    F('Mobs') ham desen: {F_mobs.hex(' ')} — bölgede {bolge.count(F_mobs)} kez")
for m in re.finditer(re.escape(F_name), bolge):
    print(f"      Name@ham {hex(m.start())} VA={hex(DVA+m.start())}")
for m in re.finditer(re.escape(F_mobs), bolge):
    print(f"      Mobs@ham {hex(m.start())} VA={hex(DVA+m.start())}")

# --- (C) ntdll & DESK- sayfaları RAW döküm ---
for hedef, isaret in ((0x1018283c, 'ntdll'), (0x1017ef64, 'DESKTOP-')):
    s = next(x for x in sf['sayfalar'] if x['va'] == hedef)
    pool = bytes.fromhex(s['pool'])
    print(f"\n[C] {isaret} sayfası {hex(hedef)} RAW pool ({len(pool)}B):")
    for i in range(0, len(pool), 16):
        satir = pool[i:i+16]
        print(f"  +{i:3d}: {satir.hex(' ')}  {''.join(chr(c) if 32<=c<127 else '.' for c in satir)}")
