#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V372 — İSTİSNA MOTORU + SYSCALL TUZAĞI
======================================
VMP 3.9.4 istisna-tabanlı kontrol akışı için gerekli tüm altyapı:

1. SYSENTER tuzağı: ntdll syscall stub'ları (mov eax,SSN; mov edx,0x7FFE0300;
   call [edx]) → KiFastSystemCall (mov edx,esp; sysenter; ret) → UC_HOOK_INSN
   ile yakalanır → SSN'e göre Python dispatch → dönüş stub'taki ret argbytes'e.

2. NtRaiseException / RtlRaiseException / KiUserExceptionDispatcher:
   EXCEPTION_RECORD + CONTEXT ile VEH → SEH zinciri sevkiyatı.
   Handler çağrısı GERÇEK koşu içinde yapılır (yönlendirme + MAGIC dönüş):
     - VEH: DWORD handler(PEXCEPTION_POINTERS)  [stdcall 1 arg]
     - SEH: DWORD handler(ER, EstablisherFrame, CTX, DispatcherContext) [4 arg]
   Dönüş değerlerine göre: devam / sonraki / bağlam-geri-yükle.

3. NtContinue(CONTEXT*): tam bağlam geri yükleme.

4. RtlUnwind: SEH çerçevelerini aç + hedefe atla.

5. int3/int1/int2D (UC_HOOK_INTR): EXCEPTION_RECORD kur + sevkiyat.
   int 0x2E: eski usul syscall — SSN dispatch.

