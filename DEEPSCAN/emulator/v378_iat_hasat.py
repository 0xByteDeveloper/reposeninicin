#!/usr/bin/env python3
"""V378 EK: İSİM→SLOT TABLOSU (IAT REBUILD) — statik hasat.
UNPACKED.dll (çalışma-anı dökümü) içindeki shim-adresli dword'leri tara:
  slot_değeri ∈ sahte-modül stub aralıkları → API adı (stub_map tersinden).
Çıktı: slot_adresi → (modül, API adı) — isim envanteriyle (521 ad) korelasyon."""
import sys, struct
sys.path.insert(0, '/home/z/my-project/scripts')
from v367b_fake_modules import make_module_image, K32_EXPORTS, NT_EXPORTS, U32_EXPORTS

WORK = '/home/z/my-project/work'
BASE = 0x10000000

# v367_kzincir FAKE_MODULES ile birebir
FAKE_MODULES = {
    'kernel32.dll': (0x77800000, K32_EXPORTS),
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
    'wtsapi32.dll': (0x75A00000, ['WTSSendMessageW','WTSSendMessageA','WTSGetActiveConsoleSessionId','WTSEnumerateSessionsW','WTSEnumerateSessionsA','WTSQuerySessionInformationW','WTSQueryUserToken','WTSEnumerateProcessesW','WTSDisconnectSession','WTSShutdownSystem','WTSLogoffSession','WTSTerminateSession','WTSVirtualChannelOpen','WTSFreeMemory','WTSRegisterSessionNotification','WTSUnRegisterSessionNotification']),
    'd3d11.dll':    (0x75E00000, ['D3D11CreateDeviceAndSwapChain','D3D11CreateDevice','D3D11CoreCreateDevice','D3D11CoreCreateLayeredDevice','D3D11CoreGetLayeredDeviceSize','D3D11CoreRegisterLayers','D3DKMTCreateAllocation']),
    'd3dcompiler_43.dll': (0x75C00000, ['D3DCompile','D3DCompile2','D3DCompileFromFile','D3DDisassemble','D3DDisassembleRegion','D3DGetTraceInstructionOffsets','D3DGetInputSignatureBlob','D3DGetOutputSignatureBlob','D3DGetInputAndOutputSignatureBlob','D3DReflect','D3DCreateLinker','D3DLoadModule','D3DPreprocess','D3DReadFileToBlob','D3DWriteBlobToFile','D3DCompressShaders','D3DDecompressShaders','D3DCreateFunctionLinkingGraph','D3DGetBlobPart','D3DSetBlobPart','D3DCreateBlob']),
}

# 1) stub haritalarını yeniden kur (harness ile birebir: sorted(apis))
stub_to_api = {}   # stub_adres → (modül, api)
modul_aralik = []
for ad, (taban, apis) in FAKE_MODULES.items():
    img, stubs = make_module_image(taban, ad, sorted(apis) if apis else ['DllMain'])
    for api, adres in stubs.items():
        stub_to_api[adres] = (ad, api)
    modul_aralik.append((taban, taban + len(img), ad))
print(f"{len(stub_to_api)} stub haritalandı, {len(modul_aralik)} modül")

# 2) MOB UNPACKED imajı tara
img = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
e_lfanew = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e_lfanew+6:e_lfanew+8])[0]
opt_size = struct.unpack('<H', img[e_lfanew+20:e_lfanew+22])[0]
sec_off = e_lfanew + 24 + opt_size
bolumler = []
for i in range(nsec):
    s = img[sec_off+40*i:sec_off+40*i+40]
    bn = s[:8].rstrip(b'\0').decode(errors='replace')
    vsize, vaddr, rsize, raddr = struct.unpack('<IIII', s[8:24])
    bolumler.append((bn, vaddr, vsize, raddr, rsize))

bulunan = []
for bn, vaddr, vsize, raddr, rsize in bolumler:
    n = min(vsize, rsize) // 4
    for i in range(n):
        v = struct.unpack_from('<I', img, raddr + i*4)[0]
        if v in stub_to_api:
            slot_adr = BASE + vaddr + i*4
            bulunan.append((slot_adr, v, bn, stub_to_api[v][0], stub_to_api[v][1]))

print(f"\n=== BULUNAN SLOT YAZILARI: {len(bulunan)} ===")
for slot, v, bn, mod, api in bulunan[:60]:
    print(f"  [0x{slot:08x}] ({bn}) = 0x{v:08x} → {mod}!{api}")

# 3) slot kümeleme (tablo bölgesi) + isim envanteriyle korelasyon
if bulunan:
    from collections import Counter
    kume = Counter((s >> 12) << 12 for s, *_ in bulunan)
    print("\n=== SLOT SAYFALARI ===")
    for p, n in kume.most_common(10):
        print(f"  0x{p:08x}: {n} slot")
    env = json.load(open(f'{WORK}/v376/mob_isim_envanteri.json')) if False else None
    import json
    env = json.load(open(f'{WORK}/v376/mob_isim_envanteri.json'))
    isimler = set(e[2] for e in env)
    eslesen = sum(1 for _, _, _, _, api in bulunan if api in isimler)
    print(f"\nisim envanteriyle eşleşen: {eslesen}/{len(bulunan)} (envanter {len(isimler)} ad)")
    json.dump([[hex(s), hex(v), bn, mod, api] for s, v, bn, mod, api in bulunan],
              open(f'{WORK}/v378/iat_slot_esleme.json', 'w'), ensure_ascii=False, indent=1)
    print("→ iat_slot_esleme.json yazıldı")
