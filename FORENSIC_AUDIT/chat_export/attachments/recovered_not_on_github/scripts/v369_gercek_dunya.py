#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V369 — GERÇEK DÜNYA BELLEK MODELİ (KHarnessReal)
================================================
Kullanıcı talimatı: "koşuda ana modülde koşarken call virtualbellek aç
fonksiyona denk geldiyse o virtualbelleği AÇIYOR MU? virtual bellek aç →
oraya yaz → kapa mantığı genelde vmprotect. simülatörü gerçek dünya
koşullarına göre güncelle."

V367'deki eksik: VirtualAlloc → heap bump (bölge muhasebesi yok),
VirtualProtect → no-op, VirtualFree → no-op, VirtualQuery → boş.
Bu modül NT bellek yöneticisinin GERÇEK semantiğini uygular:

  - VirtualAlloc/Ex:      gerçek mem_map + bölge kaydı (state/type/protect)
  - VirtualProtect/Ex:    eski protect'i out-param'a yazar, bölge günceller
  - VirtualFree:          MEM_DECOMMIT → içerik hasat + sıfırla;
                          MEM_RELEASE → içerik hasat + GERÇEKTEN unmap
  - NtAllocate/Protect/FreeVirtualMemory: aynı çekirdek (NT imzalarıyla)
  - VirtualQuery:         MEMORY_BASIC_INFORMATION'ı bölge tablosundan doldurur
                          (imaj bölümleri için gerçek PAGE_* değerleri)
  - Heap alloc'lar da bölge muhasebesine girer
  - HER alloc bölgesi yazma izlemesine tabidir; koşu sonunda HASAT:
    VMProtectDumper yaklaşımı — "harvest dynamically allocated regions"

