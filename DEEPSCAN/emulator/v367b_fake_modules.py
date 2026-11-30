#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367b — Sahte Windows modülleri: export tablolu kernel32/ntdll/user32 PE'leri.
VMProtect loader'ı export yürüyerek API'leri isim/hash ile bulur — gerçek isimler gerekli."""
import struct

def build_fake_module(base, dll_name, exports, stub_alloc=None, map_size=0x40000):
    """exports: [(isim, ...)] — her biri benzersiz stub adresi alır.
    Dönen: (yazılacak_bytes, {isim: stub_adres}) — stub adresleri modül içindedir."""
    N = len(exports)
    # DİNAMİK yerleşim (N'e göre):
    # 0x0000: PE header (0x1000)
    # 0x1000: export directory (0x28)
    # 0x1100: fonksiyon adres tablosu (N*4)
    # sonra:  isim işaretçi tablosu (N*4)
    # sonra:  ordinal tablosu (N*2)
    # sonra:  isim stringleri
    # sonra:  stub'lar (her biri 8 bayt, 0x10 hizalı)
    img = bytearray(map_size)
    FUNCS_RVA = 0x1100
    NAMES_RVA = (FUNCS_RVA + N*4 + 3) & ~3
    ORDS_RVA = (NAMES_RVA + N*4 + 1) & ~1
    name_str_base = (ORDS_RVA + N*2 + 3) & ~3
    # --- MZ/PE ---
    img[0:2] = b'MZ'
    struct.pack_into('<I', img, 0x3C, 0x40)
    pe = 0x40
    img[pe:pe+4] = b'PE\0\0'
    struct.pack_into('<H', img, pe+4, 0x14c)   # i386
    struct.pack_into('<H', img, pe+6, 1)       # 1 bölüm
    struct.pack_into('<H', img, pe+20, 0xE0)   # opt header boyutu
    struct.pack_into('<H', img, pe+22, 0x2102) # DLL, 32-bit
    opt = pe+24
    struct.pack_into('<H', img, opt, 0x10B)    # PE32
    struct.pack_into('<I', img, opt+28, base)  # ImageBase
    struct.pack_into('<I', img, opt+56, map_size)  # SizeOfImage
    # data directory[0] = export → 0x1000
    struct.pack_into('<II', img, opt+96, 0x1000, 0x28 + N*10 + 256)
    # bölüm tablosu (opt+96+128*4 = opt+608... PE32 dd 16 adet → bölüm tablosu pe+24+0xE0)
    sec = pe + 24 + 0xE0
    img[sec:sec+8] = b'.exp\0\0\0\0'
    struct.pack_into('<IIII', img, sec+8, map_size-0x1000, 0x1000, map_size-0x1000, 0x1000)
    struct.pack_into('<I', img, sec+36, 0x60000020)  # code|exec|read
    # --- export directory ---
    EXP = 0x1000
    dll_name_b = dll_name.encode()+b'\0'
    img[name_str_base:name_str_base+len(dll_name_b)] = dll_name_b
    # stub alanı: stringlerden sonra (4KB pay) 0x10 hizalı
    STUB_RVA = (name_str_base + 4096 + 15) & ~15
    struct.pack_into('<I', img, EXP+0, 0)           # Characteristics
    struct.pack_into('<I', img, EXP+4, 0x5B100000)  # TimeDateStamp
    struct.pack_into('<H', img, EXP+8, 0)           # MajorVersion
    struct.pack_into('<H', img, EXP+10, 0)
    struct.pack_into('<I', img, EXP+12, name_str_base)  # Name RVA
    struct.pack_into('<I', img, EXP+16, 1)          # OrdinalBase
    struct.pack_into('<I', img, EXP+20, N)          # NumberOfFunctions
    struct.pack_into('<I', img, EXP+24, N)          # NumberOfNames
    struct.pack_into('<I', img, EXP+28, FUNCS_RVA)     # AddressOfFunctions
    struct.pack_into('<I', img, EXP+32, NAMES_RVA)     # AddressOfNames
    struct.pack_into('<I', img, EXP+36, ORDS_RVA)     # AddressOfNameOrdinals
    # --- tablolar + isimler + stub'lar ---
    str_off = name_str_base + len(dll_name_b)
    stub_map = {}
    for i, (name, *_) in enumerate(sorted(exports)):
        nb = name.encode()+b'\0'
        img[str_off:str_off+len(nb)] = nb
        struct.pack_into('<I', img, NAMES_RVA + i*4, str_off)      # isim RVA
        struct.pack_into('<H', img, ORDS_RVA + i*2, i)            # ordinal
        stub_rva = STUB_RVA + i*16
        struct.pack_into('<I', img, FUNCS_RVA + i*4, stub_rva)     # fonksiyon RVA
        # Gerçekçi API prologu (inline-hook tespitine karşı):
        # mov edi,edi; push ebp; mov ebp,esp; push -1; push imm; mov eax,fs:[0]; ...; ret
        prologue = bytes([
            0x8B, 0xFF,             # mov edi, edi
            0x55,                   # push ebp
            0x8B, 0xEC,             # mov ebp, esp
            0x6A, 0xFF,             # push -1
            0x68, 0x10, 0x00, 0x00, 0x10,  # push 0x10000010
            0x64, 0xA1, 0x00, 0x00, 0x00, 0x00,  # mov eax, fs:[0]
        ]) + b'\xC3'
        img[stub_rva:stub_rva+len(prologue)] = prologue
        stub_map[name] = base + stub_rva
        str_off += len(nb)
    # imajı stub alanının sonuna kadar yaz (dinamik boyut)
    end_off = min(map_size, ((STUB_RVA + N*8 + 0xFFF) & ~0xFFF))
    return bytes(img[:end_off]), stub_map

# ---- API listeleri ----
K32_EXPORTS = [
    'AllocConsole','Beep','CharUpperBuffW','CloseHandle','CopyFileW','CreateEventW','CreateFileA','CreateFileW','CreateMutexW','CreateThread','DebugBreak','DecodePointer','DeleteCriticalSection','DeleteFileA','DisableThreadLibraryCalls','EnterCriticalSection','EnumProcessModules','ExitProcess','ExitThread','FindClose','FindFirstFileA','FindFirstFileW','FindNextFileW','FlushInstructionCache','FormatMessageA','FreeConsole','FreeLibrary','GetACP','GetCommandLineA','GetCommandLineW','GetCurrentProcess','GetCurrentProcessId','GetCurrentThread','GetCurrentThreadId','GetDriveTypeW','GetEnvironmentVariableA','GetFileAttributesW','GetFileSize','GetFileType','GetLastError','GetLocalTime','GetLogicalDrives','GetModuleFileNameA','GetModuleFileNameW','GetModuleHandleA','GetModuleHandleExA','GetModuleHandleExW','GetModuleHandleW','GetNativeSystemInfo','GetOEMCP','GetProcAddress','GetProcessAffinityMask','GetProcessHeap','GetStartupInfoW','GetSystemDirectoryW','GetSystemInfo','GetSystemTime','GetSystemTimeAsFileTime','GetTickCount','GetTickCount64','GetUserDefaultUILanguage','GetVersion','GetVersionExA','GetVersionExW','GetVolumeInformationW','GlobalAlloc','GlobalFree','GlobalLock','GlobalUnlock','HeapAlloc','HeapCreate','HeapDestroy','HeapFree','HeapReAlloc','HeapSize','InitializeCriticalSection','InitializeCriticalSectionAndSpinCount','InterlockedCompareExchange','InterlockedDecrement','InterlockedExchange','InterlockedIncrement','IsDebuggerPresent','IsProcessorFeaturePresent','IsWow64Process','LeaveCriticalSection','LoadLibraryA','LoadLibraryExA','LoadLibraryExW','LoadLibraryW','LocalAlloc','LocalFree','LocalReAlloc','lstrcmpA','lstrcmpiA','lstrlenA','lstrlenW','MultiByteToWideChar','OpenProcess','OutputDebugStringA','OutputDebugStringW','PeekNamedPipe','QueryPerformanceCounter','QueryPerformanceFrequency','QueueUserAPC','RaiseException','ReadFile','ReadProcessMemory','ReleaseMutex','ResumeThread','SetEndOfFile','SetEvent','SetFilePointer','SetFileTime','SetLastError','SetProcessAffinityMask','SetThreadAffinityMask','SetUnhandledExceptionFilter','SizeofResource','Sleep','SleepEx','TerminateProcess','TerminateThread','TlsAlloc','TlsFree','TlsGetValue','TlsSetValue','TryEnterCriticalSection','UnhandledExceptionFilter','VirtualAlloc','VirtualAllocEx','VirtualFree','VirtualProtect','VirtualProtectEx','VirtualQuery','WaitForSingleObject','WaitForSingleObjectEx','WideCharToMultiByte','WinExec','WriteFile','WriteProcessMemory','lstrcpynA','lstrcpyA','GetConsoleWindow','GetLogicalDriveStringsW','GetPrivateProfileStringA','WritePrivateProfileStringA','SetConsoleCtrlHandler','GetExitCodeProcess','GetExitCodeThread','CreateProcessA','GetShortPathNameW','GetLongPathNameW','FindResourceW','LoadResource','LockResource','MapViewOfFile','CreateFileMappingW','UnmapViewOfFile','GetTempPathW','GetTempFileNameW','MoveFileW','CopyFileA','GetFileSizeEx','SetFilePointerEx','FlushFileBuffers','GetFileTime','ReadFileEx','WriteFileEx','GetModuleFileNameExW','EnumProcesses','GetProcessMemoryInfo',
]
NT_EXPORTS = [
    'LdrLoadDll','LdrGetDllHandle','LdrGetProcedureAddress','LdrGetProcedureAddressEx','NtQueryInformationProcess','ZwQueryInformationProcess','NtSetInformationThread','ZwSetInformationThread','NtQuerySystemInformation','ZwQuerySystemInformation','NtQueryObject','ZwQueryObject','NtClose','ZwClose','NtOpenProcess','NtCreateFile','NtReadFile','NtWriteFile','NtQueryVirtualMemory','ZwQueryVirtualMemory','NtProtectVirtualMemory','ZwProtectVirtualMemory','NtAllocateVirtualMemory','ZwAllocateVirtualMemory','NtFreeVirtualMemory','ZwFreeVirtualMemory','NtQuerySystemInformationEx','RtlUnwind','RtlRaiseException','RtlAllocateHeap','RtlFreeHeap','RtlReAllocateHeap','RtlSizeHeap','RtlCreateHeap','RtlDestroyHeap','RtlAddFunctionTable','RtlDeleteFunctionTable','RtlCaptureContext','RtlLookupFunctionEntry','RtlVirtualUnwind','RtlNtStatusToDosError','RtlInitUnicodeString','RtlImageNtHeader','RtlImageDirectoryEntryToData','KiUserExceptionDispatcher','KiUserApcDispatcher','KiUserCallbackDispatcher','memcpy','memset','memmove','strlen','strcpy','strcmp','strncmp','wcslen','wcscpy','wcscmp','_stricmp','_wcsicmp','qsort','bsearch','RtlEnterCriticalSection','RtlLeaveCriticalSection','RtlInitializeCriticalSection','RtlDeleteCriticalSection','RtlAcquirePebLock','RtlReleasePebLock','NtCreateThreadEx','ZwCreateThreadEx','NtTerminateProcess','ZwTerminateProcess','NtSetDebugFilterState','DbgPrint','DbgBreakPoint','DbgUiRemoteBreakin','NtYieldExecution','NtDelayExecution','ZwDelayExecution','NtQueryPerformanceCounter','ZwQueryPerformanceCounter','NtOpenSection','ZwOpenSection','NtQuerySection','ZwQuerySection','NtOpenKey','ZwOpenKey','NtQueryValueKey','ZwQueryValueKey','NtCreateKey','ZwCreateKey','NtEnumerateKey','ZwEnumerateKey','NtQueryAttributesFile','ZwQueryAttributesFile','NtOpenFile','ZwOpenFile','NtDeviceIoControlFile','ZwDeviceIoControlFile','NtContinue','ZwContinue','NtRaiseException','ZwRaiseException',
]
U32_EXPORTS = [
    'BeginPaint','CallNextHookEx','CallWindowProcA','CallWindowProcW','CharLowerA','CharLowerBuffA','CharUpperA','CharUpperBuffW','ClientToScreen','CreateWindowExA','CreateWindowExW','DefWindowProcA','DefWindowProcW','DispatchMessageA','DispatchMessageW','DrawTextA','DrawTextW','EndPaint','FindWindowA','FindWindowW','FindWindowExA','FindWindowExW','GetAsyncKeyState','GetClassInfoExW','GetClientRect','GetCursorPos','GetDC','GetFocus','GetForegroundWindow','GetKeyNameTextA','GetKeyState','GetKeyboardLayout','GetKeyboardState','GetMessageA','GetMessageW','GetSystemMetrics','GetWindowRect','GetWindowTextA','GetWindowTextW','HideCaret','keybd_event','LoadCursorA','LoadIconA','MapVirtualKeyA','MapVirtualKeyW','MessageBeep','mouse_event','MsgWaitForMultipleObjects','PeekMessageA','PeekMessageW','PostMessageA','PostMessageW','PostQuitMessage','PostThreadMessageW','RegisterClassA','RegisterClassExA','RegisterClassExW','RegisterClassW','ReleaseCapture','ReleaseDC','ScreenToClient','SendMessageA','SendMessageW','SetActiveWindow','SetCursorPos','SetForegroundWindow','SetKeyboardState','SetTimer','SetWindowLongA','SetWindowLongW','SetWindowPos','SetWindowTextA','SetWindowsHookExA','SetWindowsHookExW','ShowWindow','SystemParametersInfoA','SystemParametersInfoW','TranslateMessage','UnhookWindowsHookEx','UnregisterClassA','UnregisterClassW','WindowFromPoint','wsprintfA','wsprintfW','wvsprintfA','GetDoubleClickTime','SwapMouseButton','GetCursorInfo','ClipCursor','GetClipCursor',
    # V370 eki — cheat/loader'ın arayabileceği yaygın user32 API'leri:
    'MessageBoxA','MessageBoxW','GetWindowLongA','GetWindowLongW','GetProcessWindowStation','GetUserObjectInformationA','GetUserObjectInformationW','GetDesktopWindow','GetWindowThreadProcessId','IsWindow','IsWindowVisible','IsWindowEnabled',
    'GetActiveWindow','GetLastActivePopup','SetWinEventHook','UnhookWinEvent','GetGUIThreadInfo',
    'AttachThreadInput','PrintWindow','ToAscii','ToUnicode','MapVirtualKeyExA','MapVirtualKeyExW',
    'LoadImageA','LoadImageW','GetAncestor','GetShellWindow','RealGetWindowClassA','RealGetWindowClassW',
    'EnumThreadWindows','EnumWindows','EnumChildWindows','GetClassNameA','GetClassNameW',
    'GetClassLongA','SetCapture','GetCapture','KillTimer','WaitMessage','SendInput','BlockInput',
    'GetKeyboardType','ActivateKeyboardLayout','GetInputState','GetRawInputData',
    'GetRawInputDeviceInfoA','GetRawInputDeviceInfoW','RegisterRawInputDevices',
]

def make_module_image(base, name, api_list):
    """Modül imajı üret: export tablosu + her API için benzersiz ret-stub."""
    return build_fake_module(base, name, [(a,) for a in api_list], None)

if __name__ == '__main__':
    img, stubs = make_module_image(0x77E00000, 'kernel32.dll', K32_EXPORTS)
    print(f"kernel32 fake: {len(K32_EXPORTS)} export, stub aralığı: 0x{min(stubs.values()):x}-0x{max(stubs.values()):x}")
    img2, stubs2 = make_module_image(0x77C00000, 'ntdll.dll', NT_EXPORTS)
    print(f"ntdll fake: {len(NT_EXPORTS)} export")
    # doğrulama: export tablosunu oku
    d = img
    e = 0x1000
    n_names = struct.unpack_from('<I', d, e+24)[0]
    names_rva = struct.unpack_from('<I', d, e+32)[0]
    first = struct.unpack_from('<I', d, names_rva)[0]
    end = d.index(b'\0', first)
    print(f"ilk export ismi: {d[first:end].decode()} ✓")