CONTEXT_x86 (0x2CC) ve EXCEPTION_RECORD (0x50) yapıları gerçek layout'la.
"""
import struct
from unicorn import *
from unicorn.x86_const import *

# --- sabitler ---
EXC_PAGE       = 0x0F100000          # istisna motoru sayfası (SHIM bölgesinden ayrı)
MAGIC_RET_BASE = EXC_PAGE + 0x800   # handler dönüş adresleri (id*8)
MAGIC_RET_END  = MAGIC_RET_BASE + 0x400
SCRATCH_BASE   = EXC_PAGE + 0x1000  # ER/CTX/EP yapıları (bump alloc)

# CONTEXT_x86 ofsetleri
CTX = dict(flags=0x00, dr0=0x04, dr1=0x08, dr2=0x0C, dr3=0x10, dr6=0x14, dr7=0x18,
           seggs=0x8C, segfs=0x90, ges=0x94, segds=0x98,
           edi=0x9C, esi=0xA0, ebx=0xA4, edx=0xA8, ecx=0xAC, eax=0xB0,
           ebp=0xB4, eip=0xB8, segcs=0xBC, eflags=0xC0, esp=0xC4, segss=0xC8)
CTX_SIZE = 0x2CC
ER_SIZE = 0x50

STATUS_BREAKPOINT = 0x80000003
STATUS_SINGLE_STEP = 0x80000004


class IstisnaMotoru:
    def __init__(self, harness, log_fn=None):
        self.h = harness
        self.uc = harness.uc
        self.log = log_fn or (lambda *a, **k: None)
        self.veh = []                 # [handler_va] — kayıt sırasıyla
        self.pending = {}             # magic_ret_addr → dispatch durumu
        self.next_magic = 0
        self.scratch_ptr = SCRATCH_BASE
        self.dispatch_count = 0
        self.syscall_log = []
        self.nt_impl = {}             # SSN → impl(args)→NTSTATUS|None(yönlendirme)
        self.ssn_meta = {}            # SSN → (isim, argc)
        self.vmidx_patch = None       # V372l: [frame+0xC] yaması (VM indeksini başlat)
        self.vmidx_frame = 0x2f7fb4   # SEH frame adresi
        self._vmidx_yapildi = False
        # sayfayı kur
        try:
            self.uc.mem_map(EXC_PAGE, 0x4000)
        except Exception:
            pass

    # ---------- düşük seviye ----------
    def _rd(self, a, n=4):
        try:
            return int.from_bytes(bytes(self.uc.mem_read(a, n)), 'little')
        except Exception:
            return 0

    def _wr(self, a, b):
        try:
            self.uc.mem_write(a, b)
        except Exception:
            pass

    def _regs(self):
        uc = self.uc
        return dict(
            eax=uc.reg_read(UC_X86_REG_EAX), ebx=uc.reg_read(UC_X86_REG_EBX),
            ecx=uc.reg_read(UC_X86_REG_ECX), edx=uc.reg_read(UC_X86_REG_EDX),
            esi=uc.reg_read(UC_X86_REG_ESI), edi=uc.reg_read(UC_X86_REG_EDI),
            ebp=uc.reg_read(UC_X86_REG_EBP), eip=uc.reg_read(UC_X86_REG_EIP),
            esp=uc.reg_read(UC_X86_REG_ESP), efl=uc.reg_read(UC_X86_REG_EFLAGS))

    def _ctx_pack(self, r):
        b = bytearray(CTX_SIZE)
        struct.pack_into('<I', b, CTX['flags'], 0x1003F)  # CONTEXT_FULL
        for k in ('dr0', 'dr1', 'dr2', 'dr3', 'dr6', 'dr7'):
            struct.pack_into('<I', b, CTX[k], 0)
        for seg in ('seggs', 'segfs', 'ges', 'segds', 'segcs', 'segss'):
            v = 0x3B if 'fs' in seg else (0x23 if 'cs' in seg else 0x2B)
            struct.pack_into('<I', b, CTX[seg], v)
        for k in ('edi', 'esi', 'ebx', 'edx', 'ecx', 'eax', 'ebp', 'eip', 'esp'):
            struct.pack_into('<I', b, CTX[k], r.get(k, 0) & 0xFFFFFFFF)
        struct.pack_into('<I', b, CTX['eflags'], r.get('efl', r.get('eflags', 0x246)) & 0xFFFFFFFF)
        return bytes(b)

    def _ctx_restore(self, ctx_ptr):
        uc = self.uc
        m = [('edi', UC_X86_REG_EDI), ('esi', UC_X86_REG_ESI), ('ebx', UC_X86_REG_EBX),
             ('edx', UC_X86_REG_EDX), ('ecx', UC_X86_REG_ECX), ('eax', UC_X86_REG_EAX),
             ('ebp', UC_X86_REG_EBP), ('eip', UC_X86_REG_EIP), ('eflags', UC_X86_REG_EFLAGS),
             ('esp', UC_X86_REG_ESP)]
        for k, reg in m:
            uc.reg_write(reg, self._rd(ctx_ptr + CTX[k]))
        self.log(f"[EXC] bağlam geri yüklendi: EIP=0x{self._rd(ctx_ptr+CTX['eip']):08x} "
                 f"ESP=0x{self._rd(ctx_ptr+CTX['esp']):08x}")

    def _scratch(self, n):
        a = self.scratch_ptr
        self.scratch_ptr += (n + 15) & ~15
        if self.scratch_ptr > EXC_PAGE + 0x4000 - 0x800:
            self.scratch_ptr = SCRATCH_BASE
            a = self.scratch_ptr
            self.scratch_ptr += (n + 15) & ~15
        return a

    def _seh_head(self):
        """fs:[0] → lineer 0x0 (KHarness FS hilesi)."""
        return self._rd(0x0)

    # ---------- sevkiyat ----------
    def dispatch(self, er_ptr, ctx_ptr, kaynak='api', geri=None):
        """VEH → SEH zinciri. Handler'a yönlendirir (True) veya işlenmemiş (False).
        geri: (eip_atla, esp) — işlenmemiş durumda devam noktası (INT kökenli)."""
        self.dispatch_count += 1
        code = self._rd(er_ptr)
        addr = self._rd(er_ptr + 0xC)
        npar = self._rd(er_ptr + 0x10)
        self.log(f"[EXC#{self.dispatch_count}] {kaynak}: kod=0x{code:08x} addr=0x{addr:08x} "
                 f"nparams={npar} VEH={len(self.veh)} SEH_head=0x{self._seh_head():08x}")
        durum = dict(er=er_ptr, ctx=ctx_ptr, veh_idx=0, seh_frame=self._seh_head(),
                     kaynak=kaynak, geri=geri)
        return self._ilerle(durum)

    def _ilerle(self, durum):
        """Sıradaki handler'a yönlendir; hepsi tükendiyse False."""
        uc = self.uc
        er, ctx = durum['er'], durum['ctx']
        # 1) VEH
        while durum['veh_idx'] < len(self.veh):
            h = self.veh[durum['veh_idx']]
            durum['veh_idx'] += 1
            ep = self._scratch(8)
            self._wr(ep, struct.pack('<II', er, ctx))
            magic = MAGIC_RET_BASE + self.next_magic * 8
            self.next_magic = (self.next_magic + 1) & 0x3F
            self.pending[magic] = dict(durum, tip='veh')
            esp = uc.reg_read(UC_X86_REG_ESP)
            # V372j DÜZELTME: [ESP]=magic (dönüş), [ESP+4]=ep (arg) — sıra KRİTİK!
            uc.reg_write(UC_X86_REG_ESP, esp - 8)
            self._wr(esp - 8, struct.pack('<I', magic))   # dönüş adresi (en düşük)
            self._wr(esp - 4, struct.pack('<I', ep))      # arg1: EXCEPTION_POINTERS*
            uc.reg_write(UC_X86_REG_EIP, h)
            self.log(f"[EXC] → VEH handler 0x{h:08x} (EP=0x{ep:08x})")
            return True
        # 2) SEH zinciri
        for _ in range(32):
            fr = durum['seh_frame']
            if fr == 0xFFFFFFFF or fr == 0 or not (0x1000 < fr < 0xF0000000):
                break
            nxt, handler = self._rd(fr), self._rd(fr + 4)
            durum['seh_frame'] = nxt
            if not (0x1000 < handler < 0xF0000000):
                continue
            magic = MAGIC_RET_BASE + self.next_magic * 8
            self.next_magic = (self.next_magic + 1) & 0x3F
            self.pending[magic] = dict(durum, tip='seh', frame=fr)
            esp = uc.reg_read(UC_X86_REG_ESP)
            # V372k NİHAİ DÜZELTME: yığın (düşük→yüksek) = magic, ER, frame, CTX, DC(0)
            # döngü AZALAN adrese yazar → YAZIM SIRASI ters: DC, CTX, frame, ER, magic
            for v in (0, ctx, fr, er, magic):   # [ESP]=magic, [ESP+4]=er, [ESP+8]=fr, [ESP+12]=ctx, [ESP+16]=0
                esp -= 4
                self._wr(esp, struct.pack('<I', v))
            uc.reg_write(UC_X86_REG_ESP, esp)
            uc.reg_write(UC_X86_REG_EIP, handler)
            self.log(f"[EXC] → SEH handler 0x{handler:08x} (frame=0x{fr:08x}, ER=0x{er:08x}, "
                     f"CTX=0x{ctx:08x})")
            return True
        self.log("[EXC] işleyici kalmadı")
        return False

    def on_magic(self, addr):
        """Handler MAGIC adrese döndü — EAX'e göre karar ver."""
        d = self.pending.pop(addr, None)
        if d is None:
            return False
        uc = self.uc
        eax_raw = uc.reg_read(UC_X86_REG_EAX)
        eax = eax_raw - (1 << 32) if eax_raw > 0x7FFFFFFF else eax_raw
        self.log(f"[EXC] handler döndü: EAX={eax} ({d['tip']})")
        if d['tip'] == 'veh':
            if eax != -1:      # işlendi → bağlamla devam
                self._ctx_restore(d['ctx'])
                return True
        else:                  # seh
            if eax == 0:       # ExceptionContinueExecution
                self._ctx_restore(d['ctx'])
                return True
            # 1 = ContinueSearch, 2 = NestedException, 3 = CollidedUnwind → sonraki
        if self._ilerle(d):
            return True
        return self._unhandled(d)

    def _unhandled(self, d):
        """İşlenmemiş istisna: INT kökenliyse talimatı atlayıp devam;
        aksi halde syscall dönüş yoluyla STATUS ver."""
        uc = self.uc
        esp = uc.reg_read(UC_X86_REG_ESP)
        self.log(f"[EXC] İŞLENMEMİŞ ({d.get('kaynak')}) — ESP=0x{esp:08x}")
        geri = d.get('geri')
        if geri:
            # INT kökenli: hatalı talimatı ATLA, orijinal yığınla devam
            uc.reg_write(UC_X86_REG_EAX, 0xC0000026)
            uc.reg_write(UC_X86_REG_EIP, geri[0])
            uc.reg_write(UC_X86_REG_ESP, geri[1])
            self.log(f"[EXC] INT kökenli devam: EIP=0x{geri[0]:08x} ESP=0x{geri[1]:08x}")
            return True
        uc.reg_write(UC_X86_REG_EAX, 0xC0000026)
        ret_in_stub = self._rd(esp)
        if MAGIC_RET_BASE <= ret_in_stub < MAGIC_RET_END:
            uc.reg_write(UC_X86_REG_ESP, esp + 4)
            uc.reg_write(UC_X86_REG_EIP, ret_in_stub)
        return True

    # ---------- API semantiği (NTSTATUS döner; None = akış yönlendirildi) ----------
    def nt_raise_exception(self, args):
        return self.dispatch(args[0], args[1], kaynak='NtRaiseException')

    def nt_continue(self, args):
        self._ctx_restore(args[0])
        self.log("[EXC] NtContinue: bağlam yüklendi, akış sürüyor")
        return 'YONLENDIRME'

    def rtl_raise_exception(self, args):
        r = self._regs()
        esp = self.uc.reg_read(UC_X86_REG_ESP)
        r['eip'] = self._rd(esp)          # çağıranın dönüş adresi
        r['esp'] = esp + 4
        ctx_ptr = self._scratch(CTX_SIZE)
        self._wr(ctx_ptr, self._ctx_pack(r))
        er_src = args[0]
        er_ptr = self._scratch(ER_SIZE)
        try:
            self._wr(er_ptr, bytes(self.uc.mem_read(er_src, ER_SIZE)))
        except Exception:
            self._wr(er_ptr, struct.pack('<IIII', self._rd(er_src), 0, 0, r['eip']) + b'\0'*(ER_SIZE-16))
        return self.dispatch(er_ptr, ctx_ptr, kaynak='RtlRaiseException')

    def ki_user_exception_dispatcher(self, args):
        return self.dispatch(args[0], args[1], kaynak='KiUserExceptionDispatcher')

    def rtl_unwind(self, args):
        uc = self.uc
        tf, tip, rv = args[0], args[1], args[3]
        self.log(f"[EXC] RtlUnwind(frame=0x{tf:08x}, ip=0x{tip:08x}, rv=0x{rv:08x})")
        head = self._seh_head()
        for _ in range(64):
            if head == 0xFFFFFFFF or head == 0 or head == tf:
                break
            nxt = self._rd(head)
            self._wr(0x0, struct.pack('<I', nxt))
            head = nxt
        uc.reg_write(UC_X86_REG_EAX, rv)
        if tip:
            uc.reg_write(UC_X86_REG_EIP, tip)
            if tf:
                uc.reg_write(UC_X86_REG_ESP, tf + 8)
            return 'YONLENDIRME'
        return 0

    def add_vectored(self, args):
        first, handler = args[0], args[1]
        if first:
            self.veh.insert(0, handler)
        else:
            self.veh.append(handler)
        self.log(f"[EXC] VEH kayıt: 0x{handler:08x} (first={first}) → {[hex(x) for x in self.veh]}")
        return handler

    def rtl_capture_context(self, args):
        """RtlCaptureContext(PCONTEXT) — bağlamı yakala (EIP = dönüş adresi)."""
        r = self._regs()
        esp = self.uc.reg_read(UC_X86_REG_ESP)
        r['eip'] = self._rd(esp)
        r['esp'] = esp + 4
        self._wr(args[0], self._ctx_pack(r))
        self.log(f"[EXC] RtlCaptureContext → 0x{args[0]:08x} (EIP=0x{r['eip']:08x})")
        return 0

    def remove_vectored(self, args):
        if args[0] in self.veh:
            self.veh.remove(args[0])
            return 1
        return 0

    # ---------- int yakalama ----------
    def on_intr(self, uc, intno):
        eip = uc.reg_read(UC_X86_REG_EIP)
        try:
            b = bytes(uc.mem_read(eip, 2))
        except Exception:
            b = b''
        if intno == 0x2E:  # eski usul syscall
            ssn = uc.reg_read(UC_X86_REG_EAX)
            name, argc, impl = self.ssn_meta.get(ssn, (f'SSN_{ssn:#x}', 6, None))
            esp = uc.reg_read(UC_X86_REG_ESP)
            args = [self._rd(esp + 4 + i*4) for i in range(min(argc, 11))]
            st = self._syscall_dispatch(ssn, name, args)
            st = 0 if st in (None, 'YONLENDIRME') else st
            uc.reg_write(UC_X86_REG_EAX, st & 0xFFFFFFFF)
            ret = self._rd(esp)
            uc.reg_write(UC_X86_REG_ESP, esp + 4 + argc*4)
            uc.reg_write(UC_X86_REG_EIP, ret)
            return
        kod = STATUS_BREAKPOINT if intno in (3, 0x2D) else STATUS_SINGLE_STEP
        if intno == 0xD:   # #GP — segment yüklemesi/ayrıcalıklı talimat
            kod = 0xC0000096   # STATUS_PRIVILEGED_INSTRUCTION
        r = self._regs()
        insn_uzunluk = 1 if (b and b[0] == 0xCC) else (2 if b and b[0] == 0xCD else 1)
        r['eip'] = eip  # istisna bağlamındaki EIP = talimatın kendisi
        # V372i: INT anı tam ölçüm — gerçek hatalı talimatı bul
        try:
            cevre = bytes(uc.mem_read(eip - 8, 24))
        except Exception:
            cevre = b''
        self.log(f"[V372i] INTR intno={intno:#x} EIP=0x{eip:08x} çevre={cevre.hex()} "
                 f"ESP=0x{r['esp']:08x} [ESP]=0x{self._rd(r['esp']):08x}")
        er = self._scratch(ER_SIZE)
        self._wr(er, struct.pack('<IIIIII', kod, 0, 0, eip, 0, 0) + b'\0'*(ER_SIZE-24))
        ctx = self._scratch(CTX_SIZE)
        self._wr(ctx, self._ctx_pack(r))
        # V372l: VM indeks yaması — ilk int anında [frame+0xC]'ye yaz
        if self.vmidx_patch is not None and not self._vmidx_yapildi:
            self._vmidx_yapildi = True
            self._wr(self.vmidx_frame + 0xC, struct.pack('<I', self.vmidx_patch))
            self.log(f"[V372l] VM İNDEKS YAMASI: [0x{self.vmidx_frame + 0xC:08x}] = "
                     f"0x{self.vmidx_patch:x} (eski: 0xffffffff)")
        self.log(f"[EXC] int{intno:#x} @0x{eip:08x} — sevkiyat")
        if not self.dispatch(er, ctx, kaynak=f'int{intno:#x}',
                             geri=(eip + insn_uzunluk, r['esp'])):
            uc.reg_write(UC_X86_REG_EIP, eip + insn_uzunluk)
            uc.reg_write(UC_X86_REG_EAX, kod)

    # ---------- syscall (sysenter) ----------
    def on_sysenter(self, uc):
        esp = uc.reg_read(UC_X86_REG_ESP)
        ssn = uc.reg_read(UC_X86_REG_EAX)
        sysenter_addr = uc.reg_read(UC_X86_REG_EIP)
        ret0 = self._rd(esp)
        # Argüman ofset ayrımı: [ESP] ntdll stub-alanındaysa çağrı STUB üzerinden
        # geldi (stub'un call [edx]'i bir slot itti) → arg'lar [ESP+8].
        # [ESP] çağıranın dönüş adresiyse DOĞRUDAN inline syscall → arg'lar [ESP+4].
        nt_base = getattr(self, 'nt_base', 0x77C00000)
        nt_stub_hi = getattr(self, 'nt_stub_hi', 0x77C80000)
        if nt_base <= ret0 < nt_stub_hi:
            arg_off, yol = esp + 8, 'stub'
        else:
            arg_off, yol = esp + 4, 'inline'
        name, argc, impl = self.ssn_meta.get(ssn, (f'SSN_{ssn:#x}', 6, None))
        args = [self._rd(arg_off + i*4) for i in range(min(argc, 11))]
        # ilk problarda tam bağlam yakala — params dizisi + UNICODE_STRING mesajları dahil
        if len(self.syscall_log) < 6:
            ek = [self._rd(arg_off + argc*4 + i*4) for i in range(6)]
            ekstra = ''
            if len(args) > 3 and 0x1000 < args[3] < 0xF0000000:
                pr = [self._rd(args[3] + i*4) for i in range(8)]
                ekstra = f' params@0x{args[3]:08x}={[hex(x) for x in pr]}'
                # mask ile işaretli string'leri çöz (NtRaiseHardError mesajı!)
                if len(args) > 2 and args[2]:
                    for bit in range(4):
                        if args[2] & (1 << bit) and bit < 4:
                            us = pr[bit] if bit < len(pr) else 0
                            if 0x1000 < us < 0xF0000000:
                                ln2, mx2, buf2 = (self._rd(us, 2), self._rd(us + 2, 2) & 0xFFFF, self._rd(us + 4))
                                if ln2 and 0x1000 < buf2 < 0xF0000000 and ln2 < 512:
                                    try:
                                        metin = bytes(self.uc.mem_read(buf2, ln2)).decode('utf-16-le', 'replace')
                                        ekstra += f' | US{bit}="{metin}"'
                                    except Exception:
                                        pass
            self.log(f"[SYSCALL-CTX] SSN={ssn:#x} {name} yol={yol} ret0=0x{ret0:08x} "
                     f"args={[hex(a) for a in args]} sonrası={[hex(a) for a in ek]}{ekstra}")
        st = self._syscall_dispatch(ssn, name, args)
        cur = uc.reg_read(UC_X86_REG_EIP)
        if cur != sysenter_addr:
            return  # akış yönlendirildi (NtContinue / handler vb.)
        uc.reg_write(UC_X86_REG_EAX, (st if isinstance(st, int) else 0) & 0xFFFFFFFF)
        uc.reg_write(UC_X86_REG_EIP, ret0)
        uc.reg_write(UC_X86_REG_ESP, esp + 4)

    def _syscall_dispatch(self, ssn, name, args):
        self.syscall_log.append((self.h.insn, ssn, name, [hex(a) for a in args]))
        impl = self.nt_impl.get(ssn)
        if impl is None:
            # V372d: gerçekçi varsayılan — çöp HANDLE argümanlı syscall'lar
            # gerçek Windows'ta STATUS_INVALID_HANDLE döndürür (0xC0000008)
            return 0xC0000008
        try:
            return impl(args)
        except Exception as e:
            self.log(f"[SYSCALL] {name} HATA: {e}")
            return 0xC0000001
