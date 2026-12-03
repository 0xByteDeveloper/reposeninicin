#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V392-1e: TERMİNAL TABLO ÇÖZÜMÜ II — referans yürüyüşü + kayıt düzeni +
32-bit hash eşleşmesi (temsili kontrolle).
Format bilgisi: olay kayıtları [insn, addr, value, eip].
"""
import json, struct, glob
from collections import Counter, defaultdict
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
MOBU = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
B0, B1 = 0x10bf9700, 0x10c00320   # gerçek başlangıç 0x10bf9700 civarı olabilir

data = open(MOB, 'rb').read()
pe = pefile.PE(MOB)
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        r1_off, r1_sz, r1_rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress

def va2off(va):
    return r1_off + (va - BASE - r1_rva)

def off2va(o):
    return BASE + r1_rva + (o - r1_off)

# ---- 1) TÜM loglarda bölgeye referans ----
print("=== 1) BÖLGE REFERANSLARI (değer/eip/addr alanları) ===")
ref_addr, ref_val, ref_eip = [], [], []
dosyalar = sorted(glob.glob('/home/z/my-project/work/v37*/v37*_olay_okuma*.json') +
                  glob.glob('/home/z/my-project/work/v37*/v37*_kdf_reads*.json') +
                  glob.glob('/home/z/my-project/work/v37*/v37*_mod_reads*.json') +
                  glob.glob('/home/z/my-project/work/v37*/v38*_olay_okuma*.json'))
for dosya in dosyalar:
    try:
        d = json.load(open(dosya))
    except Exception:
        continue
    if not isinstance(d, list):
        continue
    for r in d:
        try:
            a = int(r[1], 16) if isinstance(r[1], str) else int(r[1])
            v = int(r[2], 16) if isinstance(r[2], str) else int(r[2])
            e = int(r[3], 16) if isinstance(r[3], str) else int(r[3])
        except (ValueError, IndexError, TypeError):
            continue
        if B0 <= a < B1:
            ref_addr.append((dosya.split('/')[-1], r[0], a, v, e))
        if B0 <= v < B1:
            ref_val.append((dosya.split('/')[-1], r[0], v, a, e))
        if B0 <= e < B1:
            ref_eip.append((dosya.split('/')[-1], r[0], e, a, v))

print(f"doğrudan bölge OKUMASI (addr): {len(ref_addr)}")
for x in ref_addr[:12]:
    print(f"  [{x[0]}] insn={x[1]} addr={hex(x[2])} value={hex(x[3])} eip={hex(x[4])}")
print(f"bölge adresi DEĞER olarak (val): {len(ref_val)}")
print(f"bölge adresi EIP olarak: {len(ref_eip)}")

# değer-referanslarının yürüyüşü: sıralı mı, stride ne?
if ref_val:
    sira = sorted(set(v for _, _, v, _, _ in ref_val))
    print(f"\nbenzersiz bölge-içi referans: {len(sira)} · ilk 12: {[hex(x) for x in sira[:12]]}")
    farklar = Counter(sira[i+1] - sira[i] for i in range(len(sira)-1))
    print(f"ardışık farklar: {farklar.most_common(8)}")

# ---- 2) doğrudan okumalar varsa: hangi kayıtlar okundu ----
if ref_addr:
    print("\n=== 2) OKUNAN KAYITLAR ===")
    for dosya, insn, a, v, e in ref_addr[:30]:
        off = va2off(a)
        cev = data[off-6:off+6]
        print(f"  {hex(a)}: value={hex(v)} eip={hex(e)} · çevre={cev.hex(' ')}")

# ---- 3) 32-bit hash eşleşmesi (SADECE tam-u32, temiz kontrol) ----
print("\n=== 3) SBOX-CRC 32-BIT EŞLEŞME (temiz) ===")
du = open(MOBU, 'rb').read()
peu = pefile.PE(MOBU)
SBOX_OFF = None
for s in peu.sections:
    lo = BASE + s.VirtualAddress
    if lo <= 0x10572628 < lo + s.SizeOfRawData:
        SBOX_OFF = s.PointerToRawData + (0x10572628 - lo)
SBOX = list(struct.unpack('<256I', du[SBOX_OFF:SBOX_OFF + 1024]))

def sbox_crc(veri, h0=0):
    h = h0
    for b in veri:
        h = ((h >> 8) ^ SBOX[(b ^ h) & 0xFF]) ^ SBOX[0]
    return h & 0xFFFFFFFF

isimler = []
for satir in open('/home/z/my-project/download/mob_sifreli_isim_tablosu_cozuldu.txt'):
    if satir.startswith('0x'):
        parca = satir.split()
        isimler.append((parca[0], parca[1], 'GÜRÜLTÜ' not in satir))

bolge = data[va2off(B0):va2off(B1)]
tablo32 = defaultdict(list)   # değer → [konumlar]
for i in range(len(bolge) - 4):
    v = struct.unpack_from('<I', bolge, i)[0]
    tablo32[v].append(B0 + i)

eslesme32 = []
for va_hex, nm, gercek in isimler:
    for veri, et in ((nm.encode(), 'düz'), (nm.encode() + b'\x00', 'null-lü')):
        for h0e, h0 in (('0', 0), ('~0', 0xFFFFFFFF)):
            h = sbox_crc(veri, h0)
            if h in tablo32:
                eslesme32.append((nm, gercek, et, h0e, hex(h), [hex(x) for x in tablo32[h][:3]]))
print(f"tam-32-bit eşleşme: {len(eslesme32)}")
gercek_say = sum(1 for e in eslesme32 if e[1])
print(f"  gerçek isim: {gercek_say} · gürültü isim: {len(eslesme32)-gercek_say}")
for e in eslesme32[:15]:
    print(f"   {'GERÇEK' if e[1] else 'gürültü'} {e[0]:<24} ({e[2]}, h0={e[3]}) = {e[4]} @ {e[5]}")

# kontrol: rastgele dizge hash'i tabloya düşer mi
import random, string
random.seed(7)
yanlis = 0
for _ in range(2000):
    s = ''.join(random.choices(string.ascii_letters + string.digits, k=random.randint(4, 20)))
    h = sbox_crc(s.encode(), 0)
    if h in tablo32:
        yanlis += 1
print(f"kontrol (2000 rastgele isim): {yanlis} isabet — beklenen ~{2000*len(tablo32)/2**32:.3f}")

# ---- 4) eşleşen hash'lerin KONUM düzeni: kayıt içinde nerede? ----
if eslesme32:
    print("\n=== 4) HASH KONUM DÜZENİ ===")
    konum_mod12 = Counter()
    konum_mod4 = Counter()
    for nm, gercek, et, h0e, h, locs in eslesme32:
        for loc in locs:
            va = int(loc, 16)
            konum_mod12[(va - 0x10bf9700) % 12] += 1
            konum_mod4[va % 4] += 1
    print(f"  (va-0x10bf9700) mod 12: {dict(konum_mod12)}")
    print(f"  va mod 4: {dict(konum_mod4)}")
    # ardışık hash'ler arası mesafe
    hepsikon = sorted(int(l, 16) for e in eslesme32 for l in e[5])
    f = Counter(hepsikon[i+1] - hepsikon[i] for i in range(len(hepsikon)-1))
    print(f"  ardışık hash konum farkları: {f.most_common(6)}")

json.dump({'v392_1e': {
    'bolge_okuma': len(ref_addr), 'bolge_deger_ref': len(ref_val), 'bolge_eip': len(ref_eip),
    'eslesme32': [[e[0], e[1], e[2], e[3], e[4], e[5]] for e in eslesme32],
    'ref_farklar': dict(Counter(v for _, _, v, _, _ in ref_val).most_common()),
}}, open('/home/z/my-project/work/v380/v392_1e_sonuc.json', 'w'), ensure_ascii=False, indent=1)
print("\n→ work/v380/v392_1e_sonuc.json")
