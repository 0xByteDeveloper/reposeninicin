#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367f — DllMain KOŞUSU BELLEĞİ DEĞİŞTİRDİ Mİ?
  - imajın DllMain öncesi snapshot'ı
  - DllMain koşusu
  - hangi bölgelerde kaç bayt değişti (write-watch + fark)
  - .UzA0 anahtar tablosu [0x104BF9BC] yeni değeri
"""
import struct, sys
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE, STACK_BASE, STACK_SIZE, MAGIC_RET
from unicorn import *
from unicorn.x86_const import *

h = KHarness('/home/z/my-project/download/Singularity_final.UNPACKED.dll', verbose=False)
pe = h.pe

# imaj snapshot'ı (bölümler)
regions = {}
for s in pe.secs:
    start = BASE + s['va']
    size = (max(s['vsz'], s['rsz']) + 0xFFF) & ~0xFFF
    try:
        regions[s['name']] = (start, bytes(h.uc.mem_read(start, min(size, 0x800000))))
    except Exception as e:
        print(f"{s['name']}: okunamadı {e}")

# write izleyici
writes = {}
def on_write(uc, access, address, size, value, ud):
    page = address & ~0xFFFF
    writes[page] = writes.get(page, 0) + size
    return True
hw = h.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)

print("DllMain koşuluyor...")
h.run(pe.entry_rva, max_insn=20_000_000)
h.uc.hook_del(hw)

print("\n--- WRITE İZLERİ (DllMain sırasında) ---")
by_sec = {}
for page, cnt in sorted(writes.items()):
    r = page - BASE
    sec = next((n for n,(va,vsz,rsz,ra) in
                [(s['name'], (s['va'], s['vsz'], s['rsz'], s['ra'])) for s in pe.secs]
                if va <= r < va + max(vsz,rsz)), None)
    key = sec or f"0x{page:08x}"
    by_sec[key] = by_sec.get(key, 0) + cnt
for k, v in sorted(by_sec.items(), key=lambda x: -x[1]):
    print(f"  {k:<12} {v:>10,} bayt yazıldı")

print("\n--- BÖLÜM FARKLARI (önce vs sonra) ---")
for name, (start, before) in regions.items():
    s = next(x for x in pe.secs if x['name'] == name)
    size = len(before)
    try:
        after = bytes(h.uc.mem_read(start, size))
    except Exception:
        continue
    if after != before:
        diffs = [i for i in range(0, size, 4) if after[i:i+4] != before[i:i+4]]
        print(f"  {name:<8} DEĞİŞTİ: {len(diffs):,} dword fark (örnek: " +
              ", ".join(f"0x{start+d}: {before[d:d+4].hex()}→{after[d:d+4].hex()}" for d in diffs[:5]) + ")")
    else:
        print(f"  {name:<8} değişmedi")

# anahtar tablosu değeri
kt = 0x104BF9BC
print(f"\n[0x{kt:08x}] anahtar tablosu: şimdi = {h.uc.mem_read(kt, 4).hex()}")
print(f"VIP testi: gerçek çağrı noktasıyla deneme (0x10002475 dönüş adresi)")
