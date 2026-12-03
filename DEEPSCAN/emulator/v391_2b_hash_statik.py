#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-2b: EL-SIKIŞMA HASH'İNİN STATİK YENİDEN-ÜRETİMİ + KULLANIM NOKTASI.
(1) 0x10719ff1'deki 1653 baytı STATİK dökümden oku, hash'i hesapla →
    runtime 0xca37cee1 ile karşılaştır (statik≡runtime kanıtı).
(2) Hash sonrası ring'de 0xca37cee1 nerede kullanılıyor? (cmp / xor / k evrimi)
(3) 0x10719ff1 mahallesinin kimliği (hangi rezerv? içerik entropisi).
"""
import json, struct, math
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
data = open(MOB, 'rb').read()
pe = pefile.PE(MOB)
BASE = 0x10000000


def va2off(va):
    rva = va - BASE
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


# SBOX
SBOX = [struct.unpack_from('<I', data, va2off(0x10572628) + 4 * i)[0] for i in range(256)]
S0 = SBOX[0]

AKIS = 0x10719ff1
UZUN = 1653
baytlar = data[va2off(AKIS):va2off(AKIS) + UZUN]
h = 0
for b in baytlar:
    h = ((h >> 8) ^ SBOX[(b ^ h) & 0xFF] ^ S0) & 0xFFFFFFFF
print(f'STATİK hash(0x{AKIS:08x}, {UZUN} bayt) = {h:#010x}')
print(f'RUNTİME (eips)                          = 0xca37cee1')
print(f"  → {'BİREBİR — statik ≡ runtime KANITLANDI' if h == 0xca37cee1 else 'FARKLI!'}")

# --- akışın kimliği ---
ent = -sum((c / len(baytlar)) * math.log2(c / len(baytlar))
           for c in Counter(baytlar).values())
print(f'\nakış entropisi: {ent:.3f} bit/bayt · ilk 32 bayt: {baytlar[:32].hex()}')
print(f'tekil bayt: {len(set(baytlar))}/256')
# hangi rezervde? V390 rezerv listesiyle karşılaştır
rezervler = [(0x10782736, 0x10b43a18, 'ANA rezerv (akış haznesi)'),
             (0x10bba200, 0x10bba200 + 67 * 1024, 'rezerv 67KB'),
             (0x1071a910, 0x1071a910 + 126 * 1024, 'rezerv 126KB'),
             (0x10618ecc, 0x10618ecc + 65 * 1024, 'rezerv 65KB'),
             (0x10550000, 0x10550000 + 44 * 1024, 'rezerv 44KB')]
for lo, hi, ad in rezervler:
    if lo <= AKIS < hi:
        print(f'konum: {ad} içinde (ofset {AKIS-lo:#x})')
        break
else:
    print('konum: bilinen rezerv DIŞINDA — yeni bölge')

# --- hash'in kullanımı: ring'de 0xca37cee1 veya 874917857 geçen satırlar ---
print('\n=== HASH KULLANIMI (ring) ===')
hedef = f'{h & 0xFFFFFFFF:08x}'
for line in open('/home/z/my-project/work/v378/v378m_olay_ring.txt'):
    if hedef in line and ('0x' + hedef) in line:
        print(' ', line.strip()[:110])

# --- eips-log'da hash sonrası kayıtlar (3 kayıt daha vardı) ---
eips = json.load(open('/home/z/my-project/work/v378/v378m_eips_log.json'))
diger = [r for r in eips if r[1] != 0x105824ee]
print('\neips-log diğer kayıtlar:')
for r in diger:
    isim = {0x10bca98a: 'handshake hash çağrısı (mov eax,[edi+4])',
            0x1073c3f4: '?', 0x10b8af1a: '?'}.get(r[1], '?')
    print(f'  insn {r[0]:,} @0x{r[1]:08x}: EAX={r[2]:#x} EBX={r[3]:#x} ECX={r[4]:#x} '
          f'EDX={r[5]:#x} ESI={r[6]:#x} EDI={r[7]:#x} EBP={r[8]:#x} · {isim}')

json.dump({'statik_hash': hex(h), 'runtime_hash': '0xca37cee1',
           'birebir': h == 0xca37cee1, 'akis': hex(AKIS), 'uzunluk': UZUN,
           'entropi': round(ent, 3)},
          open('/home/z/my-project/work/v380/v391_hash_statik_kanit.json', 'w'), indent=1)
print('\n→ work/v380/v391_hash_statik_kanit.json')