Sayfa koruması notu: unicorn mem_protect ile sayfayı gerçekten kilitlersek
loader'ın deşifre-yazma fazı RW→RX geçişlerinde çöker. Bu yüzden sayfalar
RWX kalır; protect değerleri MUHASEBE olarak tutulur ve VirtualQuery'ye
doğru raporlanır (loader protect'i API dönüşünden ve VirtualQuery'den okur,
sayfa bayrağını doğrudan test etmez).
"""
import os, sys, struct, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v367_kzincir import KHarness, BASE, HEAP_BASE, HEAP_SIZE, STACK_BASE, STACK_SIZE

PAGE_NOACCESS        = 0x01
PAGE_READONLY        = 0x02
PAGE_READWRITE       = 0x04
PAGE_EXECUTE         = 0x10
PAGE_EXECUTE_READ    = 0x20
PAGE_EXECUTE_READWRITE = 0x40
MEM_COMMIT   = 0x1000
MEM_RESERVE  = 0x2000
MEM_DECOMMIT = 0x4000
MEM_RELEASE  = 0x8000
MEM_STATE_FREE = 0x10000
MEM_PRIVATE = 0x20000
MEM_IMAGE   = 0x1000000

VA_NEXT_INIT = 0x0D000000   # imaj (0x10000000) ile SHIM (0x0F000000) arası
VA_LIMIT     = 0x0F000000

REAL_APIS = {
    'virtualalloc', 'virtualallocex', 'virtualprotect', 'virtualprotectex',
    'virtualfree', 'virtualfreeex', 'virtualquery', 'virtualqueryex',
    'ntallocatevirtualmemory', 'zwallocatevirtualmemory',
    'ntprotectvirtualmemory', 'zwprotectvirtualmemory',
    'ntfreevirtualmemory', 'zwfreevirtualmemory',
}

def _pg(x):  return x & ~0xFFF
def _pgup(x): return (x + 0xFFF) & ~0xFFF

class KHarnessReal(KHarness):
    """Gerçek NT bellek semantiğiyle K-zinciri harness'ı."""

    def __init__(self, path, verbose=False, harvest_dir=None):
        self.harvest_dir = harvest_dir
        self.regions = {}      # base -> dict(size, protect, state, type, alloc_insn, writes, last_write_insn, src)
        self.harvested = []    # serbest bırakılan bölge kayıtları
        self.va_next = VA_NEXT_INIT
        self.query_img = {}    # sayfa -> (protect, state, type) imaj bölgeleri
        super().__init__(path, verbose=verbose)

    # ---- kurulum ----
    def _setup(self):
        super()._setup()
        self._build_img_query()

    def _build_img_query(self):
        """İmaj bölümlerinin VirtualQuery cevap tablosu (gerçek PAGE_* değerleri)."""
        prot_map = {'.text': PAGE_EXECUTE_READ, '.rdata': PAGE_READONLY,
                    '.data': PAGE_READWRITE, '.bss': PAGE_READWRITE}
        self.query_img[(0, 0x1000)] = (PAGE_READONLY, MEM_COMMIT, MEM_IMAGE)
        for s in self.pe.secs:
            p = prot_map.get(s['name'].lower())
            if p is None:
                # VMProtect bölümleri (.UzA*/.retard*): loader koşar + yazar
                p = PAGE_EXECUTE_READWRITE
            self.query_img[(_pg(BASE + s['va']), _pgup(BASE + s['va'] + max(s['vsz'], s['rsz'])))] = (p, MEM_COMMIT, MEM_IMAGE)
        # stack / heap
        self.query_img[(_pg(STACK_BASE), _pgup(STACK_BASE + STACK_SIZE))] = (PAGE_READWRITE, MEM_COMMIT, MEM_PRIVATE)
        self.query_img[(_pg(HEAP_BASE), _pgup(HEAP_BASE + HEAP_SIZE))] = (PAGE_READWRITE, MEM_COMMIT, MEM_PRIVATE)

    # ---- heap alloc da muhasebeye ----
    def _heap_alloc(self, size):
        a = super()._heap_alloc(size)
        if a and a not in self.regions:
            self.regions[a] = dict(size=(size + 0xF) & ~0xF, protect=PAGE_READWRITE,
                                   state=MEM_COMMIT, type=MEM_PRIVATE,
                                   alloc_insn=self.insn, writes=0, last_write_insn=0,
                                   src='heap')
        return a

    # ---- bölge çekirdeği ----
    def _va_alloc(self, addr, size, alloc_type, protect, src):
        size = _pgup(max(size, 0x1000))
        if addr == 0:
            addr = self.va_next
            self.va_next = addr + size
            if self.va_next >= VA_LIMIT:
                self.va_next = 0x6C000000  # fake modüllerin altı
        else:
            addr = _pg(addr)
        st = MEM_RESERVE if (alloc_type & MEM_RESERVE) and not (alloc_type & MEM_COMMIT) else MEM_COMMIT
        if addr not in self.regions:
            try:
                self.uc.mem_map(addr, size)
            except Exception:
                pass  # zaten map'li olabilir (otomatik sayfa hook'u)
            self.regions[addr] = dict(size=size, protect=protect, state=st,
                                      type=MEM_PRIVATE, alloc_insn=self.insn,
                                      writes=0, last_write_insn=0, src=src)
        else:
            r = self.regions[addr]
            if alloc_type & MEM_COMMIT:
                r['state'] = MEM_COMMIT
            if protect:
                r['protect'] = protect
        return addr

    def _va_protect(self, addr, size, newprot, old_out):
        addr = _pg(addr)
        r = self._region_of(addr)
        old = r['protect'] if r else PAGE_READWRITE
        if r:
            r['protect'] = newprot
        if old_out:
            try:
                self.uc.mem_write(old_out, struct.pack('<I', old))
            except Exception:
                pass
        return True

    def _region_of(self, addr):
        if addr in self.regions:
            return self.regions[addr]
        for base, r in self.regions.items():
            if base < addr < base + r['size']:
                return r
        return None

    def _va_free(self, addr, size, free_type, src):
        addr = _pg(addr)
        r = self._region_of(addr)
        if r is None:
            return True
        if free_type & MEM_RELEASE:
            self._harvest(addr, r, src + ':release')
            try:
                self.uc.mem_unmap(addr, r['size'])
            except Exception:
                pass
            if addr in self.regions:
                del self.regions[addr]
        elif free_type & MEM_DECOMMIT:
            self._harvest(addr, r, src + ':decommit')
            try:
                self.uc.mem_write(addr, b'\0' * r['size'])
            except Exception:
                pass
            r['state'] = MEM_RESERVE
        return True

    def _harvest(self, addr, r, tag):
        """Serbest kalan bölgenin içeriğini hasat listesine al (silinen VM tablolarını kurtarma şansı)."""
        try:
            blob = bytes(self.uc.mem_read(addr, r['size']))
        except Exception:
            blob = b''
        r = dict(r)
        r.update(freed_at_insn=self.insn, tag=tag,
                 sha16=hashlib.sha256(blob).hexdigest()[:16],
                 nz=len(blob) - len(blob.rstrip(b'\0')))
        self.harvested.append((addr, r, blob))

    # ---- VirtualQuery ----
    def _va_query(self, addr, mbi_ptr, mbi_size):
        addr = _pg(addr)
        prot, state, typ, rsize, abase = PAGE_EXECUTE_READWRITE, MEM_COMMIT, MEM_PRIVATE, 0x1000, addr
        for (lo, hi), (p, s, t) in self.query_img.items():
            if lo <= addr < hi:
                prot, state, typ = p, s, t
                abase = lo
                rsize = hi - lo
                break
        else:
            r = self._region_of(addr)
            if r:
                base = next((b for b, rr in self.regions.items() if rr is r), addr)
                prot, state, typ = r['protect'], r['state'], r['type']
                abase, rsize = base, r['size']
        if mbi_ptr and mbi_size >= 28:
            try:
                self.uc.mem_write(mbi_ptr, struct.pack('<IIIIIII', addr, abase, prot, rsize, state, prot, typ))
                return 28
            except Exception:
                pass
        return 0

    # ---- API dispatch override ----
    def _dispatch_api(self, uc, addr):
        ent = self.shim_map.get(addr)
        if not ent:
            return super()._dispatch_api(uc, addr)
        fn = ent[0].lower()
        if fn not in REAL_APIS:
            return super()._dispatch_api(uc, addr)
        fname, argc = ent[0], ent[1]
        esp = uc.reg_read(UC_X86_REG_ESP)
        ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
        args = [struct.unpack('<I', uc.mem_read(esp + 4 + i * 4, 4))[0] for i in range(min(argc, 8))]
        self.api_log.append((fname, ent[3] if len(ent) > 3 else '?', args, ret))
        self.log.append(f"[REAL-VA] {fname}({', '.join(hex(a) for a in args)}) @ret 0x{ret:08x} insn#{self.insn}")

        def retv(v):
            uc.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF)

        if fn in ('virtualalloc', 'virtualallocex'):
            retv(self._va_alloc(args[0], args[1], args[2], args[3], fn))
        elif fn in ('virtualprotect', 'virtualprotectex'):
            retv(1 if self._va_protect(args[0], args[1], args[2], args[3]) else 0)
        elif fn in ('virtualfree', 'virtualfreeex'):
            retv(1 if self._va_free(args[0], args[1], args[2], fn) else 0)
        elif fn in ('virtualquery', 'virtualqueryex'):
            retv(self._va_query(args[0], args[1], args[2]))
        elif fn in ('ntallocatevirtualmemory', 'zwallocatevirtualmemory'):
            # (HANDLE, PVOID* BaseAddress, ZeroBits, PSIZE_T RegionSize, AllocType, Protect)
            basep, sizep = args[1], args[3]
            cur = struct.unpack('<I', uc.mem_read(basep, 4))[0] if basep else 0
            sz = struct.unpack('<I', uc.mem_read(sizep, 4))[0] if sizep else 0x1000
            sz = _pgup(max(sz, 0x1000))
            a = self._va_alloc(cur, sz, args[4], args[5], fn)
            if basep:
                uc.mem_write(basep, struct.pack('<I', a))
            if sizep:
                uc.mem_write(sizep, struct.pack('<I', sz))
            retv(0)  # STATUS_SUCCESS
        elif fn in ('ntprotectvirtualmemory', 'zwprotectvirtualmemory'):
            # (HANDLE, PVOID* BaseAddress, PSIZE_T RegionSize, NewProt, PULONG OldProt)
            basep, sizep = args[1], args[2]
            a = struct.unpack('<I', uc.mem_read(basep, 4))[0] if basep else 0
            self._va_protect(a, 0x1000, args[3], args[4])
            if sizep:
                try:
                    uc.mem_write(sizep, struct.pack('<I', _pgup(struct.unpack('<I', uc.mem_read(sizep, 4))[0] or 0x1000)))
                except Exception:
                    pass
            retv(0)
        elif fn in ('ntfreevirtualmemory', 'zwfreevirtualmemory'):
            basep, sizep = args[1], args[2]
            a = struct.unpack('<I', uc.mem_read(basep, 4))[0] if basep else 0
            self._va_free(a, 0, args[3], fn)
            if sizep:
                try:
                    uc.mem_write(sizep, struct.pack('<I', 0))
                except Exception:
                    pass
            retv(0)
        # stdcall dönüş
        esp += 4 + argc * 4
        uc.reg_write(UC_X86_REG_ESP, esp)
        uc.reg_write(UC_X86_REG_EIP, ret)

    # ---- koşu sonu hasat ----
    def dump_regions(self, out_dir, tag=''):
        """TÜM alloc bölgelerini + hasat listesini diske dök."""
        os.makedirs(out_dir, exist_ok=True)
        manifest = []
        for base, r in sorted(self.regions.items()):
            try:
                blob = bytes(self.uc.mem_read(base, r['size']))
            except Exception:
                blob = b''
            fn = f"r_{base:08x}_{r['size']}_w{r['writes']}.bin"
            with open(os.path.join(out_dir, fn), 'wb') as f:
                f.write(blob)
            nz = len(blob) - len(blob.rstrip(b'\0'))
            manifest.append(dict(base=base, size=r['size'], src=r['src'], protect=r['protect'],
                                 state=r['state'], alloc_insn=r['alloc_insn'],
                                 writes=r['writes'], last_write_insn=r['last_write_insn'],
                                 nonzero_bytes=nz, file=fn))
        for base, r, blob in self.harvested:
            fn = f"FREED_{base:08x}_{r['size']}.bin"
            with open(os.path.join(out_dir, fn), 'wb') as f:
                f.write(blob)
            manifest.append(dict(base=base, size=r['size'], src=r.get('src'), freed=True,
                                 freed_at=r['freed_at_insn'], tag=r['tag'], sha16=r['sha16'],
                                 nonzero_bytes=r['nz'], file=fn))
        with open(os.path.join(out_dir, f'manifest{tag}.json'), 'w') as f:
            json.dump(manifest, f, indent=1)
        return manifest
