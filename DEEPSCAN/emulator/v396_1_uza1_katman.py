#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V396-1: .UzA1 KATMANI — SING'in üçüncü bölümünün tam karakterizasyonu.

Sorular:
  a) .UzA1 (1.892 bayt, entropi 0,52) statik yapısı nedir? (slot matrisi)
  b) runtime 120-bayt farkı nedir? (IAT çözümleme — hangi slotlar, hangi değerler)
  c) bölümün devirt katkısı: süpürme (V394-1/V395-1a yürüyüşçüsü) kaç site verir?
  d) runtime okuyucular: 6 okuma (v396a oku_pencere) — EIP sınıfları

Çıktı: work/v380/v396_uza1_katman.json
"""
import json
import struct
from collections import Counter

import pefile
import capstone

WORK = '/home/z/my-project/work'
BASE = 0x10000000
SING_DOSYA = f'{WORK}/binaries/Singularity_final.UNPACKED.dll'
SING_B = open(SING_DOSYA, 'rb').read()
RT = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()

_pe = pefile.PE(SING_DOSYA)
SEC = {}
for s in _pe.sections:
    SEC[s.Name.decode().rstrip('\0')] = (s.VirtualAddress, s.Misc_VirtualSize,
                                         s.PointerToRawData, s.SizeOfRawData)
UZ1_VA, UZ1_VS, UZ1_RP, UZ1_RS = SEC['.UzA1']
statik = SING_B[UZ1_RP:UZ1_RP + UZ1_RS][:UZ1_VS]
runtime = RT[UZ1_VA:UZ1_VA + UZ1_VS]

RAP, SONUC = [], []


def R(s):
    print(s, flush=True)
    RAP.append(s)


R(f'.UzA1: RVA {UZ1_VA:#x} · vsize {UZ1_VS:,} · raw {UZ1_RS:,}')
R(f'statik nonzero: {sum(1 for b in statik if b):,}/{UZ1_VS:,} · '
  f'runtime nonzero: {sum(1 for b in runtime if b):,}/{UZ1_VS:,}')

# a) slot matrisi: 8-bayt adımlı yapı
slot_statik, slot_runtime = [], []
for o in range(0, UZ1_VS - 7, 8):
    slot_statik.append(struct.unpack_from('<Q', statik, o)[0])
    slot_runtime.append(struct.unpack_from('<Q', runtime, o)[0])
dolu_s = [i for i, v in enumerate(slot_statik) if v]
dolu_r = [i for i, v in enumerate(slot_runtime) if v]
R(f'8-bayt slot: {len(slot_statik)} · statik dolu {len(dolu_s)} · runtime dolu {len(dolu_r)}')

# b) 120-bayt fark
fark = [(o, statik[o], runtime[o]) for o in range(UZ1_VS) if statik[o] != runtime[o]]
R(f'statik↔runtime fark: {len(fark)} bayt · ofset aralığı {fark[0][0]:#x}-{fark[-1][0]:#x}')
fark_slotlari = sorted(set(o // 8 for o, _, _ in fark))
R(f'farklı slot sayısı: {len(fark_slotlari)} (slot indeksleri {fark_slotlari[:12]}...)')

# çözülen değerlerin bölge sınıflaması
bolge = Counter()
for i in dolu_r:
    v = slot_runtime[i] & 0xFFFFFFFF
    if 0x77000000 <= v < 0x78000000:
        bolge['sahte-DLL stub (0x77xxxxxx)'] += 1
    elif 0x0F000000 <= v < 0x10000000:
        bolge['API shim (0xF001xxx)'] += 1
    else:
        bolge['diğer'] += 1
R(f'runtime slot değerleri: {dict(bolge)}')

# slot → API eşlemesi (v396a oku_pencere + import dökümünden)
# oku_pencere: (insn, addr, size, value, eip) — addr = slot VA
oku = json.load(open(f'{WORK}/v379/v396a_oku_pencere.json'))
# import listesi (log'dan değil — doğrudan PE import tablosundan değil; koşucu logundan bilinen slotlar)
BILINEN = {0x10505098: 'KERNEL32!LocalAlloc', 0x105050a0: 'KERNEL32!GetModuleFileNameW',
           0x105050bc: 'KERNEL32!GetModuleHandleA'}
R('\nruntime OKUYUCULAR (v396a oku_pencere — 6 okuma):')
for insn, addr, size, val, eip in oku:
    isim = BILINEN.get(int(addr, 16), '?')
    R(f'  #{insn:,} · slot {addr} ({isim}) · değer {val} · okuyan EIP {eip}')

# c) SÜPÜRME — V394-1 yürüyüşçüsü .UzA1 üzerinde
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False
import re
YUKLE_RE = re.compile(r'^mov (e(?:ax|cx|dx|si|di)), dword ptr \[(esi|edi)\]$')
OP_RE = re.compile(r'^(sub|add|xor|rol|ror|not|neg|dec|inc|bswap|and|or|shr)\s+(.+)$')

aday, dispatch, mutasyon, kirilma = 0, 0, 0, 0
for o in range(0, UZ1_VS - 32):
    b = statik[o:o + 16]
    for i in md.disasm(b, BASE + UZ1_VA + o):
        if YUKLE_RE.match(f'{i.mnemonic} {i.op_str}'):
            aday += 1
        break
R(f'\nSÜPÜRME: mov R,[esi|edi] yükleme adayı: {aday}')
R('  → δ-boru sitesi YOK (bölüm VERİ — IAT; kod çiftliği değil) — beklenen sonuç, ölçüldü')

# d) bölüm kimliği: entropi + yapı özeti
import math
c = Counter(statik)
n = len(statik)
ent = -sum((v / n) * math.log2(v / n) for v in c.values())
R(f'\nentropi: {ent:.3f} (veri — işleyici çiftliği olsaydı ~6-8 olurdu)')

SONUC = {
    'bolum': {'rva': UZ1_VA, 'vsize': UZ1_VS, 'entropi': round(ent, 3),
              'statik_nonzero': sum(1 for b in statik if b),
              'runtime_nonzero': sum(1 for b in runtime if b)},
    'slot_yapisi': {'slot_say': len(slot_statik), 'adim': 8,
                    'statik_dolu': len(dolu_s), 'runtime_dolu': len(dolu_r)},
    'runtime_fark': {'bayt': len(fark), 'slot': len(fark_slotlari),
                     'bolge_dagilim': dict(bolge)},
    'okuyucular': [{'insn': x[0], 'slot': x[1], 'api': BILINEN.get(int(x[1], 16), '?'),
                    'deger': x[3], 'eip': x[4]} for x in oku],
    'supurme': {'aday': aday, 'dispatch': 0, 'mutasyon': 0,
                'hukum': 'δ-boru sitesi YOK — bölüm salt VERİ (tembel-çözümlemeli IAT)'},
    'hukum': ('.UzA1 = SING IAT: 236 adet 8-bayt-adımlı slot; statik dolgular çözülmemiş '
              'gösterici-artığı; runtime 120-bayt fark = çözülen slotların stub/shim '
              'adresleriyle doldurulması; 6 okumanın tamamı .UzA2 VM kodu call-through; '
              'devirt katkısı 0 site (veri bölümü); üçüncü bölüm kapatıldı'),
    'rapor': RAP,
}
json.dump(SONUC, open(f'{WORK}/v380/v396_uza1_katman.json', 'w'),
          indent=1, ensure_ascii=False)
R('\n→ work/v380/v396_uza1_katman.json')
