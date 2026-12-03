#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V393-3b: FARM SABİTLERİ ↔ EL-SIKIŞMA HASH ZİNCİRİ KESİŞİMİ
Sürpriz koinidans: farm @0x10bfa056 dword 0xd7c7e521 = final hash 0xd7c7e520 + 1,
okuma zamanı = hash oturumu (128,066,682–128,096,418) bitişinden 561 insn sonra.

Testler:
  T1) farm'daki TÜM dword'lar ↔ 1.653 ara-hash + final + ~hash + delta'lar
      kesişimi — farm "hash zinciri tablosu" mu?
  T2) kontrol: aynı sayıda rastgele dword ile kesişim beklentisi
  T3) 0x10bfa056 çevresinin Capstone çözümlemesi (hangi talimat?)
  T4) okuyan eip 0x105e05be talimatının çözümlemesi (değer neye akıyor?)
"""
import json, struct, random
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
BASE = 0x10000000
B0, B1 = 0x10bf9700, 0x10c00320

data = open(MOB, 'rb').read()
pe = pefile.PE(MOB)
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        r1_off, r1_sz, r1_rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress


def va2off(va):
    return r1_off + (va - BASE - r1_rva)


SBOX_OFF = va2off(0x10572628)
SBOX = list(struct.unpack('<256I', data[SBOX_OFF:SBOX_OFF + 1024]))

# ---------- T1: el-sıkışma ara-hash zinciri ----------
akis = data[va2off(0x10719ff1):va2off(0x10719ff1) + 1653]
h = 0
ara_hashler = [0]
for b in akis:
    h = ((h >> 8) ^ SBOX[(b ^ h) & 0xFF]) ^ SBOX[0]
    h &= 0xFFFFFFFF
    ara_hashler.append(h)
final = h
print(f"T1) el-sıkışma: 1.653 bayt · final hash = {final:#010x} (beklenen 0xd7c7e520)")
assert final == 0xd7c7e520, "formül uyuşmazlığı!"

ara_set = set(ara_hashler)
turevler = {final: 'final', (final + 1) & 0xFFFFFFFF: 'final+1',
            (final - 1) & 0xFFFFFFFF: 'final-1', (~final) & 0xFFFFFFFF: '~final',
            0x28381adf: 'sozlesme_EDX'}
for i, x in enumerate(ara_hashler):
    pass  # ara değerler set üzerinden

# ---------- farm dword envanteri ----------
bolge = data[va2off(B0):va2off(B1)]
farm_dw = {}
for i in range(len(bolge) - 4):
    v = struct.unpack_from('<I', bolge, i)[0]
    farm_dw.setdefault(v, []).append(B0 + i)
print(f"    farm dword envanteri: {len(farm_dw):,} tekil dword ({len(bolge)-4:,} konum)")

# kesişim: ara-hash'ler
kesisim_ara = {v: farm_dw[v] for v in ara_set if v in farm_dw}
print(f"    ara-hash ({len(ara_set):,} tekil) ∩ farm: {len(kesisim_ara)}")
for v, locs in list(kesisim_ara.items())[:10]:
    print(f"      {v:#010x} @ {[hex(x) for x in locs[:3]]} (ara-hash #{ara_hashler.index(v)})")

# kesişim: türevler
kesisim_tur = {ad: farm_dw.get(v, []) for v, ad in turevler.items() if v in farm_dw}
print(f"    final/türev kesişimi: {[(ad, [hex(x) for x in ls[:3]]) for ad, ls in kesisim_tur.items()]}")

# ---------- T2: kontrol — rastgele dword beklentisi ----------
random.seed(393)
n_deneme = 500_000
isabet = sum(1 for _ in range(n_deneme) if random.getrandbits(32) in farm_dw)
beklenti = n_deneme * len(farm_dw) / 2**32
print(f"\nT2) kontrol: {n_deneme:,} rastgele dword → {isabet} isabet "
      f"(beklenti {beklenti:.2f})")

# ---------- T3: 0x10bfa056 çevresi ----------
md = Cs(CS_ARCH_X86, CS_MODE_32)
cevre = data[va2off(0x10bfa040):va2off(0x10bfa080)]
print(f"\nT3) 0x10bfa040..0x10bfa080 çözümleme (0x10bfa056 işaretli):")
for insn in md.disasm(cevre, 0x10bfa040):
    isaret = '  <<<< OKUNAN (0xd7c7e521 burada)' if insn.address <= 0x10bfa056 < insn.address + insn.size else ''
    print(f"    {insn.address:#x}: {insn.mnemonic} {insn.op_str}{isaret}")

# ---------- T4: okuyan eip 0x105e05be ----------
print(f"\nT4) okuyan talimat @0x105e05be (farm'dan 0xd7c7e521 okunduğu anda):")
cevre2 = data[va2off(0x105e05ae):va2off(0x105e05e2)]
for insn in md.disasm(cevre2, 0x105e05ae):
    isaret = '  <<<<' if insn.address == 0x105e05be else ''
    print(f"    {insn.address:#x}: {insn.mnemonic} {insn.op_str}{isaret}")

json.dump({'final_hash': hex(final),
           'farm_tekil_dword': len(farm_dw),
           'ara_hash_kesisim': {hex(v): [hex(x) for x in ls[:5]] for v, ls in kesisim_ara.items()},
           'turev_kesisim': {ad: [hex(x) for x in ls[:5]] for ad, ls in kesisim_tur.items()},
           'kontrol_isabet': isabet, 'kontrol_beklenti': beklenti},
          open('/home/z/my-project/work/v380/v393_3b_farm_hash_kesisim.json', 'w'),
          indent=1, ensure_ascii=False)
print("\n→ work/v380/v393_3b_farm_hash_kesisim.json")
