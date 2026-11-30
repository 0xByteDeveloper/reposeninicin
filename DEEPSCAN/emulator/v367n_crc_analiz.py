#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367n — MOBWARE CRC döngüsü analizi:
  1) CRC döngüsündeki [eax] kaynak aralığı (ne hash'leniyor?)
  2) Son 300 talimat: jmp ebp öncesi register durumu
  3) Çözülen anahtar (ecx) değeri
"""
import sys, struct, time
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE
from unicorn import *
from unicorn.x86_const import *
from capstone import *

md = Cs(CS_ARCH_X86, CS_MODE_32)
h = KHarness('/home/z/my-project/download/metin2-mobware-v3.UNPACKED.dll', verbose=False)

# CRC kaynağı izle: 0x10721d6d'deki movzx esi,[eax] talimatında eax'ı örnekleyelim
crc_src = {}
crc_key_samples = []
hist = []
orig = h._on_code
CRC_INSN = 0x10721d6d
def tracing(uc, addr, size, ud):
    if addr == CRC_INSN:
        eax = uc.reg_read(UC_X86_REG_EAX)
        ecx = uc.reg_read(UC_X86_REG_ECX)
        edx = uc.reg_read(UC_X86_REG_EDX)
        page = eax & ~0xFFFFF  # 1MB bloklar
        crc_src[page] = crc_src.get(page, 0) + 1
        if len(crc_key_samples) < 2000:
            crc_key_samples.append((h.insn, eax, ecx, edx))
        if len(crc_key_samples) > 0 and h.insn > 120_000_000:
            crc_key_samples.append((h.insn, eax, ecx, edx))
    # son talimat geçmişi
    hist.append((addr, size))
    if len(hist) > 300: hist.pop(0)
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, tracing)

print("Mobware koşuluyor (CRC izleme, ~130s)...")
t0 = time.time()
h.run(h.pe.entry_rva, max_insn=150_000_000)
print(f"Bitti: {h.insn:,} insn {time.time()-t0:.0f}s crash={h.crash}")

print("\n--- CRC KAYNAK DAĞILIMI (1MB bloklar) ---")
def secname(a):
    r = a - BASE
    if 0x1000<=r<0x10b000: return '.text'
    if 0x10b000<=r<0x133000: return '.rdata'
    if 0x133000<=r<0x154000: return '.data'
    if 0x154000<=r<0x550000: return '.retard0 (VM)'
    if 0x550000<=r<0xc01000: return '.retard1 (paket)'
    if 0x200000<=a<0x300000: return 'stack'
    if 0x400000<=a<0xc00000: return 'heap'
    return '?'
tot = sum(crc_src.values())
print(f"Toplam CRC iterasyonu: {tot:,}")
for p, c in sorted(crc_src.items()):
    print(f"  0x{p:08x} [{secname(p)}] × {c:,}")

print("\n--- ANAHTAR (ecx) GELİŞİMİ ---")
for i in [0, 1, len(crc_key_samples)//4, len(crc_key_samples)//2, -3, -2, -1]:
    if 0 <= i < len(crc_key_samples):
        insn, eax, ecx, edx = crc_key_samples[i]
        print(f"  insn #{insn:,}: eax(kaynak)=0x{eax:08x} ecx(anahtar)=0x{ecx:08x} edx(sayaç)=0x{edx:08x}")

# CRC aralığının kesin sınırı
if crc_key_samples:
    srcs = [e for _, e, _, _ in crc_key_samples]
    print(f"\nKaynak aralığı: 0x{min(srcs):08x} - 0x{max(srcs):08x} ({(max(srcs)-min(srcs))/1024:.0f} KB)")
    # ilk ve son kaynağın bölümü
    print(f"İlk: 0x{min(srcs):08x} [{secname(min(srcs))}], Son: 0x{max(srcs):08x} [{secname(max(srcs))}]")

print("\n--- SON 60 TALİMAT (jmp ebp öncesi) ---")
uc = h.uc
for a, sz in hist[-60:]:
    try:
        code = bytes(uc.mem_read(a, min(sz, 15)))
        ins = next(md.disasm(code, a))
        print(f"  0x{a:08x} [{secname(a)}]: {ins.mnemonic} {ins.op_str}")
    except Exception:
        print(f"  0x{a:08x} (?)")
