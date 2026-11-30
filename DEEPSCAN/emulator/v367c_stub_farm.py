#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V367c — VM STUB FARM: 769/515 VM girişinin HER BİRİNİ emüle et
  Faz 1: DllMain emülasyonu (loader init) → context kaydet
  Faz 2: her VM girişi için: context'i geri yükle, EIP=entry, temiz stack,
         bütçeyle koş → hangi API çözüldü/çağrıldı KAYDET
  Sınıflama:
    - IMPORT-STUB: API çözümü yapan (DLL!API kaydı)
    - SANALLAŞTIRILMIŞ FONKSİYON: API çağırmadan semantik icra
    - TIMEOUT: bütçe doldu (oyun döngüsü / uzun hesap)
Çıktı: v367c_<dll>_stubfarm.json + okunabilir rapor
"""
import struct, sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v367_kzincir import KHarness, MAGIC_RET, STACK_BASE, STACK_SIZE, BASE
from unicorn import *
from unicorn.x86_const import *
from capstone import *

md = Cs(CS_ARCH_X86, CS_MODE_32)

def run_stub_farm(dll_path, vm_entries_file, out_prefix, budget=3_000_000, limit=None):
    print("="*100)
    print(f"VM STUB FARM: {os.path.basename(dll_path)}")
    print("="*100)
    # Faz 1: DllMain
    h = KHarness(dll_path, verbose=False)
    h.run(h.pe.entry_rva, max_insn=20_000_000)
    ctx = h.uc.context_save()
    print(f"[F1] DllMain bitti: {h.insn:,} insn, API: {len(h.api_log)}, crash={h.crash}")
    # çözülen modüller
    print(f"[F1] modül kayıt: {list(h.mod_registry)[:6]}...")

    # Faz 2: stub'lar
    entries = []
    for line in open(vm_entries_file):
        line = line.strip()
        if line.startswith('#') or not line: continue
        parts = [x.strip() for x in line.split(',')]
        site = int(parts[0], 16)
        tgt = int(parts[1], 16)
        entries.append((site, tgt))
    if limit: entries = entries[:limit]
    print(f"[F2] {len(entries)} VM girişi taranacak (bütçe={budget:,} insn/stub)")

    results = []
    t0 = time.time()
    for idx, (site, tgt) in enumerate(entries):
        h.uc.context_restore(ctx)
        # API log temizle ama modül kayıt dursun
        h.api_log = []
        h.log = []
        h.oep_hit = None
        # taze stack: dönüş adresi MAGIC
        esp = STACK_BASE + STACK_SIZE - 0x4000
        h.uc.mem_write(esp-4, struct.pack('<I', MAGIC_RET))
        h.uc.reg_write(UC_X86_REG_ESP, esp-4)
        h.uc.reg_write(UC_X86_REG_EBP, 0)
        # argümanlar: makul sahte değerler (import çözümünü etkilemez)
        h.uc.reg_write(UC_X86_REG_ECX, 0x11111111)
        h.uc.reg_write(UC_X86_REG_EDX, 0x22222222)
        h.insn = 0
        h.crash = None
        try:
            h.uc.emu_start(tgt, MAGIC_RET, 0, budget)
        except UcError as e:
            pass
        apis = [(f, d, a) for (f, d, a, r) in h.api_log]
        resolve_names = [l for l in h.log if l.startswith('[RESOLVE]') or l.startswith('[LIB]')]
        kind = 'SANAL' if not apis else 'IMPORT'
        if h.insn >= budget*0.98:
            kind = 'TIMEOUT'
        results.append(dict(
            site=hex(site), entry=hex(tgt), insn=h.insn, kind=kind,
            crash=h.crash,
            apis=[f"{d}!{f}" for (f, d, a) in apis],
            resolves=resolve_names[:6],
        ))
        if (idx+1) % 25 == 0:
            el = time.time()-t0
            print(f"  [{idx+1}/{len(entries)}] {el:.0f}s — son: {hex(tgt)} kind={kind} apis={results[-1]['apis'][:2]}")
    dt = time.time()-t0
    # özet
    kinds = {}
    for r in results:
        kinds[r['kind']] = kinds.get(r['kind'], 0) + 1
    all_apis = {}
    for r in results:
        for a in r['apis']:
            all_apis[a] = all_apis.get(a, 0) + 1
    print(f"\n[F2] BİTTİ {dt:.0f}s — sınıflar: {kinds}")
    print(f"[F2] Toplam farklı çözülen API: {len(all_apis)}")
    for a, c in sorted(all_apis.items(), key=lambda x: -x[1])[:60]:
        print(f"    {a:<55} × {c}")
    json.dump(dict(results=results, kinds=kinds, apis=all_apis),
              open(f'/home/z/my-project/work/binaries/v367c_{out_prefix}_stubfarm.json', 'w'),
              indent=1, ensure_ascii=False)
    print(f"→ work/binaries/v367c_{out_prefix}_stubfarm.json")
    return results

if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'sing'
    limit = int(sys.argv[sys.argv.index('--limit')+1]) if '--limit' in sys.argv else None
    budget = int(sys.argv[sys.argv.index('--budget')+1]) if '--budget' in sys.argv else 3_000_000
    if which in ('sing', 'both'):
        run_stub_farm('/home/z/my-project/download/Singularity_final.UNPACKED.dll',
                      '/home/z/my-project/download/SINGULARITY_vm_girisleri.txt',
                      'SINGULARITY', budget=budget, limit=limit)
    if which in ('mob', 'both'):
        run_stub_farm('/home/z/my-project/download/metin2-mobware-v3.UNPACKED.dll',
                      '/home/z/my-project/download/MOBWARE_vm_girisleri.txt',
                      'MOBWARE', budget=budget, limit=limit)
