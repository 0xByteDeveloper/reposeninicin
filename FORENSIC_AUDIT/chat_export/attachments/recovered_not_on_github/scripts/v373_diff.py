#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V373 — DİFERANSİYEL HASH AVI (her iki DLL)
===========================================
V372 sonucu: GERÇEKÇİ ortamda her iki DLL de VMP dosya-bütünlük kapısında
"File corrupted!" yiyor (Singularity: NtRaiseHardError 0x50000018,
mobware: MessageBoxW). Bölüm deşifresi bu kapının ARKASINDA.

YÖNTEM (kullanıcı V373 planı):
  1. Baseline koşu → mesaj olayı anında tam yığın dökümü + sayfa-okuma
     sayaçları + son 300k talimat ring-buffer + yığın yazma dökümü
  2. 1 bayt pertürbasyonlu dosya ile tekrar → yığın farkı:
     DEĞİŞEN slotlar = hesaplanan hash zinciri
     SABIT komşular = beklenen (dosyaya gömülü) hash
  3. V373_SYNC=src,dst@insn → beklenen slota hesaplanan yaz → GEÇER
  4. Checksum sonrası: bölüm deşifresi + OEP + VM tablo hasadı izleme

Ek düzeltmeler (V372'ye göre):
  - SEH dönüş semantiği: -1=ContinueExecution(bağlamla), 0=ContinueSearch,
    1=ExecuteHandler(HandlerContext CTX değiştirdiyse bağlamla devam — VMP
    ham çerçeveleri için pragmatik)
  - int 0x2D: STATUS_BREAKPOINT + EIP+3 (Windows'un 1 bayt atlama kuralı)
  - int 0x21 ve benzerleri: STATUS_PRIVILEGED_INSTRUCTION (0xC0000096)
  - MessageBoxW/A olay kancası (mobware mesajı)
  - OEP avı: olay sonrası .text/.rdata/.data içindeki EIP'ler kaydedilir

Ortam değişkenleri:
  V372_DLL, V372_NT=1, V372_EXC=1, V372_BUDGET, V372_UZA0,
  V373_TAG (koşu etiketi — çıktı dosya adları),
  V373_SNAPFROM (yığın anlık görüntü başlangıç insn, varsayılan 118_000_000),
  V373_SNAPSTEP (adım, varsayılan 250_000),
  V373_SYNC="src,dst@insn" (bypass yaması), V373_SYNC2=...
"""
import sys, os, json, struct, time
from array import array
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_MODE_64
from v369_gercek_dunya import KHarnessReal, PAGE_READWRITE, MEM_COMMIT, MEM_PRIVATE
from v372_ntdll_win7 import build_win7_ntdll, build_ksd, _argc_for
from v372_istisna import IstisnaMotoru, MAGIC_RET_BASE, MAGIC_RET_END, EXC_PAGE, CTX as _CTX_TABLO, ER_SIZE, CTX_SIZE, STATUS_BREAKPOINT, STATUS_SINGLE_STEP

CTX_EIP_OFST = _CTX_TABLO['eip']

DLL    = os.environ.get('V372_DLL', '/home/z/my-project/work/binaries/Singularity_final.dll')
OUTDIR = os.environ.get('V373_OUTDIR', '/home/z/my-project/work/v373')
TAG    = os.environ.get('V373_TAG', 'run')
SNAPFROM = int(os.environ.get('V373_SNAPFROM', '118000000'))
SNAPSTEP = int(os.environ.get('V373_SNAPSTEP', '250000'))
SYNC_CFG = [os.environ.get('V373_SYNC', ''), os.environ.get('V373_SYNC2', '')]
SEHFIX = os.environ.get('V373_SEHFIX', '1') == '1'
NT_BASE = 0x77C00000
KSD_BASE = 0x7FFE0000
LDR_NEW = 0x7FFE2000
BASE = 0x10000000
md32 = Cs(CS_ARCH_X86, CS_MODE_32)
md64 = Cs(CS_ARCH_X86, CS_MODE_64)

# V383: RDTSC-DEĞER KANCASI — rdtsc dönüş değerlerini yazma loguna düşür.
# Sorun: post-handshake fazında 2 rdtsc değeri hiçbir bellek yazmasına yansımıyor
# (görünmez TSC). Canlı koşuda değerleri yakala → motor tohumu.
# m32: ('m32', rdtsc_insn, sonraki_insn, sonraki_addr, EAX, EDX)
# hg64: ('hg64', h.insn, gz_insn, rdtsc_addr, tsc32)
TSCLOG = os.environ.get('V373_TSCLOG', '0') == '1'
RDTSC_DEGER = []          # global: kopru() + cb() + çıkış bölümü erişir
RDTSC_BEKLE = [None]      # [rdtsc_insn] — bir sonraki talimat kancasında EAX okunur
# V383: RETARD1-YAZMA LOGU — .retard1 (VA 0x10550000-0x10c01000) runtime inşası.
# Sorun: C(-106) anında 0x109a7eb3'teki baytlar ≠ UNPACKED son hali (lcall ≠ gerçek).
# Çözüm: retard1'e yapılan TÜM yazmalar (insn, addr, size, value, eip) loglanır →
# C(-106) anındaki gerçek baytlar geri-oynatılabilir.
RETARDLOG = os.environ.get('V373_RETARDLOG', '0') == '1'
RETARD_YAZ = []
# V383: RETARD1-OKUMA LOGU — retard bölgesi okumaları (insn, addr, size, value)
RETARD_OKU = []
# V383: İMGDUMP — belirli insn anında retard0+retard1 bölgesinin TAM dökümü
# (C(-106) IV anındaki gerçek imaj baytları → motor tohumu)
IMGDUMP = [int(x) for x in os.environ.get('V373_IMGDUMP', '').split(',') if x.strip()]
# V401: TAM-İMAJ DÖKÜMÜ — belirli insn anlarında [BASE, BASE+0xC03000) tamamı
# (PE başlık + tüm bölümler; eşlenmemiş sayfalar atlanır). İçerik-farkı testi:
# süpürme-öncesi bellek ↔ dosya baytları → zehir-aday baytlar.
IMGDUMPFULL = [int(x) for x in os.environ.get('V373_IMGDUMPFULL', '').split(',') if x.strip()]
# V383: TRACE_MAX — {TAG}_tamiz.txt satır limiti (TRACE_FROM sonrası erken faz izi)
TRACE_MAX = int(os.environ.get('V373_TRACE_MAX', '0'))   # 0 = limitsiz


def log_yaz(*a):
    print(*a, flush=True)


# ================= V373: düzeltilmiş istisna motoru =================
class V373Motor(IstisnaMotoru):
    """V372 motoru + DOĞRU Windows semantiği:
    - SEH: -1=ContinueExecution (CTX handler tarafından değiştirilmiş olabilir
      → değiştirilmiş bağlamla devam!), 0=ContinueSearch, 1=ExecuteHandler
      (CTX.EIP değiştiyse bağlamla devam — VMP ham çerçevesi pragmatizması)
    - int 0x2D: BREAKPOINT + devam EIP+3 (CD 2D + atlanan 1 bayt)
    - int 0x21/0x05/... (DPL kapıları): STATUS_PRIVILEGED_INSTRUCTION
    """
    def on_magic(self, addr):
        d = self.pending.pop(addr, None)
        if d is None:
            return False
        uc = self.uc
        eax_raw = uc.reg_read(UC_X86_REG_EAX)
        eax = eax_raw - (1 << 32) if eax_raw > 0x7FFFFFFF else eax_raw
        if d['tip'] == 'veh':
            self.log(f"[EXC] VEH handler döndü: EAX={eax}")
            if eax != -1:      # işlendi → bağlamla devam
                self._ctx_restore(d['ctx'])
                return True
        else:                  # seh
            ctx = d['ctx']
            try:
                ctx_eip = self._rd(ctx + CTX_EIP_OFST)
            except Exception:
                ctx_eip = None
            self.log(f"[EXC] SEH handler döndü: EAX={eax} (CTX.EIP=0x{ctx_eip:08x} "
                     f"orijinal=0x{d.get('ctx_eip_orig', 0):08x})")
            if eax == -1:                      # ContinueExecution
                self._ctx_restore(ctx)
                return True
            if eax == 1:                       # ExecuteHandler
                if ctx_eip is not None and ctx_eip != d.get('ctx_eip_orig'):
                    self.log("[EXC] ExecuteHandler + CTX.EIP değişmiş → bağlamla devam (VMP ham çerçeve)")
                    self._ctx_restore(ctx)
                    return True
        if self._ilerle(d):
            return True
        return self._unhandled(d)

    def dispatch(self, er_ptr, ctx_ptr, kaynak='api', geri=None):
        """CTX.EIP orijinalini kaydet (ExecuteHandler+değişim tespiti için)."""
        self._ctx_eip_orig = self._rd(ctx_ptr + CTX_EIP_OFST)
        return super().dispatch(er_ptr, ctx_ptr, kaynak, geri)

    def _ilerle(self, durum):
        """SEH handler çağrılırken ctx_eip_orig'i pending'e göm."""
        veh_n = len(self.veh)
        r = super()._ilerle(durum)
        if r and durum.get('veh_idx', veh_n) >= veh_n:
            # son eklenen pending kaydını bul (seh ise orijinali ekle)
            for k, v in self.pending.items():
                if v.get('tip') == 'seh' and 'ctx_eip_orig' not in v:
                    v['ctx_eip_orig'] = getattr(self, '_ctx_eip_orig', 0)
        return r

    def on_intr(self, uc, intno):
        eip = uc.reg_read(UC_X86_REG_EIP)
        try:
            b = bytes(uc.mem_read(eip, 2))
        except Exception:
            b = b''
        if intno == 0x2E:
            return super().on_intr(uc, intno)
        if intno == 3:
            kod = STATUS_BREAKPOINT
            atla = 1 if (b and b[0] == 0xCC) else 1
        elif intno == 1:
            kod = STATUS_SINGLE_STEP
            atla = 1
        elif intno == 0x2D:
            kod = STATUS_BREAKPOINT       # Windows: int2D = breakpoint + EIP+1
            atla = 3 if (b and b[0] == 0xCD) else 1   # CD 2D + 1 bayt atla
        else:
            kod = 0xC0000096              # STATUS_PRIVILEGED_INSTRUCTION
            atla = 2 if (b and b[0] == 0xCD) else 1
        r = self._regs()
        r['eip'] = eip
        self.log(f"[V373] INTR intno={intno:#x} EIP=0x{eip:08x} kod=0x{kod:08x} atla={atla}")
        er = self._scratch(ER_SIZE)
        self._wr(er, struct.pack('<IIIIII', kod, 0, 0, eip, 0, 0) + b'\0' * (ER_SIZE - 24))
        ctx = self._scratch(CTX_SIZE)
        self._wr(ctx, self._ctx_pack(r))
        self.dispatch(er, ctx, kaynak=f'int{intno:#x}', geri=(eip + atla, r['esp']))
        # dispatch False dönerse motor kendi geri dönüşünü yapamaz → biz yapalım
        if uc.reg_read(UC_X86_REG_EIP) == eip:
            uc.reg_write(UC_X86_REG_EIP, eip + atla)
            uc.reg_write(UC_X86_REG_EAX, kod)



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
            _tsm = os.environ.get('V370_TSC', '')
            try:
                _carpan = float(_tsm) if _tsm else 4
            except ValueError:
                _carpan = 0.75 if _tsm == 'fast' else 4
            try:
                _tscbase = int(os.environ.get('V370_TSCBASE', '0'), 16)
            except ValueError:
                _tscbase = 0
            tsc = _tscbase + 0x1000 + int((h.insn + gz['insn']) * _carpan)
            uc.reg_write(UC_X86_REG_RAX, tsc & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_RDX, (tsc >> 32) & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_RIP, addr + 2)
            if TSCLOG:
                RDTSC_DEGER.append(('hg64', h.insn, gz['insn'], addr, tsc & 0xFFFFFFFF))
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
    # V383: 64-bit taraf retard-yazma kancası — retard1 inşası HG stub'larından
    # geliyor (32-bit on_wr boş kaldı — kanıt). Kayıt: (h.insn, gz_insn, addr, size, value, 0)
    if RETARDLOG:
        def w64(uc, access, address, size, value, ud):
            if 0x10550000 <= address < 0x10C01000 and len(RETARD_YAZ) < 3_000_000:
                RETARD_YAZ.append((h.insn, gz['insn'], address, size,
                                   value & ((1 << (8 * size)) - 1), 0))
        uc64.hook_add(UC_HOOK_MEM_WRITE, w64)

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

    MotorSinif = V373Motor if SEHFIX else IstisnaMotoru
    eng = MotorSinif(h, log_fn=lambda *a, **k: log_yaz(*a))
    eng.nt_base = NT_BASE
    eng.nt_stub_hi = NT_BASE + 0x80000
    log_yaz(f"[V373] motor={MotorSinif.__name__} TAG={TAG} SNAP={SNAPFROM}+{SNAPSTEP}")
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

    # ------------------- V373: DİFERANSİYEL AV ENSTRÜMANTASYONU -------------------
    from collections import deque, Counter
    # V396: YAZ-PENCERE — insn aralığında TÜM yazmalar (adres sınırsız, EIP'li)
    # (mesaj-üretim anını yakalamak için: 'File corrupted' yığın yazımı #135.75-136.0M)
    YAZP_LO = int(os.environ.get('V373_YAZPLO', '0'))
    YAZP_HI = int(os.environ.get('V373_YAZPHI', '0'))
    # V396: HEAP-RING — imaj + yığın DIŞI yazmalar (koşu-boyu, array tabanlı)
    HEAPRING_MAX = int(os.environ.get('V373_HEAPRING', '0'))
    # V396: OKU-PENCERE — adres aralığı okumaları (EIP'li; .UzA1 okuyucular için)
    OKP_LO = int(os.environ.get('V373_OKPLO', '0'), 16)
    OKP_HI = int(os.environ.get('V373_OKPHI', '0'), 16)
    # V449: OKPMAX — olay tavanı env-yapılandırılabilir (200k sabiti: geniş
    # pencerede erken-tarama taşması turları maskediyordu)
    OKP_MAX = int(os.environ.get('V373_OKPMAX', '200000'))
    # V407: OKPREG — OKU-PENCERE okumalarında yazmaçları da kaydet (CRC durumu avı)
    OKPREG = os.environ.get('V373_OKPREG', '0') == '1'
    # V408: IZP — iz-pencere: OKP okuması (EIP filtreli, insn penceresi) tetikler,
    # sonraki N talimat TAM yazmaçlarla kaydedilir (xor-anı EBX + vm_yazin + esi avı)
    IZP = os.environ.get('V373_IZP', '0') == '1'
    IZP_N = int(os.environ.get('V373_IZPN', '48'))
    IZP_FROM = int(os.environ.get('V373_IZPFROM', '0'))
    IZP_TOI = int(os.environ.get('V373_IZPTO', '0'))
    IZP_EIP_DIS = [int(x, 16) for x in
                   os.environ.get('V373_IZPEXCL', '0x10721d6d').split(',') if x.strip()]
    # V409: IZPMAX — iz kaydı üst sınırı (varsayılan 400k; büyük fazlar için artırılır)
    IZP_MAX = int(os.environ.get('V373_IZPMAX', '400000'))
    # V407: CRCFETCH — EIP-eşleşmeli veri-okuma kanalı: verilen EIP'lerde (virgülle
    # ayrılmış hex listesi) imaj-okumaları TÜM yazmaçlarla kaydedilir (adres serbest —
    # CRC fetch döngüsünün başka bölgelere dağılmış yürüyüşlerini de yakalar)
    # V407b: CRCFETCH_LO/HI — insn pencere filtresi ( erken-bölge tıkanması dersi:
    # ilk 6M insn'de 300k fetch doldu; geç-faz yürüyüşü için pencere aç)
    CRCFETCH_EIP = [int(x, 16) for x in
                    os.environ.get('V373_CRCFETCH', '').split(',') if x.strip()]
    CRCFETCH_SET = frozenset(CRCFETCH_EIP)
    CRCFETCH_ILO = int(os.environ.get('V373_CRCFETCHLO', '0'))
    CRCFETCH_IHI = int(os.environ.get('V373_CRCFETCHHI', '0'))
    # V407: CRCWRITE — EIP-eşleşmeli YAZMA kanalı (CRC sonuç deposu [ebp] avı)
    CRCWRITE_SET = frozenset(int(x, 16) for x in
                             os.environ.get('V373_CRCWRITE', '').split(',') if x.strip())
    # V396: RING-EIP kapısı — V373_RINGEIP=0 → talimat-başı ring append atlanır
    # (v396 kanal seti ring gerektirmiyor; v395a ring'le deterministik-aynı)
    RINGEIP_ACIK = os.environ.get('V373_RINGEIP', '1') == '1'
    V3 = dict(
        olay_oldu=False,                 # mesaj olayı tetiklendi mi
        regring=[],                      # V402: REGRING — penceredeki talimat+ yazmaçlar
        olay_insn=None, olay_tipi=None,  # olay anı bilgileri
        olay_metin='',
        patch_yapildi=set(),             # V392: uygulanan sabit-yamalar (insn,addr)
        snapshots={},                    # insn → 8KB stack bytes
        snap_sonraki=SNAPFROM,
        page_reads=Counter(),            # imaj sayfası → okuma sayısı (TÜM koşu)
        page_writes=Counter(),
        ring_eip=deque(maxlen=400000),   # (insn, eip) — V396: V373_RINGEIP=0 ile kapatılabilir (141M append tasarrufu)
        stack_wr=deque(maxlen=int(os.environ.get('V373_YAZRING', '100000'))),   # (insn, addr, size, value) 0x2f6000-0x2f8000 — V385: boyut env-configurable
        stack_rd=deque(maxlen=int(os.environ.get('V373_OKRING', '200000'))),   # (insn, addr, value, eip) 0x2f6000-0x2f8000 — V386: boyut env-configurable
        img_rd=(None if int(os.environ.get('V373_IMGRING', '0')) <= 0 else {
            'n': array('q'), 'a': array('q'), 's': array('q'),
            'max': int(os.environ.get('V373_IMGRING', '0')),
            'lo': int(os.environ.get('V373_IMGFILTLO', '0'), 16),
            'hi': int(os.environ.get('V373_IMGFILTHI', '0'), 16),
            'sz': int(os.environ.get('V373_IMGSZ', '0'))}),  # (insn, addr, size) İMAJ bölgesi — V387 kayıt-düzeyi veri-okuma; V395: array-tabanlı (12M+ kayıt / 3GB RAM) + V373_IMGFILTLO/HI bölge filtresi; V401: V373_IMGSZ>0 → yalnız o boyuttaki okumalar (süpürme bayt-okuma ayrımı — S-kutusu dword'larını dışlar)
        # V399: İKİNCİ img-ring — ayrı bölge filtresiyle (retard0 ↔ ana-rezerv eş-zamanlı
        # tam-koşu kanıtı; tek menzil sınırlamasını aşar, kayıt pasif = determinizm korunur)
        img_rd2=(None if int(os.environ.get('V373_IMGRING2', '0')) <= 0 else {
            'n': array('q'), 'a': array('q'), 's': array('q'), 'e': array('q'),
            'max': int(os.environ.get('V373_IMGRING2', '0')),
            'lo': int(os.environ.get('V373_IMGFILT2LO', '0'), 16),
            'hi': int(os.environ.get('V373_IMGFILT2HI', '0'), 16)}),
        # V399b: SAYFA-HARİTA — imaj sayfası → (ilk insn, son insn, sayac, ilk eip, son eip)
        # tüm-imaj okuma coğrafyasının ZAMAN eksenini verir (süpürme tespiti); pasif.
        sayfa_harita=(None if os.environ.get('V373_SAYFAHARITA', '0') != '1' else {}),
        trace_fh=None, trace_aktif=False,
        blob_ilk_okuma={},            # örneklenmiş blob sayfası → ilk/son okuma insn'leri
        vw_reads=[],                      # karar penceresindeki imaj okumaları (beklenen-hash avı)
        text_eip=[],                     # olay SONRASI .text/.rdata/.data içindeki EIP'ler (OEP avı)
        sync_yapildi=set(),
        # V396 kanalları
        yaz_pencere=[],              # (insn, addr, size, value, eip) — insn-pencereli TÜM yazmalar
        heap_wr=(None if HEAPRING_MAX <= 0 else {   # imaj+yığın dışı yazmalar (koşu-boyu ring)
            'n': array('q'), 'a': array('q'), 's': array('q'), 'v': array('q'), 'e': array('q'),
            'max': HEAPRING_MAX}),
        oku_pencere=[],              # (insn, addr, size, value, eip) — adres-pencereli okumalar
        olay_buf=[],                 # HardError UNICODE_STRING buffer adresleri (V396-4)
        # V407 kanalları
        oku_pencere_reg=[],          # (insn, eip, eax,ebx,ecx,edx,esi,edi,ebp,esp) — OKPREG=1
        crc_fetch=[],                # (insn, eip, addr, size, value, eax,ebx,ecx,edx,esi,edi,ebp) — CRCFETCH
        crc_write=[],                # (insn, eip, addr, size, value, eax,ebx,ecx,edx,esi,edi,ebp) — CRCWRITE
        # V408 kanalları
        izp_iz=[],                   # (insn, eip, eax..esp) — IZP iz-pencere kayıtları (kesintisiz)
        izp_tetik=[],                # (insn, addr, size) — IZP tetik anları (OKP okuması)
        izp_kalan=0,                 # kalan iz talimat sayısı
    )
    TRACE_FROM = int(os.environ.get('V373_TRACE_FROM', '0'))   # 0 = kapalı
    # V397: TRACEREG — tam iz satırına yazmaçları ekle (eax ebx ecx edx esi edi esp ebp)
    # mesaj-fazı anahtar-evrimi yeniden-oynatımı için (Y188).
    TRACE_REG = os.environ.get('V373_TRACEREG', '0') == '1'
    # KARAR ANI: string'in ilk yazılması = karar dalından hemen sonrası
    STR_LO = int(os.environ.get('V373_STRLO', '0'), 16)
    STR_HI = int(os.environ.get('V373_STRHI', '0'), 16)
    W_LO = int(os.environ.get('V373_WLO', '0'))
    W_HI = int(os.environ.get('V373_WH', '0'))
    # KARŞILAŞTIRMA GÜNLÜKÇÜSÜ: dar pencerede her cmp/test yazmaç operandlarıyla
    CMP_LO = int(os.environ.get('V373_CMPLO', '0'))
    CMP_HI = int(os.environ.get('V373_CMPHI', '0'))
    # V402: REGRING — penceredeki TÜM talimatlar tam yazmaçlarla (cmp-DIŞI verdict
    # desenleri için: sub/test/bellek-karşılaştırma/sentinel — SING verdict avı)
    RR_LO = int(os.environ.get('V373_RRLO', '0'))
    RR_HI = int(os.environ.get('V373_RRHI', '0'))
    RR_MAX = int(os.environ.get('V373_RRMAX', '400000'))
    # VERDICT-FORCE: penceredeki cmp/test'leri atla + ZF=1 (eşit) yaz
    ZF_LO = int(os.environ.get('V373_ZFLO', '0'))
    ZF_HI = int(os.environ.get('V373_ZFHI', '0'))
    # V374: PUSHFD-FORCE — penceredeki her pushfd/pushf ÖNCESI EFLAGS'a ZF=1/CF=0/SF=0 yaz
    # (talimat ATLANMAZ — itilen bayrak sözcüğü 'eşit' taşır; native akış ve veri bozulmaz)
    ZFPF = os.environ.get('V373_ZFPF', '0') == '1'
    # V374b: ZFACC — penceredeki 'add edx,<reg32>' vAdd'ları SONUÇ=0 ile çalıştır:
    # EDX=0 yaz + bayrakları 'sonuç sıfır' kur (ZF=1,CF=0,SF=0,OF=0,PF=1).
    # Gerçek geçişte H_i + E_i = 0 olduğundan akümülatör ÇÍFTLİK durumla birebir uyuşur.
    ZFACC = os.environ.get('V373_ZFACC', '0') == '1'
    # V374c: VADDLOG — penceredeki vAdd'ların işlenenlerini logla (zorlama YOK, saf gözlem)
    # [esi]=beklenen dword, [esi+4]=akümülatör → 9 checkpoint'in tam tablosu
    # KENDİ pencere env'leri (V373_ZFLO ile çakışmasın — zorlama açmasın!)
    VADDLOG = os.environ.get('V373_VADDLOG', '0') == '1'
    VL_LO = int(os.environ.get('V373_VLLO', '0')) or ZF_LO
    VL_HI = int(os.environ.get('V373_VLHI', '0')) or ZF_HI
    # V374: OEP avı olay beklemeden bu talimattan sonra başlar
    OEPFROM = int(os.environ.get('V373_OEPFROM', '0'))
    # V374: IAT bölgesi yazma günlüğü (import çözümleme avı)
    IATLOG = os.environ.get('V373_IATLOG', '0') == '1'
    IAT_VA = 0x105CD000 if 'mobware' in DLL.lower() else 0x10505000   # IAT sayfası
    # V374d: EIP-kancalı yazmaç günlükçüsü — V373_EIPLOG=0xAABBCC (tek EIP, her tetikte yaz)
    EIPLOG = int(os.environ.get('V373_EIPLOG', '0'), 16)
    EIPLOG_MAX = int(os.environ.get('V373_EIPLOGMAX', '5000'))
    # V375: çoklu-EIP yazmaç dökümü — V373_EIPS=0xaa,0xbb,... (+ V373_EIPSLO/HI pencere)
    EIPS = [int(v.strip(), 16) for v in os.environ.get('V373_EIPS', '').split(',') if v.strip()]
    EIPS_SET = set(EIPS)
    EIPS_LO = int(os.environ.get('V373_EIPSLO', '0'))
    EIPS_HI = int(os.environ.get('V373_EIPSHI', '0'))
    if EIPS:
        log_yaz(f"[V375] EIPS: {len(EIPS)} EIP kancalandı, pencere=[{EIPS_LO:,},{EIPS_HI:,}]")
    # V375: VERDICT-FORCE — cerrahi OK-yolu geçişi (dosya crack'i telafi)
    # VFORCE=a: xor ecx,ebx'den önce EBX ← VKEY (anahtar-diverjans hipotezi)
    # VFORCE=b: cmp'de ECX ← 0x5c454bb9 (w-patch'lenmiş hipotezi; ZF doğal 1)
    # Tetik koşulu: ESI/slot kimliği (handler çok kez çalışır — SADECE verdict anında!)
    # VFORCE=g: GENEL mod — VADDR'de VESI eşitken EBX ← VKEY (her DLL için)
    VFORCE = os.environ.get('V373_VFORCE', '')
    VKEY = int(os.environ.get('V373_VKEY', '0x79d9bb98'), 16)
    VSLOT = int(os.environ.get('V373_VSLOT', '0x10615b63'), 16)
    VADDR = int(os.environ.get('V373_VADDR', '0'), 16)
    VESI = int(os.environ.get('V373_VESI', '0'), 16)
    if VFORCE:
        log_yaz(f"[V375] VFORCE={VFORCE} VKEY=0x{VKEY:08x} VSLOT=0x{VSLOT:08x} "
                f"VADDR=0x{VADDR:08x} VESI=0x{VESI:08x} — cerrahi OK-yolu")
    # V378: MEMPATCH — talimat N'de bellek baytına XOR (anahtar-saptırma deneyi)
    # Format: V373_MEMPATCH=0xADDR:0xVAL@INSN  →  @INSN'de [ADDR] ^= VAL (tek bayt)
    MEMPATCH = os.environ.get('V373_MEMPATCH', '')
    MP = None
    if MEMPATCH:
        try:
            _bolum = MEMPATCH.split('@')
            _ad, _vl = _bolum[0].split(':')
            MP = {'addr': int(_ad, 16), 'val': int(_vl, 16), 'insn': int(_bolum[1]),
                  'done': False}
            log_yaz(f"[V378] MEMPATCH hazır: @#{MP['insn']:,} [0x{MP['addr']:08x}] ^= 0x{MP['val']:02x}")
        except Exception as e:
            log_yaz(f"[V378] MEMPATCH çözümleme hatası ({MEMPATCH!r}): {e}")
    # V378: REGPATCH — talimat N'de yazmaca XOR uygula (anahtar-düzeltme: doğal verdict geçişi)
    # Format: V373_REGPATCH=REG:0xVAL@INSN  →  @INSN'de REG ^= VAL (bir kez)
    REGPATCH = os.environ.get('V373_REGPATCH', '')
    RP = None
    if REGPATCH:
        try:
            _b = REGPATCH.split('@')
            _rg, _rv = _b[0].split(':')
            RP = {'reg': _rg.strip().upper(), 'val': int(_rv, 16), 'insn': int(_b[1]),
                  'done': False}
            log_yaz(f"[V378] REGPATCH hazır: @#{RP['insn']:,} {RP['reg']} ^= 0x{RP['val']:08x}")
        except Exception as e:
            log_yaz(f"[V378] REGPATCH çözümleme hatası ({REGPATCH!r}): {e}")
    # V378c: MODREAD — sahte-modül bölgesi (0x75000000-0x7A000000) okumaları:
    # ihracat-tablosu yürüyüşleri (import çözümleme mekaniği) görünür olur
    MODREAD = os.environ.get('V373_MODREAD', '0') == '1'
    V3['mod_reads'] = []
    if MODREAD:
        log_yaz("[V378] MODREAD: 0x75000000-0x7A000000 okumaları kaydediliyor (cap 150k)")
    # V378c: SHIMLOG — değeri stub-adresi olan yazmalar (çözümleme sonuç depoları)
    SHIMLOG = os.environ.get('V373_SHIMLOG', '0') == '1'
    V3['shim_yaz'] = []
    V3['shim_map_ters'] = {}
    if SHIMLOG:
        try:
            for _mn, _stubs in getattr(h, 'mod_stubs', {}).items():
                for _api, _adr in _stubs.items():
                    V3['shim_map_ters'][_adr] = (_mn, _api)
            log_yaz(f"[V378] SHIMLOG: {len(V3['shim_map_ters'])} stub adresi izlenecek (değer=yazma)")
        except Exception as e:
            log_yaz(f"[V378] SHIMLOG hazırlık hatası: {e}")
    # V375: KEYLOG — penceredeki EBX (rolling anahtar) değişimleri + rdtsc siteleri
    # Amaç: verdict anahtarının zehirlenme NOKTASINI bulmak.
    # Kayıt: (yazan_insn, yazan_EIP, yeni_EBX, ESI, EBP) — değişim SONRAKİ talimatta görünür,
    # bu yüzden 'kl_prev' (önceki talimat) yazan olarak kaydedilir.
    KEYLOG = os.environ.get('V373_KEYLOG', '0') == '1'
    KL_LO = int(os.environ.get('V373_KLLO', '0'))
    KL_HI = int(os.environ.get('V373_KLHI', '0'))
    V3['keylog'] = []
    V3['kl_last'] = None
    V3['kl_prev'] = (0, 0)
    V3['rdtsc_log'] = []
    if KEYLOG:
        log_yaz(f"[V375] KEYLOG: EBX zinciri [{KL_LO:,},{KL_HI:,}] + rdtsc siteleri")
    # V374e: DEĞER-İZLEME — bu değerler herhangi bir yazmaçta göründüğünde kaydet (ilk N)
    VALWATCH = [int(v, 16) for v in os.environ.get('V373_VALWATCH', '').split(',') if v.strip()]
    VALWATCH_MAX = int(os.environ.get('V373_VALWATCHMAX', '40'))
    # CERRAHİ MOD: sadece beklenen sabit taşıyan cmp/test'ler zorlanır
    ZF_EXPECT = set()
    for _v in os.environ.get('V373_ZFEXPECT', '').split(','):
        if _v.strip():
            ZF_EXPECT.add(int(_v.strip(), 16) & 0xFFFFFFFF)
    # blob bölgesi (DLL'ye göre) — okuma sırası örnekleme
    BLOB_LO = 0x10550000 if 'mobware' in DLL.lower() else 0x10506000
    BLOB_HI = 0x10c01000 if 'mobware' in DLL.lower() else 0x10bf7000

    # SYNC çözümle: "src,dst@insn"
    SYNC_LIST = []
    for cfg in SYNC_CFG:
        if not cfg:
            continue
        try:
            src_s, dst_s, insn_s = cfg.replace('@', ',').split(',')
            SYNC_LIST.append((int(insn_s), int(src_s, 16), int(dst_s, 16), cfg))
            log_yaz(f"[V373] SYNC kayıtlı: [0x{int(dst_s,16):08x}] = [0x{int(src_s,16):08x}] @insn#{int(insn_s):,}")
        except Exception as e:
            log_yaz(f"[V373] SYNC çözümleme hatası ({cfg!r}): {e}")

    # V392: PATCH — "addr:value@insn" (SABİT yazma + TB önbellek temizliği).
    # SYNC'in bellek-kaynaklı kardeşi: hesaplanan değerin bellekte kopyası yoksa
    # (SING app-check cmp edx,imm32 gibi) kod içi imm32'yi doğrudan yamalar.
    PATCH_LIST = []
    for _pcfg in (os.environ.get('V373_PATCH', ''), os.environ.get('V373_PATCH2', ''),
                  os.environ.get('V373_PATCH3', ''), os.environ.get('V373_PATCH4', '')):
        if not _pcfg:
            continue
        try:
            _pa, _rest = _pcfg.split(':')
            _pv, _pi = _rest.split('@')
            PATCH_LIST.append((int(_pi), int(_pa, 16), int(_pv, 16), _pcfg))
            log_yaz(f"[V392] PATCH kayıtlı: [0x{int(_pa,16):08x}] = 0x{int(_pv,16):08x} "
                    f"@insn#{int(_pi):,}")
        except Exception as _pe:
            log_yaz(f"[V392] PATCH çözümleme hatası ({_pcfg!r}): {_pe}")

    def v3_olay(uc, tipi, metin=''):
        """MESAJ OLAYI — 'File corrupted' anı. Tam saha dökümü."""
        if V3['olay_oldu']:
            return
        V3['olay_oldu'] = True
        V3['olay_insn'] = h.insn
        V3['olay_tipi'] = tipi
        V3['olay_metin'] = metin
        r = {k: uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k}'))
             for k in ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP', 'EIP']}
        try:
            stack16 = bytes(uc.mem_read(0x2f6000, 0x4000))
        except Exception:
            stack16 = b''
        with open(os.path.join(OUTDIR, f'{TAG}_olay_yigin.bin'), 'wb') as f:
            f.write(stack16)
        # ring → dök (son 120k talimat) — V388 RAWRING: disasm yerine ham (insn,addr)
        RAWRING = os.environ.get('V373_RAWRING', '0') == '1'
        with open(os.path.join(OUTDIR, f'{TAG}_olay_ring.txt'), 'w') as f:
            f.write(f"# OLAY: {tipi} insn={h.insn:,} metin={metin!r}\n")
            f.write(f"# regs: {r}\n")
            for n, a in list(V3['ring_eip'])[-120000:]:
                if RAWRING:
                    f.write(f"#{n} 0x{a:08x}\n")
                    continue
                try:
                    i2 = next(md32.disasm(bytes(uc.mem_read(a, 12)), a))
                    f.write(f"#{n} 0x{a:08x}: {i2.mnemonic} {i2.op_str}\n")
                except Exception:
                    f.write(f"#{n} 0x{a:08x}: ?\n")
        # yığın yazma geçmişi (TAM deque — V423-8 dersi: [-60000:] dilimleyicisi
        # 60.000 sınırını YAZRING env'inden bağımsız uyguluyordu; Y340 teşhisi
        # ("halka kapasitesi") yanlıştı — deque 800K'ydı, döküm kısılıyordu)
        with open(os.path.join(OUTDIR, f'{TAG}_olay_yazma.json'), 'w') as f:
            json.dump([(n, hex(a), s, hex(v & 0xFFFFFFFF), hex(e)) for n, a, s, v, e in list(V3['stack_wr'])], f)
        # V373: yığın OKUMA geçmişi (son 200k — karşılaştırma avı)
        with open(os.path.join(OUTDIR, f'{TAG}_olay_okuma.json'), 'w') as f:
            json.dump([(n, hex(a), hex(v & 0xFFFFFFFF), hex(e)) for n, a, v, e in list(V3['stack_rd'])], f)
        if V3['trace_fh'] is not None:
            V3['trace_fh'].close()
            V3['trace_fh'] = None
            log_yaz(f"[V373] TAM İZ kapatıldı (olay anı)")
        log_yaz(f"[V373] *** OLAY: {tipi} @insn#{h.insn:,} metin={metin[:80]!r} — "
                f"yığın+ring+yazma döküldü (EIP=0x{r['EIP']:08x} ESP=0x{r['ESP']:08x}) ***")

    def v3_snapshot(uc, n):
        try:
            V3['snapshots'][n] = bytes(uc.mem_read(0x2f6000, 0x2000))
        except Exception:
            pass

    def v3_karar_ani(uc, addr, value):
        """STRING İLK YAZMA = KARAR ANI. Ring kuyruğunun son 400 talimatını
        disasm ederek dök + yazmaçlar + tam yığın + son yığın okuma/yazmaları."""
        if V3.get('karar_ani_yapildi'):
            return
        V3['karar_ani_yapildi'] = True
        r = {k: uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k}'))
             for k in ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP', 'EIP']}
        ring_kuyruk = list(V3['ring_eip'])[-400:]
        with open(os.path.join(OUTDIR, f'{TAG}_karar_ani.txt'), 'w') as f:
            f.write(f"# KARAR ANI: [0x{addr:08x}] = 0x{value & 0xFFFFFFFF:08x} @insn#{h.insn:,}\n")
            f.write(f"# regs: {r}\n# --- son 400 talimat (ring) ---\n")
            for n, a in ring_kuyruk:
                try:
                    i2 = next(md32.disasm(bytes(uc.mem_read(a, 12)), a))
                    f.write(f"#{n} 0x{a:08x}: {i2.mnemonic} {i2.op_str}\n")
                except Exception:
                    f.write(f"#{n} 0x{a:08x}: ?\n")
        try:
            with open(os.path.join(OUTDIR, f'{TAG}_karar_yigin.bin'), 'wb') as f:
                f.write(bytes(uc.mem_read(0x2f6000, 0x4000)))
        except Exception:
            pass
        with open(os.path.join(OUTDIR, f'{TAG}_karar_okuma.json'), 'w') as f:
            json.dump([(n, hex(a), hex(v & 0xFFFFFFFF), hex(e)) for n, a, v, e in list(V3['stack_rd'])[-30000:]], f)
        # karar penceresi imaj okumaları (beklenen-hash adayları)
        with open(os.path.join(OUTDIR, f'{TAG}_vw_reads.json'), 'w') as f:
            json.dump([(n, hex(a), hex(v & 0xFFFFFFFF), hex(e)) for n, a, v, e in V3['vw_reads']], f)
        log_yaz(f"[V373] karar penceresi imaj okumaları: {len(V3['vw_reads']):,} kayıt → {TAG}_vw_reads.json")
        # V402: REGRING dökümü (olay anı — kısmi pencere; koşu-sonunda üzerine yazılır)
        if V3.get('regring'):
            with open(os.path.join(OUTDIR, f'{TAG}_regring.json'), 'w') as f:
                json.dump([(n, hex(a), s, list(r)) for n, a, s, r in V3['regring']], f)
            log_yaz(f"[V402] REGRING (olay): {len(V3['regring']):,} kayıt → {TAG}_regring.json")
        # karşılaştırma günlüğü
        if V3.get('cmp_log'):
            with open(os.path.join(OUTDIR, f'{TAG}_cmp_log.json'), 'w') as f:
                json.dump([(n, hex(a), s, r2) for n, a, s, r2 in V3['cmp_log']], f)
            log_yaz(f"[V373] cmp/test günlüğü: {len(V3['cmp_log']):,} kayıt → {TAG}_cmp_log.json")
        log_yaz(f"[V373] *** KARAR ANI: string ilk yazma [0x{addr:08x}] @insn#{h.insn:,} — "
                f"son 400 talimat + yığın + okumalar döküldü (EIP=0x{r['EIP']:08x}) ***")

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
        # V388: senaryo içi isim-yuvası + modül-okuma izleme (el-sıkışma sonrası)
        if HOST['aktif'] and HOST['anlik'] is not None:
            if 0x74000000 <= address < 0x7C000000:
                HOST['anlik']['mod_okuma'] += 1
            _ls = ISIM_SAYFA.get(address >> 12)
            if _ls:
                for (_lo, _hi, _ad) in _ls:
                    if _lo <= address < _hi:
                        HOST['anlik']['isim_okuma'].append((h.insn, hex(address), _ad))
                        break
        # V387: İMAJ-BÖLGESİ KAYIT-DÜZEYİ OKUMA — motor img_read modelinin canlı karşıtı
        # (UC_HOOK_MEM_READ talimat-fetch'te tetiklenmez → yalnız VERİ okumaları;
        #  motor tarafında da fetch'ler img_read_kur'dan geçer, mem_read'a girmez)
        # HIZ: değer/eip burada ALINMAZ (14.5M okuma × uc.mem_read+reg_read ≈ 45 sn) —
        # imaj bölgesine koşu boyunca TEK YAZMA YOK (sayfa_yazma=0, v378k/l) ⟹ değerler
        # sabit; koşu sonunda TEK toplu okumadan doldurulur (doğrulama: 0 yazılan sayfa).
        if V3['img_rd'] is not None and BASE <= address < BASE + 0xC100000:
            _irr = V3['img_rd']
            if (_irr['lo'] <= 0 or _irr['lo'] <= address < _irr['hi']) \
                    and (not _irr['sz'] or size == _irr['sz']):
                _irr['n'].append(h.insn)
                _irr['a'].append(address)
                _irr['s'].append(size)
                if len(_irr['n']) > _irr['max'] + 262144:
                    del _irr['n'][:262144]
                    del _irr['a'][:262144]
                    del _irr['s'][:262144]
        # V399: ikinci img-ring (aynı kanca, ayrı filtre — eip'li)
        if V3['img_rd2'] is not None and BASE <= address < BASE + 0xC100000:
            _irr2 = V3['img_rd2']
            if _irr2['lo'] <= 0 or _irr2['lo'] <= address < _irr2['hi']:
                _irr2['n'].append(h.insn)
                _irr2['a'].append(address)
                _irr2['s'].append(size)
                _irr2['e'].append(uc.reg_read(UC_X86_REG_EIP))
                if len(_irr2['n']) > _irr2['max'] + 262144:
                    del _irr2['n'][:262144]
                    del _irr2['a'][:262144]
                    del _irr2['s'][:262144]
                    del _irr2['e'][:262144]
        # V399b: SAYFA-HARİTA güncelle (tüm imaj okumaları — filtresiz)
        if V3.get('sayfa_harita') is not None and BASE <= address < BASE + 0xC100000:
            _pg = address & ~0xFFF
            _sh = V3['sayfa_harita'].get(_pg)
            if _sh is None:
                V3['sayfa_harita'][_pg] = [h.insn, h.insn, 1,
                                           uc.reg_read(UC_X86_REG_EIP),
                                           uc.reg_read(UC_X86_REG_EIP)]
            else:
                _sh[1] = h.insn
                _sh[2] += 1
                _sh[4] = uc.reg_read(UC_X86_REG_EIP)
        # V378c: MODREAD — sahte-modül bölgesi okumaları (ihracat yürüyüşleri)
        if MODREAD and 0x75000000 <= address < 0x7A000000 and len(V3['mod_reads']) < 150000:
            try:
                _mv = int.from_bytes(bytes(uc.mem_read(address, min(size, 4))), 'little')
            except Exception:
                _mv = -1
            V3['mod_reads'].append((h.insn, address, _mv, uc.reg_read(UC_X86_REG_EIP)))
        # V383: RETARD-OKU — retard0+1 bölgesi okumaları (runtime bayt kanıtı)
        if RETARDLOG and 0x10154000 <= address < 0x10C01000 and len(RETARD_OKU) < 800000:
            try:
                _rv = int.from_bytes(bytes(uc.mem_read(address, min(size, 4))), 'little')
            except Exception:
                _rv = -1
            RETARD_OKU.append((h.insn, address, size, _rv, uc.reg_read(UC_X86_REG_EIP)))
        # V376: KDF penceresi — imaj okumaları (şifreli isim baytları + SBOX erişimleri)
        if V3.get('kdf_lo') and V3['kdf_lo'] <= h.insn <= V3['kdf_hi'] \
           and BASE <= address < BASE + 0xC100000 and len(V3['kdf_reads']) < 400000:
            try:
                _kv = int.from_bytes(bytes(uc.mem_read(address, min(size, 4))), 'little')
            except Exception:
                _kv = -1
            V3['kdf_reads'].append((h.insn, address, _kv, uc.reg_read(UC_X86_REG_EIP)))
        # V373: KARAR PENCERESİ imaj okumaları — beklenen-hash blob'dan okunuyor!
        if STR_LO and W_LO <= h.insn <= W_HI and BASE <= address < BASE + 0xC100000 \
           and len(V3['vw_reads']) < 300000:
            try:
                _vv = int.from_bytes(bytes(uc.mem_read(address, min(size, 4))), 'little')
            except Exception:
                _vv = -1
            V3['vw_reads'].append((h.insn, address, _vv, uc.reg_read(UC_X86_REG_EIP)))
        # V396: OKU-PENCERE (adres aralığı, EIP'li — .UzA1 okuyucular)
        if OKP_LO and OKP_LO <= address < OKP_HI and len(V3['oku_pencere']) < OKP_MAX:
            try:
                _ov = int.from_bytes(bytes(uc.mem_read(address, min(size, 4))), 'little')
            except Exception:
                _ov = -1
            _eip_okp = uc.reg_read(UC_X86_REG_EIP)
            V3['oku_pencere'].append((h.insn, address, size, _ov, _eip_okp))
            # V407: OKPREG — pencere okumasının yazmaç anlık görüntüsü (CRC durumu)
            if OKPREG and len(V3['oku_pencere_reg']) < 200_000:
                V3['oku_pencere_reg'].append((h.insn, _eip_okp,
                    uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EBX),
                    uc.reg_read(UC_X86_REG_ECX), uc.reg_read(UC_X86_REG_EDX),
                    uc.reg_read(UC_X86_REG_ESI), uc.reg_read(UC_X86_REG_EDI),
                    uc.reg_read(UC_X86_REG_EBP), uc.reg_read(UC_X86_REG_ESP)))
            # V408: IZP — iz-pencere tetiği (EIP-filtreli; CRC fetch'i dışla)
            if IZP and _eip_okp not in IZP_EIP_DIS \
                    and (not IZP_FROM or IZP_FROM <= h.insn) \
                    and (not IZP_TOI or h.insn <= IZP_TOI) \
                    and len(V3['izp_iz']) < IZP_MAX:
                V3['izp_kalan'] = max(V3['izp_kalan'], IZP_N)
                V3['izp_tetik'].append((h.insn, address, size))
        # V407: CRCFETCH — EIP-eşleşmeli imaj-okuma kanalı (CRC fetch / tanımlayıcı yükü)
        if CRCFETCH_SET and BASE <= address < BASE + 0xC100000 \
                and len(V3['crc_fetch']) < 2_000_000 \
                and (not CRCFETCH_ILO or CRCFETCH_ILO <= h.insn) \
                and (not CRCFETCH_IHI or h.insn <= CRCFETCH_IHI):
            _eip_cf = uc.reg_read(UC_X86_REG_EIP)
            if _eip_cf in CRCFETCH_SET:
                try:
                    _cv = int.from_bytes(bytes(uc.mem_read(address, min(size, 4))), 'little')
                except Exception:
                    _cv = -1
                V3['crc_fetch'].append((h.insn, _eip_cf, address, size, _cv,
                    uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EBX),
                    uc.reg_read(UC_X86_REG_ECX), uc.reg_read(UC_X86_REG_EDX),
                    uc.reg_read(UC_X86_REG_ESI), uc.reg_read(UC_X86_REG_EDI),
                    uc.reg_read(UC_X86_REG_EBP)))
        # V373: yığın 4-bayt okuma kaydı (rolling — karşılaştırma avı)
        if 0x2f6000 <= address < 0x2f8000 and size == 4:
            try:
                _v = int.from_bytes(bytes(uc.mem_read(address, 4)), 'little')
            except Exception:
                _v = -1
            V3['stack_rd'].append((h.insn, address, _v, uc.reg_read(UC_X86_REG_EIP)))
        # V373: imaj sayfa-okuma sayaçları (TÜM koşu — pertürbasyon noktası seçimi için)
        if BASE <= address < BASE + 0xC100000:
            V3['page_reads'][address & ~0xFFF] += 1
            # blob okuma sırası örneği: her 64. sayfanın TÜM okuma anları
            if BLOB_LO <= address < BLOB_HI:
                pg = address & ~0xFFF
                if ((pg - BLOB_LO) >> 12) % 64 == 0:
                    l = V3['blob_ilk_okuma'].setdefault(pg, [])
                    if len(l) < 4100:
                        l.append(h.insn)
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
        # V407: CRCWRITE — EIP-eşleşmeli yazma kanalı (CRC sonuç deposu)
        if CRCWRITE_SET and len(V3['crc_write']) < 100_000:
            _eip_cw = uc.reg_read(UC_X86_REG_EIP)
            if _eip_cw in CRCWRITE_SET:
                V3['crc_write'].append((h.insn, _eip_cw, address, size,
                                        value & 0xFFFFFFFF,
                    uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EBX),
                    uc.reg_read(UC_X86_REG_ECX), uc.reg_read(UC_X86_REG_EDX),
                    uc.reg_read(UC_X86_REG_ESI), uc.reg_read(UC_X86_REG_EDI),
                    uc.reg_read(UC_X86_REG_EBP)))
        # V405: TRACEDUMP — senaryo izi: yazmalar (değer + boyut)
        try:
            _trw = HOST['trace'] if HOST.get('aktif') else None
            if _trw is not None and _trw['on'] and len(_trw['wr']) < 300000:
                _trw['wr'].append((h.insn, address, size, value & 0xFFFFFFFF))
        except Exception:
            pass
        # V396: YAZ-PENCERE (insn aralığı, adres sınırsız)
        if YAZP_LO and YAZP_LO <= h.insn <= YAZP_HI and len(V3['yaz_pencere']) < 2_000_000:
            V3['yaz_pencere'].append((h.insn, address, size, value & 0xFFFFFFFF,
                                      uc.reg_read(UC_X86_REG_EIP)))
        # V396: HEAP-RING (imaj + yığın dışı)
        _hw = V3['heap_wr']
        if _hw is not None and not (BASE <= address < BASE + 0xC100000) \
           and not (0x2f6000 <= address < 0x2f8000) and len(_hw['n']) < _hw['max']:
            _hw['n'].append(h.insn); _hw['a'].append(address); _hw['s'].append(size)
            _hw['v'].append(value & 0xFFFFFFFF); _hw['e'].append(uc.reg_read(UC_X86_REG_EIP))
        # V378c: SHIMLOG — değeri stub-adresi olan yazma (çözümleme depoları)
        if SHIMLOG and size == 4 and (value & 0xFFFFFFFF) in V3['shim_map_ters'] \
           and len(V3['shim_yaz']) < 30000:
            V3['shim_yaz'].append((h.insn, address, value & 0xFFFFFFFF,
                                   uc.reg_read(UC_X86_REG_EIP)))
        # V373: yığın yazma kaydı (tüm koşu, rolling) + imaj sayfa-yazma sayacı
        if 0x2f6000 <= address < 0x2f8000:
            V3['stack_wr'].append((h.insn, address, size, value, uc.reg_read(UC_X86_REG_EIP)))
        # V373: KARAR ANI — string bölgesine ilk yazma (pencere içinde)
        if STR_LO and STR_LO <= address < STR_HI and W_LO <= h.insn <= W_HI:
            v3_karar_ani(uc, address, value)
        if BASE <= address < BASE + 0xC100000:
            V3['page_writes'][address & ~0xFFF] += 1
        # V383: retard1 bölgesi yazmaları — C(-106) runtime baytlarını çözmek için
        if RETARDLOG and 0x10550000 <= address < 0x10C01000 and len(RETARD_YAZ) < 3_000_000:
            RETARD_YAZ.append((h.insn, address, size, value & ((1 << (8 * size)) - 1),
                               uc.reg_read(UC_X86_REG_EIP)))
        # V374: IAT bölgesi yazmaları — import çözümleme (değer = çözülen API/shim adresi)
        if IATLOG and IAT_VA <= address < IAT_VA + 0x2000 and len(V3.setdefault('iat_yaz', [])) < 4000:
            V3['iat_yaz'].append((h.insn, address, size, value & 0xFFFFFFFF,
                                  uc.reg_read(UC_X86_REG_EIP)))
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
        # V388: senaryo modunda FETCH hatası = sayfayı eşle + içine jmp yaz
        # (TEST: reg_write(EIP)+return True FETCH'te ÇALIŞMAZ — UC_ERR_MAP;
        #  sayfa eşle + jmp rel32 yaz + return True ÇALIŞIR)
        if HOST['aktif']:
            if access in (UC_MEM_FETCH_UNMAPPED, UC_MEM_FETCH_PROT):
                eip = uc.reg_read(UC_X86_REG_EIP)
                hedef = None
                if eip in getattr(h, 'iat_ters', {}):
                    slot = h.iat_ters[eip]
                    deger, dll, fname = h.iat_dosya[slot]
                    hedef = h._make_shim(dll, fname)
                    uc.mem_write(slot, struct.pack('<I', hedef))
                    log_yaz(f"[V388][IAT-TEMBEL] senaryo FETCH: {dll}!{fname} → shim 0x{hedef:08x}")
                if hedef is None:
                    hedef = HOST['sayfa'][0]     # mini-host sayfa-başı = senaryo-son işaretçisi
                pg = address & ~0xFFF
                try:
                    uc.mem_map(pg, 0x1000)
                    HOST['harita'].append(pg)
                except Exception:
                    pass
                try:
                    rel = (hedef - (address + 5)) & 0xFFFFFFFF
                    uc.mem_write(address, b'\xE9' + struct.pack('<I', rel))
                    log_yaz(f"[V388] senaryo FETCH-hatası 0x{address:08x} → jmp 0x{hedef:08x} "
                            f"(senaryo{' sonlanıyor' if hedef == HOST['sayfa'][0] else ' IAT-shim'})")
                except Exception as _e:
                    log_yaz(f"[V388] jmp yazma hatası: {_e} — emu durduruluyor")
                    uc.emu_stop()
                return True
            # veri hatası: sayfayı BİZ eşleyelim (izlenebilir — senaryo sonunda kaldırılır)
            # akış butce/süre korumasıyla sınırlı kalır
            pg = address & ~0xFFF
            try:
                uc.mem_map(pg, 0x1000)
                HOST['harita'].append(pg)
            except Exception:
                pass
            log_yaz(f"[V388] senaryo veri-hatası 0x{address:08x} (access={access}) — "
                    f"sayfa eşlendi (izlenebilir)")
            return True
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
    # V388 düzeltmesi: kanca bağlı-metodu yakalar — ATTRIBUTE ataması yetmez!
    # (eski IAT-TEMBEL FETCH kodu bu yüzden hiç tetiklenmemişti — ölü koddu)
    try:
        h.uc.hook_del(h.hook_mem)
    except Exception:
        pass
    h.hook_mem = h.uc.hook_add(UC_HOOK_MEM_INVALID, mem_invalid)

    # --- sysenter + int kancaları ---
    if exc_acik:
        def sysenter_cb(uc, ud):
            eng.on_sysenter(uc)
            return True
        h.uc.hook_add(UC_HOOK_INSN, sysenter_cb, None, 1, 0, UC_X86_INS_SYSENTER)

        def intr_cb(uc, intno, ud):
            eng.on_intr(uc, intno)
        h.uc.hook_add(UC_HOOK_INTR, intr_cb)

    # ---------- V373: OLAY KANCALARI (HardError + MessageBox) ----------
    # 1) NtRaiseHardError sysenter'ı → olay (Singularity yolu)
    for _ssn, (_isim, _argc, _impl) in list(eng.ssn_meta.items()):
        if _isim.lower() in ('ntraiseharderror', 'zwraiseharderror') and _ssn in eng.nt_impl:
            _orig_impl = eng.nt_impl[_ssn]

            def _hard_sarmal(a, _orig=_orig_impl):
                if not V3['olay_oldu'] and len(a) >= 1 and (a[0] & 0xFFFFFFFF) == 0x50000018:
                    metin = ''
                    try:
                        # params + mask ile string'leri çöz (v372 on_sysenter formatı)
                        if len(a) > 3 and a[3]:
                            for _bit in range(4):
                                if len(a) > 2 and a[2] & (1 << _bit):
                                    _us = eng._rd(a[3] + _bit * 4)
                                    _ln = eng._rd(_us, 2)
                                    _buf = eng._rd(_us + 4)
                                    if _ln and 0x1000 < _buf < 0xF0000000 and _ln < 512:
                                        metin += bytes(eng.uc.mem_read(_buf, _ln)).decode('utf-16-le', 'replace') + ' | '
                                        V3['olay_buf'].append((h.insn, _bit, _us, _ln, _buf))
                    except Exception:
                        pass
                    v3_olay(eng.uc, 'NtRaiseHardError(0x50000018)', metin)
                return _orig(a)
            eng.nt_impl[_ssn] = _hard_sarmal
            log_yaz(f"[V373] HardError olay kancası kuruldu (SSN={_ssn:#x})")
            break

    # 2) MessageBoxW/A shim çağrısı → olay (mobware yolu)
    _orig_disp2 = h._dispatch_api
    V3['api_insn'] = []      # V375: (insn, fname, args, ret) — TÜM API çağrıları
    # V376: NAMELOG — isim taşıyan API çağrılarının string dökümü (isim-KDF avı)
    V3['namelog'] = os.environ.get('V376_NAMELOG', '0') == '1'
    V3['namelog_kayit'] = []
    # V376: KDF penceresi — imaj okuma kaydı (şifreli isim baytları avı)
    V3['kdf_lo'] = int(os.environ.get('V376_KLO', '0'))
    V3['kdf_hi'] = int(os.environ.get('V376_KHI', '0'))
    V3['kdf_reads'] = []
    if V3['kdf_lo']:
        log_yaz(f"[V376] KDF penceresi [{V3['kdf_lo']:,},{V3['kdf_hi']:,}] — imaj okumaları kaydediliyor")
    # V376: PIVOT — verilen talimat noktasında yürütmeyi PIVOT_EIP'e yönlendir
    # (bölümler deşifre olduktan SONRA uygulama fonksiyonunu yapay çağır!)
    V3['pivot_eip'] = int(os.environ.get('V376_PIVOT_EIP', '0'), 16)
    V3['pivot_at'] = int(os.environ.get('V376_PIVOT_AT', '0'))
    V3['pivot_yapildi'] = False
    V3['pivot_sonuc'] = None
    V3['PIVOT_SENTINEL'] = 0x0DEF0DEF
    if V3['pivot_eip']:
        log_yaz(f"[V376] PIVOT: @#{V3['pivot_at']:,} EIP←0x{V3['pivot_eip']:08x} "
                f"(yapay çağrı — dönüşte EAX yakalanır)")
    if V3['namelog']:
        log_yaz("[V376] NAMELOG açık — modül/API isim string'leri çağrı anında dökülecek")

    def disp2(uc, addr):
        ent = h.shim_map.get(addr)
        if ent and not V3['olay_oldu'] and ent[0].lower() in (
                'messageboxw', 'messageboxa', 'messageboxtimeoutw', 'messageboxtimeouta'):
            try:
                esp = uc.reg_read(UC_X86_REG_ESP)
                _args = [struct.unpack('<I', uc.mem_read(esp + 4 + i * 4, 4))[0] for i in range(4)]
                _genis = ent[0].lower().endswith('w')
                metin = ''
                if 0x1000 < _args[1] < 0xF0000000:
                    if _genis:
                        _raw = bytes(uc.mem_read(_args[1], 512))
                        metin = _raw.decode('utf-16-le', 'replace').split('\x00')[0]
                    else:
                        _raw = bytes(uc.mem_read(_args[1], 512))
                        metin = _raw.decode('latin-1', 'replace').split('\x00')[0]
                v3_olay(uc, ent[0], metin)
            except Exception:
                v3_olay(uc, ent[0], '(metin okunamadı)')
        # V375: API çağrısı insn kaydı (dönüş DEĞERİ ile — retv sonrası yakalanamaz,
        # bu yüzden argümanlar + çağrı anı; dönüş için api_log'a güven)
        if ent and len(V3['api_insn']) < 3000:
            try:
                esp = uc.reg_read(UC_X86_REG_ESP)
                _na = _argc_for(ent[0].lower())
                _args = [struct.unpack('<I', uc.mem_read(esp + 4 + i * 4, 4))[0] for i in range(_na)]
            except Exception:
                _args = []
            V3['api_insn'].append((h.insn, ent[0], ent[1], _args))
            # V376: NAMELOG — isim taşıyan API'lerde arg string'lerini BELLEKTEN dök
            # (KDF'in stack'e çözülmüş modül/API isimleri = şifreli isim tablosunun açık metni!)
            if V3.get('namelog') and ent[0].lower() in (
                    'getmodulehandlea', 'getmodulehandlew', 'loadlibrarya', 'loadlibraryw',
                    'loadlibraryexa', 'loadlibraryexw', 'getprocaddress'):
                try:
                    _genis = ent[0].lower().endswith('w')
                    def _str_oku(p):
                        if not (0x1000 < p < 0xF0000000):
                            return None
                        _raw = bytes(uc.mem_read(p, 256))
                        if _genis:
                            s = _raw.decode('utf-16-le', 'replace').split('\x00')[0]
                        else:
                            s = _raw.decode('latin-1', 'replace').split('\x00')[0]
                        s = s[:128]
                        return s if s and all(31 < ord(c) < 127 for c in s) else None
                    s0 = _str_oku(_args[0]) if _args else None
                    s1 = _str_oku(_args[1]) if len(_args) > 1 else None
                    # V404: arg0 ham baytları (şifreli/çözülmemiş isim tamponu görünür olsun)
                    _hex0 = ''
                    if _args and 0x1000 < _args[0] < 0xF0000000:
                        try:
                            _hex0 = bytes(uc.mem_read(_args[0], 24)).hex()
                        except Exception:
                            _hex0 = '(okunamadi)'
                    esp_deger = uc.reg_read(UC_X86_REG_ESP)
                    # V405: FN1DUMP — senaryo içindeki çağrıda TAM 260-bayt arg0
                    # (fn1 isim-tamponu: çözülmüş isim + kuyruk) + senaryo atfı
                    _hex260 = ''
                    _hex260b = ''
                    _sen_ad = ''
                    if _args and 0x1000 < _args[0] < 0xF0000000 and HOST.get('aktif'):
                        try:
                            _hex260 = bytes(uc.mem_read(_args[0], 260)).hex()
                        except Exception:
                            _hex260 = ''
                        _sen_ad = (HOST['senaryolar'][HOST['idx']].get('ad', '')
                                   if 0 <= HOST['idx'] < len(HOST['senaryolar']) else '')
                    # V406: args[1] tamponu da dök (GPA: arg0=handle, arg1=isim!)
                    if len(_args) > 1 and 0x1000 < _args[1] < 0xF0000000 and HOST.get('aktif'):
                        try:
                            _hex260b = bytes(uc.mem_read(_args[1], 260)).hex()
                        except Exception:
                            _hex260b = ''
                    V3['namelog_kayit'].append((h.insn, ent[0], _args, s0, s1,
                                                esp_deger, _hex0, _hex260, _sen_ad, _hex260b))
                    log_yaz(f"[V376-NAME] #{h.insn:,} {ent[0]} s0={s0!r} s1={s1!r} "
                            f"arg0={_args[0]:#x} hex0={_hex0} sen={_sen_ad}" if _args else f"[V376-NAME] #{h.insn:,} {ent[0]}")
                except Exception as _e:
                    log_yaz(f"[V376-NAME] hata: {_e}")
        return _orig_disp2(uc, addr)
    h._dispatch_api = disp2

    # --- kod kancası: MAGIC + HG köprüsü + orijinal ---
    orig = h._on_code

    # ================= V388: MİNİ-HOST SÜRÜCÜSÜ =================
    # El-sıkışma (EIP=0x042bb869) yakalanır → sözleşme + tam anlık görüntü →
    # senaryo süpürmesi: her senaryo anlık görüntüden geri yüklenir, VIP'e
    # dispatch edilir, butce kadar talimat çalışır; isim-çözümleme olayları
    # (isim-yuvası okuma, modül-ihracat yürüyüşü, stub-yazma, API çağrısı)
    # insn-aralığıyla senaryoya atfedilir.
    V388_HOST = os.environ.get('V388_HOST', '0') == '1'
    V388_BUTCE = int(os.environ.get('V388_HOSTBUTCE', '80000'))
    V388_SURE = float(os.environ.get('V388_SURE', '4'))   # senaryo başına duvar-saati koruması (sn)
    _mh_env = os.environ.get('V373_MINIHOST', '')
    MH_ADDR = int(_mh_env, 16) if _mh_env else 0
    HOST = dict(aktif=False, basladi=False, bitti=False, idx=-1, insn=0,
                senaryolar=[], kayitlar=[], anlik=None, snapshot=None,
                sozlesme=None, eip_set=None, harita=[],
                sayfa=(MH_ADDR & ~0xFFF, (MH_ADDR & ~0xFFF) + 0x2000))
    ISIM_SAYFA = {}      # sayfa → [(lo, hi, ad), ...] — 521 isim yuvası
    if V388_HOST:
        try:
            # V407: V388_ISIMENV — envanter dosyası seçilebilir (SING koşuları için)
            _isim_yol = os.environ.get(
                'V388_ISIMENV', '/home/z/my-project/download/mob_isim_envanteri.json')
            _env = json.load(open(_isim_yol))
            for (_a, _bolum, _ad, _uz) in _env:
                _lo, _hi = int(_a, 16), int(_a, 16) + _uz
                ISIM_SAYFA.setdefault(_lo >> 12, []).append((_lo, _hi, _ad))
            log_yaz(f"[V388] isim envanteri ({os.path.basename(_isim_yol)}): "
                    f"{len(_env)} yuva / {len(ISIM_SAYFA)} sayfa izlemeye alındı")
        except Exception as _e:
            log_yaz(f"[V388] isim envanteri hatası: {_e}")
        try:
            _sen = json.load(open(os.environ.get(
                'V388_SENARYOLAR', '/home/z/my-project/scripts/v388_host_senaryolar.json')))
            HOST['senaryolar'] = ([dict(tip='devam', **s) for s in _sen.get('devam_adaylari', [])]
                                  + [dict(tip='giris', **s) for s in _sen.get('handler_girisleri', [])])
            log_yaz(f"[V388] MİNİ-HOST SÜRÜCÜSÜ: {len(HOST['senaryolar'])} senaryo · "
                    f"butce {V388_BUTCE:,} insn/senaryo · el-sıkışma 0x{MH_ADDR:08x}")
        except Exception as _e:
            log_yaz(f"[V388] senaryo yükleme hatası: {_e}")
            V388_HOST = False

    _REGMAP32 = {r: getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{r}')
                 for r in ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP', 'EIP']}

    def host_snapshot_al(uc):
        bol = [(b, bytes(uc.mem_read(b, s))) for (b, s) in bolgeler(h)]
        regs = {r: uc.reg_read(k) for r, k in _REGMAP32.items()}
        return (bol, regs, uc.reg_read(UC_X86_REG_EFLAGS))

    def host_geri_yukle(uc):
        bol, regs, efl = HOST['snapshot']
        for (b, data) in bol:
            try:
                uc.mem_write(b, data)
            except Exception:
                pass
        for r, k in _REGMAP32.items():
            uc.reg_write(k, regs[r])
        uc.reg_write(UC_X86_REG_EFLAGS, efl)

    def host_senaryo_baslat(uc, idx):
        host_geri_yukle(uc)
        s = HOST['senaryolar'][idx]
        vip = int(s['vip'], 16)
        # VIP eşlenmiş mi? (eslenmemiş aday = atla, kaydet)
        try:
            uc.mem_read(vip, 1)
        except Exception:
            kayit = dict(idx=idx, ad=s.get('ad'), tip=s.get('tip'), vip=s.get('vip'),
                         neden='eslenmemis-vip', insn=0, bas_insn=h.insn, son_insn=h.insn,
                         isim_okuma_say=0, isimler=[], mod_okuma=0, eip_cesit=0,
                         son_eip=s.get('vip'), son_ebx='-', son_esi='-')
            HOST['kayitlar'].append(kayit)
            log_yaz(f"[V388] ▶ senaryo {idx+1}/{len(HOST['senaryolar'])}: {s['ad']} "
                    f"VIP 0x{vip:08x} — EŞLENMEMİŞ, atlandı")
            host_rapor_yaz()
            if idx + 1 >= len(HOST['senaryolar']):
                HOST['bitti'] = True
                log_yaz("[V388] SÜPÜRME TAMAM (tümü atlandı)")
                uc.emu_stop()
            else:
                host_senaryo_baslat(uc, idx + 1)
            return
        if s['tip'] == 'devam':
            uc.reg_write(UC_X86_REG_EBX, int(s['anahtar_sonraki'], 16))
        # V403: senaryo-bazlı yazmaç override (eax/esi/edi/edx) — iş-listesi
        # işaretçisi senaryoları host-çağrı sözleşmesi varyantlarıyla sınanır
        for _r, _k in (('eax', UC_X86_REG_EAX), ('esi', UC_X86_REG_ESI),
                       ('edi', UC_X86_REG_EDI), ('edx', UC_X86_REG_EDX)):
            if s.get(_r):
                uc.reg_write(_k, int(s[_r], 16))
        # V405: push_ret — yapay-çağrı senaryoları: dönüş adresi olarak mini-host
        # sayfa-başını yığına it (fn1 RET'i → senaryo TEMİZ biter; null-gezinti yok)
        if s.get('push_ret'):
            _esp = uc.reg_read(UC_X86_REG_ESP) - 4
            uc.reg_write(UC_X86_REG_ESP, _esp)
            uc.mem_write(_esp, struct.pack('<I', HOST['sayfa'][0]))
        # V406: yaz — senaryo-başı adres←dword yazımları (sahte çağrı-çerçevesi:
        # GPA-thunk [ebp+0xc]=isim-işaretçisi gibi yığın-argümanlı sözleşmeler)
        for _ya, _yv in (s.get('yaz') or []):
            uc.mem_write(int(_ya, 16), struct.pack('<I', int(_yv, 16)))
        # V405: senaryo-bazlı butce override (fn1 süpürmesi kısa, fn2 uzun)
        try:
            HOST['butce'] = int(s.get('butce') or V388_BUTCE)
        except Exception:
            HOST['butce'] = V388_BUTCE
        # V405: TRACEDUMP — senaryo-bazlı iz (EIP dizisi + yazmalar + yazmaç örnekleri)
        HOST['trace'] = dict(eip=[], wr=[], regs=[], on=bool(s.get('trace'))) \
            if s.get('trace') else None
        # V406: ebp override (GPA-thunk gibi ebp-çerçeveli sözleşmeler; varsayılan vip)
        uc.reg_write(UC_X86_REG_EBP, int(s['ebp'], 16) if s.get('ebp') else vip)
        uc.reg_write(UC_X86_REG_EIP, vip)
        HOST.update(aktif=True, idx=idx, insn=0, eip_set=set(), harita=[],
                    anlik=dict(bas_insn=h.insn, bas_t=time.time(), isim_okuma=[],
                               mod_okuma=0, eip_ornek=[]))
        log_yaz(f"[V388] ▶ senaryo {idx+1}/{len(HOST['senaryolar'])}: {s['tip']} {s['ad']} "
                f"VIP 0x{vip:08x} @insn#{h.insn:,}")

    def host_rapor_yaz():
        try:
            _hs = HOST['sozlesme']['insn'] if HOST['sozlesme'] else 0
            json.dump(dict(sozlesme=HOST['sozlesme'], senaryolar=HOST['kayitlar'],
                           api_insn=[(n, f, d, [hex(x) for x in a])
                                     for (n, f, d, a) in V3['api_insn'] if n >= _hs],
                           shim_yaz=[(n, hex(a), hex(v), hex(e))
                                     for (n, a, v, e) in V3.get('shim_yaz', []) if n >= _hs],
                           mod_okuma=[(n, hex(a), v, hex(e))
                                      for (n, a, v, e) in V3.get('mod_reads', [])[:200000] if n >= _hs]),
                      open(os.path.join(OUTDIR, f'{TAG}_host_rapor.json'), 'w'), indent=1)
        except Exception as _e:
            log_yaz(f"[V388] host raporu yazma hatası: {_e}")

    def host_senaryo_bitir(uc, neden):
        a = HOST['anlik'] or {}
        s = HOST['senaryolar'][HOST['idx']] if HOST['idx'] >= 0 else {}
        # senaryo sırasında eşlenen hata sayfalarını geri kaldır (çapraz bulaşma olmasın)
        for pg in HOST.get('harita', []):
            try:
                uc.mem_unmap(pg, 0x1000)
            except Exception:
                pass
        HOST['harita'] = []
        # V405: TRACEDUMP — senaryo izini dosyala (artımlı: süreç ölürse iz kalır)
        _tr = HOST.get('trace')
        if _tr is not None and (_tr['eip'] or _tr['wr']):
            try:
                json.dump(dict(
                    ad=s.get('ad'), vip=s.get('vip'), insn=HOST['insn'],
                    eip=[(_n, hex(_a)) for (_n, _a) in _tr['eip']],
                    wr=[(_n, hex(_a), _sz, hex(_v)) for (_n, _a, _sz, _v) in _tr['wr']],
                    regs=[tuple(hex(_x) for _x in _r) for _r in _tr['regs']]),
                    open(os.path.join(OUTDIR, f'{TAG}_trace_{s.get("ad", HOST["idx"])}.json'), 'w'))
                log_yaz(f"[V405] TRACE yazildi ({s.get('ad')}): {len(_tr['eip']):,} eip "
                        f"· {len(_tr['wr']):,} yazma · {len(_tr['regs'])} yazmac-örnek")
            except Exception as _e:
                log_yaz(f"[V405] TRACE yazma hatasi: {_e}")
        kayit = dict(idx=HOST['idx'], ad=s.get('ad'), tip=s.get('tip'), vip=s.get('vip'),
                     neden=neden, insn=HOST['insn'], bas_insn=a.get('bas_insn'),
                     son_insn=h.insn,
                     isim_okuma_say=len(a.get('isim_okuma', [])),
                     isimler=sorted({x[2] for x in a.get('isim_okuma', [])})[:40],
                     mod_okuma=a.get('mod_okuma', 0),
                     eip_cesit=len(HOST['eip_set']) if HOST['eip_set'] else 0,
                     son_eip=hex(uc.reg_read(UC_X86_REG_EIP)),
                     son_ebx=hex(uc.reg_read(UC_X86_REG_EBX)),
                     son_esi=hex(uc.reg_read(UC_X86_REG_ESI)))
        HOST['kayitlar'].append(kayit)
        log_yaz(f"[V388] ■ bitti: {s.get('ad')} · {neden} · {HOST['insn']:,} insn · "
                f"isim-oku {kayit['isim_okuma_say']} · mod-oku {kayit['mod_okuma']} · "
                f"EIP çeşit {kayit['eip_cesit']}")
        # V404: EIPDUMP — senaryonun tekil EIP kümesini dosyaya dök
        if os.environ.get('V404_EIPDUMP', '0') == '1' and HOST['eip_set']:
            try:
                _mevcut = {}
                _yol = os.path.join(OUTDIR, f'{TAG}_host_eips.json')
                if os.path.exists(_yol):
                    _mevcut = json.load(open(_yol))
                _mevcut[s.get('ad', str(HOST['idx']))] = dict(
                    vip=s.get('vip'), insn=HOST['insn'], adet=len(HOST['eip_set']),
                    eipler=sorted(hex(e) for e in HOST['eip_set']))
                json.dump(_mevcut, open(_yol, 'w'), indent=1)
            except Exception as _e:
                log_yaz(f"[V404] EIPDUMP hatasi: {_e}")
        host_rapor_yaz()          # artımlı — süreç ölürse veri kalır
        HOST['aktif'] = False
        if HOST['idx'] + 1 >= len(HOST['senaryolar']):
            HOST['bitti'] = True
            log_yaz(f"[V388] SÜPÜRME TAMAM: {len(HOST['kayitlar'])} senaryo — durduruluyor")
            uc.emu_stop()
        else:
            host_senaryo_baslat(uc, HOST['idx'] + 1)

    # V429: REGPIN ayrıştırma (kanca gövdesinden önce — boş sözlük = etkisiz)
    # biçim: 'REG@insn=0xDEGER[,REG@insn=0xDEGER]' — ilgili talimat yürütülmeden
    # yazmaca deger yazılır (ampirik üretici-F örnekleme kanalı — V429-2).
    REGPIN_KALAN = {}
    for _par in os.environ.get('V373_REGPIN', '').split(','):
        if '@' in _par and '=' in _par:
            _r, _geri = _par.split('@', 1)
            _n, _v = _geri.split('=', 1)
            REGPIN_KALAN[(_r.strip().upper(), int(_n))] = int(_v, 0)
    _REGPIN_UC = {}

    def cb(uc, addr, size, ud):
        # V429: REGPIN — ilgili talimat yürütülmeden yazmaca deger yaz
        if REGPIN_KALAN:
            _anahtar = ('EAX', h.insn)
            if _anahtar in REGPIN_KALAN:
                _v = REGPIN_KALAN.pop(_anahtar)
                uc.reg_write(UC_X86_REG_EAX, _v)
                log_yaz(f"[V429-REGPIN] #{h.insn:,} 0x{addr:08x}: EAX←0x{_v:08x}")
            _anahtar = ('ECX', h.insn)
            if _anahtar in REGPIN_KALAN:
                _v = REGPIN_KALAN.pop(_anahtar)
                uc.reg_write(UC_X86_REG_ECX, _v)
                log_yaz(f"[V429-REGPIN] #{h.insn:,} 0x{addr:08x}: ECX←0x{_v:08x}")
        iz['ring'].append((h.insn, addr))
        if len(iz['ring']) > 400:
            iz['ring'].pop(0)
        # ---- V388: mini-host sürücüsü ----
        if V388_HOST and not HOST['bitti']:
            if not HOST['basladi'] and addr == MH_ADDR:
                regs = {r: uc.reg_read(k) for r, k in _REGMAP32.items() if r != 'EIP'}
                try:
                    _top = struct.unpack('<IIII', bytes(uc.mem_read(regs['ESP'], 16)))
                except Exception:
                    _top = (0, 0, 0, 0)
                HOST['sozlesme'] = dict(insn=h.insn, **{k: hex(v) for k, v in regs.items()},
                                        yigin=[hex(x) for x in _top])
                # V404: WLDUMP — el-sıkıŞma anında iş-listesi + yığın dökümü
                if os.environ.get('V404_WLDUMP', '0') == '1':
                    try:
                        _wl = {}
                        _edi = regs['EDI']
                        for _k in range(24):
                            _wl[f'[EDI+{_k*4}]'] = hex(struct.unpack('<I', bytes(uc.mem_read(_edi + _k * 4, 4)))[0])
                        _st = {}
                        for _k in range(24):
                            _st[f'[ESP+{_k*4}]'] = hex(struct.unpack('<I', bytes(uc.mem_read(regs['ESP'] + _k * 4, 4)))[0])
                        _kasab = _edi & ~0xF
                        _kasa = [hex(struct.unpack('<I', bytes(uc.mem_read(a, 4)))[0])
                                 for a in range(_kasab - 0x40, _kasab + 0x100, 4)]
                        json.dump(dict(edi=hex(_edi), esp=hex(regs['ESP']), islistesi=_wl,
                                       yigin=_st, kasa=_kasa),
                                  open(os.path.join(OUTDIR, f'{TAG}_host_wl.json'), 'w'), indent=1)
                        log_yaz(f"[V404] WLDUMP yazildi: {TAG}_host_wl.json (EDI=0x{_edi:08x})")
                    except Exception as _e:
                        log_yaz(f"[V404] WLDUMP hatasi: {_e}")
                HOST['snapshot'] = host_snapshot_al(uc)
                HOST['basladi'] = True
                log_yaz(f"[V388] ★ EL-SIKIŞMA YAKALANDI @insn#{h.insn:,}: "
                        + ' '.join(f'{k}={v:#010x}' for k, v in regs.items())
                        + f" · [ESP]=[{' '.join(hex(x) for x in _top[:2])}] — anlık görüntü alındı")
                host_senaryo_baslat(uc, 0)
                return
            if HOST['aktif']:
                pg0, pg1 = HOST['sayfa']
                if pg0 <= addr < pg1:
                    host_senaryo_bitir(uc, f'minihost-donus-0x{addr:08x}')
                    return
                HOST['insn'] += 1
                if HOST['eip_set'] is not None:
                    HOST['eip_set'].add(addr)
                # V405: TRACEDUMP — EIP dizisi + her 64 talimatta yazmaç örneği
                _tr = HOST.get('trace')
                if _tr is not None and _tr['on']:
                    if len(_tr['eip']) < 250000:
                        _tr['eip'].append((HOST['insn'], addr))
                    if HOST['insn'] % 64 == 0 and len(_tr['regs']) < 4000:
                        _tr['regs'].append((HOST['insn'],) + tuple(
                            uc.reg_read(_REGMAP32[_r]) for _r in
                            ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP')))
                if HOST['insn'] >= HOST.get('butce', V388_BUTCE) \
                   or (time.time() - HOST['anlik']['bas_t']) > V388_SURE:
                    host_senaryo_bitir(uc, 'butce' if HOST['insn'] >= HOST.get('butce', V388_BUTCE) else 'sure')
                    return
        # V383: rdtsc-değer kancası (32-bit taraf) — önceki talimat rdtsc ise EAX/EDX yakala
        if IMGDUMP and h.insn in IMGDUMP and h.insn not in V3.get('imgdump_yapildi', set()):
            V3.setdefault('imgdump_yapildi', set()).add(h.insn)
            try:
                with open(os.path.join(OUTDIR, f'{TAG}_imgdump_{h.insn}.bin'), 'wb') as f:
                    f.write(bytes(uc.mem_read(BASE + 0x154000, 0xC01000 - 0x154000)))
                log_yaz(f"[V383] İMGDUMP @#{h.insn:,}: retard0+1 → {TAG}_imgdump_{h.insn}.bin")
            except Exception as _e:
                log_yaz(f"[V383] İMGDUMP hata: {_e}")
        # V401: TAM-İMAJ DÖKÜMÜ (sayfa-sayfa — eşlenmemiş sayfa atlanır, konumu 0xCC işaretle)
        if IMGDUMPFULL and h.insn in IMGDUMPFULL and h.insn not in V3.get('imgdf_yapildi', set()):
            V3.setdefault('imgdf_yapildi', set()).add(h.insn)
            _okunan = 0
            with open(os.path.join(OUTDIR, f'{TAG}_imgfull_{h.insn}.bin'), 'wb') as _f:
                for _pg in range(BASE, BASE + 0xC03000, 0x1000):
                    try:
                        _f.write(bytes(uc.mem_read(_pg, 0x1000)))
                        _okunan += 0x1000
                    except Exception:
                        _f.write(b'\xcc' * 0x1000)
            log_yaz(f"[V401] İMGDUMPFULL @#{h.insn:,}: {_okunan:,}/{0xC03000:,} bayt "
                    f"→ {TAG}_imgfull_{h.insn}.bin (0xCC=sayfa-eşlenmedi)")
        if TSCLOG:
            if RDTSC_BEKLE[0] is not None:
                RDTSC_DEGER.append(('m32', RDTSC_BEKLE[0], h.insn, addr,
                                    uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EDX)))
                RDTSC_BEKLE[0] = None
            if size == 2:
                try:
                    if bytes(uc.mem_read(addr, 2)) == b'\x0f\x31':
                        RDTSC_BEKLE[0] = h.insn
                except Exception:
                    pass
            if h.insn % 1_000_000 == 0 and (RDTSC_DEGER or RETARD_YAZ):
                # periyodik sigorta — süreç ölürse (timeout) veri kaybolmasın
                try:
                    json.dump(RDTSC_DEGER, open(os.path.join(OUTDIR, f'{TAG}_rdtsc_deger.json'), 'w'))
                    json.dump(RETARD_YAZ, open(os.path.join(OUTDIR, f'{TAG}_retard_yaz.json'), 'w'))
                except Exception:
                    pass
        # ---------- V376: PIVOT — yapay çağrı (uygulama fonksiyonu profili) ----------
        if V3['pivot_eip'] and not V3['pivot_yapildi'] and h.insn >= V3['pivot_at']:
            V3['pivot_yapildi'] = True
            esp_yeni = 0x2f7000
            uc.reg_write(UC_X86_REG_ESP, esp_yeni)
            uc.mem_write(esp_yeni, struct.pack('<I', V3['PIVOT_SENTINEL']))
            uc.reg_write(UC_X86_REG_EBP, esp_yeni + 0x800)
            for r in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                      UC_X86_REG_ESI, UC_X86_REG_EDI):
                uc.reg_write(r, 0)
            log_yaz(f"[V376] PIVOT ÇALIŞTI @#{h.insn:,}: EIP←0x{V3['pivot_eip']:08x} "
                    f"ESP=0x{esp_yeni:x} (sentinel 0x{V3['PIVOT_SENTINEL']:08x})")
            uc.reg_write(UC_X86_REG_EIP, V3['pivot_eip'])
            return
        if addr == V3['PIVOT_SENTINEL']:
            _eax = uc.reg_read(UC_X86_REG_EAX)
            V3['pivot_sonuc'] = (h.insn, _eax)
            log_yaz(f"[V376] PIVOT DÖNÜŞ @#{h.insn:,}: EAX=0x{_eax:08x} — emulasyon durduruldu")
            uc.emu_stop()
            return
        # ---------- V373: ring + snapshot + SYNC + OEP avı ----------
        if RINGEIP_ACIK:
            V3['ring_eip'].append((h.insn, addr))
        if TRACE_FROM and not V3['trace_aktif'] and h.insn >= TRACE_FROM:
            V3['trace_aktif'] = True
            V3['trace_fh'] = open(os.path.join(OUTDIR, f'{TAG}_tamiz.txt'), 'w', buffering=1 << 20)
            V3['trace_say'] = 0
            log_yaz(f"[V373] TAM İZ AÇIK @#{h.insn:,} → {TAG}_tamiz.txt")
        if V3['trace_aktif'] and V3['trace_fh'] is not None:
            if TRACE_REG:   # V397: yazmaçlı tam iz — 9 alan → analiz betiği değeri-yaralayıcı
                try:
                    V3['trace_fh'].write(
                        f"{h.insn} {addr:08x}"
                        f" {uc.reg_read(UC_X86_REG_EAX):08x} {uc.reg_read(UC_X86_REG_EBX):08x}"
                        f" {uc.reg_read(UC_X86_REG_ECX):08x} {uc.reg_read(UC_X86_REG_EDX):08x}"
                        f" {uc.reg_read(UC_X86_REG_ESI):08x} {uc.reg_read(UC_X86_REG_EDI):08x}"
                        f" {uc.reg_read(UC_X86_REG_ESP):08x} {uc.reg_read(UC_X86_REG_EBP):08x}\n")
                except Exception:
                    V3['trace_fh'].write(f"{h.insn} {addr:08x}\n")
            else:
                V3['trace_fh'].write(f"{h.insn} {addr:08x}\n")
            if TRACE_MAX:
                V3['trace_say'] = V3.get('trace_say', 0) + 1
                if V3['trace_say'] >= TRACE_MAX:
                    V3['trace_fh'].close()
                    V3['trace_fh'] = None
                    log_yaz(f"[V383] TAM İZ KAPANDI: {TRACE_MAX} satır (#{h.insn:,})")
        if h.insn >= V3['snap_sonraki']:
            v3_snapshot(uc, V3['snap_sonraki'])
            V3['snap_sonraki'] += SNAPSTEP
            # V374: sigorta — her 5M talimatta kısa durum dosyası (timeout olursa veri kalır)
            if h.insn % 5_000_000 < SNAPSTEP:
                try:
                    json.dump(dict(insn=h.insn, zfpf=V3.get('zfpf_sayac', 0),
                                   zfacc=V3.get('zfacc_sayac', 0),
                                   oep=V3['text_eip'][:20],
                                   iat_yaz=V3.get('iat_yaz', [])[-200:],
                                   olay=V3['olay_tipi']),
                              open(os.path.join(OUTDIR, f'{TAG}_canli.json'), 'w'))
                except Exception:
                    pass
        for _insn, _src, _dst, _cfg in SYNC_LIST:
            if h.insn >= _insn and _insn not in V3['sync_yapildi']:
                V3['sync_yapildi'].add(_insn)
                try:
                    _v = int.from_bytes(bytes(uc.mem_read(_src, 4)), 'little')
                    uc.mem_write(_dst, struct.pack('<I', _v))
                    log_yaz(f"[V373] SYNC UYGULANDI @#{h.insn:,}: [0x{_dst:08x}] = 0x{_v:08x} "
                            f"(kaynak 0x{_src:08x}, cfg={_cfg})")
                except Exception as e:
                    log_yaz(f"[V373] SYNC HATA: {e}")
        # V392: SABİT PATCH — kod/veri adresine dword yaz + ilgili sayfanın
        # Unicorn TB önbelleğini temizle (öz-değiştiren kod güvenliği için).
        if PATCH_LIST and h.insn >= PATCH_LIST[0][0]:
            for _pinsn, _padr, _pdeg, _pcfg in PATCH_LIST:
                if h.insn >= _pinsn and (_pinsn, _padr) not in V3['patch_yapildi']:
                    V3['patch_yapildi'].add((_pinsn, _padr))
                    try:
                        uc.mem_write(_padr, struct.pack('<I', _pdeg))
                        try:
                            _pg = _padr & ~0xFFF
                            uc.ctl_remove_cache(_pg, _pg + 0x1000)
                        except Exception:
                            try:
                                uc.ctl_flush_tb()
                            except Exception:
                                pass
                        log_yaz(f"[V392] PATCH UYGULANDI @#{h.insn:,}: [0x{_padr:08x}] = "
                                f"0x{_pdeg:08x} (TB temizlendi, cfg={_pcfg})")
                    except Exception as _pe2:
                        log_yaz(f"[V392] PATCH HATA: {_pe2}")
        if (V3['olay_oldu'] or (OEPFROM and h.insn >= OEPFROM)) and len(V3['text_eip']) < 400:
            _r = addr - BASE
            for _n, _lo, _hi in SECS[:3]:          # .text/.rdata/.data = OEP bölgesi
                if _lo <= _r < _hi:
                    V3['text_eip'].append((h.insn, addr))
                    if len(V3['text_eip']) == 1:
                        log_yaz(f"[V373] *** OEP ADAYI: 0x{addr:08x} (RVA 0x{_r:06x}) "
                                f"@insn#{h.insn:,} — olay sonrası İLK .text kodu! ***")
                    break
        # V408: IZP — iz-pencere kaydı (tetikten sonraki N talimat, tam yazmaçlar)
        if IZP and V3['izp_kalan'] > 0 and len(V3['izp_iz']) < IZP_MAX:
            V3['izp_kalan'] -= 1
            V3['izp_iz'].append((h.insn, addr,
                uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EBX),
                uc.reg_read(UC_X86_REG_ECX), uc.reg_read(UC_X86_REG_EDX),
                uc.reg_read(UC_X86_REG_ESI), uc.reg_read(UC_X86_REG_EDI),
                uc.reg_read(UC_X86_REG_EBP), uc.reg_read(UC_X86_REG_ESP)))
        # V374e: DEĞER-İZLEME — izlenen değer yazmaçlarda göründü mü? (ilk doğuş anı avı)
        if VALWATCH and len(V3.setdefault('valwatch', [])) < VALWATCH_MAX:
            _vw = {k: uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k}'))
                   for k in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP')}
            for _k, _v in _vw.items():
                if _v in VALWATCH:
                    V3['valwatch'].append((h.insn, addr, _k, _v))
                    if len(V3['valwatch']) <= 30:
                        log_yaz(f"[V374-VW] #{h.insn:,} 0x{addr:08x}: {_k}={_v:#010x} "
                                f"(kayıt #{len(V3['valwatch'])})")
                    break
        # V374d: EIP-kancalı yazmaç günlükçüsü (segment listesi vb.)
        if EIPLOG and addr == EIPLOG and len(V3.setdefault('eiplog', [])) < EIPLOG_MAX:
            V3['eiplog'].append((h.insn, addr,
                                 uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EBX),
                                 uc.reg_read(UC_X86_REG_ECX), uc.reg_read(UC_X86_REG_EDX),
                                 uc.reg_read(UC_X86_REG_ESI), uc.reg_read(UC_X86_REG_EDI),
                                 uc.reg_read(UC_X86_REG_EBP), uc.reg_read(UC_X86_REG_ESP)))
        # V375: çoklu-EIP yazmaç dökümü
        if EIPS_SET and addr in EIPS_SET and (not EIPS_LO or EIPS_LO <= h.insn <= EIPS_HI) \
                and len(V3.setdefault('eips_log', [])) < EIPLOG_MAX:
            V3['eips_log'].append((h.insn, addr,
                                   uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EBX),
                                   uc.reg_read(UC_X86_REG_ECX), uc.reg_read(UC_X86_REG_EDX),
                                   uc.reg_read(UC_X86_REG_ESI), uc.reg_read(UC_X86_REG_EDI),
                                   uc.reg_read(UC_X86_REG_EBP), uc.reg_read(UC_X86_REG_ESP)))
        # V375: KEYLOG — EBX değişimi tespiti (yazan = önceki talimat) + rdtsc sitesi
        if KEYLOG and KL_LO <= h.insn <= KL_HI:
            try:
                _ebx = uc.reg_read(UC_X86_REG_EBX)
                if _ebx != V3['kl_last']:
                    if V3['kl_last'] is not None:
                        V3['keylog'].append((V3['kl_prev'][0], V3['kl_prev'][1], _ebx,
                                             uc.reg_read(UC_X86_REG_ESI),
                                             uc.reg_read(UC_X86_REG_EBP)))
                    V3['kl_last'] = _ebx
                V3['kl_prev'] = (h.insn, addr)
                if size == 2:
                    _rb = bytes(uc.mem_read(addr, 2))
                    if _rb == b'\x0f\x31':
                        V3['rdtsc_log'].append((h.insn, addr))
            except Exception:
                pass
        # V375: VERDICT-FORCE — cerrahi OK-yolu (tek atım, kimlikli tetik)
        if VFORCE and not V3.get('vforce_done'):
            try:
                if VFORCE == 'g' and addr == VADDR and uc.reg_read(UC_X86_REG_ESI) == VESI:
                    uc.reg_write(UC_X86_REG_EBX, VKEY)
                    V3['vforce_done'] = True
                    log_yaz(f"[V375] ★VFORCE-G: EBX ← 0x{VKEY:08x} @#{h.insn:,} 0x{VADDR:08x} "
                            f"(ESI=0x{VESI:08x}) — cerrahi anahtar!")
                elif VFORCE == 'a' and addr == 0x1060b37a \
                        and uc.reg_read(UC_X86_REG_ESI) == VSLOT:
                    uc.reg_write(UC_X86_REG_EBX, VKEY)
                    V3['vforce_done'] = True
                    log_yaz(f"[V375] ★VFORCE-A: EBX ← 0x{VKEY:08x} @#{h.insn:,} 0x1060b37a "
                            f"(verdict fetch, ESI=0x{VSLOT:08x}) — OK yolu tasarım anahtarıyla!")
                elif VFORCE == 'b' and addr == 0x1077055c \
                        and uc.reg_read(UC_X86_REG_EBX) == 0xf3faa6e0:
                    uc.reg_write(UC_X86_REG_ECX, 0x5c454bb9)
                    V3['vforce_done'] = True
                    log_yaz(f"[V375] ★VFORCE-B: ECX ← 0x5c454bb9 @#{h.insn:,} 0x1077055c "
                            f"(cmp — ZF doğal 1) — OK yolu bizim anahtar + tasarım değeriyle!")
            except Exception:
                pass
        # V378: MEMPATCH — tek atımlık bellek baytı XOR (anahtar-saptırma)
        if MP and not MP['done'] and h.insn >= MP['insn']:
            try:
                _eski = bytes(uc.mem_read(MP['addr'], 1))[0]
                uc.mem_write(MP['addr'], bytes([_eski ^ MP['val']]))
                MP['done'] = True
                log_yaz(f"[V378] ★MEMPATCH uygulandı @#{h.insn:,}: [0x{MP['addr']:08x}] "
                        f"0x{_eski:02x}→0x{_eski ^ MP['val']:02x}")
            except Exception as e:
                log_yaz(f"[V378] MEMPATCH hatası: {e}")
        # V378: REGPATCH — tek atımlık yazmaç XOR (anahtar-düzeltme, doğal verdict)
        if RP and not RP['done'] and h.insn >= RP['insn']:
            try:
                _regmap = {'EAX': UC_X86_REG_EAX, 'EBX': UC_X86_REG_EBX, 'ECX': UC_X86_REG_ECX,
                           'EDX': UC_X86_REG_EDX, 'ESI': UC_X86_REG_ESI, 'EDI': UC_X86_REG_EDI,
                           'EBP': UC_X86_REG_EBP, 'ESP': UC_X86_REG_ESP}
                _r = _regmap[RP['reg']]
                _eski_r = uc.reg_read(_r)
                uc.reg_write(_r, (_eski_r ^ RP['val']) & 0xFFFFFFFF)
                RP['done'] = True
                log_yaz(f"[V378] ★REGPATCH uygulandı @#{h.insn:,}: {RP['reg']} "
                        f"0x{_eski_r:08x}→0x{(_eski_r ^ RP['val']) & 0xFFFFFFFF:08x}")
            except Exception as e:
                log_yaz(f"[V378] REGPATCH hatası: {e}")
        # V374c: VADDLOG — penceredeki vAdd işlenenlerini kaydet (EDX=[esi]=beklenen,
        # EAX=[esi+4]=akümülatör; sonuç ve bayraklar degismez)
        if VADDLOG and VL_LO and VL_LO <= h.insn <= VL_HI:
            try:
                # V375 hız: opcode önfiltre
                #   03 /r: ADD r32(dest=reg), r/m32 → add edx,X: reg=010 → modrm 11_010_xxx → (b1&0xF8)==0xD0
                #   01 /r: ADD r/m32(dest=rm), r32 → add edx,X: rm=010  → modrm 11_xxx_010 → (b1&0xC7)==0xC2
                _b2 = bytes(uc.mem_read(addr, 2))
                if ((_b2[0] == 0x03 and (_b2[1] & 0xF8) == 0xD0) or
                        (_b2[0] == 0x01 and (_b2[1] & 0xC7) == 0xC2)):
                    insn = next(md32.disasm(bytes(uc.mem_read(addr, 12)), addr))
                    if insn.mnemonic == 'add' and insn.op_str in (
                            'edx, ecx', 'edx, eax', 'edx, ebx', 'edx, esi', 'edx, edi',
                            'edx, ebp', 'edx, esp', 'edx, edx'):
                        _esi = uc.reg_read(UC_X86_REG_ESI)
                        try:
                            _s0 = struct.unpack('<I', bytes(uc.mem_read(_esi, 4)))[0]
                            _s1 = struct.unpack('<I', bytes(uc.mem_read(_esi + 4, 4)))[0]
                        except Exception:
                            _s0 = _s1 = 0
                        V3.setdefault('vadd_log', []).append(
                            (h.insn, addr, uc.reg_read(UC_X86_REG_EDX), uc.reg_read(UC_X86_REG_EAX),
                             _s0, _s1, _esi))
                        log_yaz(f"[V374-VADDLOG] #{h.insn:,} 0x{addr:08x}: add {insn.op_str} "
                                f"EDX={uc.reg_read(UC_X86_REG_EDX):#010x} EAX={uc.reg_read(UC_X86_REG_EAX):#010x} "
                                f"[esi]={_s0:#010x} [esi+4]={_s1:#010x} esi={_esi:#x}")
            except Exception:
                pass
        # V374b: ZFACC — vAdd (add edx,<reg32>) pencerede SONUÇ=0 ile çalışır
        # (atlama + EDX=0 + bayraklar sıfır-sonuç; akümülatör ve VM bayrak slotu tutarlı kalır)
        if ZFACC and ZF_LO and ZF_LO <= h.insn <= ZF_HI:
            try:
                insn = next(md32.disasm(bytes(uc.mem_read(addr, 12)), addr))
                if insn.mnemonic == 'add' and insn.op_str in (
                        'edx, ecx', 'edx, eax', 'edx, ebx', 'edx, esi', 'edx, edi',
                        'edx, ebp', 'edx, esp', 'edx, edx'):
                    uc.reg_write(UC_X86_REG_EDX, 0)
                    efl = uc.reg_read(UC_X86_REG_EFLAGS)
                    efl = (efl | 0x40 | 0x4) & ~0x1 & ~0x80 & ~0x400  # ZF=1,PF=1,CF=0,SF=0,OF=0
                    uc.reg_write(UC_X86_REG_EFLAGS, efl)
                    uc.reg_write(UC_X86_REG_EIP, addr + insn.size)
                    V3['zfacc_sayac'] = V3.get('zfacc_sayac', 0) + 1
                    if V3['zfacc_sayac'] <= 12:
                        log_yaz(f"[V374-ZFACC] #{h.insn:,} 0x{addr:08x}: add {insn.op_str} "
                                f"→ EDX=0 + sıfır-bayrakları (toplam {V3['zfacc_sayac']})")
                    return
            except Exception:
                pass
        # V374: PUSHFD-FORCE — penceredeki pushfd/pushf öncesi EFLAGS'a 'eşit' yaz.
        # Talimat normal çalışır; itilen bayrak sözcüğü (VM bayrak slotuna giden) ZF=1 taşır.
        # Native EFLAGS yalnız bir sonraki bayrak-yazan talimata kadar etkilenir.
        if ZFPF and ZF_LO and ZF_LO <= h.insn <= ZF_HI:
            try:
                insn = next(md32.disasm(bytes(uc.mem_read(addr, 12)), addr))
                if insn.mnemonic in ('pushfd', 'pushf'):
                    efl = uc.reg_read(UC_X86_REG_EFLAGS)
                    efl = (efl | 0x40) & ~0x1 & ~0x80 & ~0x400   # ZF=1, CF=0, SF=0, OF=0
                    uc.reg_write(UC_X86_REG_EFLAGS, efl)
                    V3['zfpf_sayac'] = V3.get('zfpf_sayac', 0) + 1
                    if V3['zfpf_sayac'] <= 12:
                        log_yaz(f"[V374-ZFPF] #{h.insn:,} 0x{addr:08x}: pushfd → EFLAGS ZF=1 "
                                f"(toplam {V3['zfpf_sayac']})")
            except Exception:
                pass
        # V373: VERDICT-FORCE — cmp/test'i ATLA, ZF=1 CF=0 yaz (eşit sonucu)
        # CERRAHİ: operand yazmaçlarından biri ZF_EXPECT sabitini taşıyorsa YALNIZ o zorlanır
        # BYTE-MOD (ZF_BYTE=1): yalnız 8-bit yazmaç çifti karşılaştırmaları zorlanır
        ZF_BYTE = os.environ.get('V373_ZFBYTE', '0') == '1'
        if ZF_LO and ZF_LO <= h.insn <= ZF_HI:
            try:
                insn = next(md32.disasm(bytes(uc.mem_read(addr, 12)), addr))
                if insn.mnemonic in ('cmp', 'test'):
                    zorla = True
                    if ZF_BYTE:
                        parca = [x.strip() for x in insn.op_str.split(',')]
                        r8 = {'al', 'ah', 'bl', 'bh', 'cl', 'ch', 'dl', 'dh'}
                        zorla = len(parca) == 2 and parca[0] in r8 and parca[1] in r8
                    elif ZF_EXPECT:
                        zorla = False
                        for _rn in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP'):
                            if uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{_rn}')) in ZF_EXPECT:
                                zorla = True
                                break
                    if zorla:
                        efl = uc.reg_read(UC_X86_REG_EFLAGS)
                        efl = (efl | 0x40) & ~0x1 & ~0x80      # ZF=1, CF=0, SF=0
                        uc.reg_write(UC_X86_REG_EFLAGS, efl)
                        uc.reg_write(UC_X86_REG_EIP, addr + insn.size)
                        V3['zf_sayac'] = V3.get('zf_sayac', 0) + 1
                        if V3['zf_sayac'] <= 8:
                            log_yaz(f"[V373-ZF] #{h.insn:,} 0x{addr:08x}: {insn.mnemonic} {insn.op_str} "
                                    f"→ ATLANDI, ZF=1 (byte={ZF_BYTE})")
                        return
            except Exception:
                pass
        # V402: REGRING — pencerede her talimat (disasm + 8 yazmaç anlık görüntüsü)
        if RR_LO and RR_LO <= h.insn <= RR_HI and len(V3['regring']) < RR_MAX:
            try:
                _rr_i = next(md32.disasm(bytes(uc.mem_read(addr, 12)), addr))
                _rr_r = (uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EBX),
                         uc.reg_read(UC_X86_REG_ECX), uc.reg_read(UC_X86_REG_EDX),
                         uc.reg_read(UC_X86_REG_ESI), uc.reg_read(UC_X86_REG_EDI),
                         uc.reg_read(UC_X86_REG_EBP), uc.reg_read(UC_X86_REG_ESP))
                V3['regring'].append((h.insn, addr, f'{_rr_i.mnemonic} {_rr_i.op_str}', _rr_r))
            except Exception:
                pass
        # V373: KARŞILAŞTIRMA GÜNLÜKÇÜSÜ — dar pencerede cmp/test operandları
        if CMP_LO and CMP_LO <= h.insn <= CMP_HI:
            try:
                insn = next(md32.disasm(bytes(uc.mem_read(addr, 12)), addr))
                if insn.mnemonic in ('cmp', 'test'):
                    r2 = {k: uc.reg_read(getattr(sys.modules['unicorn.x86_const'], f'UC_X86_REG_{k}'))
                          for k in ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP']}
                    V3.setdefault('cmp_log', []).append(
                        (h.insn, addr, f'{insn.mnemonic} {insn.op_str}', r2))
            except Exception:
                pass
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

    # --- V379: MINIHOST — enjektör el-sıkışma bölgesine sayfa eşle + ret doldur ---
    MINIHOST = os.environ.get('V373_MINIHOST', '')
    if MINIHOST:
        try:
            mh_adr = int(MINIHOST, 16)
            mh_taban = mh_adr & ~0xFFF
            h.uc.mem_map(mh_taban, 0x2000)
            h.uc.mem_write(mh_taban, b'\xC3' * 0x2000)   # her adres ret
            log_yaz(f"[V379] MINIHOST: 0x{mh_taban:08x}+0x2000 eşlendi, ret (0xC3) dolduruldu — "
                    f"el-sıkışma 0x{mh_adr:08x} artık yakalanabilir")
        except Exception as e:
            log_yaz(f"[V379] MINIHOST hatası: {e}")

    # --- KOŞU ---
    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=bütçe)
    log_yaz(f"\n[V372] bitti: insn={h.insn:,} ({time.time()-t0:.0f}s) crash={h.crash} "
            f"geçiş={st['gecis']} atlanan-seg={st['atlanan_seg']}")

    # ---------- V388: MİNİ-HOST final raporu ----------
    if V388_HOST:
        host_rapor_yaz()
        _sz = HOST['sozlesme']['insn'] if HOST['sozlesme'] else 0
        log_yaz(f"[V388] MİNİ-HOST RAPORU: {len(HOST['kayitlar'])} senaryo · "
                f"sözleşme insn #{_sz:,} → {TAG}_host_rapor.json")

    # ---------- V373: OLAY OLMADIYSA DA TAM DÖKÜM ----------
    if not V3['olay_oldu']:
        v3_olay(h.uc, 'KOŞU-SONU (mesaj olayı YOK — ya geçti ya başka yoldan bitti)', '')
        V3['olay_oldu'] = False   # koşu-sonu dökümü 'olay' sayılmasın
    # ---------- V385: KOŞU-SONU TAM YAZMA DÖKÜMÜ ----------
    # olay_yazma.json OLAY ANINDA (MessageBoxW @#128,141,566) dökülür — MBW/FL/
    # MAGIC_RET bölgesi yazmaları (#128,141,566+) o dosyada YOK (V384 Görev 2:
    # 1,492 sınıfı = ring-dışı). Bu döküm KOŞU SONUNDA tüm stack_wr deque'ini
    # ayrı dosyaya yazar ⟹ kanal-sonu bölgesi dahil tam yazma kanıtı (v378k).
    try:
        _sw = list(V3['stack_wr'])
        with open(os.path.join(OUTDIR, f'{TAG}_son_yazma.json'), 'w') as f:
            json.dump([(n, hex(a), s, hex(v & 0xFFFFFFFF), hex(e))
                       for n, a, s, v, e in _sw], f)
        log_yaz(f"[V385] KOŞU-SONU yazma dökümü: {len(_sw):,} kayıt (son insn "
                f"#{_sw[-1][0]:,}) → {TAG}_son_yazma.json")
    except Exception as _e:
        log_yaz(f"[V385] koşu-sonu yazma dökümü hatası: {_e}")
    # ---------- V386: KOŞU-SONU TAM OKUMA DÖKÜMÜ ----------
    # olay_okuma.json da OLAY ANINDA dökülür — MBW/FL/MAGIC_RET bölgesi okumaları
    # (#128,141,565+) orada YOK. Bu döküm KOŞU SONUNDA tüm stack_rd deque'ini ayrı
    # dosyaya yazar ⟹ yazmanın (son_yazma) okuma-tamamı (v378l).
    try:
        _sr = list(V3['stack_rd'])
        with open(os.path.join(OUTDIR, f'{TAG}_son_okuma.json'), 'w') as f:
            json.dump([(n, hex(a), hex(v & 0xFFFFFFFF), hex(e))
                       for n, a, v, e in _sr], f)
        log_yaz(f"[V386] KOŞU-SONU okuma dökümü: {len(_sr):,} kayıt (son insn "
                f"#{_sr[-1][0]:,}) → {TAG}_son_okuma.json")
    except Exception as _e:
        log_yaz(f"[V386] koşu-sonu okuma dökümü hatası: {_e}")
    # ---------- V387: KOŞU-SONU İMAJ-BÖLGESİ OKUMA DÖKÜMÜ ----------
    # Sayfa-düzeyi sayaçlar (sayfa_okuma.json) her koşuda vardı; KAYIT-düzeyi yoktu.
    # Bu döküm imaj bölgesi [BASE, BASE+0xC100000) veri-okumalarını (insn, addr,
    # size, value, eip) olarak yazar → motorun img_read modelinin canlı karşıtı
    # (v387_1_c_imgread.py ↔ v387_3_img_dogrula.py karşılaştırması).
    if V3.get('img_rd') is not None:
        try:
            import numpy as _np
            _irr = V3['img_rd']
            _yazilan_img = [p for p in V3['page_writes'] if BASE <= p < BASE + 0xC100000]
            _n = _np.asarray(_irr['n'], dtype=_np.int64)
            _a = _np.asarray(_irr['a'], dtype=_np.int64)
            _s = _np.asarray(_irr['s'], dtype=_np.int64)
            _np.savez(os.path.join(OUTDIR, f'{TAG}_img_okuma.npz'),
                      n=_n, a=_a, s=_s)   # V395: değer doldurma ERTELENDİ — analiz
                                           # betiği runtime dökümünden okur (hız)
            with open(os.path.join(OUTDIR, f'{TAG}_img_okuma.json'), 'w') as f:
                json.dump([(int(_n[i]), hex(int(_a[i])), int(_s[i]))
                           for i in range(min(2000, len(_n)))], f)
            log_yaz(f"[V387/V395] KOŞU-SONU imaj-okuma dökümü: {len(_n):,} kayıt "
                    f"(ilk insn #{int(_n[0]):,} → son insn #{int(_n[-1]):,}) — "
                    f"imaj-bölge yazma sayfası: {len(_yazilan_img)} "
                    f"→ {TAG}_img_okuma.npz (n,a,s — değerler analizde)")
        except Exception as _e:
            log_yaz(f"[V387] imaj-okuma dökümü hatası: {_e}")
    # ---------- V399: İKİNCİ İMG-RİNG DÖKÜMÜ (tam JSON + değer doldurma) ----------
    # Küçük-beklenen halkalar (retard0 ~1 kayıt · ana-rezerv ~0) ⟹ değerler koşu
    # sonunda tek toplu okumayla doldurulur (imaj bölgesine yazma yok — sayfa_sayaç
    # ile doğrulanır); menzil filtreli olduğu için halka taşması = bölge çok-okunuyor
    # demektir (raporda raporlanır).
    if V3.get('img_rd2') is not None:
        try:
            _ir2 = V3['img_rd2']
            _yaz2 = [p for p in V3['page_writes'] if _ir2['lo'] <= p < _ir2['hi']]
            _kayit2 = []
            for _i in range(len(_ir2['n'])):
                _adr2 = int(_ir2['a'][_i])
                _by2 = int(_ir2['s'][_i])
                try:
                    _v2 = int.from_bytes(bytes(uc.mem_read(_adr2, min(_by2, 4))), 'little')
                except Exception:
                    _v2 = -1
                _kayit2.append((int(_ir2['n'][_i]), hex(_adr2), _by2, hex(_v2),
                                hex(int(_ir2['e'][_i])) if len(_ir2['e']) == len(_ir2['n']) else -1))
            json.dump(_kayit2, open(os.path.join(OUTDIR, f'{TAG}_img2_okuma.json'), 'w'))
            log_yaz(f"[V399] İKİNCİ img-ring dökümü: {len(_kayit2):,} kayıt "
                    f"(filtre 0x{_ir2['lo']:x}-0x{_ir2['hi']:x} · bölgeye yazma sayfası: "
                    f"{len(_yaz2)}) → {TAG}_img2_okuma.json")
        except Exception as _e:
            log_yaz(f"[V399] ikinci img-ring dökümü hatası: {_e}")
    # ---------- V399b: SAYFA-HARİTA DÖKÜMÜ (zaman-eksenli okuma coğrafyası) ----------
    if V3.get('sayfa_harita') is not None:
        try:
            _shd = {hex(pg): v for pg, v in V3['sayfa_harita'].items()}
            json.dump(_shd, open(os.path.join(OUTDIR, f'{TAG}_sayfa_harita.json'), 'w'))
            log_yaz(f"[V399b] SAYFA-HARİTA dökümü: {len(_shd):,} sayfa "
                    f"(ilk/son insn · sayaç · ilk/son eip) → {TAG}_sayfa_harita.json")
        except Exception as _e:
            log_yaz(f"[V399b] sayfa-harita dökümü hatası: {_e}")
    # cmp günlüğü olay tetiklenmediyse de dökülsün
    if V3.get('cmp_log') and not os.path.exists(os.path.join(OUTDIR, f'{TAG}_cmp_log.json')):
        with open(os.path.join(OUTDIR, f'{TAG}_cmp_log.json'), 'w') as f:
            json.dump([(n, hex(a), s, r2) for n, a, s, r2 in V3['cmp_log']], f)
        log_yaz(f"[V373] cmp/test günlüğü (koşu sonu): {len(V3['cmp_log']):,} kayıt")
    # V402: REGRING koşu-sonu tam dökümü (olay anındaki kısmi dökümün ÜZERİNE —
    # olay-sonrası talimatlar da penceredeyse tam listeyi içerir)
    if V3.get('regring'):
        with open(os.path.join(OUTDIR, f'{TAG}_regring.json'), 'w') as f:
            json.dump([(n, hex(a), s, list(r)) for n, a, s, r in V3['regring']], f)
        log_yaz(f"[V402] REGRING (koşu sonu): {len(V3['regring']):,} kayıt → {TAG}_regring.json")
    # V378c: MODREAD + SHIMLOG dökümleri
    if V3.get('mod_reads'):
        json.dump(V3['mod_reads'], open(os.path.join(OUTDIR, f'{TAG}_mod_reads.json'), 'w'))
        log_yaz(f"[V378] MODREAD: {len(V3['mod_reads']):,} modül okuması → {TAG}_mod_reads.json")
    if V3.get('shim_yaz'):
        json.dump(V3['shim_yaz'], open(os.path.join(OUTDIR, f'{TAG}_shim_yaz.json'), 'w'))
        log_yaz(f"[V378] SHIMLOG: {len(V3['shim_yaz']):,} stub-değerli yazma → {TAG}_shim_yaz.json")

    # ---------- V373: DİFERANSİYEL AV ÇIKTILARI ----------
    # 1) snapshot'lar: tek dosya (insn sıralı) + indeks
    if V3['snapshots']:
        sn_db = os.path.join(OUTDIR, f'{TAG}_snap.bin')
        idx = []
        with open(sn_db, 'wb') as f:
            off = 0
            for n in sorted(V3['snapshots']):
                b = V3['snapshots'][n]
                f.write(b)
                idx.append((n, off, len(b)))
                off += len(b)
        json.dump(idx, open(os.path.join(OUTDIR, f'{TAG}_snap_idx.json'), 'w'))
        log_yaz(f"[V373] snapshot: {len(idx)} adet → {TAG}_snap.bin ({off:,} bayt)")
    # 2) sayfa-okuma sayaçları (pertürbasyon noktası seçimi + hash bölgesi)
    pr = {hex(p): c for p, c in V3['page_reads'].most_common()}
    json.dump(pr, open(os.path.join(OUTDIR, f'{TAG}_sayfa_okuma.json'), 'w'))
    pw = {hex(p): c for p, c in V3['page_writes'].most_common()}
    json.dump(pw, open(os.path.join(OUTDIR, f'{TAG}_sayfa_yazma.json'), 'w'))
    log_yaz(f"[V373] sayfa sayaçları: {len(pr)} okunan / {len(pw)} yazılan sayfa "
            f"→ {TAG}_sayfa_okuma.json")
    # 2b) blob okuma sırası (örneklenmiş)
    bo = {hex(p): l for p, l in sorted(V3['blob_ilk_okuma'].items())}
    json.dump(bo, open(os.path.join(OUTDIR, f'{TAG}_blob_sira.json'), 'w'))
    # 3) olay özeti + OEP adayları
    log_yaz(f"[V373] OLAY ÖZETİ: tipi={V3['olay_tipi']!r} insn={V3['olay_insn']} "
            f"metin={V3['olay_metin'][:100]!r}")
    if V3['text_eip']:
        log_yaz(f"[V373] OEP AVI: olay sonrası {len(V3['text_eip'])} .text talimatı — "
                f"ilk 10: {[(f'#{n:,}', hex(a)) for n, a in V3['text_eip'][:10]]}")
    else:
        log_yaz("[V373] OEP AVI: olay sonrası .text'e giriş YOK (deşifre tetiklenmedi)")
    # V374: IAT yazma günlüğü + zfpf sayacı dökümü
    if V3.get('iat_yaz'):
        json.dump([(n, hex(a), s, hex(v), hex(e)) for n, a, s, v, e in V3['iat_yaz']],
                  open(os.path.join(OUTDIR, f'{TAG}_iat_yaz.json'), 'w'))
        log_yaz(f"[V374] IAT YAZMALARI: {len(V3['iat_yaz'])} kayıt → {TAG}_iat_yaz.json — "
                f"ilk 10: {[(f'#{n:,}', hex(a), hex(v)) for n, a, s, v, e in V3['iat_yaz'][:10]]}")
    if V3.get('eiplog'):
        json.dump([(n, hex(a), hex(r0), hex(r1), hex(r2), hex(r3), hex(r4), hex(r5), hex(r6), hex(r7))
                   for n, a, r0, r1, r2, r3, r4, r5, r6, r7 in V3['eiplog']],
                  open(os.path.join(OUTDIR, f'{TAG}_eiplog.json'), 'w'))
        log_yaz(f"[V374] EIPLOG: {len(V3['eiplog'])} kayıt → {TAG}_eiplog.json")
    if V3.get('eips_log'):
        log_yaz(f"[V375] EIPS: {len(V3['eips_log'])} kayıt → {TAG}_eips_log.json")
        json.dump(V3['eips_log'], open(os.path.join(OUTDIR, f'{TAG}_eips_log.json'), 'w'))
    if V3.get('keylog'):
        log_yaz(f"[V375] KEYLOG: {len(V3['keylog'])} EBX değişimi → {TAG}_keylog.json")
        json.dump(V3['keylog'], open(os.path.join(OUTDIR, f'{TAG}_keylog.json'), 'w'))
    if V3.get('rdtsc_log'):
        log_yaz(f"[V375] RDTSC: {len(V3['rdtsc_log'])} okuma → {TAG}_rdtsc.json")
        json.dump(V3['rdtsc_log'], open(os.path.join(OUTDIR, f'{TAG}_rdtsc.json'), 'w'))
    if TSCLOG and RDTSC_DEGER:
        log_yaz(f"[V383] RDTSC-DEGER: {len(RDTSC_DEGER)} kayit -> {TAG}_rdtsc_deger.json")
        json.dump(RDTSC_DEGER, open(os.path.join(OUTDIR, f'{TAG}_rdtsc_deger.json'), 'w'))
        print(f"[V383] rdtsc-deger ilk 5: {RDTSC_DEGER[:5]}", flush=True)
        print(f"[V383] rdtsc-deger son 5: {RDTSC_DEGER[-5:]}", flush=True)
    if RETARDLOG and RETARD_YAZ:
        log_yaz(f"[V383] RETARD-YAZ: {len(RETARD_YAZ)} kayit -> {TAG}_retard_yaz.json")
        json.dump(RETARD_YAZ, open(os.path.join(OUTDIR, f'{TAG}_retard_yaz.json'), 'w'))
    if RETARDLOG and RETARD_OKU:
        log_yaz(f"[V383] RETARD-OKU: {len(RETARD_OKU)} kayit -> {TAG}_retard_oku.json")
        json.dump(RETARD_OKU, open(os.path.join(OUTDIR, f'{TAG}_retard_oku.json'), 'w'))
    if V3.get('api_insn'):
        log_yaz(f"[V375] API-INSN: {len(V3['api_insn'])} çağrı → {TAG}_api_insn.json")
        json.dump(V3['api_insn'], open(os.path.join(OUTDIR, f'{TAG}_api_insn.json'), 'w'))
    if V3.get('namelog_kayit'):
        log_yaz(f"[V376] NAMELOG: {len(V3['namelog_kayit'])} isim çağrısı → {TAG}_namelog.json")
        json.dump(V3['namelog_kayit'], open(os.path.join(OUTDIR, f'{TAG}_namelog.json'), 'w'))
    if V3.get('kdf_reads'):
        log_yaz(f"[V376] KDF-READS: {len(V3['kdf_reads'])} imaj okuması → {TAG}_kdf_reads.json")
        json.dump(V3['kdf_reads'], open(os.path.join(OUTDIR, f'{TAG}_kdf_reads.json'), 'w'))
    if V3.get('zfpf_sayac'):
        log_yaz(f"[V374] ZFPF: toplam {V3['zfpf_sayac']} pushfd bayrak-zorlaması uygulandı")
    if V3.get('zfacc_sayac'):
        log_yaz(f"[V374] ZFACC: toplam {V3['zfacc_sayac']} vAdd sıfır-sonuç zorlaması uygulandı")
    # V396: yeni kanalların dökümü
    if V3['yaz_pencere']:
        json.dump([(n, hex(a), s, hex(v), hex(e)) for n, a, s, v, e in V3['yaz_pencere']],
                  open(os.path.join(OUTDIR, f'{TAG}_yaz_pencere.json'), 'w'))
        log_yaz(f"[V396] YAZ-PENCERE: {len(V3['yaz_pencere'])} yazma → {TAG}_yaz_pencere.json")
    if V3['oku_pencere']:
        json.dump([(n, hex(a), s, hex(v), hex(e)) for n, a, s, v, e in V3['oku_pencere']],
                  open(os.path.join(OUTDIR, f'{TAG}_oku_pencere.json'), 'w'))
        log_yaz(f"[V396] OKU-PENCERE: {len(V3['oku_pencere'])} okuma → {TAG}_oku_pencere.json")
    # V407: OKPREG + CRCFETCH dökümleri
    if V3['oku_pencere_reg']:
        json.dump([(n, hex(e), *[hex(x) for x in r])
                   for (n, e, *r) in V3['oku_pencere_reg']],
                  open(os.path.join(OUTDIR, f'{TAG}_oku_pencere_reg.json'), 'w'))
        log_yaz(f"[V407] OKPREG: {len(V3['oku_pencere_reg'])} yazmaçlı okuma "
                f"→ {TAG}_oku_pencere_reg.json")
    if V3['crc_fetch']:
        json.dump([(n, hex(e), hex(a), s, hex(v), *[hex(x) for x in r])
                   for (n, e, a, s, v, *r) in V3['crc_fetch']],
                  open(os.path.join(OUTDIR, f'{TAG}_crc_fetch.json'), 'w'))
        log_yaz(f"[V407] CRCFETCH: {len(V3['crc_fetch'])} yakalama → {TAG}_crc_fetch.json")
    if V3['crc_write']:
        json.dump([(n, hex(e), hex(a), s, hex(v), *[hex(x) for x in r])
                   for (n, e, a, s, v, *r) in V3['crc_write']],
                  open(os.path.join(OUTDIR, f'{TAG}_crc_write.json'), 'w'))
        log_yaz(f"[V407] CRCWRITE: {len(V3['crc_write'])} yakalama → {TAG}_crc_write.json")
    # V408: IZP dökümleri (iz-pencere: tetik anları + kesintisiz talimat izleri)
    if V3['izp_tetik']:
        json.dump([(n, hex(a), s) for (n, a, s) in V3['izp_tetik']],
                  open(os.path.join(OUTDIR, f'{TAG}_izp_tetik.json'), 'w'))
        log_yaz(f"[V408] IZP-TETİK: {len(V3['izp_tetik'])} tetik → {TAG}_izp_tetik.json")
    if V3['izp_iz']:
        json.dump([(n, hex(e), *[hex(x) for x in r])
                   for (n, e, *r) in V3['izp_iz']],
                  open(os.path.join(OUTDIR, f'{TAG}_izp_iz.json'), 'w'))
        log_yaz(f"[V408] IZP-İZ: {len(V3['izp_iz'])} talimat izi → {TAG}_izp_iz.json")
    if V3['olay_buf']:
        json.dump(V3['olay_buf'], open(os.path.join(OUTDIR, f'{TAG}_olay_buf.json'), 'w'))
        log_yaz(f"[V396] OLAY-BUF: {len(V3['olay_buf'])} UNICODE_STRING → {TAG}_olay_buf.json")
    if V3['heap_wr'] is not None and len(V3['heap_wr']['n']):
        _hw = V3['heap_wr']
        import numpy as np
        np.savez_compressed(os.path.join(OUTDIR, f'{TAG}_heap_yaz.npz'),
                            n=np.array(_hw['n']), a=np.array(_hw['a']),
                            s=np.array(_hw['s']), v=np.array(_hw['v']), e=np.array(_hw['e']))
        log_yaz(f"[V396] HEAP-YAZ: {len(_hw['n'])} imaj-dışı yazma → {TAG}_heap_yaz.npz")
    json.dump(dict(tag=TAG, dll=os.path.basename(DLL), olay=V3['olay_tipi'],
                   olay_insn=V3['olay_insn'], olay_metin=V3['olay_metin'],
                   insn=h.insn, crash=str(h.crash),
                   pivot_sonuc=V3.get('pivot_sonuc'),
                   oep_adaylari=[(n, hex(a)) for n, a in V3['text_eip'][:50]],
                   sync=sorted(V3['sync_yapildi']),
                   zfpf=V3.get('zfpf_sayac', 0),
                   iat_yaz=[(n, hex(a), s, hex(v), hex(e)) for n, a, s, v, e in V3.get('iat_yaz', [])][:2000],
                   eax=hex(h.uc.reg_read(UC_X86_REG_EAX))),
              open(os.path.join(OUTDIR, f'{TAG}_ozet.json'), 'w'), indent=1)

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
