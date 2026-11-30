#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V369 — DISK SNAPSHOT MODÜLÜ
===========================
Unicorn koşusunun TAM durumunu diske kaydet / geri yükle.
V368'deki eksiklik: snapshot bellekte kalıyordu → her deneme için
120M talimat yeniden koşuluyordu. Artık:
  - checkpoint 120M'de BİR KEZ kaydedilir
  - tüm jcc flip denemeleri saniyeler içinde restore'dan başlar
Kayıt: tüm map'li bölgelerin içeriği + tüm registerler + KHarness Python durumu.
"""
import pickle, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *

# kaydedilecek registerler (UnicornContext pickle edilemez → tek tek)
REGS32 = [UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
          UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
          UC_X86_REG_EIP, UC_X86_REG_EFLAGS,
          UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_SS,
          UC_X86_REG_FS, UC_X86_REG_GS]

def save_snapshot(h, path, note=''):
    """KHarness h'nin tam durumunu diske kaydet."""
    uc = h.uc
    regions = []
    for (start, end, perms) in uc.mem_regions():
        sz = end - start + 1
        if sz > 0x4000000:   # 64MB üstü koruma
            continue
        try:
            regions.append((start, end, perms, bytes(uc.mem_read(start, sz))))
        except Exception:
            pass
    regs = {int(r): uc.reg_read(r) for r in REGS32}
    py = dict(insn=h.insn, heap_ptr=h.heap_ptr, tsc=h.tsc,
              tls_idx=getattr(h, 'tls_idx', 0),
              next_shim=h.next_shim, note=note)
    d = dict(regions=regions, regs=regs, py=py,
             lib_handles=dict(h.lib_handles), proc_cache=dict(h.proc_cache),
             mod_registry=dict(h.mod_registry), shim_map=dict(h.shim_map))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'wb') as f:
        pickle.dump(d, f, protocol=4)
    os.replace(tmp, path)
    return path

def load_snapshot(h, path):
    """Snapshot'ı h'ye geri yükle (h kurulu olmalı; eksik bölgeler map edilir)."""
    uc = h.uc
    with open(path, 'rb') as f:
        d = pickle.load(f)
    # 1) bölgeler: mevcut değilse map, sonra içerik yaz
    for (start, end, perms, blob) in d['regions']:
        sz = end - start + 1
        try:
            uc.mem_read(start, 1)
        except Exception:
            try:
                uc.mem_map(start, sz)
            except Exception:
                continue
        try:
            uc.mem_write(start, blob)
        except Exception:
            pass
    # 2) registerler
    for r, v in d['regs'].items():
        try:
            uc.reg_write(r, v)
        except Exception:
            pass
    # 3) Python durumu
    p = d['py']
    h.insn = p['insn']; h.heap_ptr = p['heap_ptr']; h.tsc = p['tsc']
    h.next_shim = p['next_shim']
    if 'tls_idx' in p:
        h.tls_idx = p['tls_idx']
    h.lib_handles = dict(d['lib_handles'])
    h.proc_cache = dict(d['proc_cache'])
    h.mod_registry = dict(d['mod_registry'])
    h.shim_map = dict(d['shim_map'])
    # deneme-temiz durumu
    h.api_log = []; h.log = []; h.crash = None; h.oep_hit = None
    h.pending_threads = []
    return d['py'].get('note', '')
