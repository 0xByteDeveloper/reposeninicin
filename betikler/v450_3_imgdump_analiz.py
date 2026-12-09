#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V450-3: İMGDUMP ANALİZİ — runtime kodun çözümlenmesi.

v450s1 koşusu 3 noktada retard0+1 dökümü aldı:
  123253345 (tur-0, karakter sahnelenmesi öncesi)
  123286833 (tur-1, aynı an)  · 123320321 (tur-2, aynı an)
Analiz:
  1) üç dökümün farkı — kod turdan tura DEĞİŞİYOR MU? (kendi-kendini-
     değiştiren kod kesin testi; beklenti: DEĞİŞMİYOR);
  2) 0x1059303c (EDX yükleyici) + 0x106e18da/0x106e18dc (karakter doğuşu)
     + 0x10593044/48 (push+store) talimatlarının RUNTIME çözümlemesi;
  3) 0x2f7f00+t tabanı: ECX'in gösterdiği yer — ama bu STACK (döküme dahil
     değil); bunun yerine karakter-aritmetiği talimat zinciri çıkarılır.
Çıktı: v450_3_imgdump_analiz.json
"""
import json
import os
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
t0 = time.time()
BASE = 0x10000000
DUMP_LO = 0x154000            # döküm başlangıcı (VA)

dumps = {}
for insn in (123253345, 123286833, 123320321):
    p = f'{W}/v450s1_imgdump_{insn}.bin'
    if os.path.exists(p):
        dumps[insn] = open(p, 'rb').read()
        print(f'döküm @{insn}:, {len(dumps[insn]):,} bayt')
    else:
        print(f'döküm @{insn}: YOK')

if not dumps:
    raise SystemExit('döküm yok')

# 1) dökümler arası fark
anahtarlar = sorted(dumps)
ref_k, ref_v = anahtarlar[0], dumps[anahtarlar[0]]
for k in anahtarlar[1:]:
    fark = [i for i in range(min(len(ref_v), len(dumps[k])))
            if ref_v[i] != dumps[k][i]]
    print(f'\ntur-0 dökümü ↔ @{k} dökümü: {len(fark)} farklı bayt')
    if fark:
        va = [hex(BASE + DUMP_LO + i) for i in fark[:10]]
        print(f'  ilk farklar (VA): {va}')

# 2) runtime çözümleme
md = Cs(CS_ARCH_X86, CS_MODE_32)
kod = dumps[anahtarlar[-1]]


def coz(va, adet=10, etiket=''):
    off = va - BASE - DUMP_LO
    print(f'\n--- {hex(va)} runtime {etiket} ---')
    print('   ham:', ' '.join(f'{b:02x}' for b in kod[off:off+adet*6]))
    cikti = []
    for i in md.disasm(kod[off:off + adet * 6], va):
        cikti.append(f'{i.address:#x}: {i.mnemonic} {i.op_str}')
        if len(cikti) >= adet:
            break
    for c in cikti:
        print('   ', c)
    return cikti


SONUC = {'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
         'dokum_fark': {}}
for k in anahtarlar[1:]:
    SONUC['dokum_fark'][str(k)] = sum(
        1 for i in range(min(len(ref_v), len(dumps[k])))
        if ref_v[i] != dumps[k][i])

SONUC['cozumler'] = {
    'edx_yukleyici_1059303c': coz(0x10593030, 8, '(0x1059303c dahil)'),
    'karakter_dogusu_106e18da': coz(0x106e18da, 8, '(0x106e18dc dahil)'),
    'push_store_10593044': coz(0x10593044, 6, '(push+store zinciri)'),
    'tampon_yazici_10789d5a': coz(0x10789d50, 6, '(u16 tampon yazıcı)'),
}
json.dump(SONUC, open(f'{W}/v450_3_imgdump_analiz.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\ntamam ({time.time()-t0:.0f} sn)')
