#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367k — TOPLU STUB PROTOKOL ANALİZİ:
  A) .UzA0 tablo bölgesi (0x4B0000+) değer dağılımı
  B) 20 stub'ı GERÇEK retaddr'larla (census dosyasındaki site+5) çağır,
     ilk 20 talimatı izle → protokol desenlerini çıkar
"""
import struct, sys
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE, STACK_BASE, STACK_SIZE
from unicorn import *
from unicorn.x86_const import *
from capstone import *
from collections import Counter

md = Cs(CS_ARCH_X86, CS_MODE_32)
h = KHarness('/home/z/my-project/download/Singularity_final.UNPACKED.dll', verbose=False)
pe = h.pe

# ---- A) tablo bölgesi istatistiği ----
print("="*90)
print("A) .UzA0 TABLO BÖLGESİ (RVA 0x4B0000-0x504883) DEĞER DAĞILIMI")
off = pe.rva2off(0x4b0000)
size = 0x504883 - 0x4b0000
blob = bytes(pe.data[off:off+size])
vals = struct.unpack(f'<{size//4}I', blob[:(size//4)*4])
cat = Counter()
for v in vals:
    if v == 0: cat['sıfır'] += 1
    elif 0x101B6000 <= v < 0x10504883: cat['UzA0-içi işaretçi'] += 1
    elif 0x10000000 <= v < 0x10C00000: cat['imaj-içi (diğer)'] += 1
    elif v < 0x1000: cat['küçük'] += 1
    elif v > 0xC0000000: cat['yüksek (0xC0+)'] += 1
    elif 0x80000000 <= v: cat['2GB+ (geçersiz)'] += 1
    else: cat['orta (0x1000-0x80000000)'] += 1
print(f"   {len(vals):,} dword:", dict(cat))
# işaretçi olanlar nereye yoğun?
ptrs = [v for v in vals if 0x101B6000 <= v < 0x10504883]
if ptrs:
    print(f"   UzA0-içi işaretçiler: {len(ptrs):,}, örnek: {[hex(x) for x in ptrs[:8]]}")

# ---- B) gerçek retaddr'larla stub protokolleri ----
print("\n" + "="*90)
print("B) 20 STUB — GERÇEK RETADDR İLE PROTOKOL İZİ")
entries = []
for line in open('/home/z/my-project/download/SINGULARITY_vm_girisleri.txt'):
    if line.startswith('#') or not line.strip(): continue
    a, b, k = [x.strip() for x in line.split(',')]
    entries.append((int(a, 16), int(b, 16)))
print(f"   {len(entries)} giriş yüklendi, ilk 20 izlenecek")

h.run(pe.entry_rva, max_insn=20_000_000)  # DllMain init
ctx = h.uc.context_save()

REGS = {'eax': UC_X86_REG_EAX, 'ebx': UC_X86_REG_EBX, 'ecx': UC_X86_REG_ECX, 'edx': UC_X86_REG_EDX,
        'esi': UC_X86_REG_ESI, 'edi': UC_X86_REG_EDI}

# izleyici
trace = []
cap = [25]
orig = h._on_code
def tracing(uc, addr, size, ud):
    if len(trace) < cap[0]:
        c = bytes(uc.mem_read(addr, min(size, 15)))
        ins = next(md.disasm(c, addr), None)
        rv = {k: uc.reg_read(r) for k, r in REGS.items()}
        if ins: trace.append((addr, ins.mnemonic, ins.op_str, rv))
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, tracing)

protokoller = Counter()
for i, (site, entry) in enumerate(entries[:20]):
    h.uc.context_restore(ctx)
    h.api_log = []; h.log = []; h.insn = 0; h.crash = None
    trace.clear()
    retaddr = site + 5  # gerçek dönüş adresi (.text içinde)
    # stack: [retaddr] — call yeni yapılmış gibi
    esp = STACK_BASE + STACK_SIZE - 0x8000  # stack üstü
    h.uc.mem_write(esp, struct.pack('<I', retaddr))
    # üstünde makul argümanlar (arena işaretçileri)
    ARENA = 0x20000000
    try: h.uc.mem_map(ARENA, 0x10000)
    except: pass
    h.uc.mem_write(ARENA, struct.pack('<I', ARENA+0x100)*(0x10000//4))
    h.uc.reg_write(UC_X86_REG_ESP, esp)
    h.uc.reg_write(UC_X86_REG_EBP, esp + 0x40)
    for r, o in [(UC_X86_REG_EAX,0x100),(UC_X86_REG_EBX,0x200),(UC_X86_REG_ECX,0x300),(UC_X86_REG_EDX,0x400),(UC_X86_REG_ESI,0x500),(UC_X86_REG_EDI,0x600)]:
        h.uc.reg_write(r, ARENA+o)
    try:
        h.uc.emu_start(entry, retaddr, 0, 60_000)
    except UcError as e:
        pass
    # protokol deseni çıkar: ilk 3 anlamlı talimat
    sig = []
    for a, mn, ops, rv in trace[:6]:
        sig.append(f"{mn} {ops}".strip())
    protokol = ' | '.join(sig[:3])
    protokoller[protokol] += 1
    durum = 'OK-döndü' if h.crash is None and h.insn < 60_000 else (f'hata:{str(h.crash)[:40]}' if h.crash else 'bütçe')
    print(f"\n   [{i}] site=0x{site:x} entry=0x{entry:x} ret=0x{retaddr:x} → {durum} ({h.insn} insn, API:{len(h.api_log)})")
    for j, (a, mn, ops, rv) in enumerate(trace[:8]):
        print(f"       {j}. 0x{a:08x}: {mn} {ops}")
        print(f"          {' '.join(f'{k}={v:08x}' for k,v in rv.items())}")
    if h.api_log:
        print(f"       API'ler: {[(f,d) for f,d,ar,r in h.api_log][:5]}")

print("\n" + "="*90)
print("PROTOKOL DAĞILIMI (ilk-3-talimat imzaları):")
for p, c in protokoller.most_common():
    print(f"  × {c}  {p}")
