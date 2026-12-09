#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V450-4: KARAKTER TÜRETME PROGRAMININ TAM YENİDEN YAPILANDIRILMASI.

tur-0'da karakter doğuşu (0x106e18da çalışması insn ~123.250.841) öncesi
120 talimatın: iz EIP dizisi + runtime dökümünden talimat çözümlemesi +
DOĞRU sütunlarla yazmaç girdi/çıktıları. Çıktı: okunabilir program listesi
+ t-bağımlılığın ECX'ten (0x2f7f00+t) karaktere izlediği yol.
Çıktı: v450_4_turetme_programi.json
"""
import gzip
import json
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
t0 = time.time()
BASE = 0x10000000
DUMP_LO = 0x154000
HEDEF = 123250841
PENCERE = 120

kod = open(f'{W}/v450s1_imgdump_123253345.bin', 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

# izden EIP dizisi + yazmaçlar (DOĞRU sütunlar: insn eip eax ebx ecx edx
# esi edi ESP EBP)
satirlar = []
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        n = int(line.split()[0])
        if HEDEF - PENCERE <= n <= HEDEF + 4:
            satirlar.append(line.split())
        if n > HEDEF + 4:
            break
print(f'pencere: {len(satirlar)} talimat')


def coz(va, uzunluk):
    off = va - BASE - DUMP_LO
    try:
        insn = next(md.disasm(kod[off:off + uzunluk + 4], va, count=1))
        return f'{insn.mnemonic} {insn.op_str}'
    except StopIteration:
        return f'? ({uzunluk}B)'


REG = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ESP', 'EBP']
program = []
for i, p in enumerate(satirlar):
    n, eip = int(p[0]), int(p[1], 16)
    uzunluk = (int(satirlar[i + 1][1], 16) - eip) if i + 1 < len(satirlar) else 1
    talimat = coz(eip, uzunluk)
    girdi = {REG[j]: p[2 + j] for j in range(8)}
    cikti_girdi_fark = []
    if i + 1 < len(satirlar):
        for j in range(8):
            if satirlar[i + 1][2 + j] != p[2 + j]:
                cikti_girdi_fark.append(
                    f'{REG[j]}: {p[2+j]}→{satirlar[i+1][2+j]}')
    program.append({
        'insn': n, 'eip': hex(eip), 'talimat': talimat,
        'girdi': girdi, 'degisim': cikti_girdi_fark})
    isaret = ' ←t-imleç' if girdi['ecx'] in (
        f'{0x2f7f00 + (n - 123231316) // 33488:08x}') else ''
    print(f"  #{n} {hex(eip)}: {talimat:32s} "
          f"{'; '.join(cikti_girdi_fark) if cikti_girdi_fark else ''}{isaret}")

json.dump(program, open(f'{W}/v450_4_turetme_programi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\ntamam ({time.time()-t0:.0f} sn)')
