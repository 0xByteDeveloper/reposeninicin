#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V368 — KAPI PATCH: bütünlük kararını veren jne'yi bul ve çevir.
  1) insn 122.40M'de checkpoint (register context + stack/heap snapshot)
  2) karar penceresi [122.40M, WTS-çağrısı] jne listesi
  3) her jne'yi tek tek çevir (snapshot'tan hızlı geri yükleme)
  4) kapıyı geçiren (WTS çağrılmayan / daha uzun koşan) çevirmeyi raporla
"""
import sys, struct, time
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE, MAGIC_RET, STACK_BASE, STACK_SIZE, HEAP_BASE
from unicorn import *
from unicorn.x86_const import *
from capstone import *
md = Cs(CS_ARCH_X86, CS_MODE_32)

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
CHECKPOINT_AT = 122_400_000

# ---- Faz 1: checkpoint'e kadar koş ----
h = KHarness(DLL, verbose=False)
jne_window = []
saved_ctx = [None]
snap_done = [False]

orig = h._on_code
def tracing(uc, addr, size, ud):
    n = h.insn
    if not snap_done[0] and n >= CHECKPOINT_AT:
        saved_ctx[0] = uc.context_save()
        # bellek snapshot: stack + heap (en çok yazılan bölgeler)
        h._snap_mem = {}
        for name, start, sz in [('stack', STACK_BASE, STACK_SIZE), ('heap', HEAP_BASE, 0x800000),
                                 ('nullteb', 0, 0x3000), ('teb', 0x7FFDE000, 0x10000)]:
            try: h._snap_mem[name] = (start, bytes(uc.mem_read(start, sz)))
            except: pass
        snap_done[0] = True
        print(f"[CKPT] insn #{n:,} — context + bellek snapshot alındı")
    if snap_done[0]:
        # karar penceresi jne'leri topla (checkpoint → WTS çağrısına kadar)
        if size >= 2:
            try:
                b = bytes(uc.mem_read(addr, 2))
                if b[0] in (0x75, 0x74) or (b[0] == 0x0F and 0x84 <= b[1] <= 0x85):  # jne/je
                    jne_window.append((addr, n))
            except: pass
    return orig(uc, addr, size, ud)
h.uc.hook_del(h.hook_code)
h.uc.hook_add(UC_HOOK_CODE, tracing)

h.run(h.pe.entry_rva, max_insn=200_000_000)
wts_called = any('WTSSend' in f for f, d, a, r in h.api_log)
wts_insn = None
print(f"[F1] baz koşu: insn={h.insn:,} WTS={'VAR (kapı kapandı)' if wts_called else 'YOK'}")
uniq = sorted(set(a for a, n in jne_window))
print(f"[F1] checkpoint sonrası benzersiz jne/je: {len(uniq)}")

# WTS çağrısının insn numarasını bulmak için api_log'da insn bilgisi yok —
# yaklaşık: jne_window'daki son kayıt WTS'ye yakın; pencereyi sınırla:
# karar penceresi = checkpoint'ten LoadLibraryA'ya kadar
# (LoadLibraryA ~#122.49M) — jne'leri insn'e göre filtrele:
window_jnes = [(a, n) for a, n in jne_window if n < 122_490_000]
uniq_dec = sorted(set(a for a, n in window_jnes))
print(f"[F1] karar penceresi (WTS öncesi) benzersiz jne: {len(uniq_dec)}")

# ---- Faz 2: flip taraması ----
def restore_and_run(flip_addr=None, budget=2_000_000):
    h.uc.context_restore(saved_ctx[0])
    for name, (start, blob) in h._snap_mem.items():
        h.uc.mem_write(start, blob)
    h.api_log = []; h.log = []; h.crash = None; h.insn = CHECKPOINT_AT
    flipped = [False]
    def flipper(uc, addr, size, ud):
        if flip_addr is not None and addr == flip_addr and not flipped[0]:
            flipped[0] = True
            efl = uc.reg_read(UC_X86_REG_EFLAGS)
            uc.reg_write(UC_X86_REG_EFLAGS, efl ^ 0x40)  # ZF çevir → dal yönü değişir
        return orig_no_trace(uc, addr, size, ud)
    h.uc.hook_del(h.uc.hook_add if False else 0) if False else None
    # trace'siz orig callback
    h.uc.hook_del(cur_hook[0])
    cur_hook[0] = h.uc.hook_add(UC_HOOK_CODE, flipper)
    try:
        h.uc.emu_start(h.uc.reg_read(UC_X86_REG_EIP), MAGIC_RET, 0, budget)
    except UcError:
        pass
    return dict(insn=h.insn, wts=any('WTSSend' in f for f, d, a, r in h.api_log),
                crash=h.crash, apis=len(h.api_log), flipped=flipped[0],
                eax=h.uc.reg_read(UC_X86_REG_EAX))

cur_hook = [None]
# orig'in trace'siz hali (dispatch için)
def orig_no_trace(uc, addr, size, ud):
    return h._on_code(uc, addr, size, ud)
cur_hook[0] = h.uc.hook_add(UC_HOOK_CODE, orig_no_trace)  # ilk kurulum (run zaten bitti, yeniden kurulacak)

# baz: restore + koş (flip yok)
base = restore_and_run(None)
print(f"\n[BAZ] restore+koş: insn=+{base['insn']-CHECKPOINT_AT:,} WTS={'VAR' if base['wts'] else 'YOK'} crash={base['crash']}")

print(f"\n[FLIP] {len(uniq_dec)} jne taranıyor...")
hits = []
t0 = time.time()
for i, ja in enumerate(uniq_dec):
    r = restore_and_run(ja)
    if r['wts'] != base['wts'] or (r['insn'] - CHECKPOINT_AT) > (base['insn'] - CHECKPOINT_AT) * 1.5:
        print(f"  *** 0x{ja:08x}: WTS={'VAR' if r['wts'] else 'YOK'} insn=+{r['insn']-CHECKPOINT_AT:,} apis={r['apis']} crash={str(r['crash'])[:40]} EAX=0x{r['eax']:08x}")
        hits.append((ja, r))
    if (i+1) % 20 == 0:
        print(f"  ... {i+1}/{len(uniq_dec)} ({time.time()-t0:.0f}s)")
print(f"\n[SONUÇ] {len(hits)} jne kapıyı etkiledi:")
for ja, r in hits[:10]:
    print(f"   0x{ja:08x} → WTS={'VAR' if r['wts'] else 'YOK'} insn=+{r['insn']-CHECKPOINT_AT:,}")
