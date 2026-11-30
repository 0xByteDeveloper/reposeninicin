#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367p — CRC karşılaştırma noktasını bul:
  - CRC döngüsünün son iterasyonu (final ecx = hesaplanan CRC)
  - Sonrasındaki .retard1 okumaları (beklenen değer yüklemeleri)
  - cmp/test talimatları ve dallanmalar
"""
import sys, struct, time
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE
from unicorn import *
from unicorn.x86_const import *
from capstone import *

md = Cs(CS_ARCH_X86, CS_MODE_32)
h = KHarness('/home/z/my-project/work/binaries/metin2-mobware-v3.dll', verbose=False)

CRC_INSN = 0x10721d6d   # movzx esi, [eax] — döngü gövdesi
WINDOW_START = 121_000_000  # son ~1.9M pencere
events = []             # (insn, tür, detay)
last_crc_state = None
orig = h._on_code

def tracing(uc, addr, size, ud):
    n = h.insn
    if n >= WINDOW_START:
        if addr == CRC_INSN:
            eax = uc.reg_read(UC_X86_REG_EAX)
            ecx = uc.reg_read(UC_X86_REG_ECX)
            edx = uc.reg_read(UC_X86_REG_EDX)
            events.append(('CRC', n, f"src=0x{eax:08x} key=0x{ecx:08x} cnt=0x{edx:08x}"))
        else:
            try:
                code = bytes(uc.mem_read(addr, min(size, 15)))
                ins = next(md.disasm(code, addr))
                if ins.mnemonic in ('cmp', 'test'):
                    events.append(('CMP', n, f"0x{addr:08x}: {ins.mnemonic} {ins.op_str}"))
                elif ins.mnemonic.startswith('j'):
                    events.append(('JCC', n, f"0x{addr:08x}: {ins.mnemonic} {ins.op_str}"))
                # .retard1 okumaları: [reg+disp] biçimli memory operandlar
                elif '[' in ins.op_str and ins.mnemonic.startswith('mov') and n > 122_300_000:
                    events.append(('READ', n, f"0x{addr:08x}: {ins.mnemonic} {ins.op_str}"))
            except Exception:
                pass
    return orig(uc, addr, size, ud)

h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, tracing)

print("Koşuluyor (~2 dk)...")
h.run(h.pe.entry_rva, max_insn=200_000_000)
print(f"Bitti: {h.insn:,} insn, EAX=0x{h.uc.reg_read(UC_X86_REG_EAX):08x}")

# CRC son iterasyonu
crc_events = [e for e in events if e[0] == 'CRC']
if crc_events:
    last = crc_events[-1]
    print(f"\nSON CRC İTERASYONU: insn #{last[1]}: {last[2]}")
    # son 3
    for e in crc_events[-3:]:
        print(f"   #{e[1]}: {e[2]}")

# CRC bitişinden sonraki olaylar (ilk 60)
last_crc_insn = crc_events[-1][1] if crc_events else 0
post = [e for e in events if e[1] > last_crc_insn]
print(f"\nCRC BİTİŞİ SONRASI ({len(post)} olay, ilk 50):")
for e in post[:50]:
    print(f"   #{e[1]:>9,} [{e[0]}] {e[2]}")
# CMP'ler vurgula
print("\nTÜM CMP/TEST olayları (pencere sonunda):")
for e in post:
    if e[0] == 'CMP':
        print(f"   #{e[1]:>9,} {e[2]}")
