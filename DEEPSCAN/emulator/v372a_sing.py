#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V372a — SINGULARITY: GERÇEKÇİ WIN7 ntdll + İSTİSNA MOTORU + SYSCALL TUZAĞI
==========================================================================
V371 sonu: 6 HG kapısı geçildi, checksum OK, son ntdll yürüyüşü NtRaiseException'ı
buldu ama NumberOfFunctions=102 okuyup durdu; DllMain sessiz FALSE.

Bu koşu:
  1. Sahte ntdll → GERÇEKÇİ Win7 SP1 x86 (1729 fonksiyon / 1149 isim / gerçek
     syscall stub'ları / KiFastSystemCall / KUSER_SHARED_DATA)
  2. LDR girdileri 0x7FFE0000'den (KSD çakışması!) 0x7FFE2000'ye taşınır
  3. İstisna motoru: NtRaiseException/NtContinue/Rtl*/KiUser*/VEH/SEH + int3
  4. sysenter tuzağı: SSN dispatch (bellek API'leri → KHarnessReal bölge
     çekirdeği, dosya API'leri → VFS)
  5. Heaven's Gate köprüsü (ESP-8) + genişletilmiş bölge kopyası
  6. Zengin son-faz enstrümantasyonu (ham ntdll okumaları, MAP olayları,
     bölüm yazma muhasebesi = DEŞİFRE TESPİTİ)
Ortam değişkenleri:
  V372_DLL (varsayılan Singularity), V372_NT=0/1 (eski/yeni ntdll),
  V372_EXC=0/1 (istisna motoru), V372_BUDGET (talimat bütçesi)
"""
import sys, os, json, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_MODE_64
from v369_gercek_dunya import KHarnessReal, PAGE_READWRITE, MEM_COMMIT, MEM_PRIVATE
from v372_ntdll_win7 import build_win7_ntdll, build_ksd, _argc_for
from v372_istisna import IstisnaMotoru, MAGIC_RET_BASE, MAGIC_RET_END, EXC_PAGE

DLL    = os.environ.get('V372_DLL', '/home/z/my-project/work/binaries/Singularity_final.dll')
OUTDIR = '/home/z/my-project/work/v372'
NT_BASE = 0x77C00000
KSD_BASE = 0x7FFE0000
LDR_NEW = 0x7FFE2000
BASE = 0x10000000
md32 = Cs(CS_ARCH_X86, CS_MODE_32)
md64 = Cs(CS_ARCH_X86, CS_MODE_64)


def log_yaz(*a):
    print(*a, flush=True)


# ================= Heaven's Gate köprüsü (v371c uyarlaması) =================
def bolgeler(h):
    blg = [(0x0, 0x3000), (0x200000, 0x100000), (0x400000, 0x800000),
           (0x0F000000, 0x10000), (EXC_PAGE, 0x4000),
           (BASE, (h.pe.size_image + 0xFFF) & ~0xFFF), (0x7FFDE000, 0x10000)]
    for mn, mb in h.mod_registry.items():
        sz = 0x80000 if mn == 'ntdll.dll' else 0x40000
        blg.append((mb, sz))
    for rb, r in h.regions.items():
        blg.append((rb, r['size']))
    return blg


def kopru(uc32, h, target64, g):
    g32 = {r: uc32.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}'))
           for r in ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP']}
    efl = uc32.reg_read(UC_X86_REG_EFLAGS)
    log_yaz(f"[HG{g}] geçiş: ESP=0x{g32['ESP']:08x} EAX=0x{g32['EAX']:08x} → 0x{target64:08x}")

    uc64 = Uc(UC_ARCH_X86, UC_MODE_64)
    blg = bolgeler(h)
    for base, size in blg:
        try:
            data = bytes(uc32.mem_read(base, size))
            uc64.mem_map(base, size)
            uc64.mem_write(base, data)
        except Exception:
            pass

    gz = dict(insn=0, retf_rip=None, retf_rsp=None, efl=None, regs={})

    def c64(uc, addr, size, ud):
        gz['insn'] += 1
        try:
            b = bytes(uc.mem_read(addr, 2))
        except Exception:
            return
        if b == b'\x0f\x31':   # rdtsc — sentetik, 32-bit tarafla tutarlı
            _carpan = 0.75 if os.environ.get('V370_TSC') == 'fast' else 4
            tsc = 0x1000 + int((h.insn + gz['insn']) * _carpan)
            uc.reg_write(UC_X86_REG_RAX, tsc & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_RDX, (tsc >> 32) & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_RIP, addr + 2)
            return
        if b[0] == 0xCB or b[0] == 0xCA:
            sp = uc.reg_read(UC_X86_REG_RSP)
            try:
                fr = struct.unpack('<QQ', bytes(uc.mem_read(sp, 16)))
            except Exception:
                fr = (0, 0)
            gz['retf_rip'] = fr[0] & 0xFFFFFFFF
            gz['retf_rsp'] = sp + 16
            gz['efl'] = uc.reg_read(UC_X86_REG_EFLAGS)
            for r in ['RAX', 'RBX', 'RCX', 'RDX', 'RSI', 'RDI', 'RBP']:
                gz['regs'][r] = uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}'))
            log_yaz(f"[HG{g}] RETF → 0x{gz['retf_rip']:08x} ({gz['insn']:,} 64-bit talimat)")
            uc.emu_stop()
    uc64.hook_add(UC_HOOK_CODE, c64)

    m32_64 = dict(EAX='RAX', EBX='RBX', ECX='RCX', EDX='RDX', ESI='RSI', EDI='RDI', EBP='RBP', ESP='RSP')
    for k32, k64 in m32_64.items():
        uc64.reg_write(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k64}'), g32[k32])
    uc64.reg_write(UC_X86_REG_EFLAGS, efl)

    t0 = time.time()
    try:
        uc64.emu_start(target64, 0, 0, 200_000_000)
    except UcError as e:
        log_yaz(f"[HG{g}] 64-bit HATA: {e} @RIP 0x{uc64.reg_read(UC_X86_REG_RIP):x} ({gz['insn']:,})")
        h.log.append(f"[HG{g}] 64-bit hata: {e}")
        return False
    if gz['retf_rip'] is None:
        log_yaz(f"[HG{g}] retf YOK ({gz['insn']:,})")
        return False
    for base, size in blg:
        try:
            uc32.mem_write(base, bytes(uc64.mem_read(base, size)))
        except Exception:
            pass
    for k64, k32 in [('RAX', 'EAX'), ('RBX', 'EBX'), ('RCX', 'ECX'), ('RDX', 'EDX'),
                     ('RSI', 'ESI'), ('RDI', 'EDI'), ('RBP', 'EBP')]:
        uc32.reg_write(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k32}'),
                       gz['regs'][k64] & 0xFFFFFFFF)
    uc32.reg_write(UC_X86_REG_ESP, (gz['retf_rsp'] - 8) & 0xFFFFFFFF)
    if gz['efl'] is not None:
        uc32.reg_write(UC_X86_REG_EFLAGS, gz['efl'])
    uc32.reg_write(UC_X86_REG_EIP, gz['retf_rip'])
    h.insn += gz['insn']
    log_yaz(f"[HG{g}] geri: EIP=0x{gz['retf_rip']:08x} ESP=0x{(gz['retf_rsp']-8) & 0xFFFFFFFF:08x} "
            f"EAX=0x{gz['regs']['RAX'] & 0xFFFFFFFF:08x} ({time.time()-t0:.1f}s)")
    return True


def uza0_enjekte(h, unpacked_yol=None):
    """V372h: statik-unpack .UzA0 içeriğini runtime belleğine enjekte et.
    Akış .UzA0'ı SEH handler'a kadar OKUMUYOR (karar penceresi sadece .UzA2) —
    enjeksiyon görünmez; #GP anında handler CANLI olur."""
    import os as _os
    if _os.environ.get('V372_UZA0', '1') != '1':
        return False
    if unpacked_yol is None:
        unpacked_yol = _os.environ.get(
            'V372_UNPACKED', '/home/z/my-project/download/Singularity_final.UNPACKED.dll')
    if 'mobware' in (getattr(h, 'dll_path_disk', '') or ''):
        unpacked_yol = _os.environ.get(
            'V372_UNPACKED', '/home/z/my-project/download/metin2-mobware-v3.UNPACKED.dll')
    try:
        import pefile
        pe2 = pefile.PE(unpacked_yol)
        hedef = None
        for s in pe2.sections:
            nm = s.Name.decode(errors='replace').rstrip('\x00')
            if nm in ('.UzA0', '.retard0'):
                hedef = s
                break
        if hedef is None:
            log_yaz(f"[V372h] UYARI: {unpacked_yol} içinde .UzA0/.retard0 yok — enjeksiyon atlandı")
            return False
        data = pe2.get_data(hedef.VirtualAddress, hedef.Misc_VirtualSize)
        rva = hedef.VirtualAddress
        h.uc.mem_write(BASE + rva, data)
        nz = sum(1 for b in data[:0x10000] if b)
        log_yaz(f"[V372h] .UzA0 ENJEKSİYONU: 0x{rva:x} RVA'ya {len(data):,} bayt "
                f"(ilk 64KB'de {nz:,} sıfır-olmayan) — SEH handler artık CANLI")
        return True
    except Exception as e:
        log_yaz(f"[V372h] enjeksiyon hatası: {e}")
        return False


# ================= ntdll değiştirme + LDR taşıma =================
def ntdll_degistir(h):
    """Eski sahte ntdll'yi gerçekçi Win7 inşasıyla değiştir + LDR girdilerini taşı."""
    uc = h.uc
    # 1) eski ntdll bölgesini boşalt, yenisini yaz
    try:
        uc.mem_unmap(NT_BASE, 0x40000)
    except Exception:
        pass
    img, stub_map, meta = build_win7_ntdll(NT_BASE)
    uc.mem_map(NT_BASE, 0x80000)
    uc.mem_write(NT_BASE, img)
    # 2) shim_map'ten eski ntdll girdilerini sil
    eski_adresler = [a for a, e in h.shim_map.items() if NT_BASE <= a < NT_BASE + 0x40000]
    for a in eski_adresler:
        del h.shim_map[a]
    h.proc_cache.clear()
    # 3) YENİ: sadece GERÇEKTEN uygulanan API'ler shim'lenir (doğru argc ile).
    #    Geri kalan stub'lar kendi prologue+ret kodlarını ÇALIŞTIRIR —
    #    loader'ın stub-walk probe'ları yanlış argc'li genel shim'le KİRLENMEZ!
    SHIM_BEYAZ = {
        # harness'ta mevcut impl'ler (orig _dispatch_api)
        'RtlAllocateHeap': 3, 'RtlFreeHeap': 3, 'RtlReAllocateHeap': 4, 'RtlSizeHeap': 2,
        'RtlCreateHeap': 3, 'RtlDestroyHeap': 1,
        'RtlEnterCriticalSection': 1, 'RtlLeaveCriticalSection': 1,
        'RtlInitializeCriticalSection': 1, 'RtlDeleteCriticalSection': 1,
        'RtlInitUnicodeString': 2, 'RtlImageNtHeader': 1, 'RtlImageDirectoryEntryToData': 4,
        'RtlNtStatusToDosError': 1,
        'LdrLoadDll': 4, 'LdrGetProcedureAddress': 4, 'LdrGetProcedureAddressEx': 4,
        'LdrGetDllHandle': 4, 'LdrFindEntryForAddress': 2,
        # istisna motoru / özel impl'ler (kur_rtl_yakalama'da)
        'RtlRaiseException': 1, 'RtlUnwind': 4, 'RtlAddVectoredExceptionHandler': 2,
        'RtlRemoveVectoredExceptionHandler': 1, 'KiUserExceptionDispatcher': 2,
        'RtlCaptureContext': 1, 'DbgBreakPoint': 0, 'DbgUserBreakPoint': 0,
        'DbgBreakPointWithStatus': 1,
        # CRT cdecl (harness cdecl düzeltmeli)
        'memcpy': 3, 'memmove': 3, 'memset': 3,
    }
    for api, addr in stub_map.items():
        if api in SHIM_BEYAZ:
            h.shim_map[addr] = (api, SHIM_BEYAZ[api], None, 'ntdll.dll')
    h.mod_stubs['ntdll.dll'] = stub_map
    # 4) LDR girdilerini ÖNCE 0x7FFE0000'den 0x7FFE2000'ye taşı (KSD çakışması!)
    ldr_tasi(uc, h)
    # 5) KUSER_SHARED_DATA (0x7FFE0000 — TEB bölgesi içinde; LDR taşındıktan SONRA yaz!)
    ksd = build_ksd(meta['kfs_va'])
    uc.mem_write(KSD_BASE, ksd)
    # 6) IAT ntdll slotlarını yeni stub adresleriyle yeniden doldur
    yeniden = 0
    for slot, dll, fname in getattr(h, 'iat_slots', []):
        if 'ntdll' in (dll or '').lower():
            yeni = None
            if fname in meta['syscall_va']:
                yeni = meta['syscall_va'][fname]
            elif fname in stub_map:
                yeni = stub_map[fname]
            if yeni is None:
                yeni = h._make_shim('ntdll.dll', fname)  # genel shim (ret) — güvenli düşüş
                uc.mem_write(slot, struct.pack('<I', yeni))
                log_yaz(f"[V372] UYARI: IAT '{fname}' yeni tabloda yok → genel shim 0x{yeni:08x}")
            else:
                uc.mem_write(slot, struct.pack('<I', yeni))
            yeniden += 1
    if yeniden:
        log_yaz(f"[V372] IAT ntdll slotları yeniden dolduruldu: {yeniden}")
    log_yaz(f"[V372] ntdll değişti: {meta['n_names']} isim / {meta['n_funcs']} fonksiyon, "
            f"KiFastSystemCall=0x{meta['kfs_va']:08x}, syscall stub={len(meta['syscall_va'])}")
    return meta


def iat_tembel_kur(h, dll_yol):
    """TEMBEL IAT (V372f): slotları DOSYA değerlerine geri yaz.
    Çağrılar okuma-kancasında yakalanıp hijack edilir (checksum dosya değerini görür!).
    VMP'in bütünlük kontrolü IAT bölgesini okursa SAF DOSYA baytları görür —
    test: 'File corrupted!' kaybolursa IAT dolgumuz suçluydu."""
    import os as _os
    if _os.environ.get('V372_LAZYIAT', '0') != '1':
        return None
    uc = h.uc
    h.iat_dosya = {}    # slot_va → (dosya_değeri, dll, fname)
    h.iat_ters = {}     # dosya_değeri → slot_va (FETCH fallback için)
    for slot, dll, fname in getattr(h, 'iat_slots', []):
        rva = slot - BASE
        off = h.pe.rva2off(rva)
        if off is None:
            continue
        try:
            deger = struct.unpack_from('<I', h.pe.data, off)[0]
        except Exception:
            continue
        h.iat_dosya[slot] = (deger, dll, fname)
        if deger not in h.iat_ters:
            h.iat_ters[deger] = slot
        uc.mem_write(slot, struct.pack('<I', deger))
    log_yaz(f"[V372f] TEMBEL IAT: {len(h.iat_dosya)} slot dosya değerlerine döndü "
            f"(checksum saf dosya görecek; çağrılar hijack edilecek)")
    return True


def ldr_tasi(uc, h):
    PEB_BASE = 0x7FFDF000
    ldr = PEB_BASE + 0x100
    ilk = struct.unpack('<I', uc.mem_read(ldr + 0x0C, 4))[0]
    if not (0x7FFE0000 <= ilk < 0x7FFE1000):
        return  # zaten taşınmış
    girdiler = []
    cur = ilk
    for _ in range(64):
        girdiler.append(cur)
        nxt = struct.unpack('<I', uc.mem_read(cur, 4))[0]
        if nxt == ilk or not (0x7FFE0000 <= nxt < 0x7FFE2000):
            break
        cur = nxt
    tablo = {e: LDR_NEW + i * 0x100 for i, e in enumerate(girdiler)}
    for e, y in tablo.items():
        b = bytearray(uc.mem_read(e, 0x100))
        # 3 liste çifti (Flink/Blink) — girdi adresleri
        for off in (0x00, 0x04, 0x08, 0x0C, 0x10, 0x14):
            v = struct.unpack_from('<I', b, off)[0]
            if v in tablo:
                struct.pack_into('<I', b, off, tablo[v])
        # UNICODE_STRING.Buffer (+0x6C BaseDllName, +0x7C FullDllName) = girdi+0x90
        for off in (0x6C, 0x7C):
            v = struct.unpack_from('<I', b, off)[0]
            if (v - 0x90) in tablo:
                struct.pack_into('<I', b, off, tablo[v - 0x90] + 0x90)
        uc.mem_write(y, bytes(b))
    uc.mem_write(ldr + 0x0C, struct.pack('<II', tablo[girdiler[0]], tablo[girdiler[-1]]))
    # eski alanı temizle (KSD bölgesi!)
    for e in girdiler:
        uc.mem_write(e, b'\0' * 0x100)
    log_yaz(f"[V372] LDR girdileri taşındı: {len(girdiler)} modül → 0x{LDR_NEW:08x}+")


# ================= syscall uygulamaları =================
def vfs_init(h):
    if not hasattr(h, 'vfs'):
        h.vfs = {}
        h.vfs_handles = {}
        h.vfs_next = 0x2ABC0000
        try:
            h.vfs[h.dll_path.lower()] = open(h.dll_path_disk, 'rb').read()
        except Exception:
            pass


def vfs_yol(uc, oa_ptr):
    try:
        name_ptr = struct.unpack('<I', uc.mem_read(oa_ptr + 8, 4))[0]
        ln, mx, buf = struct.unpack('<HHI', uc.mem_read(name_ptr, 8))
        raw = bytes(uc.mem_read(buf, ln))
        p = raw.decode('utf-16-le', errors='replace')
        for pre in ('\\??\\', '\\??', ''):
            if p.startswith(pre):
                p2 = p[len(pre):]
                if len(p2) > 1 and p2[1] == ':':
                    return p2
        return p
    except Exception:
        return None


def kur_syscall_impl(h, eng, meta):
    uc = h.uc

    def _rd(a):
        try:
            return struct.unpack('<I', uc.mem_read(a, 4))[0]
        except Exception:
            return 0

    def _rd2(a):
        return _rd(a)

    def _wr(a, v):
        try:
            uc.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
        except Exception:
            pass

    def vfs_ac(args):
        vfs_init(h)
        yol = vfs_yol(uc, args[2]) if len(args) > 2 else None
        key = (yol or '').lower()
        for k, v in h.vfs.items():
            if key.endswith(k) or k.endswith(key) or key in k:
                hd = h.vfs_next
                h.vfs_next += 4
                h.vfs_handles[hd] = [k, 0]
                _wr(args[0], hd)
                if len(args) > 3 and args[3]:
                    uc.mem_write(args[3], struct.pack('<II', 0, 1))
                eng.log(f"[VFS] AÇILDI: {yol} → h=0x{hd:x}")
                return 0
        eng.log(f"[VFS] YOK: {yol!r}")
        return 0xC0000035

    def vfs_dosya(args):
        vfs_init(h)
        return h.vfs_handles.get(args[0]) if args else None

    def nt_readfile(a):
        fh = vfs_dosya(a)
        if not fh:
            return 0xC0000008
        data = h.vfs.get(fh[0], b'')
        ln = a[6] if len(a) > 6 else 0
        off = _rd(a[7]) if (len(a) > 7 and a[7]) else fh[1]
        chunk = data[off:off+ln]
        try:
            uc.mem_write(a[5], chunk)
            if a[4]:
                uc.mem_write(a[4], struct.pack('<II', 0, len(chunk)))
        except Exception:
            pass
        fh[1] = off + len(chunk)
        return 0

    def nt_queryinfofile(a):
        fh = vfs_dosya(a)
        if not fh:
            return 0xC0000008
        data = h.vfs.get(fh[0], b'')
        if a[4] == 5:  # FileStandardInformation
            uc.mem_write(a[2], struct.pack('<QQIBB', (len(data)+0xFFF) & ~0xFFF, len(data), 1, 0, 0))
            uc.mem_write(a[1], struct.pack('<II', 0, 24))
        elif a[4] == 15:  # FilePositionInformation
            uc.mem_write(a[2], struct.pack('<Q', fh[1]))
            uc.mem_write(a[1], struct.pack('<II', 0, 8))
        return 0

    def nt_setinfofile(a):
        fh = vfs_dosya(a)
        if fh and len(a) > 4 and a[4] == 15:
            try:
                fh[1] = struct.unpack('<Q', uc.mem_read(a[2], 8))[0]
            except Exception:
                pass
        return 0

    def nt_close(a):
        vfs_init(h)
        h.vfs_handles.pop(a[0], None) if a else None
        return 0

    def nt_allocvm(a):
        basep, sizep = a[1], a[3]
        cur = _rd(basep) if basep else 0
        sz = _rd(sizep) if sizep else 0x1000
        sz = (max(sz, 0x1000) + 0xFFF) & ~0xFFF
        ad = h._va_alloc(cur, sz, a[4], a[5], 'syscall')
        if basep:
            _wr(basep, ad)
        if sizep:
            _wr(sizep, sz)
        return 0

    def nt_freevm(a):
        basep = a[1]
        h._va_free(_rd(basep) if basep else 0, 0, a[3] if len(a) > 3 else 0x8000, 'syscall')
        if a[2]:
            _wr(a[2], 0)
        return 0

    def nt_protectvm(a):
        basep, sizep = a[1], a[2]
        ad = _rd(basep) if basep else 0
        h._va_protect(ad, 0x1000, a[3], a[4])
        if sizep:
            _wr(sizep, 0x1000)
        return 0

    def nt_queryvm(a):
        n = h._va_query(a[1], a[3], a[4] if len(a) > 4 else 28)
        if len(a) > 5 and a[5]:
            _wr(a[5], n)
        return 0

    def nt_queryinfoproc(a):
        if a[2] and a[3]:
            try:
                uc.mem_write(a[2], b'\0' * min(a[3], 64))
            except Exception:
                pass
        if len(a) > 4 and a[4]:
            _wr(a[4], a[3] if a[3] else 4)
        return 0

    def nt_queryperf(a):
        try:
            uc.mem_write(a[0], struct.pack('<II', h.tsc, 0))
        except Exception:
            pass
        return 0

    def nt_dummy_ok(a):
        return 0

    def nt_dummy_err(a):
        return 0xC0000004

    def okunabilir_mi(a, n=4):
        try:
            uc.mem_read(a, n)
            return True
        except Exception:
            return False

    def nt_raise_hard_error(a):
        """TAM ReactOS semantiği (ntoskrnl/ex/harderr.c):
        (ErrorStatus, NumberOfParameters, UnicodeStringParameterMask, Parameters,
         ValidResponseOptions, Response)"""
        if len(a) < 6:
            return 0xC00000F0
        error_status, nparams, mask, params, option, response = a[:6]
        if nparams > 5:                       # MAXIMUM_HARDERROR_PARAMETERS = 5 (KeBugCheck 5 param)
            eng.log(f"[HARDERR] nParams={nparams} > 5 → STATUS_INVALID_PARAMETER_2")
            return 0xC00000F0                 # STATUS_INVALID_PARAMETER_2
        if params != 0 and nparams == 0:
            return 0xC00000F0
        if option > 8:                        # 9 geçerli seçenek (0-8)
            eng.log(f"[HARDERR] option={option} > 8 → STATUS_INVALID_PARAMETER_4")
            return 0xC00000F2                 # STATUS_INVALID_PARAMETER_4
        if response == 0 or not okunabilir_mi(response, 4):
            eng.log(f"[HARDERR] Response ptr 0x{response:08x} geçersiz → AV")
            return 0xC0000005                 # ProbeForWriteUlong başarısız
        if params and not okunabilir_mi(params, max(nparams, 1) * 4):
            eng.log(f"[HARDERR] Parameters ptr 0x{params:08x} geçersiz → AV")
            return 0xC0000005
        # mask string'leri: set bit i → params[i] = PUNICODE_STRING
        for i in range(min(nparams, 5)):
            if mask & (1 << i):
                us = _rd2(params + i * 4)
                if not okunabilir_mi(us, 8):
                    eng.log(f"[HARDERR] mask bit {i}: US ptr 0x{us:08x} geçersiz → AV")
                    return 0xC0000005
                ln, mx, buf = struct.unpack('<HHI', uc.mem_read(us, 8))
                if ln and not okunabilir_mi(buf, ln):
                    eng.log(f"[HARDERR] mask bit {i}: US buffer 0x{buf:08x} geçersiz → AV")
                    return 0xC0000005
        # tüm doğrulamalar geçti → hard error gösterildi say:
        cevap = int(os.environ.get('V372_HERESP', '1'), 0)
        try:
            uc.mem_write(response, struct.pack('<I', cevap))
        except Exception:
            pass
        eng.log(f"[HARDERR] ErrorStatus=0x{error_status:08x} nParams={nparams} mask={mask} "
                f"option={option} → SUCCESS, *Response={cevap}")
        return 0

    def nt_queryinfoproc2(a):
        return nt_queryinfoproc(a)

    IMPL = {
        'ntopenfile': vfs_ac, 'zwopenfile': vfs_ac, 'ntcreatefile': vfs_ac, 'zwcreatefile': vfs_ac,
        'ntreadfile': nt_readfile, 'zwreadfile': nt_readfile,
        'ntqueryinformationfile': nt_queryinfofile, 'zwqueryinformationfile': nt_queryinfofile,
        'ntsetinformationfile': nt_setinfofile, 'zwsetinformationfile': nt_setinfofile,
        'ntclose': nt_close, 'zwclose': nt_close,
        'ntallocatevirtualmemory': nt_allocvm, 'zwallocatevirtualmemory': nt_allocvm,
        'ntfreevirtualmemory': nt_freevm, 'zwfreevirtualmemory': nt_freevm,
        'ntprotectvirtualmemory': nt_protectvm, 'zwprotectvirtualmemory': nt_protectvm,
        'ntqueryvirtualmemory': nt_queryvm, 'zwqueryvirtualmemory': nt_queryvm,
        'ntqueryinformationprocess': nt_queryinfoproc, 'zwqueryinformationprocess': nt_queryinfoproc,
        'ntqueryinformationthread': nt_queryinfoproc, 'zwqueryinformationthread': nt_queryinfoproc,
        'ntsetinformationthread': nt_dummy_ok, 'zwsetinformationthread': nt_dummy_ok,
        'ntsetinformationprocess': nt_dummy_ok,
        'ntquerysysteminformation': nt_dummy_err, 'zwquerysysteminformation': nt_dummy_err,
        'ntdelayexecution': nt_dummy_ok, 'zwdelayexecution': nt_dummy_ok,
        'ntqueryperformancecounter': nt_queryperf, 'zwqueryperformancecounter': nt_queryperf,
        'ntyieldexecution': nt_dummy_ok, 'nttestalert': nt_dummy_ok,
        'ntgetcontextthread': nt_dummy_ok, 'ntsetcontextthread': nt_dummy_ok,
        'ntflushinstructioncache': nt_dummy_ok,
        'ntwritefile': nt_dummy_ok, 'zwwritefile': nt_dummy_ok,
        'ntterminateprocess': nt_dummy_ok, 'ntcurrentteb': nt_dummy_ok,
        'ntraiseexception': eng.nt_raise_exception,
        'ntraiseharderror': nt_raise_hard_error,
        'ntcontinue': eng.nt_continue, 'zwcontinue': eng.nt_continue,
    }
    ssn_by_name = meta['ssn']
    for isim, ssn in ssn_by_name.items():
        anahtar = isim.lower()
        impl = IMPL.get(anahtar)
        if impl is None and isim.startswith('Zw'):
            impl = IMPL.get('nt' + isim[2:].lower())
        if impl is None and isim.startswith('Nt'):
            impl = IMPL.get(anahtar)
        eng.ssn_meta[ssn] = (isim, _argc_for(isim.lower()), impl)
        if impl is not None:
            eng.nt_impl[ssn] = impl
    log_yaz(f"[V372] syscall tablosu: {len(eng.ssn_meta)} SSN, {len(eng.nt_impl)} impl")


# ================= Rtl* / istisna API yakalama =================
def kur_rtl_yakalama(h, eng):
    orig = h._dispatch_api

    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent:
            fn = ent[0].lower()
            argc = ent[1]
            RTL = {
                'rtlraiseexception': (eng.rtl_raise_exception, 1),
                'rtlunwind': (eng.rtl_unwind, 4),
                'rtladdvectoredexceptionhandler': (eng.add_vectored, 2),
                'rtlremovevectoredexceptionhandler': (eng.remove_vectored, 1),
                'kiuserexceptiondispatcher': (eng.ki_user_exception_dispatcher, 2),
                'rtlcapturecontext': (eng.rtl_capture_context, 1),
            }
            if fn.startswith('dbg'):   # DbgBreakPoint ailesi → gerçek int3 istisnası
                esp = uc.reg_read(UC_X86_REG_ESP)
                ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
                args = [struct.unpack('<I', uc.mem_read(esp + 4 + i * 4, 4))[0]
                        for i in range(argc)]
                h.api_log.append((ent[0], 'ntdll.dll', args, ret))
                r = eng._regs()
                r['eip'] = ret
                r['esp'] = esp + 4 + argc * 4
                er = eng._scratch(0x50)
                eng._wr(er, struct.pack('<IIIIII', 0x80000003, 0, 0, ret, 0, 0) + b'\0' * 56)
                ctx = eng._scratch(0x2CC)
                eng._wr(ctx, eng._ctx_pack(r))
                log_yaz(f"[EXC] {ent[0]} → int3 istisnası @0x{ret:08x}")
                if not eng.dispatch(er, ctx, kaynak=ent[0]):
                    uc.reg_write(UC_X86_REG_EAX, 0)
                    uc.reg_write(UC_X86_REG_ESP, esp + 4 + argc * 4)
                    uc.reg_write(UC_X86_REG_EIP, ret)
                return
            if fn in RTL:
                impl, dogru_argc = RTL[fn]
                esp = uc.reg_read(UC_X86_REG_ESP)
                ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
                args = [struct.unpack('<I', uc.mem_read(esp + 4 + i * 4, 4))[0]
                        for i in range(dogru_argc)]
                h.api_log.append((ent[0], 'ntdll.dll', args, ret))
                sonuc = impl(args)
                if sonuc in ('YONLENDIRME', True) or (sonuc is None and fn in (
                        'rtlraiseexception', 'kiuserexceptiondispatcher')):
                    return  # akış motor tarafından yönlendirildi
                if sonuc is False:
                    sonuc = 0xC0000026
                uc.reg_write(UC_X86_REG_EAX, sonuc & 0xFFFFFFFF)
                uc.reg_write(UC_X86_REG_ESP, esp + 4 + dogru_argc * 4)
                uc.reg_write(UC_X86_REG_EIP, ret)
                return
        return orig(uc, addr)
    h._dispatch_api = disp


# ================= GetProcAddress düzeltmesi: syscall stub'ları =================
def kur_gpa(h, meta):
    orig = h._make_shim

    def make_shim(dll, fname):
        dl = (dll or '').lower().rsplit('\\', 1)[-1]
        if 'ntdll' in dl and fname in meta['syscall_va']:
            return meta['syscall_va'][fname]
        return orig(dll, fname)
    h._make_shim = make_shim


# ================= ana =================
def main():
    os.makedirs(OUTDIR, exist_ok=True)
    os.environ.setdefault('V370_BUILD', '7601')
    yeni_nt = os.environ.get('V372_NT', '1') == '1'
    exc_acik = os.environ.get('V372_EXC', '1') == '1'
    bütçe = int(os.environ.get('V372_BUDGET', '300000000'))
    log_yaz(f"[V372] DLL={os.path.basename(DLL)} BUILD={os.environ.get('V370_BUILD')} "
            f"yeni-ntdll={yeni_nt} istisna={exc_acik} bütçe={bütçe:,}")
    h = KHarnessReal(DLL, verbose=False)
    meta = ntdll_degistir(h) if yeni_nt else None
    uza0_enjekte(h)   # V372h: statik-unpack .UzA0 enjeksiyonu (V372_UZA0=0 ile kapat)

    eng = IstisnaMotoru(h, log_fn=lambda *a, **k: log_yaz(*a))
    eng.nt_base = NT_BASE
    eng.nt_stub_hi = NT_BASE + 0x80000
    _vmidx = os.environ.get('V372_VMIDX')
    if _vmidx is not None:
        eng.vmidx_patch = int(_vmidx, 0)
        log_yaz(f"[V372l] VM indeks yaması AKTİF: {eng.vmidx_patch} (ilk int anında)")
    if yeni_nt:
        kur_syscall_impl(h, eng, meta)
        kur_gpa(h, meta)
    kur_rtl_yakalama(h, eng)

    st = dict(gecis=0, atlanan_seg=0, sec_writes={})
    iz = dict(nt=[], ksd=[], ring=[], map_olay=[], seh=[], iat=[], tsc_okuma=0, img_yaz=[],
              img_okuma={}, baglam_dokum=[], tam_iz=[], iz_modu=False)

    # --- bellek kancaları ---
    iat_tembel_kur(h, DLL)   # V372f: tembel IAT (V372_LAZYIAT=1 ile)

    # V372g: karar penceresi imaj-okuma haritası + VM bağlam dökümü
    iz['img_okuma'] = {}      # sayfa → sayaç (100M-141M)
    iz['baglam_dokum'] = []   # (etiket, regs, stack_8k)

    def baglam_dok(uc, etiket):
        r = {k: uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k}'))
             for k in ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP', 'EIP']}
        try:
            stack = bytes(uc.mem_read(0x2f6000, 0x2000))
        except Exception:
            stack = b''
        iz['baglam_dokum'].append((etiket, r, stack))
        log_yaz(f"[V372g] BAĞLAM DÖKÜMÜ '{etiket}' @insn#{h.insn:,}: "
                f"EAX=0x{r['EAX']:08x} EBX=0x{r['EBX']:08x} ECX=0x{r['ECX']:08x} "
                f"EDX=0x{r['EDX']:08x} ESI=0x{r['ESI']:08x} EDI=0x{r['EDI']:08x} "
                f"EBP=0x{r['EBP']:08x} ESP=0x{r['ESP']:08x} EIP=0x{r['EIP']:08x}")

    oncelikli_dokum = dict(ongate=False, songate=False)

    def on_rd(uc, access, address, size, value, ud):
        # V372g: karar penceresinde imaj okumaları (bölüm bazlı)
        if 100_000_000 < h.insn < 141_500_000 and BASE <= address < BASE + 0xC100000:
            pg = address & ~0xFFF
            iz['img_okuma'][pg] = iz['img_okuma'].get(pg, 0) + 1
        # V372m: karar penceresinde VM-yığını okumaları (hash karşılaştırmasını yakala)
        if 130_000_000 < h.insn < 141_000_000 and 0x2f6000 <= address < 0x2f8000 \
           and size == 4 and len(iz.setdefault('stack_okuma', [])) < 30000:
            try:
                v = int.from_bytes(bytes(uc.mem_read(address, 4)), 'little')
            except Exception:
                v = -1
            iz['stack_okuma'].append((h.insn, address, v, uc.reg_read(UC_X86_REG_EIP)))
        if yeni_nt and h.insn > 139_000_000 and NT_BASE <= address < NT_BASE + 0x80000 \
           and len(iz['nt']) < 60000:
            try:
                v = int.from_bytes(bytes(uc.mem_read(address, size)), 'little')
            except Exception:
                v = -1
            iz['nt'].append((h.insn, address, size, v))
        if h.insn > 139_000_000 and KSD_BASE <= address < KSD_BASE + 0x1000 and len(iz['ksd']) < 2000:
            iz['ksd'].append((h.insn, address))
        # IAT okuma izleme (her iki DLL'nin aralığı)
        if (0x105cd000 <= address < 0x105cd0c0 or 0x10505000 <= address < 0x10505100) \
           and len(iz['iat']) < 60:
            iz['iat'].append((h.insn, address))
        # TEMBEL IAT: slot okundu — okuyan talimat call/jmp ise HIJACK
        if getattr(h, 'iat_dosya', None) and address in h.iat_dosya:
            deger, dll, fname = h.iat_dosya[address]
            if size == 4:
                eip = uc.reg_read(UC_X86_REG_EIP)
                try:
                    insn = next(md32.disasm(bytes(uc.mem_read(eip, 8)), eip))
                    if insn.mnemonic in ('call', 'jmp') and '[' in insn.op_str:
                        shim = h._make_shim(dll, fname)
                        if insn.mnemonic == 'call':
                            esp = uc.reg_read(UC_X86_REG_ESP) - 4
                            uc.reg_write(UC_X86_REG_ESP, esp)
                            uc.mem_write(esp, struct.pack('<I', eip + insn.size))
                        uc.reg_write(UC_X86_REG_EIP, shim)
                        if len(iz['iat']) < 60:
                            iz['iat'].append((h.insn, address))
                        h.api_log.append((f"IAT→{fname}", dll, [], eip + insn.size))
                        return True
                except Exception:
                    pass
        return True
    h.uc.hook_add(UC_HOOK_MEM_READ, on_rd)

    SECS = None
    if 'mobware' in DLL:
        SECS = [('.text', 0x1000, 0x10b000), ('.rdata', 0x10b000, 0x133000),
                ('.data', 0x133000, 0x154000), ('.retard0', 0x154000, 0x550000),
                ('.retard1', 0x550000, 0xc01000)]
    else:
        SECS = [('.text', 0x1000, 0x86000), ('.rdata', 0x86000, 0x159000),
                ('.data', 0x159000, 0x1b6000), ('.UzA0', 0x1b6000, 0x505000),
                ('.UzA1', 0x505000, 0x506000), ('.UzA2', 0x506000, 0xbf7000)]

    def on_wr(uc, access, address, size, value, ud):
        # V372m: karar penceresinde VM-yığını yazmaları
        if 130_000_000 < h.insn < 141_000_000 and 0x2f6000 <= address < 0x2f8000 \
           and size == 4 and len(iz.setdefault('stack_yazma', [])) < 30000:
            iz['stack_yazma'].append((h.insn, address, value))
        if BASE <= address < BASE + 0xC100000:
            r = address - BASE
            for n, lo, hi in SECS:
                if lo <= r < hi:
                    d = st['sec_writes'].setdefault(n, [0, set()])
                    d[0] += size
                    d[1].add(address & ~0xFFF)
                    # V372f: imaj-yazma detayı (deşifre tetikleyicilerini görmek için)
                    if len(iz.get('img_yaz', [])) < 200:
                        iz.setdefault('img_yaz', []).append(
                            (h.insn, address, size, value, uc.reg_read(UC_X86_REG_EIP)))
                    break
        if address < 0x3000 and len(iz['seh']) < 5000:  # SEH zinciri / null-TEB yazmaları
            iz['seh'].append((h.insn, address, size, value))
            # sadece DEĞİŞİŞİMLERİ yazdır (0xb4 spam'ini sustur)
            if iz['seh'][-1][3] != iz['seh'][-2][3] if len(iz['seh']) > 1 else True:
                detay = None
                if address == 0 and value:
                    try:
                        nxt2 = struct.unpack('<I', uc.mem_read(value, 4))[0]
                        hnd = struct.unpack('<I', uc.mem_read(value + 4, 4))[0]
                        detay = (nxt2, hnd)
                    except Exception:
                        pass
                    log_yaz(f"[SEH] fs:[0] → 0x{value:08x} @insn#{h.insn:,} "
                            f"(Next=0x{detay[0]:08x}, Handler=0x{detay[1]:08x})" if detay else
                            f"[SEH] fs:[0] → 0x{value:08x} @insn#{h.insn:,}")
        return True
    h.uc.hook_add(UC_HOOK_MEM_WRITE, on_wr)

    # otomatik-map olaylarını izle + TEMBEL IAT FETCH fallback
    orig_mem_invalid = h._on_mem_invalid

    def mem_invalid(uc, access, address, size, value, ud):
        if access in (UC_MEM_FETCH_UNMAPPED, UC_MEM_FETCH_PROT):
            eip = uc.reg_read(UC_X86_REG_EIP)
            if eip in getattr(h, 'iat_ters', {}):
                slot = h.iat_ters[eip]
                deger, dll, fname = h.iat_dosya[slot]
                shim = h._make_shim(dll, fname)
                uc.mem_write(slot, struct.pack('<I', shim))
                uc.reg_write(UC_X86_REG_EIP, shim)
                log_yaz(f"[IAT-TEMBEL] FETCH yakalandı: slot 0x{slot:08x} {dll}!{fname} → 0x{shim:08x} @insn#{h.insn:,}")
                return True
        if h.insn > 139_000_000 and len(iz['map_olay']) < 200:
            iz['map_olay'].append((h.insn, address, access))
        return orig_mem_invalid(uc, access, address, size, value, ud)
    h._on_mem_invalid = mem_invalid

    # --- sysenter + int kancaları ---
    if exc_acik:
        def sysenter_cb(uc, ud):
            eng.on_sysenter(uc)
            return True
        h.uc.hook_add(UC_HOOK_INSN, sysenter_cb, None, 1, 0, UC_X86_INS_SYSENTER)

        def intr_cb(uc, intno, ud):
            eng.on_intr(uc, intno)
        h.uc.hook_add(UC_HOOK_INTR, intr_cb)

    # --- kod kancası: MAGIC + HG köprüsü + orijinal ---
    orig = h._on_code

    def cb(uc, addr, size, ud):
        iz['ring'].append((h.insn, addr))
        if len(iz['ring']) > 400:
            iz['ring'].pop(0)
        # V372i: dispatch sonrası TAM İZ (her talimat) — cap 40k
        if (not iz['iz_modu']) and eng.dispatch_count >= 1:
            iz['iz_modu'] = True
            log_yaz(f"[V372i] TAM İZ AÇIK @insn#{h.insn:,} (dispatch sonrası)")
        if iz['iz_modu'] and len(iz['tam_iz']) < 40000:
            try:
                regs = (uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EBX),
                        uc.reg_read(UC_X86_REG_ECX), uc.reg_read(UC_X86_REG_EDX),
                        uc.reg_read(UC_X86_REG_ESI), uc.reg_read(UC_X86_REG_EDI),
                        uc.reg_read(UC_X86_REG_EBP), uc.reg_read(UC_X86_REG_ESP))
                iz['tam_iz'].append((h.insn, addr, regs))
            except Exception:
                pass
        # V372g: kapı-1 öncesi + kapı-6 sonrası bağlam dökümü
        if not oncelikli_dokum['ongate'] and 120_400_000 < h.insn < 120_640_000:
            oncelikli_dokum['ongate'] = True
            baglam_dok(uc, 'önce-kapı1')
        if oncelikli_dokum['ongate'] and not oncelikli_dokum['songate'] \
           and st['gecis'] >= 6 and h.insn > 121_700_000:
            oncelikli_dokum['songate'] = True
            baglam_dok(uc, 'sonra-kapı6')
        # istisna handler dönüşleri
        if MAGIC_RET_BASE <= addr < MAGIC_RET_END:
            eng.on_magic(addr)
            return
        if h.insn > 100_000_000:
            try:
                b = uc.mem_read(addr, 7)
            except Exception:
                return orig(uc, addr, size, ud)
            if b[0] == 0xEA and b[5] == 0x33 and b[6] == 0x00:
                tgt = struct.unpack('<I', bytes(b[1:5]))[0]
                st['gecis'] += 1
                if not kopru(uc, h, tgt, st['gecis']):
                    uc.emu_stop()
                return
            if b[0] == 0x8E or (len(b) > 1 and b[0] in (0x66, 0x67, 0xF0) and b[1] == 0x8E):
                try:
                    insn = next(md32.disasm(bytes(uc.mem_read(addr, 15)), addr))
                    uc.reg_write(UC_X86_REG_EIP, addr + insn.size)
                    st['atlanan_seg'] += 1
                    return
                except Exception:
                    pass
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    # --- KOŞU ---
    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=bütçe)
    log_yaz(f"\n[V372] bitti: insn={h.insn:,} ({time.time()-t0:.0f}s) crash={h.crash} "
            f"geçiş={st['gecis']} atlanan-seg={st['atlanan_seg']}")

    # --- sonuç raporu ---
    log_yaz(f"[V372] EAX (DllMain dönüş) = 0x{h.uc.reg_read(UC_X86_REG_EAX):08x}")
    log_yaz(f"[V372] İSTİSNA: dispatch={eng.dispatch_count} VEH={len(eng.veh)} "
            f"syscall={len(eng.syscall_log)}")
    if eng.veh:
        log_yaz(f"[V372] VEH handler'lar: {[hex(x) for x in eng.veh]}")
    if eng.syscall_log:
        log_yaz("[V372] syscall çağrıları (ilk 30):")
        for n, ssn, nm, ar in eng.syscall_log[:30]:
            log_yaz(f"    #{n:,} SSN={ssn:#x} {nm}({', '.join(ar)})")
    log_yaz(f"[V372] BÖLÜM YAZMALARI (DEŞİFRE TESPİTİ): "
            f"{ {k: (v[0], len(v[1])) for k, v in st['sec_writes'].items()} }")
    log_yaz(f"[V372] son API'ler: {[f'{d}!{f}' for f, d, a, r in h.api_log[-20:]]}")
    # V372g: karar penceresi imaj-okuma haritası (bölüm bazlı özet)
    if iz['img_okuma']:
        bolum_say = {}
        for pg, c in iz['img_okuma'].items():
            rva = pg - BASE
            for n, lo, hi in SECS:
                if lo <= rva < hi:
                    d = bolum_say.setdefault(n, [0, 0])
                    d[0] += c
                    d[1] += 1
                    break
        log_yaz(f"[V372g] KARAR PENCERESİ (100M-141.5M) imaj okumaları: "
                f"{ {k: (f'{v[0]:,} okuma', f'{v[1]} sayfa') for k, v in bolum_say.items()} }")
        en_cok = sorted(iz['img_okuma'].items(), key=lambda kv: -kv[1])[:15]
        log_yaz(f"[V372g] en çok okunan 15 sayfa: "
                f"{[(hex(p), f'{c:,}') for p, c in en_cok]}")
    for etiket, r, stack in iz.get('baglam_dokum', []):
        fn = os.path.join(OUTDIR, f'baglam_{etiket.replace("ı","i").replace("ö","o")}.bin')
        with open(fn, 'wb') as f:
            f.write(stack)
    if iz['tam_iz']:
        with open(os.path.join(OUTDIR, 'tam_iz_dispatch.txt'), 'w') as f:
            for n, a, regs in iz['tam_iz']:
                f.write(f"#{n} 0x{a:08x} EAX={regs[0]:08x} EBX={regs[1]:08x} ECX={regs[2]:08x} "
                        f"EDX={regs[3]:08x} ESI={regs[4]:08x} EDI={regs[5]:08x} "
                        f"EBP={regs[6]:08x} ESP={regs[7]:08x}\n")
        log_yaz(f"[V372i] tam iz kaydedildi: {len(iz['tam_iz'])} talimat → tam_iz_dispatch.txt")
    if iz.get('stack_okuma'):
        with open(os.path.join(OUTDIR, 'stack_okuma_karar.json'), 'w') as f:
            json.dump([(n, hex(a), hex(v & 0xFFFFFFFF), hex(e))
                       for n, a, v, e in iz['stack_okuma']], f, indent=0)
        # V372m: hash slotlarının okuma zaman çizelgesi + YAZMALAR
        for slot in (0x2f7610, 0x2f77ac):
            olaylar = [(n, hex(v & 0xFFFFFFFF), hex(e)) for n, a, v, e in iz['stack_okuma']
                       if a == slot]
            log_yaz(f"[V372m] hash slotu 0x{slot:08x} okumaları ({len(olaylar)}): {olaylar[:15]}")
        yz = [(n, hex(a), hex(v & 0xFFFFFFFF), hex(e)) for n, a, s, v, e in iz.get('img_yaz', [])]
        log_yaz(f"[V372m] imaj yazmaları: {yz[:10]}")
        # yığın YAZMALARINI da yakala (hash ne zaman yazıldı?)
        if iz.get('stack_yazma'):
            for slot in (0x2f7610, 0x2f77ac):
                olaylar = [(n, hex(v & 0xFFFFFFFF)) for n, a, v in iz['stack_yazma'] if a == slot]
                log_yaz(f"[V372m] hash slotu 0x{slot:08x} YAZMALAR ({len(olaylar)}): {olaylar[:15]}")
            log_yaz(f"[V372m] karar penceresi stack yazmaları: {len(iz['stack_yazma'])} kayıt")
        log_yaz(f"[V372m] karar penceresi stack okumaları: {len(iz['stack_okuma'])} kayıt "
                f"→ stack_okuma_karar.json")
    log_yaz(f"[V372f] IAT okuma/hijack olayları ({len(iz['iat'])}): "
            f"{[(f'#{n:,}', hex(a)) for n, a in iz['iat'][:30]]}")
    if iz.get('img_yaz'):
        log_yaz(f"[V372f] İMAJ YAZMALARI ({len(iz['img_yaz'])}) — ilk 20:")
        for n, a, s, v, e in iz['img_yaz'][:20]:
            log_yaz(f"    #{n:,} 0x{a:08x} sz={s} v=0x{v & 0xFFFFFFFF:08x} yazan EIP=0x{e:08x}")
    log_yaz(f"[V372] otomatik-MAP olayları (139M+): {len(iz['map_olay'])} — "
            f"{[(f'#{n:,}', hex(a)) for n, a, ac in iz['map_olay'][:10]]}")
    log_yaz(f"[V372] KSD okumaları: {len(iz['ksd'])}")
    log_yaz(f"[V372] SEH/null-TEB yazmaları: {len(iz['seh'])} — ilk 15: "
            f"{[(f'#{n:,}', hex(a), hex(v & 0xFFFFFFFF)) for n, a, s, v in iz['seh'][:15]]}")
    if iz['nt']:
        log_yaz(f"[V372] son-faz ntdll okumaları: {len(iz['nt'])} — SON 60:")
        for n, a, s, v in iz['nt'][-60:]:
            rel = a - NT_BASE
            bolge = ('exp-dir' if 0x1000 <= rel < 0x1100 else
                     'funcs' if 0x1100 <= rel < 0x1100+1729*4 else
                     'names' if rel < 0x1100+1729*4+1149*4 else
                     'ords/str' if rel < 0xCB00 else 'stub')
            log_yaz(f"    #{n:,} +0x{rel:05x} [{bolge}] sz={s} v={v if isinstance(v, int) else v:#x}")
    # son talimatlar
    if iz['ring']:
        log_yaz("[V372] SON 20 talimat:")
        for n, a in iz['ring'][-20:]:
            try:
                i2 = next(md32.disasm(bytes(h.uc.mem_read(a, 12)), a))
                log_yaz(f"    #{n:,} {a:08x}: {i2.mnemonic} {i2.op_str}")
            except Exception:
                log_yaz(f"    #{n:,} {a:08x}: ?")
    # RET-MAGIC
    rm = [l for l in h.log if 'RET-MAGIC' in l]
    log_yaz(f"[V372] DllMain dönüşü (MAGIC_RET): {'EVET — ' + rm[0] if rm else 'HAYIR'}")

    # imaj farkı + runtime dökümü
    try:
        rt = bytes(h.uc.mem_read(BASE, min(h.pe.size_image, 0xC00000)))
        with open(os.path.join(OUTDIR, 'sing_runtime_dump.bin'), 'wb') as f:
            f.write(rt)
        farklar = {}
        for s in h.pe.secs:
            if s['rsz']:
                dos = bytes(h.pe.data[s['ra']:s['ra']+min(s['rsz'], 0x400000)])
                rtb = rt[s['va']:s['va']+len(dos)]
                farklar[s['name']] = sum(1 for x, y in zip(rtb, dos) if x != y)
            else:
                rtb = rt[s['va']:s['va']+min(s['vsz'], 0x400000)]
                farklar[s['name']] = sum(1 for x in rtb if x)
        log_yaz(f"[V372] imaj durumu (RSZ=0 bölümleri için sıfırdan-farklı bayt): {farklar}")
    except Exception as e:
        log_yaz(f"[V372] döküm hatası: {e}")

    json.dump(dict(insn=h.insn, crash=str(h.crash), gecis=st['gecis'],
                   eax=hex(h.uc.reg_read(UC_X86_REG_EAX)),
                   dispatch=eng.dispatch_count, veh=[hex(x) for x in eng.veh],
                   syscall=[(n, ssn, nm, ar) for n, ssn, nm, ar in eng.syscall_log[:200]],
                   sec_writes={k: [v[0], len(v[1])] for k, v in st['sec_writes'].items()},
                   nt_okuma_son=[(n, hex(a), s, hex(v & 0xFFFFFFFF) if isinstance(v, int) else v)
                                 for n, a, s, v in iz['nt'][-400:]],
                   seh=[(n, hex(a), hex(v & 0xFFFFFFFF)) for n, a, s, v in iz['seh'][:200]],
                   map_olay=[(n, hex(a)) for n, a, ac in iz['map_olay']],
                   iat=[(n, hex(a)) for n, a in iz['iat']],
                   img_yaz=[(n, hex(a), s, hex(v & 0xFFFFFFFF), hex(e))
                            for n, a, s, v, e in iz.get('img_yaz', [])],
                   api=[[f, d, [hex(x) for x in a2], hex(r)] for f, d, a2, r in h.api_log[-60:]]),
              open(os.path.join(OUTDIR, 'v372a_sonuc.json'), 'w'), indent=1)
    log_yaz(f"[V372] sonuç: {OUTDIR}/v372a_sonuc.json")


if __name__ == '__main__':
    main()
