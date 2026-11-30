#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V368b — TAM SNAPSHOT ile kapı arama:
  - checkpoint 120M (daha erken — CRC karşılaştırmasını da kapsar)
  - TÜM map'li bölgelerin tam snapshot'ı (tam geri yükleme = kesin)
  - karar penceresindeki tüm jne'leri tara
"""
import sys, struct, time
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE, MAGIC_RET
from unicorn import *
from unicorn.x86_const import *
from capstone import *
md = Cs(CS_ARCH_X86, CS_MODE_32)

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
CHECKPOINT_AT = 120_000_000
DECISION_END = 122_490_000  # LoadLibraryA civarı

h = KHarness(DLL, verbose=False)
jne_window = []
snap = {}

orig = h._on_code
saved_ctx = [None]
done = [False]
def tracing(uc, addr, size, ud):
    if not done[0] and h.insn >= CHECKPOINT_AT:
        saved_ctx[0] = uc.context_save()
        for (start, end, perms) in uc.mem_regions():
            sz = end - start + 1
            if sz > 0x2000000: continue  # 32MB üstü atla (yok)
            try: snap[start] = bytes(uc.mem_read(start, sz))
            except: pass
        done[0] = True
        print(f"[CKPT] #{h.insn:,}: {len(snap)} bölge snapshot ({sum(len(v) for v in snap.values())/1e6:.0f}MB)")
    if done[0] and h.insn < DECISION_END and size >= 2:
        try:
            b = bytes(uc.mem_read(addr, 2))
            if b[0] in (0x75, 0x74) or (b[0] == 0x0F and 0x84 <= b[1] <= 0x85):
                jne_window.append((addr, h.insn))
        except: pass
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, tracing)

h.run(h.pe.entry_rva, max_insn=200_000_000)
print(f"[F1] baz: insn={h.insn:,} WTS={'VAR' if any('WTSSend' in f for f,d,a,r in h.api_log) else 'YOK'}")
uniq = sorted(set(a for a, n in jne_window))
print(f"[F1] karar penceresi benzersiz jne/je: {len(uniq)}")

def restore_all():
    h.uc.context_restore(saved_ctx[0])
    for start, blob in snap.items():
        h.uc.mem_write(start, blob)

def run_tail(flip_addr=None, budget=3_000_000):
    restore_all()
    h.api_log = []; h.log = []; h.crash = None
    h.insn = CHECKPOINT_AT  # TSC tutarlılığı: sayaç checkpoint'a dön
    flipped = [False]
    def cb(uc, addr, size, ud):
        if flip_addr is not None and addr == flip_addr and not flipped[0]:
            flipped[0] = True
            efl = uc.reg_read(UC_X86_REG_EFLAGS)
            uc.reg_write(UC_X86_REG_EFLAGS, efl ^ 0x40)
        return h._on_code(uc, addr, size, ud)
    hk = h.uc.hook_add(UC_HOOK_CODE, cb)
    try:
        h.uc.emu_start(h.uc.reg_read(UC_X86_REG_EIP), MAGIC_RET, 0, budget)
    except UcError:
        pass
    h.uc.hook_del(hk)
    return dict(insn=h.insn, wts=any('WTSSend' in f for f, d, a, r in h.api_log),
                crash=h.crash, apis=[f"{d}!{f}" for f, d, a, r in h.api_log],
                flipped=flipped[0], eax=h.uc.reg_read(UC_X86_REG_EAX),
                eip=h.uc.reg_read(UC_X86_REG_EIP))

# baz (flip yok)
base = run_tail(None)
print(f"\n[BAZ] +{base['insn']-CHECKPOINT_AT:,} insn WTS={'VAR' if base['wts'] else 'YOK'} apis={len(base['apis'])} crash={str(base['crash'])[:60]}")

print(f"\n[FLIP] {len(uniq)} jne taranıyor (baz +{base['insn']-CHECKPOINT_AT:,})...")
hits = []
t0 = time.time()
for i, ja in enumerate(uniq):
    r = run_tail(ja)
    delta = r['insn'] - CHECKPOINT_AT
    base_delta = base['insn'] - CHECKPOINT_AT
    # kapı atlandı mı: WTS çağrılmadı VEYA belirgin şekilde farklı uzunluk
    if (not r['wts'] and base['wts']) or abs(delta - base_delta) > base_delta * 0.2 or len(r['apis']) != len(base['apis']):
        print(f"  *** 0x{ja:08x}: WTS={'VAR' if r['wts'] else 'YOK'} +{delta:,} insn apis={r['apis'][:4]} EAX=0x{r['eax']:08x} crash={str(r['crash'])[:50]}")
        hits.append((ja, r))
    if (i+1) % 25 == 0:
        print(f"  ... {i+1}/{len(uniq)} ({time.time()-t0:.0f}s)", flush=True)

print(f"\n[SONUÇ] {len(hits)} etkili jne:")
for ja, r in hits[:15]:
    print(f"   0x{ja:08x} → WTS={'VAR' if r['wts'] else 'YOK'} +{r['insn']-CHECKPOINT_AT:,} insn")
