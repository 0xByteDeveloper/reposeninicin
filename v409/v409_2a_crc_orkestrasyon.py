#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-2a: MOB CRC-FAZI ORKESTRASYON ANALİZİ (v409k2 izinden).
(1) bölge-2+ CRC döngü yapısı (tablo okuyucu 0x10721d7f);
(2) CRC yazımları çevresinde VM orkestrasyon adımları;
(3) tanımlayıcı alanı [0x106f10dc, 0x106f14cd) okuma deseni;
(4) döngü-gürültüsü EIP kümesi → filtrelenmiş orkestrasyon kayıtları.
"""
import json
import struct
from collections import Counter
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

UP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
data = open(UP, 'rb').read()
pe_off = struct.unpack('<I', data[0x3c:0x40])[0]
nsec = struct.unpack('<H', data[pe_off+6:pe_off+8])[0]
opt_size = struct.unpack('<H', data[pe_off+0x14:pe_off+0x16])[0]
sec0 = pe_off + 0x18 + opt_size
secs = []
for i in range(nsec):
    o = sec0 + i*40
    vsz, va, rsz, ro = struct.unpack('<IIII', data[o+8:o+24])
    secs.append((va, vsz, ro, rsz))

def va2off(va):
    rva = va - BASE
    for sva, vsz, ro, rsz in secs:
        if sva <= rva < sva + max(vsz, rsz):
            return ro + (rva - sva)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
_cache = {}

def talimat(eip):
    if eip in _cache:
        return _cache[eip]
    off = va2off(eip)
    r = None
    if off is not None:
        try:
            insn = next(md.disasm(data[off:off+16], eip))
            r = (insn.mnemonic, insn.op_str)
        except StopIteration:
            r = None
    _cache[eip] = r
    return r

iz = json.load(open('/home/z/my-project/work/v390/v409k2_izp_iz.json'))
kayitlar = [(int(r[0]), int(r[1], 16), *[int(x, 16) for x in r[2:]]) for r in iz]
cw = json.load(open('/home/z/my-project/work/v390/v409k2_crc_write.json'))
print(f'iz: {len(kayitlar)} · CRC yazımı: {len(cw)}')
print('CRC yazım insn:', [w[0] for w in cw[:8]])

# --- (1) döngü yapısı: bir tablo okuması çevresi ---
print('\n=== (1) BÖLGE-2+ DÖNGÜ YAPISI (ilk tablo tetiği çevresi) ===')
tet = json.load(open('/home/z/my-project/work/v390/v409k2_izp_tetik.json'))
# ilk 0x1075dXXX tablo tetiği
ilk_tab = next(t for t in tet if 0x1075d7e0 <= int(t[1], 16) < 0x1075dc00)
cevre = [k for k in kayitlar if ilk_tab[0] - 12 <= k[0] <= ilk_tab[0] + 40]
for k in cevre:
    t = talimat(k[1])
    ts = f'{t[0]} {t[1]}' if t else '???'
    print(f"  #{k[0]:,} 0x{k[1]:08x} {ts:<30} eax=0x{k[2]:08x} ebx=0x{k[3]:08x} "
          f"ecx=0x{k[4]:08x} edx=0x{k[5]:08x} esi=0x{k[6]:08x}")

# döngü EIP kümesi (sık tekrar eden EIP'ler)
eipc = Counter(k[1] for k in kayitlar)
dongu_eip = {e for e, c in eipc.items() if c > 2000}
print(f'\ndöngü-gürültü EIP kümesi ({len(dongu_eip)}): '
      f'{sorted(hex(e) for e in dongu_eip)[:14]}')

# --- (2) CRC yazımı çevresi: orkestrasyon (döngü filtreli) ---
print('\n=== (2) BÖLGE-GEÇİŞ ORKESTRASYONU (yazım #2 çevresi, döngü filtreli) ===')
w2 = int(cw[1][0])
cevre2 = [k for k in kayitlar if w2 - 260 <= k[0] <= w2 + 60
          and k[1] not in dongu_eip]
for k in cevre2[:45]:
    t = talimat(k[1])
    ts = f'{t[0]} {t[1]}' if t else '???'
    print(f"  #{k[0]:,} 0x{k[1]:08x} {ts:<26} eax=0x{k[2]:08x} ebx=0x{k[3]:08x} "
          f"ecx=0x{k[4]:08x} edx=0x{k[5]:08x} esi=0x{k[6]:08x} edi=0x{k[7]:08x} "
          f"ebp=0x{k[8]:08x}")

# --- (3) tanımlayıcı okuma deseni ---
print('\n=== (3) TANIMLAYICI ALANI OKUMA DESENİ ===')
op = json.load(open('/home/z/my-project/work/v390/v409k2_oku_pencere.json'))
def R(x):
    return int(x, 16) if isinstance(x, str) else x
desc = [x for x in op if 0x106f10dc <= R(x[1]) < 0x106f1500]
print(f'tanımlayıcı okuma: {len(desc)}')
# okuma sırası: adresler artan mı (tablo taraması) mı?
ilk20 = [(x[0], hex(R(x[1])), x[2], x[3]) for x in desc[:20]]
for x in ilk20:
    print('  ', x)
# CRC yazımlarıyla ilişki: her yazım öncesi kaç tanımlayıcı okuması
yazim_insn = [int(w[0]) for w in cw]
bolme = Counter()
for x in desc:
    onceki = [i for i, wi in enumerate(yazim_insn) if wi <= x[0]]
    bolme[len(onceki)] += 1
print('  yazım-indeksine göre dağılım:', dict(sorted(bolme.items())[:12]))
