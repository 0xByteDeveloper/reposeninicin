#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367o — OEP HEDEFİ ÇÖZME (handle brute-force):
GetProcessWindowStation farklı değerler döndür → jmp hedefi değişiyor mu?
Hedef .text aralığına (0x10001000-0x1010b000) düşen değer = doğru handle!
"""
import sys, struct, time
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness
from unicorn import *
from unicorn.x86_const import *

DLL = '/home/z/my-project/download/metin2-mobware-v3.UNPACKED.dll'
TEST_VALUES = [1, 0x60, 0x194, 0x3c0, 0x2c4, 0x100, 0x40, 0x18]

results = {}
for ret in TEST_VALUES:
    h = KHarness(DLL, verbose=False)
    # GetProcessWindowStation dönüşünü override et
    orig_dispatch = h._dispatch_api
    def patched(uc, addr, shim_ret=ret, _orig=orig_dispatch):
        fname, argc, impl, dll = h.shim_map[addr]
        if fname == 'GetProcessWindowStation':
            esp = uc.reg_read(UC_X86_REG_ESP)
            ret_addr = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            uc.reg_write(UC_X86_REG_EAX, shim_ret)
            esp += 4  # 0 arg (void)
            uc.reg_write(UC_X86_REG_ESP, esp)
            uc.reg_write(UC_X86_REG_EIP, ret_addr)
            h.api_log.append((f'GetProcessWindowStation@{shim_ret:x}', dll, [], ret_addr))
            return
        return _orig(uc, addr)
    h._dispatch_api = patched
    # _on_code dispatch'i bizim fonksiyona yönlensin — hook kapanımına dikkat:
    # _on_code self._dispatch_api çağırır → patched kullanılır ✓ (method lookup runtime)
    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=150_000_000)
    target = None
    if h.crash and 'FETCH-UNMAPPED' in str(h.crash):
        target = int(str(h.crash).split('0x')[1].split(' ')[0], 16)
    else:
        target = h.uc.reg_read(UC_X86_REG_EIP)
    results[ret] = (target, h.insn, time.time()-t0)
    t = results[ret][0]
    in_text = t and 0x10001000 <= t < 0x1010b000
    print(f"  handle=0x{ret:04x} → hedef=0x{t:08x} {'<<< .TEXT İÇİNDE!!!' if in_text else ''} ({h.insn:,} insn, {results[ret][2]:.0f}s)")

# hedefler farklı mı? → hesaba giriyor
vals = set(t for t, _, _ in results.values() if t)
print(f"\nFarklı hedef sayısı: {len(vals)} → {'HESABA GİRİYOR ✓ (çözülebilir!)' if len(vals) > 1 else 'hesaba girmiyor'}")
for ret, (t, i, dt) in sorted(results.items()):
    print(f"  0x{ret:04x} → 0x{t:08x}")
