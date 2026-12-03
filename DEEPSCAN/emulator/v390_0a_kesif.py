#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V390 keşif: uzak-zincir sitelerinde add_eip sonrası disassembly."""
import json, re, struct
import capstone, pefile

WORK = '/home/z/my-project/work'
BASE = 0x10000000
DUMP = open(f'{WORK}/v378/sing_runtime_dump.bin', 'rb').read()
_pe = pefile.PE(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll')
R1_VA = next(s.VirtualAddress for s in _pe.sections
             if s.Name.decode().rstrip('\0') == '.retard1')
R1_LO, R1_HI = BASE + R1_VA, BASE + 0xC00000

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False
st = json.load(open(f'{WORK}/v380/v389_site_boru.json'))['tablo']
akis = json.load(open(f'{WORK}/v380/v389_failpath_akis.json'))

uzak = [(k, v) for k, v in st.items() if v['kuyruk'] == 'uzak-zincir']
uzak.sort(key=lambda kv: -kv[1].get('dinamik_sayi', 0))
print('AKIŞ HARİTASI:', len(akis), 'olay · örnek:')
for a in akis[:2]:
    print('  ', json.dumps(a, ensure_ascii=False))


def yuru(va, adim=70):
    """add_eip'ten ileriye: koşulsuz jmp takip + jcc düşüş, ekrana bas."""
    print(f'--- yürüyüş 0x{va:08x} ---')
    for i in range(adim):
        for ins in md.disasm(DUMP[va - BASE:va - BASE + 16], va):
            print(f'  {va:08x}: {ins.mnemonic} {ins.op_str}')
            va2 = va + ins.size
            if ins.mnemonic == 'jmp':
                if re.match(r'^0x[0-9a-f]+$', ins.op_str):
                    va2 = int(ins.op_str, 16)
                else:
                    print('  ... jmp reg/mem — DUR')
                    return
            va = va2
            break
        else:
            print('  ... çözülemedi — DUR')
            return


# en çok yürütülen 2 uzak-zincir + 1 hiç-yürütülmemiş
for k, v in uzak[:2]:
    print(f'\n===== {k} (dinamik {v.get("dinamik_sayi", 0)} kez) =====')
    print('  boru:', v['boru'])
    yuru(int(v['add_eip'], 16) + 2)   # add ebp,R genelde 2 bayt (03 eb)
hic = [(k, v) for k, v in uzak if not v['dinamik_goruldu']]
print(f'\n===== {hic[0][0]} (hiç yürütülmemiş) =====')
yuru(int(hic[0][1]['add_eip'], 16) + 2)
