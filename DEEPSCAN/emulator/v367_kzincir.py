#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V367 — K-ZİNCİRİ UNICORN HARNESS (MVP_GOD_SSS_TIER_SIMULATOR_UI mimarisiyle)
================================================================================
Amaç: UNPACKED DLL'yi belleğe map et, Windows loader'ın yapacağını yap
(IAT doldur), sonra VMProtect EP stub'ını EMÜLE ET:
  - loader'ın çağırdığı TÜM API'leri shim'le (LoadLibraryA/GetProcAddress dahil)
  - her LoadLibrary/GetProcAddress çağrısını KAYDET → gerçek import listesi
  - RDTSC/CPUID/anti-debug shim (KozDbg 3.9.4 bilgisi)
  - OEP'e ulaşırsak DUMP
Kullanım: python3 v367_kzincir.py <dll> [--ep RVA] [--maxinsn N] [--trace]
"""
import struct, sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from capstone import *
from v367b_fake_modules import make_module_image, K32_EXPORTS, NT_EXPORTS, U32_EXPORTS

FAKE_MODULES = {
    'kernel32.dll': (0x77800000, K32_EXPORTS),  # V370: ntdll > kernel32 (gerçek Win7/Win10 düzeni)
    'ntdll.dll':    (0x77C00000, NT_EXPORTS),
    'user32.dll':   (0x77A00000, U32_EXPORTS),
    'kernelbase.dll': (0x77E00000, K32_EXPORTS),
    'msvcrt.dll':   (0x77600000, ['malloc','free','memcpy','memset','memmove','strlen','strcpy','strcmp','strncmp','_stricmp','printf','sprintf','qsort','bsearch','_errno','tolower','fseek','strtod','localeconv','_dsign','_lock','_unlock','_iob','calloc','realloc','wcslen','wcscpy']),
    'advapi32.dll': (0x77400000, ['RegOpenKeyExA','RegOpenKeyExW','RegQueryValueExA','RegQueryValueExW','RegCloseKey','RegSetValueExA','RegCreateKeyExA','RegDeleteKeyA','RegEnumKeyExA','SystemFunction036']),
    'd3dx9_43.dll': (0x77000000, ['D3DXVec4Transform']),
    'shell32.dll':  (0x76E00000, ['ShellExecuteA','ShellExecuteW','ShellExecuteExA','ShellExecuteExW','Shell_NotifyIconA','Shell_NotifyIconW','SHGetFolderPathA','SHGetFolderPathW','CommandLineToArgvW','DragAcceptFiles']),
    'ole32.dll':    (0x76C00000, ['CoCreateGuid','CoInitialize','CoUninitialize','CoTaskMemAlloc','CoTaskMemFree']),
    'imm32.dll':    (0x76A00000, ['ImmAssociateContextEx','ImmAssociateContext','ImmGetContext','ImmReleaseContext','ImmGetCompositionStringA','ImmGetCompositionStringW','ImmSetCompositionWindow','ImmSetCandidateWindow','ImmGetOpenStatus','ImmSetOpenStatus','ImmCreateContext','ImmDestroyContext','ImmGetVirtualDesktop','ImmIsUIMessageA','ImmIsUIMessageW']),
    'shlwapi.dll':  (0x76800000, ['PathFileExistsA','PathFileExistsW','PathStripPathA','PathStripPathW','PathRemoveFileSpecA','PathRemoveFileSpecW','PathFindFileNameA','PathFindFileNameW','PathAppendA','PathAppendW','PathCombineA','PathCombineW','PathIsDirectoryA','PathIsDirectoryW','StrStrA','StrStrW','StrStrIA','StrStrIW','StrCmpIA','StrCmpIW','StrToIntA','StrToIntW','SHDeleteKeyA','PathMatchSpecA','PathMatchSpecW']),
    'gdi32.dll':    (0x75400000, ['GetDeviceCaps','CreateCompatibleDC','CreateCompatibleBitmap','DeleteDC','DeleteObject','SelectObject','GetStockObject','BitBlt','CreateDIBSection','GetDIBits','SetDIBits','StretchBlt','TextOutA','TextOutW','GetTextMetricsA','GetTextMetricsW','SetTextColor','SetBkColor','SetBkMode','BeginPath','EndPath','FillPath','CreateFontA','CreateFontW','CreateSolidBrush','CreatePen','Rectangle','Ellipse','MoveToEx','LineTo','GetPixel','SetPixel','CreatePalette','RealizePalette','GetSystemPaletteEntries','SetDIBColorTable','GetDIBColorTable','GdiFlush']),
    'dwmapi.dll':   (0x75600000, ['DwmExtendFrameIntoClientArea','DwmIsCompositionEnabled','DwmEnableComposition','DwmFlush','DwmGetWindowAttribute','DwmSetWindowAttribute','DwmEnableBlurBehindWindow','DwmInvalidateIconicBitmaps','DwmSetIconicThumbnail','DwmSetIconicLivePreviewBitmap','DwmAttachMilContent','DwmDetachMilContent']),
    'dxgi.dll':     (0x75800000, ['CreateDXGIFactory','CreateDXGIFactory1','CreateDXGIFactory2','DXGID3D10CreateDevice','DXGID3D10CreateLayeredDevice','DXGID3D10GetLayeredDeviceSize','DXGID3D10RegisterLayers','DXGIGetDebugInterface','DXGIGetDebugInterface1','DXGIReportAdapterConfiguration','DXGIDumpJournal','SetAppMetadataString','TrimCopyScheduleBuffer','DXGIDeclareAdapterRemovalSupport','DXGIGetFrameStatistics']),
    'd3dx11_43.dll': (0x75200000, ['D3DX11CreateShaderResourceViewFromFileA','D3DX11CreateShaderResourceViewFromFileW','D3DX11CreateTextureFromFileA','D3DX11CreateTextureFromFileW','D3DX11CreateTextureFromMemory','D3DX11GetImageInfoFromFileA','D3DX11GetImageInfoFromFileW','D3DX11GetImageInfoFromMemory','D3DX11CreateSprite','D3DX11FilterTexture','D3DX11SaveTextureToFileA','D3DX11SaveTextureToFileW','D3DX11UnsetAllPSResources','D3DX11CreateAsyncShaderResourceViewProcessor','D3DX11CreateAsyncTextureProcessor','D3DX11CreateAsyncMemoryProcessor','D3DX11ComputeNormalMap']),
    'ws2_32.dll':   (0x76600000, ['WSAStartup','socket','connect','send','recv','closesocket','WSACleanup','htons','inet_addr','select']),
    'winmm.dll':    (0x76400000, ['timeBeginPeriod','timeEndPeriod','timeGetTime']),
    'msvcp140.dll': (0x76200000, ['?_Gettrue@_Locinfo@std@@QBEPBDXZ']),
    'vcruntime140.dll': (0x76000000, ['memmove']),
    'wtsapi32.dll': (0x75A00000, ['WTSSendMessageW','WTSSendMessageA','WTSGetActiveConsoleSessionId','WTSEnumerateSessionsW','WTSEnumerateSessionsA','WTSQuerySessionInformationW','WTSQueryUserToken','WTSEnumerateProcessesW','WTSDisconnectSession','WTSShutdownSystem','WTSLogoffSession','WTSTerminateProcess','WTSVirtualChannelOpen','WTSFreeMemory','WTSRegisterSessionNotification','WTSUnRegisterSessionNotification']),
    'd3d11.dll':    (0x75E00000, ['D3D11CreateDeviceAndSwapChain','D3D11CreateDevice','D3D11CoreCreateDevice','D3D11CoreCreateLayeredDevice','D3D11CoreGetLayeredDeviceSize','D3D11CoreRegisterLayers','D3DKMTCreateAllocation']),
    'd3dcompiler_43.dll': (0x75C00000, ['D3DCompile','D3DCompile2','D3DCompileFromFile','D3DDisassemble','D3DDisassembleRegion','D3DGetTraceInstructionOffsets','D3DGetInputSignatureBlob','D3DGetOutputSignatureBlob','D3DGetInputAndOutputSignatureBlob','D3DReflect','D3DCreateLinker','D3DLoadModule','D3DPreprocess','D3DReadFileToBlob','D3DWriteBlobToFile','D3DCompressShaders','D3DDecompressShaders','D3DCreateFunctionLinkingGraph','D3DGetBlobPart','D3DSetBlobPart','D3DCreateBlob']),
}

md = Cs(CS_ARCH_X86, CS_MODE_32)
BASE = 0x10000000

# ---------------- PE ----------------
class PE:
    def __init__(self, path):
        self.data = bytearray(open(path,'rb').read())
        d = self.data
        self.e_lfanew = struct.unpack_from('<I', d, 0x3c)[0]
        self.machine = struct.unpack_from('<H', d, self.e_lfanew+4)[0]
        assert self.machine == 0x14c, "32-bit değil"
        self.nsec = struct.unpack_from('<H', d, self.e_lfanew+6)[0]
        self.opt_size = struct.unpack_from('<H', d, self.e_lfanew+20)[0]
        opt = self.e_lfanew+24
        self.entry_rva = struct.unpack_from('<I', d, opt+16)[0]
        self.base = struct.unpack_from('<I', d, opt+28)[0]
        self.size_image = struct.unpack_from('<I', d, opt+56)[0]
        self.secs = []
        for i in range(self.nsec):
            so = opt+self.opt_size+i*40
            name = bytes(d[so:so+8]).rstrip(b'\0').decode('latin1')
            vsz, va, rsz, ra = struct.unpack_from('<IIII', d, so+8)
            self.secs.append(dict(name=name, va=va, vsz=vsz, rsz=rsz, ra=ra))
        dd = opt + 96
        self.import_rva, self.import_sz = struct.unpack_from('<II', d, dd+8)
        self.iat_rva, self.iat_sz = struct.unpack_from('<II', d, dd+12)
        self.tls_rva, self.tls_sz = struct.unpack_from('<II', d, dd+72)

    def rva2off(self, rva):
        for s in self.secs:
            if s['va'] <= rva < s['va']+max(s['vsz'], s['rsz']):
                if s['rsz'] == 0: return None
                return s['ra'] + (rva-s['va'])
        return None

    def cstr(self, rva):
        o = self.rva2off(rva)
        if o is None: return None
        e = self.data.index(b'\0', o)
        return bytes(self.data[o:e]).decode('latin1', 'replace')

# ---------------- K-ZİNCİRİ ORTAMI ----------------
STACK_BASE = 0x00200000   # K0
STACK_SIZE = 0x00100000
SHIM_BASE  = 0x0F000000   # K3: API shim sayfaları
HEAP_BASE  = 0x00400000   # K2
HEAP_SIZE  = 0x00800000
TEB_BASE   = 0x7FFDE000   # K1
PEB_BASE   = 0x7FFDF000
FAKE_NT    = 0x77C00000   # sahte ntdll
FAKE_K32   = 0x77800000   # sahte kernel32 (V370: ntdll'nin altında)
GDT_ADDR   = 0x30000000
MAGIC_RET  = 0x0F000010   # EP dönüş = koşu sonu

class KHarness:
    def __init__(self, path, verbose=False):
        self.dll_path_disk = path
        self.dll_path = os.environ.get('V370_PATH') or ('C:\\game\\' + os.path.basename(path))
        self.pe = PE(path)
        self.uc = Uc(UC_ARCH_X86, UC_MODE_32)
        self.verbose = verbose
        self.log = []
        self.api_log = []          # (api, args) kayıtları
        self.lib_handles = {}      # isim → fake handle
        self.proc_cache = {}       # (dll, isim) → shim adresi
        self.next_shim = SHIM_BASE + 0x1000
        self.shim_map = {}         # adres → (isim, argcount, impl)
        self.tsc = 0x12345678
        self.insn = 0
        self.crash = None
        self.oep_hit = None
        self.pending_threads = []   # (start, param, isim)
        self._setup()

    # ---- bellek kurulumu ----
    def _setup(self):
        uc, pe = self.uc, self.pe
        # imaj
        uc.mem_map(BASE, (pe.size_image + 0xFFF) & ~0xFFF)
        uc.mem_write(BASE, bytes(pe.data[:0x1000]))  # header
        for s in pe.secs:
            if s['rsz']:
                uc.mem_write(BASE+s['va'], bytes(pe.data[s['ra']:s['ra']+s['rsz']]))
        # RSZ=0 ama vsz>0 bölümler: UNPACKED dosyada zaten dolu (rsz>0 yazılmış olmalı)
        # yığın
        uc.mem_map(STACK_BASE, STACK_SIZE)
        # shim alanı
        uc.mem_map(SHAMEM := SHIM_BASE & ~0xFFF, 0x10000)
        # heap
        uc.mem_map(HEAP_BASE, HEAP_SIZE)
        self.heap_ptr = HEAP_BASE + 0x1000
        # TEB/PEB
        uc.mem_map(TEB_BASE, 0x10000)  # TEB + PEB + LDR modül girdileri (16+ modül)
        self._setup_gdt_fs()
        self._setup_peb_teb()
        self._setup_fake_modules()
        self._fill_iat()
        self._install_hooks()

    def _setup_gdt_fs(self):
        """FS hilesi: Unicorn 32-bit'te segment yükleme YOK (QEMU user-mode).
        Çözüm: FS base=0 kabul et → fs:[X] erişimi lineer X'e düşer.
        0. sayfayı (0x0-0x3000) TEB olarak map et, 0x30'da PEB işaretçisi.
        fs:[0x18] (TEB self) = 0 → [teb+Y] okumaları da aynı sayfaya düşer."""
        uc = self.uc
        uc.mem_map(0, 0x3000)  # null sayfa = TEB
        teb = bytearray(0x3000)
        struct.pack_into('<I', teb, 0x00, 0xFFFFFFFF)   # SEH zinciri boş
        struct.pack_into('<I', teb, 0x04, STACK_BASE)   # StackLimit
        struct.pack_into('<I', teb, 0x08, STACK_BASE+STACK_SIZE)  # StackBase
        struct.pack_into('<I', teb, 0x18, 0)            # Self → null TEB
        struct.pack_into('<I', teb, 0x30, PEB_BASE)     # ProcessEnvironmentBlock
        struct.pack_into('<I', teb, 0x34, 0)            # LastErrorValue
        struct.pack_into('<I', teb, 0xE0, STACK_BASE+STACK_SIZE-0x2000)
        uc.mem_write(0, bytes(teb))

    def _setup_peb_teb(self):
        uc = self.uc
        # TEB: +0x30 PEB, +4 stack limit/base, +0x18 TEB
        teb = bytearray(0x1000)
        struct.pack_into('<I', teb, 0x30, PEB_BASE)
        struct.pack_into('<I', teb, 0x18, TEB_BASE)
        struct.pack_into('<I', teb, 0x04, STACK_BASE)
        struct.pack_into('<I', teb, 0x08, STACK_BASE+STACK_SIZE)
        struct.pack_into('<I', teb, 0xE0, STACK_BASE+STACK_SIZE-0x2000)  # deallocation stack
        uc.mem_write(TEB_BASE, bytes(teb))
        # PEB: +2 BeingDebugged=0, +0x68 NtGlobalFlag=0, +0x0C Ldr
        peb = bytearray(0x1000)
        struct.pack_into('<B', peb, 2, 0)                    # BeingDebugged = 0
        struct.pack_into('<I', peb, 0x08, BASE)             # ImageBaseAddress ← KRİTİK (RVA→VA dönüşümü)
        # ProcessParameters (PEB+0x10): minimal RTL_USER_PROCESS_PARAMETERS
        pp = PEB_BASE + 0x800
        struct.pack_into('<I', peb, 0x10, pp)
        # ImagePathName (UNICODE_STRING) alanına yol yaz
        path = 'C:\\game\\metin2-mobware-v3.dll'
        pb = path.encode('utf-16-le') + b'\0\0'
        struct.pack_into('<HHI', peb, 0x850, len(pb)-2, len(pb), PEB_BASE+0x900)
        peb[0x900:0x900+len(pb)] = pb
        # RTL_USER_PROCESS_PARAMETERS başlangıcı: sadece ImagePathName (offset 0x38) doldur
        struct.pack_into('<HHI', peb, 0x800+0x38, len(pb)-2, len(pb), PEB_BASE+0x900)
        struct.pack_into('<I', peb, 0x0C, PEB_BASE+0x100)   # Ldr
        struct.pack_into('<I', peb, 0x68, 0)                # NtGlobalFlag
        struct.pack_into('<I', peb, 0x64, 4)                # NumberOfProcessors
        struct.pack_into('<H', peb, 0xA4, 10)               # OSCSDVersion? — değil: OSMajorVersion +0xA4
        struct.pack_into('<I', peb, 0xA4, 10)               # OSMajorVersion = Win10
        struct.pack_into('<I', peb, 0xA8, 0)                # OSMinorVersion
        _build = int(os.environ.get('V370_BUILD', '19045'))
        struct.pack_into('<I', peb, 0xAC, _build)          # OSBuildNumber (varsayılan 19045 22H2)
        struct.pack_into('<I', peb, 0xB0, 2)                # OSPlatformId = VER_PLATFORM_WIN32_NT
        struct.pack_into('<I', peb, 0xB8, 2)                # ImageSubsystem = WINDOWS_CUI (konsol)
        struct.pack_into('<I', peb, 0x1000-4, 0)            # pad
        uc.mem_write(PEB_BASE, bytes(peb))

    def _setup_fake_modules(self):
        """K1: export tablolu sahte modüller + PEB_LDR_DATA listesi."""
        uc = self.uc
        self.mod_registry = {}   # isim → base
        self.mod_stubs = {}      # isim → {api: stub_adres}
        next_base = 0x75000000
        _perturb = os.environ.get('V370_NTPERTURB')
        for name, (base, apis) in FAKE_MODULES.items():
            # V370: export isimleri ALFABETİK SIRALI olmalı (gerçek Windows gibi) —
            # loader ikili arama yapıyor; sırasız tablo aramayı bozuyordu!
            _apis = list(apis)
            if _perturb == '1' and name == 'ntdll.dll':
                _apis = ['AaaDummyV370'] + _apis   # tüm ordinalleri +1 kaydır
            if _perturb == '2' and name == 'kernel32.dll':
                _apis = ['AaaDummyV370'] + _apis   # kernel32 stub ofsetlerini kaydır
            img, stubs = make_module_image(base, name, sorted(_apis) if _apis else ['DllMain'])
            uc.mem_map(base, 0x40000)
            uc.mem_write(base, img)
            self.mod_registry[name] = base
            self.mod_stubs[name] = stubs
            # stub'ları shim_map'e kaydet
            n = API_IMPL.get('placeholder', (3,))[0]
            for api, addr in stubs.items():
                self.shim_map[addr] = (api, API_IMPL.get(api.lower(), (4,))[0], None, name)
        # PEB_LDR_DATA at PEB+0x100
        ldr = PEB_BASE + 0x100
        mods = list(self.mod_registry.items())
        entries = []
        for i, (name, base) in enumerate(mods):
            entries.append((PEB_BASE + 0x1000 + i*0x100, base, name))
        for i, (addr, base, name) in enumerate(entries):
            nxt = entries[(i+1) % len(entries)][0]
            prv = entries[(i-1) % len(entries)][0]
            b = bytearray(0x100)
            struct.pack_into('<II', b, 0x00, nxt, prv)
            struct.pack_into('<II', b, 0x08, nxt, prv)
            struct.pack_into('<II', b, 0x10, nxt, prv)
            struct.pack_into('<I', b, 0x18, base)
            nm = name.encode('utf-16-le') + b'\0\0'
            struct.pack_into('<HHI', b, 0x68, len(nm)-2, len(nm), addr+0x90)
            struct.pack_into('<HHI', b, 0x78, len(nm)-2, len(nm), addr+0x90)
            b[0x90:0x90+len(nm)] = nm
            uc.mem_write(addr, bytes(b))
        uc.mem_write(ldr+0x0C, struct.pack('<II', entries[0][0], entries[-1][0]))

    # ---- IAT doldurma (Windows loader davranışı) ----
    def _fill_iat(self):
        uc, pe = self.uc, self.pe
        self.iat_slots = []  # (slot_addr, dll, fname)
        imp = pe.import_rva
        while True:
            o = pe.rva2off(imp)
            if o is None: break
            oft, ts, fc, name_rva, ft = struct.unpack_from('<IIIII', pe.data, o)
            if name_rva == 0: break
            dll = pe.cstr(name_rva)
            arr = ft if ft else oft
            idx = 0
            while True:
                ao = pe.rva2off(arr + idx*4)
                if ao is None: break
                v = struct.unpack_from('<I', pe.data, ao)[0]
                if v == 0: break
                if v & 0x80000000:
                    fname = f"ordinal#{v & 0xFFFF}"
                else:
                    no = pe.rva2off(v)
                    fname = pe.cstr(v+2) if no else f"?{v:x}"
                slot = BASE + arr + idx*4
                if os.environ.get('V370_IAT_FILE'):
                    # V371: IAT slotunu DOSYA içeriğiyle bırak (VMP verisini bozma!)
                    self.iat_slots.append((slot, dll, fname))
                    idx += 1
                    continue
                shim = self._make_shim(dll, fname)
                uc.mem_write(slot, struct.pack('<I', shim))
                self.iat_slots.append((slot, dll, fname))
                idx += 1
            imp += 20
        print(f"[K] IAT dolduruldu: {len(self.iat_slots)} slot")
        for s, d, f in self.iat_slots:
            print(f"    0x{s:08x} {d:<30} {f}")

    # ---- API shim altyapısı ----
    def _make_shim(self, dll, fname):
        key = (dll.lower(), fname.lower())
        if key in self.proc_cache:
            return self.proc_cache[key]
        # 1) modül export'larındaki stub'ı kullan
        dl = dll.lower().rsplit('\\',1)[-1]
        for mn, stubs in getattr(self, 'mod_stubs', {}).items():
            if fname in stubs and (dl in mn or mn in dl or dl == 'unknown'):
                self.proc_cache[key] = stubs[fname]
                return stubs[fname]
        # 2) genel shim sayfasında yeni stub
        addr = self.next_shim
        self.next_shim += 8
        self.uc.mem_write(addr, b'\xC3')  # ret
        n = API_IMPL.get(fname.lower(), (4,))[0]
        self.shim_map[addr] = (fname, n, None, dll)
        self.proc_cache[key] = addr
        return addr

    def _install_hooks(self):
        uc = self.uc
        self.hook_code = uc.hook_add(UC_HOOK_CODE, self._on_code)
        self.hook_mem = uc.hook_add(UC_HOOK_MEM_INVALID, self._on_mem_invalid)
        self.hook_insn = uc.hook_add(UC_HOOK_INSN, self._on_cpuid, None, 1, 0, UC_X86_INS_CPUID)

    # ---- callback'ler ----
    def _on_cpuid(self, uc, user):
        """CPUID sahte çıktısı: GenuineIntel + aile. Anti-VM bayrakları temiz."""
        eax_in = uc.reg_read(UC_X86_REG_EAX)
        if eax_in == 0:
            uc.reg_write(UC_X86_REG_EAX, 0x0000000D)
            uc.reg_write(UC_X86_REG_EBX, 0x756E6547)  # Genuine
            uc.reg_write(UC_X86_REG_ECX, 0x6C65746E)
            uc.reg_write(UC_X86_REG_EDX, 0x49656E69)
        elif eax_in == 1:
            uc.reg_write(UC_X86_REG_EAX, 0x000206A7)   # Sandy Bridge
            uc.reg_write(UC_X86_REG_EBX, 0x00000800)
            uc.reg_write(UC_X86_REG_ECX, 0x81E8EE03)   # hypervisor biti=0
            uc.reg_write(UC_X86_REG_EDX, 0xBFEBFBFF)
        elif eax_in == 0x80000001:
            uc.reg_write(UC_X86_REG_EAX, 0)
            uc.reg_write(UC_X86_REG_EBX, 0)
            uc.reg_write(UC_X86_REG_ECX, 0x10000000)   # RDTSC destekli
            uc.reg_write(UC_X86_REG_EDX, 0)
        else:
            for r in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX):
                uc.reg_write(r, 0)
        return True

    def _on_code(self, uc, addr, size, user_data):
        self.insn += 1
        # talimat geçmişi (son 40)
        if not hasattr(self, 'hist'):
            self.hist = []
        self.hist.append((addr, size))
        if len(self.hist) > 40:
            self.hist.pop(0)
        # RDTSC yakalama (Unicorn INSN hook desteklemiyor → opcode taraması + atlama)
        if size == 2:
            try:
                b = uc.mem_read(addr, 2)
                if b == b'\x0f\x31':  # rdtsc
                    # V370 TSC modeli seçimi: V370_TSC=fast → 0.75 cycle/talimat (gerçek IPC),
                    # varsayılan → 4 cycle/talimat (eski model)
                    _tsm = os.environ.get('V370_TSC', '')
                    try:
                        _carpan = float(_tsm)          # V374: sayısal çarpan (ör. 1, 2, 0.5)
                    except ValueError:
                        _carpan = 0.75 if _tsm == 'fast' else 4
                    # V375: gerçekçi TSC tabanı (V370_TSCBASE, hex) — önyükleme süresi × GHz
                    try:
                        _tscbase = int(os.environ.get('V370_TSCBASE', '0'), 16)
                    except ValueError:
                        _tscbase = 0
                    self.tsc = _tscbase + 0x1000 + int(self.insn * _carpan) + (self.insn % 7)
                    uc.reg_write(UC_X86_REG_EAX, self.tsc & 0xFFFFFFFF)
                    uc.reg_write(UC_X86_REG_EDX, (self.tsc >> 32) & 0xFFFFFFFF)
                    uc.reg_write(UC_X86_REG_EIP, addr + 2)  # gerçek rdtsc'yi atla
            except: pass
        if addr == MAGIC_RET:
            self.log.append(f"[RET-MAGIC] DllMain dönüşü! insn #{self.insn}")
            uc.emu_stop()
            return
        if addr in self.shim_map:
            self._dispatch_api(uc, addr)
            return
        # OEP tespiti: .text içinde klasik prologue'a düşüş (imports çözüldükten sonra)
        if self.oep_hit is None and 0x10001000 <= addr < 0x10086000:
            code = uc.mem_read(addr, 3)
            if bytes(code) == b'\x55\x8b\xec' or bytes(code)[:1] == b'\xe9':
                self.oep_hit = addr
                self.log.append(f"[OEP] .text'e giriş: 0x{addr:08x} (insn #{self.insn})")

    def _dispatch_api(self, uc, addr):
        fname, argc, impl, dll = self.shim_map[addr]
        esp = uc.reg_read(UC_X86_REG_ESP)
        ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
        args = [struct.unpack('<I', uc.mem_read(esp+4+i*4, 4))[0] for i in range(min(argc, 8))]
        self.api_log.append((fname, dll, args, ret))
        if self.verbose or fname.lower() in TRACE_APIS:
            argstr = ', '.join(f'0x{a:08x}' for a in args)
            self.log.append(f"[API] {fname}({argstr}) @ret 0x{ret:08x} (insn #{self.insn})")
        # ---- implementasyonlar ----
        def retv(v):
            uc.reg_write(UC_X86_REG_EAX, v & 0xFFFFFFFF)

        # ================= V371: SANAL DOSYA SİSTEMİ (native + kernel32) =================
        fn = fname.lower()
        def _vfs_init():
            if not hasattr(self, 'vfs'):
                self.vfs = {}
                self.vfs_handles = {}
                self.vfs_next = 0x2ABC0000
                # DLL'nin kendi dosyasını kaydet (self-CRC için)
                try:
                    self.vfs[self.dll_path.lower()] = open(self.dll_path_disk, 'rb').read()
                except Exception:
                    pass
        def _vfs_path_from_oa(oa_ptr):
            """OBJECT_ATTRIBUTES* → yol string'i."""
            try:
                name_ptr = struct.unpack('<I', uc.mem_read(oa_ptr + 8, 4))[0]
                ln, mx, buf = struct.unpack('<HHI', uc.mem_read(name_ptr, 8))
                raw = bytes(uc.mem_read(buf, ln))
                p = raw.decode('utf-16-le', errors='replace')
                # \??\C:\... → C:\...
                for pre in ('\\??\\', '\\??', ''):
                    if p.startswith(pre):
                        p2 = p[len(pre):]
                        if p2 and (len(p2) > 1 and p2[1] == ':'):
                            return p2
                return p
            except Exception:
                return None
        def _vfs_open(path, handle_out, iosb):
            _vfs_init()
            key = (path or '').lower()
            for k, v in self.vfs.items():
                if key.endswith(k) or k.endswith(key) or key in k:
                    h = self.vfs_next; self.vfs_next += 4
                    self.vfs_handles[h] = [k, 0]
                    try:
                        uc.mem_write(handle_out, struct.pack('<I', h))
                        if iosb:
                            uc.mem_write(iosb, struct.pack('<II', 0, 1))  # Status, FILE_OPENED
                    except Exception:
                        pass
                    self.log.append(f"[VFS] AÇILDI: {path} → h=0x{h:x} ({len(v)} bayt)")
                    return 0  # STATUS_SUCCESS
            self.log.append(f"[VFS] BULUNAMADI: {path!r} (kayıtlı: {list(self.vfs.keys())})")
            return 0xC0000035  # STATUS_OBJECT_NAME_NOT_FOUND
        def _vfs_file(h):
            _vfs_init()
            return self.vfs_handles.get(h)

        if fn in ('ntopenfile', 'zwopenfile'):
            # (PHANDLE, ACCESS, POBJECT_ATTRIBUTES, PIO_STATUS_BLOCK, Share, Options)
            st = _vfs_open(_vfs_path_from_oa(args[2]), args[0], args[3]) if len(args) > 3 else 0xC0000000
            retv(st)
        elif fn in ('ntcreatefile', 'zwcreatefile'):
            # (PHANDLE, ACCESS, OA, IOSB, AllocSize*, Attributes, Share, Disposition, CreateOptions, EaBuffer, EaLen)
            st = _vfs_open(_vfs_path_from_oa(args[2]), args[0], args[3]) if len(args) > 3 else 0xC0000000
            retv(st)
        elif fn in ('ntreadfile', 'zwreadfile'):
            # (HANDLE, Event, Apc, Ctx, IOSB, Buffer, Length, ByteOffset*, Key)
            fh = _vfs_file(args[0]) if args else None
            if fh:
                data = self.vfs.get(fh[0], b'')
                ln = args[6] if len(args) > 6 else 0
                try:
                    off = struct.unpack('<I', uc.mem_read(args[7], 4))[0] if (len(args) > 7 and args[7]) else fh[1]
                except Exception:
                    off = fh[1]
                chunk = data[off:off+ln]
                try:
                    uc.mem_write(args[5], chunk)
                    if args[4]:
                        uc.mem_write(args[4], struct.pack('<II', 0, len(chunk)))
                except Exception:
                    pass
                fh[1] = off + len(chunk)
                self.log.append(f"[VFS] OKU h=0x{args[0]:x} off={off} len={ln} → {len(chunk)}")
                retv(0)
            else:
                retv(0xC0000008)  # INVALID_HANDLE
        elif fn in ('ntqueryinformationfile', 'zwqueryinformationfile'):
            # (HANDLE, IOSB, FileInfo*, Length, Class)
            fh = _vfs_file(args[0]) if args else None
            if fh and len(args) > 4:
                cls = args[4]
                data = self.vfs.get(fh[0], b'')
                if cls == 5:  # FileStandardInformation
                    try:
                        uc.mem_write(args[2], struct.pack('<QQIBB', ((len(data)+0xFFF)&~0xFFF), len(data), 1, 0, 0))
                        uc.mem_write(args[1], struct.pack('<II', 0, 24))
                    except Exception:
                        pass
                elif cls in (14, 15):  # FileName/Position
                    try:
                        if cls == 15:
                            uc.mem_write(args[2], struct.pack('<Q', fh[1]))
                            uc.mem_write(args[1], struct.pack('<II', 0, 8))
                    except Exception:
                        pass
                retv(0)
            else:
                retv(0xC0000008)
        elif fn in ('ntsetinformationfile', 'zwsetinformationfile'):
            fh = _vfs_file(args[0]) if args else None
            if fh and len(args) > 4 and args[4] == 15:  # FilePositionInformation
                try:
                    fh[1] = struct.unpack('<Q', uc.mem_read(args[2], 8))[0]
                except Exception:
                    pass
            retv(0)
        elif fn in ('ntclose', 'zwclose'):
            _vfs_init()
            if args and args[0] in self.vfs_handles:
                del self.vfs_handles[args[0]]
            retv(0)
        elif fn in ('createfilew', 'createfilea'):
            # (lpFileName, ..., ...) — geniş/dar yolu çöz
            try:
                if fn.endswith('w'):
                    raw = bytes(uc.mem_read(args[0], 512))
                    p = raw.split(b'\0\0')[0].decode('utf-16-le', errors='replace')
                else:
                    p = s(args[0])
            except Exception:
                p = None
            st = _vfs_open(p, 0, 0)
            if st == 0:
                retv(list(self.vfs_handles.keys())[-1])  # INVALID_HANDLE_VALUE yerine gerçek h
            else:
                retv(0xFFFFFFFF)  # INVALID_HANDLE_VALUE
        elif fn == 'readfile':
            # (hFile, Buffer, nToRead, *nRead, Overlapped)
            fh = _vfs_file(args[0]) if args else None
            if fh:
                data = self.vfs.get(fh[0], b'')
                ln = args[2]
                chunk = data[fh[1]:fh[1]+ln]
                try:
                    uc.mem_write(args[1], chunk)
                    if args[3]:
                        uc.mem_write(args[3], struct.pack('<I', len(chunk)))
                except Exception:
                    pass
                fh[1] += len(chunk)
                retv(1)
            else:
                retv(0)
        elif fn == 'getfilesize':
            fh = _vfs_file(args[0]) if args else None
            retv(len(self.vfs.get(fh[0], b'')) if fh else 0)
        elif fn == 'setfilepointer':
            fh = _vfs_file(args[0]) if args else None
            if fh:
                fh[1] = args[1] if len(args) > 1 else fh[1]
                retv(fh[1] & 0xFFFFFFFF)
            else:
                retv(0xFFFFFFFF)
        elif fn == 'closehandle':
            _vfs_init()
            if args and args[0] in self.vfs_handles:
                del self.vfs_handles[args[0]]
            retv(1)
        # ================= /V371 VFS =================
        def s(x):  # C string oku
            if not x: return ''
            try:
                out = b''
                while True:
                    c = uc.mem_read(x+len(out), 1)
                    if c == b'\0' or len(out) > 260: break
                    out += bytes(c)
                return out.decode('latin1', 'replace')
            except: return ''
        def ws(x):  # geniş string
            try:
                out = b''
                while True:
                    c = uc.mem_read(x+len(out), 2)
                    if c == b'\0\0' or len(out) > 520: break
                    out += bytes(c)
                return out.decode('utf-16-le', 'replace')
            except: return ''
        fn = fname.lower()
        if fn == 'loadlibrarya':
            name = s(args[0]); self.log.append(f"[LIB] LoadLibraryA(\"{name}\")"); retv(self._lib_handle(name))
        elif fn == 'loadlibraryw':
            name = ws(args[0]); retv(self._lib_handle(name))
        elif fn == 'getmodulehandlea':
            name = s(args[0]); self.log.append(f"[LIB] GetModuleHandleA(\"{name}\")"); retv(self._lib_handle(name) if name else BASE)
        elif fn == 'getmodulehandlew':
            name = ws(args[0]); self.log.append(f"[LIB] GetModuleHandleW(\"{name}\")"); retv(self._lib_handle(name) if name else BASE)
        elif fn == 'getprocaddress':
            h, proc = args[0], args[1]
            dllname = self.lib_handles.get(h, f'h{h:x}')
            if proc & 0xFFFF0000:
                pname = s(proc)
            else:
                pname = f"ordinal#{proc & 0xFFFF}"
            shim = self._make_shim(dllname, pname)
            self.api_log[-1] = (f"GetProcAddress→{pname}", dllname, args, ret)
            if self.verbose or True:
                self.log.append(f"[RESOLVE] {dllname}!{pname} → 0x{shim:08x}")
            retv(shim)
        elif fn == 'virtualalloc':
            size = args[1]
            addr = self._heap_alloc(size)
            retv(addr)
        elif fn in ('localalloc','globalalloc'):
            size = args[1] if len(args) > 1 else 0
            retv(self._heap_alloc(max(size, 16)))
        elif fn in ('localfree','globalfree','virtualfree'):
            retv(1)
        elif fn == 'getmodulefilenamew' or fn == 'getmodulefilenamea':
            buf = args[1] if fn.endswith('a') else args[2]
            path = getattr(self, 'dll_path', 'C:\\game\\module.dll')
            # V375: çağrı-bazlı dönüş değeri override — V370_GMFN1 / V370_GMFN2
            # (n. çağrının DÖNÜŞ DEĞERİNİ zorla; tampon yine gerçek yolu alır)
            _cn = getattr(self, '_gmfn_n', 0) + 1
            self._gmfn_n = _cn
            _ret = len(path)
            for _k in (1, 2, 3, 4):
                _ov = os.environ.get(f'V370_GMFN{_k}')
                if _ov is not None and _cn == _k:
                    try:
                        _ret = int(_ov)
                    except ValueError:
                        pass
            # V403: çağrı-bazlı dönüş override — tampon İÇERİĞİNİ DE değiştir
            # (V370_GMFNP<k>=yol: n. çağrının tamponuna farklı yol yaz)
            for _k in (1, 2, 3, 4):
                _ovp = os.environ.get(f'V370_GMFNP{_k}')
                if _ovp is not None and _cn == _k:
                    path = _ovp
                    _ret = len(_ovp)
            if fn.endswith('w'):
                b = path.encode('utf-16-le')+b'\0\0'
            else:
                b = path.encode('latin1')+b'\0'
            uc.mem_write(args[-2] if len(args)>1 else buf, b)
            retv(_ret)
        elif fn in ('pathstrippatha', 'pathstrippathw'):
            # V375: GERÇEK Windows semantiği — yolu sondaki '\'/'/' e kadar yerinde kırpa
            # (SHLWAPI PathStripPath: buffer'daki yolu dosya adına indirger, void döner)
            try:
                pbuf = args[0]
                wide = fn.endswith('w')
                if wide:
                    raw = bytes(uc.mem_read(pbuf, 1040))
                    s256 = raw.decode('utf-16-le', 'replace').split('\x00')[0]
                    stripped = s256.replace('/', '\\').rsplit('\\', 1)[-1]
                    uc.mem_write(pbuf, stripped.encode('utf-16-le') + b'\0\0')
                    self.log.append(f"[V375] PathStripPathW: {s256!r} → {stripped!r} @insn#{self.insn}")
                else:
                    raw = bytes(uc.mem_read(pbuf, 520))
                    s8 = raw.decode('latin1', 'replace').split('\x00')[0]
                    stripped = s8.replace('/', '\\').rsplit('\\', 1)[-1]
                    uc.mem_write(pbuf, stripped.encode('latin1') + b'\0')
                    self.log.append(f"[V375] PathStripPathA: {s8!r} → {stripped!r} @insn#{self.insn}")
                retv(0)
            except Exception as e:
                self.log.append(f"[V375] PathStripPath HATA: {e}")
                retv(0)
        elif fn == 'multibytetowidechar':
            src, srclen, dst, dstlen = args[3], args[4], (args[5] if len(args)>5 else 0), 0
            if srclen == -1:
                txt = s(src); n = len(txt)+1
            else:
                txt = s(src)[:srclen]; n = srclen
            if len(args) > 5 and args[5]:
                uc.mem_write(args[5], txt.encode('utf-16-le')[:args[6] if len(args)>6 else 1024]+b'\0\0')
            retv(n)
        elif fn == 'sleep':
            pass  # uyuma yok
        elif fn in ('messageboxa', 'messageboxw', 'messagoboxw'):
            # V370: IDOK döndür — loader hata kutusunu gösterip devam eder
            try:
                t = s(args[1]) if fn.endswith('a') else ws(args[1])
            except Exception:
                t = None
            self.log.append(f"[MSGBOX] text={t!r} caption=0x{args[2]:08x} @insn#{self.insn}")
            retv(1)
        elif fn == 'exitprocess' or fn == 'exitthread':
            self.log.append(f"[EXIT] {fname}({args[0]}) — koşu normal bitti")
            uc.emu_stop()
        elif fn in ('createthread',):
            start, param = args[2], args[3]
            self.pending_threads.append((start, param, f'thrd{len(self.pending_threads)}'))
            self.log.append(f"[THREAD] CreateThread(start=0x{start:08x}, param=0x{param:08x}) kuyruğa alındı")
            retv(0x7A000000 + len(self.pending_threads))  # sahte handle
        elif fn in ('ntcreatethreadex', 'zwcreatethreadex'):
            # NTSTATUS NtCreateThreadEx(PHANDLE out, ACCESS, POBJECTATTR, PROC, start, arg, flags, stack, stacksize, cbsize, PS_ATTRIBUTE_LIST)
            start = args[4]; param = args[5]
            self.pending_threads.append((start, param, f'nt{len(self.pending_threads)}'))
            if args[0]: uc.mem_write(args[0], struct.pack('<I', 0x7A000000 + len(self.pending_threads)))
            self.log.append(f"[THREAD] NtCreateThreadEx(start=0x{start:08x}, param=0x{param:08x}) kuyruğa alındı")
            retv(0)
        elif fn in ('resumethread',):
            self.log.append(f"[THREAD] ResumeThread({args[0]:#x}) — thread'ler ana koşu bitince çalışacak")
            retv(1)
        elif fn in ('waitforsingleobject','waitforsingleobjectex'):
            retv(0)  # WAIT_OBJECT_0
        elif fn in ('ntqueryinformationprocess','zwqueryinformationprocess'):
            retv(0)  # STATUS_SUCCESS; ProcessDebugPort=0 çıkışı
            if len(args) > 2:
                uc.mem_write(args[2], b'\0'*4)
        elif fn == 'gettickcount':
            retv(self.tsc & 0x7FFFFFFF)
        elif fn == 'queryperformancecounter':
            uc.mem_write(args[0], struct.pack('<II', self.tsc, 0)); retv(1)
        elif fn == 'isdebuggerpresent':
            retv(0)
        elif fn == 'checkremotedebuggerpresent':
            if args[1]: uc.mem_write(args[1], b'\0\0\0\0')
            retv(1)
        elif fn == 'getsystemtimeasfiletime':
            t = int(time.time()*10_000_000 + 116444736000000000)
            if args[0]: uc.mem_write(args[0], struct.pack('<II', t & 0xFFFFFFFF, t >> 32))
        elif fn == 'outputdebugstringa' or fn == 'outputdebugstringw':
            self.log.append(f"[ODS] {s(args[0]) if fn.endswith('a') else ws(args[0])}")
            retv(0)
        elif fn == 'getlasterror': retv(0)
        elif fn == 'setlasterror': pass
        elif fn == 'critical_section' in fn or 'initializecriticalsection' == fn:
            if args[0]: uc.mem_write(args[0], b'\0'*24)
        elif fn == 'getcurrentprocessid': retv(0x1234)
        elif fn == 'getcurrentthreadid': retv(0x999)
        elif fn == 'getcurrentprocess': retv(0xFFFFFFFF)
        elif fn == 'getcurrentthread': retv(0xFFFFFFFE)
        elif fn == 'tlsalloc':
            self.tls_idx = getattr(self, 'tls_idx', -1) + 1
            retv(self.tls_idx)
        elif fn == 'tlsgetvalue': retv(0)
        elif fn == 'tlssetvalue': retv(1)
        elif fn == 'entercriticalsection' or fn == 'leavecriticalsection': pass
        elif fn == 'getversion': retv(0x1DB10106)  # Win10 build
        elif fn == 'getprocessaffinitymask':
            if len(args) > 2 and args[2]: uc.mem_write(args[2], struct.pack('<I', 0xF))
            if len(args) > 3 and args[3]: uc.mem_write(args[3], struct.pack('<I', 0xF))
            retv(1)
        elif fn == 'setprocessaffinitymask' or fn == 'setthreadaffinitymask': retv(0xF)
        elif fn == 'iswow64process':
            # V370 varyant deneyleri: V370_NOWOW64=1 → 32-bit OS gibi davran
            wow = 0 if os.environ.get('V370_NOWOW64') else 1
            if args[1]: uc.mem_write(args[1], struct.pack('<I', wow))
            retv(1)
        elif fn == 'widechartomultibyte':
            retv(0)
        elif fn == 'ldrloaddll':
            # NTSTATUS LdrLoadDll(PWCHAR path, DWORD flags, PUNICODE_STRING name, PHANDLE mod)
            try:
                us = args[2]
                ln = struct.unpack('<H', uc.mem_read(us, 2))[0]
                ptr = struct.unpack('<I', uc.mem_read(us+4, 4))[0]
                nm = bytes(uc.mem_read(ptr, ln)).decode('utf-16-le', 'replace')
            except: nm = ''
            base = self._lib_handle(nm)
            if args[3]: uc.mem_write(args[3], struct.pack('<I', base))
            self.log.append(f"[LIB] LdrLoadDll(\"{nm}\") → 0x{base:08x}")
            retv(0)
        elif fn in ('ldrgetprocedureaddress','ldrgetprocedureaddressex'):
            h, a1, a2, out = args[0], args[1], args[2], args[3]
            dllname = next((n for n,b in self.mod_registry.items() if b == h), f'h{h:x}')
            try:
                ln = struct.unpack('<H', uc.mem_read(a1, 2))[0]
                ptr = struct.unpack('<I', uc.mem_read(a1+4, 4))[0]
                pname = bytes(uc.mem_read(ptr, ln)).decode('utf-16-le', 'replace') if ptr else ''
            except: pname = ''
            shim = self._make_shim(dllname, pname or 'unknown')
            if out: uc.mem_write(out, struct.pack('<I', shim))
            self.log.append(f"[RESOLVE] LdrGetProcedureAddress {dllname}!{pname} → 0x{shim:08x}")
            retv(0)
        elif fn == 'ntsetinformationthread':
            retv(0)  # ThreadHideFromDebugger başarı
        elif fn == 'getprocesswindowstation':
            # V403: GPWS dönüş override — gerçek süreçte HWINSTA tanıtıcısı
            # döner (genel shim 1 döndürüyordu; gerçek değer ≠ 1 → Δk adayı)
            _gp = os.environ.get('V403_GPWSRET', '')
            retv(int(_gp, 16) if _gp else 1)
        elif fn in ('getuserobjectinformationw','getuserobjectinformationa'):
            # (hObj, nIndex, pvInfo, cbInfo, pcchOut)
            nindex, pv, cb, pco = args[1], args[2], args[3], args[4]
            wide = fn.endswith('w')
            if nindex == 2:      # UOI_NAME → "WinSta0"
                txt = 'WinSta0'
            elif nindex == 3:    # UOI_TYPE → "WindowStation"
                txt = 'WindowStation'
            elif nindex == 1:    # UOI_FLAGS → USEROBJECTFLAGS{fInherit,fReserved,dwFlags}
                # V370 düzeltmesi: 12 baytın TAMAMI yazılmalı — dwFlags=WSF_VISIBLE
                # (önceki kod 8 bayt yazıyordu: dwFlags yığın çöpü kalıyordu →
                #  loader "Initialization error 3" veriyordu!)
                if pv: uc.mem_write(pv, struct.pack('<III', 0, 0, 1))  # fInherit=0, fReserved=0, dwFlags=WSF_VISIBLE
                retv(1)
                esp_fix = True
                txt = None
            else:
                txt = None
            if txt is not None:
                b = txt.encode('utf-16-le')+b'\0\0' if wide else txt.encode('latin1')+b'\0'
                if pv and cb >= len(b): uc.mem_write(pv, b)
                if pco: uc.mem_write(pco, struct.pack('<I', len(txt)))
                retv(1)
        elif fn in ('getwindowlonga','getwindowlongw'):
            retv(0x0010CFE0 if args[1] in (-16, 0xFFF0) else 0)  # GWL_STYLE-ish
        elif fn == 'getdevicecaps':
            retv({0:1024, 1:768, 2:32, 4:32, 12:1024, 118:96}.get(args[1], 0))
        elif fn == 'virtualquery':
            # (addr, pMBI, len) → MEMORY_BASIC_INFORMATION doldur
            if args[1] and args[2] >= 28:
                page = args[0] & ~0xFFF
                state, protect, typ = 0x1000, 0x04, 0x20000  # commit, RW, private
                if BASE <= args[0] < BASE + 0xC100000:
                    state, protect, typ = 0x1000, 0x02, 0x20000  # R/X private (imaj)
                uc.mem_write(args[1], struct.pack('<IIIIIII', page, 0x1000, page, state, protect, typ, 0x1000))
            retv(28)
        elif fn == 'getdesktopwindow':
            retv(0x00010014)
        elif fn == 'iswindow' or fn == 'iswindowvisible':
            retv(1)
        elif fn in ('wtssendmessagew','wtssendmessagea'):
            # (hServer, SessionId, pTitle, TitleLen, pMessage, MsgLen, Style, Timeout, pResponse, bWait)
            if len(args) > 8 and args[8]:
                uc.mem_write(args[8], struct.pack('<I', 1))  # IDOK
            retv(1)  # başarı
        elif fn == 'getsystemmetrics':
            retv({0:1024, 1:768, 2:16, 3:120, 4:8}.get(args[0], 0))
        elif fn == 'ntquerysysteminformation':
            retv(0xC0000004)  # STATUS_INFO_LENGTH_MISMATCH → bilgi yok
        elif fn == 'ntdelayexecution':
            pass
        elif fn in ('rtlinitunicodestring',):
            pass
        elif fn == 'rtlallocateheap':
            retv(self._heap_alloc(args[2] if len(args) > 2 else 16))
        elif fn == 'rtlfreeheap':
            retv(1)
        elif fn in ('memcpy','memmove','memset'):
            # cdecl: çağıran temizler — stdall temizleme YAPMA
            if fn == 'memset' and len(args) >= 3:
                uc.mem_write(args[0], bytes([args[1] & 0xFF]) * args[2])
                retv(args[0])
            esp -= argc*4  # cdecl düzeltme
            uc.reg_write(UC_X86_REG_ESP, esp)
            uc.reg_write(UC_X86_REG_EIP, ret)
            return
        else:
            # genel: 0 döndür (bool TRUE gerekenler için 1 daha güvenli olabilir)
            retv(1)
        # stdcall: args temizle + ret
        esp += 4 + argc*4
        uc.reg_write(UC_X86_REG_ESP, esp)
        uc.reg_write(UC_X86_REG_EIP, ret)

    def _lib_handle(self, name):
        name = (name or '').lower().replace('\\', '/')
        name = name.rsplit('/', 1)[-1]  # tam yolsa dosya adını al
        if name in self.mod_registry:
            return self.mod_registry[name]
        # bilinmeyen modül: genel sahte modül oluştur
        if name and name not in self.mod_registry:
            global NEXT_UNKNOWN
            base = 0x70000000 - len(self.mod_registry)*0x40000
            try:
                img, stubs = make_module_image(base, name or 'unknown.dll', ['DllMain'])
                self.uc.mem_map(base, 0x40000)
                self.uc.mem_write(base, img)
                self.mod_registry[name] = base
                self.mod_stubs[name] = stubs
                self.log.append(f"[MOD] yeni sahte modül: {name} @0x{base:08x}")
            except Exception as e:
                self.log.append(f"[MOD] {name} oluşturulamadı: {e}")
                return 0
            return base
        return 0

    def _heap_alloc(self, size):
        size = max(16, (size + 0xF) & ~0xF)
        a = self.heap_ptr
        self.heap_ptr += size + 0x10
        if self.heap_ptr > HEAP_BASE + HEAP_SIZE:
            # heap büyüt
            extra = 0x400000
            try: self.uc.mem_map(HEAP_BASE+HEAP_SIZE, extra)
            except: pass
            # basitlik: ileride patlarsa görürüz
        return a

    def _on_mem_invalid(self, uc, access, address, size, value, user):
        """Erişilemeyen bellek: FETCH = kontrol kaybı (durdur); RW = otomatik map."""
        page = address & ~0xFFF
        if access in (UC_MEM_FETCH_UNMAPPED, UC_MEM_FETCH_PROT):
            eip = uc.reg_read(UC_X86_REG_EIP)
            self.crash = f"FETCH-UNMAPPED 0x{address:08x} (EIP 0x{eip:08x}) — kontrol kaybı"
            self.log.append(f"[CRAWL] {self.crash}")
            uc.emu_stop()
            return False
        try:
            uc.mem_map(page, 0x1000)
            self.log.append(f"[MAP] sayfa 0x{page:08x} otomatik map (erişim 0x{address:08x})")
            return True
        except:
            pass
        eip = uc.reg_read(UC_X86_REG_EIP)
        self.crash = f"EIP 0x{eip:08x} erişim 0x{address:08x} (access={access}, size={size})"
        self.log.append(f"[CRASH] {self.crash}")
        try:
            code = bytes(uc.mem_read(eip, 16))
            for ins in md.disasm(code, eip):
                self.log.append(f"    0x{ins.address:08x}: {ins.mnemonic} {ins.op_str}")
                break
        except: pass
        return False

    # ---- koşu ----
    def run(self, ep_rva, max_insn=50_000_000, as_dll=True):
        uc = self.uc
        esp = STACK_BASE + STACK_SIZE - 0x8000
        if as_dll:
            # DllMain(hinstDLL, fdwReason, lpReserved) çağrı çerçevesi
            uc.mem_write(esp-4, struct.pack('<I', 0))          # lpReserved
            uc.mem_write(esp-8, struct.pack('<I', 1))          # DLL_PROCESS_ATTACH
            uc.mem_write(esp-12, struct.pack('<I', BASE))      # hinstDLL
            uc.mem_write(esp-16, struct.pack('<I', MAGIC_RET)) # dönüş
            uc.reg_write(UC_X86_REG_ESP, esp-16)
        else:
            uc.mem_write(esp-4, struct.pack('<I', MAGIC_RET))
            uc.reg_write(UC_X86_REG_ESP, esp-4)
        uc.reg_write(UC_X86_REG_EBP, 0)
        start = BASE + ep_rva
        print(f"[K] EP: 0x{start:08x}, talimat bütçesi: {max_insn:,}")
        t0 = time.time()
        try:
            uc.emu_start(start, MAGIC_RET, 0, max_insn)
        except UcError as e:
            self.crash = self.crash or f"UcError: {e} @EIP 0x{uc.reg_read(UC_X86_REG_EIP):08x}"
            self.log.append(f"[ERR] {self.crash}")
        # ---- K5: kooperatif thread zamanlayıcı ----
        round_no = 0
        while self.pending_threads and round_no < 4:
            batch = self.pending_threads[:]
            self.pending_threads = []
            round_no += 1
            for start, param, tname in batch:
                self.log.append(f"[K5] {tname} başlatılıyor: 0x{start:08x} (param 0x{param:08x})")
                esp = STACK_BASE + STACK_SIZE - 0x10000 - round_no*0x8000
                try:
                    self.uc.mem_write(esp-4, struct.pack('<I', MAGIC_RET))
                    self.uc.reg_write(UC_X86_REG_ESP, esp-4)
                    self.uc.reg_write(UC_X86_REG_EBP, 0)
                    self.uc.reg_write(UC_X86_REG_EAX, param)
                    self.uc.reg_write(UC_X86_REG_ECX, param)
                    self.uc.reg_write(UC_X86_REG_EDX, param)
                except Exception as e:
                    self.log.append(f"[K5] stack kurulamadı: {e}")
                    continue
                try:
                    self.uc.emu_start(start, MAGIC_RET, 0, max_insn)
                except UcError as e:
                    self.log.append(f"[K5] {tname} hata: {e}")
                self.log.append(f"[K5] {tname} bitti: insn toplam {self.insn:,}")
        dt = time.time() - t0
        print(f"[K] Bitti: {self.insn:,} talimat, {dt:.1f}s, crash={self.crash}")
        print(f"[K] Son EIP: 0x{uc.reg_read(UC_X86_REG_EIP):08x}")
        print("[K] Son 25 talimat:")
        from collections import Counter as _C
        sec_hits = _C()
        for a, sz in self.hist[-25:]:
            sec = '.UzA2' if 0x506000 <= a-BASE < 0xBF61B0 else ('.UzA0' if 0x1b6000 <= a-BASE < 0x504883 else ('.text' if 0x1000 <= a-BASE < 0x86000 else '?'))
            sec_hits[sec] += 1
            try:
                code = bytes(uc.mem_read(a, min(sz, 16)))
                ins = next(md.disasm(code, a))
                print(f"    0x{a:08x} [{sec}] {ins.mnemonic} {ins.op_str}")
            except Exception:
                print(f"    0x{a:08x} [{sec}] (okunamadı)")
        print(f"[K] Geçmiş bölüm dağılımı: {dict(sec_hits)}")
        return self

    def call_vm_stub(self, entry_va, ctx=None, budget=3_000_000):
        """VM stub'ını güvenli argüman arenasıyla çağır.
        Arena: 0x20000000, 16 sayfa; registerler arena işaretçileri;
        [ESP]=MAGIC_RET, [ESP+4..]=arena işaretçileri (arg1..arg6)."""
        uc = self.uc
        ARENA = 0x20000000
        try:
            uc.mem_map(ARENA, 0x10000)
        except Exception:
            pass
        # arena içeriği: kendi kendine işaret eden dwords (geçerli pointer'lar)
        for off in range(0, 0x10000, 4):
            pass  # tek seferde yaz:
        arena = struct.pack('<I', ARENA + 0x100) * (0x10000 // 4)
        uc.mem_write(ARENA, arena)
        esp = STACK_BASE + STACK_SIZE - 0x4000
        frame = [
            MAGIC_RET,
            ARENA + 0x100, ARENA + 0x200, ARENA + 0x300, ARENA + 0x400,
            ARENA + 0x500, ARENA + 0x600,
        ]
        uc.mem_write(esp - len(frame)*4, b''.join(struct.pack('<I', x) for x in frame))
        uc.reg_write(UC_X86_REG_ESP, esp - len(frame)*4)
        uc.reg_write(UC_X86_REG_EBP, esp + 0x100)
        uc.reg_write(UC_X86_REG_EAX, ARENA + 0x100)
        uc.reg_write(UC_X86_REG_EBX, ARENA + 0x200)
        uc.reg_write(UC_X86_REG_ECX, ARENA + 0x300)
        uc.reg_write(UC_X86_REG_EDX, ARENA + 0x400)
        uc.reg_write(UC_X86_REG_ESI, ARENA + 0x500)
        uc.reg_write(UC_X86_REG_EDI, ARENA + 0x600)
        self.insn = 0
        self.crash = None
        try:
            uc.emu_start(entry_va, MAGIC_RET, 0, budget)
        except UcError as e:
            if not self.crash:
                self.crash = f"UcError: {e}"
        return dict(insn=self.insn, crash=self.crash,
                    apis=[(f, d) for (f, d, a, r) in self.api_log],
                    log_tail=self.log[-30:])

    def report(self, out_json):
        seen = {}
        for fname, dll, args, ret in self.api_log:
            seen.setdefault((dll, fname), 0)
            seen[(dll, fname)] += 1
        rep = dict(
            insn=self.insn, crash=self.crash, oep=(hex(self.oep_hit) if self.oep_hit else None),
            api_calls=len(self.api_log),
            distinct_resolved=sorted(f"{d}!{f}" for (d, f) in seen.items()),
            log_tail=self.log[-80:],
        )
        json.dump(rep, open(out_json, 'w'), indent=1, ensure_ascii=False)
        print(f"[K] Rapor: {out_json}")
        print(f"    API çağrısı: {rep['api_calls']}, farklı API: {len(rep['distinct_resolved'])}")
        if rep['distinct_resolved']:
            print("    Çözülen importlar (ilk 40):")
            for x in rep['distinct_resolved'][:40]: print(f"      {x}")
        return rep

API_IMPL = {
    # isim → (stdcall arg sayısı, özel)
    'loadlibrarya': (1,), 'loadlibraryw': (1,), 'getmodulehandlea': (1,), 'getmodulehandlew': (1,),
    'getprocaddress': (2,), 'virtualalloc': (4,), 'virtualfree': (3,), 'virtualprotect': (4,),
    'localalloc': (2,), 'localfree': (1,), 'localrealloc': (3,),
    'globalalloc': (2,), 'globalfree': (1,),
    'getmodulefilenamew': (3,), 'getmodulefilenamea': (3,),
    'multibytetowidechar': (6,), 'widechartomultibyte': (6,),
    'sleep': (1,), 'exitprocess': (1,), 'exitthread': (1,),
    'gettickcount': (0,), 'queryperformancecounter': (1,),
    'isdebuggerpresent': (0,), 'checkremotedebuggerpresent': (2,),
    'getsystemtimeasfiletime': (1,), 'outputdebugstringa': (1,),
    'getlasterror': (0,), 'setlasterror': (1,),
    'initializecriticalsection': (1,), 'entercriticalsection': (1,), 'leavecriticalsection': (1,),
    'deletecriticalsection': (1,),
    'getcurrentprocessid': (0,), 'getcurrentthreadid': (0,),
    'getcurrentprocess': (0,), 'getcurrentthread': (0,),
    'tlsalloc': (0,), 'tlsgetvalue': (1,), 'tlssetvalue': (2,),
    'getversion': (0,), 'getprocessaffinitymask': (3,),
    'setprocessaffinitymask': (1,), 'setthreadaffinitymask': (2,),
    'ntqueryinformationprocess': (5,), 'iswow64process': (2,),
    'getmodulehandleexw': (3,), 'getmodulehandleexa': (3,),
    'disablethreadlibrarycalls': (1,), 'heapalloc': (3,), 'heapfree': (3,),
    'heapcreate': (3,), 'heapdestroy': (1,), 'getprocessheap': (0,),
    'closehandle': (1,), 'getstartupinfow': (1,), 'getstartupinfoa': (1,),
    # V371: dosya I/O argc'leri
    'ntopenfile': (6,), 'zwopenfile': (6,), 'ntcreatefile': (11,), 'zwcreatefile': (11,),
    'ntreadfile': (9,), 'zwreadfile': (9,), 'ntwritefile': (9,), 'zwwritefile': (9,),
    'ntqueryinformationfile': (5,), 'zwqueryinformationfile': (5,),
    'ntsetinformationfile': (5,), 'zwsetinformationfile': (5,),
    'ntclose': (1,), 'zwclose': (1,),
    'createfilew': (7,), 'createfilea': (7,), 'readfile': (5,), 'getfilesize': (2,),
    'setfilepointer': (4,), 'getfilesizeex': (2,), 'setfilepointerex': (4,),
    'interlockedincrement': (1,), 'interlockeddecrement': (1,),
    # mobware IAT + Win32 standartları
    'getprocesswindowstation': (0,), 'getuserobjectinformationw': (5,),
    'getuserobjectinformationa': (5,), 'pathstrippatha': (1,), 'pathstrippathw': (1,),
    'getwindowlonga': (2,), 'getwindowlongw': (2,), 'setwindowlonga': (3,),
    'getdevicecaps': (2,), 'shell_notifyicona': (3,), 'shell_notifyiconw': (3,),
    'immassociatecontextex': (3,), 'globalfree': (1,), 'globalalloc': (2,),
    'virtualquery': (3,), 'virtualqueryex': (4,), 'freelibrary': (1,),
    'freelibraryandexitthread': (2,), 'd3d11createdeviceandswapchain': (13,),
    'd3dcompile': (9,), 'd3dx11createshaderresourceviewfromfilea': (7,),
    'd3dx11createshaderresourceviewfromfilew': (7,), 'wtssendmessagew': (10,), 'wtssendmessagea': (10,),
    'getuserdefaultlangid': (0,), 'getsystemdefaultlangid': (0,),
    'getsystemmetrics': (1,), 'iswindow': (1,), 'iswindowvisible': (1,),
    'getdesktopwindow': (0,), 'getforegroundwindow': (0,),
    'getcurrentdirectoryw': (2,), 'getcurrentdirectorya': (2,),
    'setcurrentdirectoryw': (1,), 'gettemppathw': (2,),
    'findwindoww': (2,), 'findwindowa': (2,), 'getwindowthreadprocessid': (2,),
    'enumwindows': (2,), 'getclassnamea': (3,), 'getclassnamew': (3,),
    'messagoboxw': (4,), 'messageboxw': (4,), 'messageboxa': (4,),
    'getlastactivepopup': (1,), 'getprocesswindowstation': (0,),
}
TRACE_APIS = {'loadlibrarya','loadlibraryw','getprocaddress','getmodulehandlea','virtualalloc','virtualprotect'}

if __name__ == '__main__':
    dll = sys.argv[1] if len(sys.argv) > 1 else '/home/z/my-project/download/Singularity_final.UNPACKED.dll'
    verbose = '--verbose' in sys.argv
    h = KHarness(dll, verbose=verbose)
    h.run(h.pe.entry_rva, max_insn=int(sys.argv[sys.argv.index('--maxinsn')+1]) if '--maxinsn' in sys.argv else 30_000_000)
    out = os.path.splitext(os.path.basename(dll))[0]
    h.report(f'/home/z/my-project/work/binaries/v367_{out}_kzincir.json')
    print("\n--- LOG SONU ---")
    for l in h.log[-40:]: print(l)
