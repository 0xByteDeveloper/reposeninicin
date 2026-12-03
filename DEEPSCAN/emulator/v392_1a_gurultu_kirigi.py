#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V392-1a: GÜRÜLTÜ KAYITLARININ KİRİĞİ — kullanıcı hipotezi:
"çözülmemiş kısa stringler belki başka SEED/formülle şifreli".

V391 sınıflaması 165 kısa kaydı 'gürültü' dedi ama yalnız SEED=0x37A93A62
ile test etti. Bu betik ÜÇ EKSENDE yeniden sınar:

  A) SÖZLÜK İNVERSİYONU (kesin test): KDF'yi TERSİNE çevir — bir kayıt
     HERHANGİ bir SEED altında sözlükteki bir gerçek isme çözülüyorsa
     tutarlı SEED mevcuttur (yanlış-pozitif olasılığı ~2^-7(L-1) ≈ 0).
     Kontrol: gerçek isimlerde saldırı SEED=0x37A93A62'yi geri BULMALI.
  B) ADRES/SIRA-BAĞIMLI SEED (kullanıcı hipotezi): SEED^VA, SEED+VA,
     SEED^index, rol32(SEED,index), ... varyantları.
  C) SIRA-KAYMALI KDF (kullanıcı 'sıra' önerisi): akış indeksi i+o ile
     kayma o=0..2047 — tablo tek akışta çözülüyorsa kayıtlar kaymalıdır.

Ek: hızlı sabit-SEED adayları (SING SEED, türevler, el-sıkışma sabitleri).
"""
import json, re, struct
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
SING_SEED = 0x343C3DC2
BASE = 0x10000000
M32 = 0xFFFFFFFF


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x


def key_stream(seed, n=280, shift=0):
    """shift: akış indeksi i+shift (sıra-kayması)"""
    return bytes(((rol32(seed, (i + shift)) & 0xFF) + (i + shift)) & 0xFF
                 for i in range(n))


KELIME = re.compile(rb'^[A-Za-z][A-Za-z0-9_@.$#-]{3,63}$')

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
bolum = []
for s in pe.sections:
    if s.SizeOfRawData:
        nm = s.Name.decode(errors='replace').rstrip('\x00')
        bolum.append((nm, s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData))


def va2off(va):
    for nm, vrva, off, sz in bolum:
        if vrva <= va - BASE < vrva + sz:
            return off + (va - BASE - vrva)
    return None


# ---------- 1) envanteri yeniden üret (V376 tarayıcısı) ----------
def coz(KEY, off):
    out = bytearray()
    for i in range(len(KEY)):
        d = KEY[i] ^ data[off + i]
        if d == 0:
            return (bytes(out), i + 1) if len(out) >= 3 else None
        if not (0x20 < d < 0x7f):
            return None
        out.append(d)
    return None


env = []
for nm, vrva, off, sz in bolum:
    KEY = key_stream(SEED, 264)
    for o in range(off, off + sz - 8):
        r = coz(KEY, o)
        if r and KELIME.match(r[0]):
            env.append((BASE + vrva + (o - off), nm, r[0].decode('latin-1'), r[1]))
env.sort()
print(f"envanter yeniden: {len(env)} kayıt")

MINI_IAT = {'Sleep'}
gurultu = [(va, sec, nm, uz) for va, sec, nm, uz in env
           if len(nm) <= 5 and nm not in MINI_IAT]
gercek = [(va, sec, nm, uz) for va, sec, nm, uz in env
          if len(nm) > 5 or nm in MINI_IAT]
print(f"gerçek: {len(gercek)} · gürültü-sınıfı (test hedefi): {len(gurultu)}")

# ---------- 2) SÖZLÜK (yalnız GERÇEK isimler — gürültü stringleri HARİÇ) ----------
gurultu_isimleri = set(nm for _, _, nm, _ in gurultu)
sozluk = set()
# manifestlerden — ama yalnız >5 karakterli gerçek isimler (gürültü öz-eşleşmesi önlenir)
for mf in ('download/mob_import_manifesti.json', 'download/sing_import_manifesti.json'):
    m = json.load(open(mf))
    for mod, lst in (m.get('manifest') or {}).items():
        for x in lst:
            ad = x if isinstance(x, str) else x[0]
            if ad not in gurultu_isimleri:
                sozluk.add(ad)
# çözülmüş tablodan
for va, sec, nm, uz in gercek:
    sozluk.add(nm)
# mini-IAT (V390) + el listesi
sozluk.update('''Sleep ExitProcess TerminateProcess GetTickCount QueryPerformanceCounter
GetCurrentThreadId GetCurrentProcessId GetCurrentProcess OpenProcess ReadProcessMemory
WriteProcessMemory VirtualAlloc VirtualAllocEx VirtualFree VirtualProtect VirtualQuery
LoadLibraryA LoadLibraryW LoadLibraryExA LoadLibraryExW GetModuleHandleA GetModuleHandleW
GetProcAddress FreeLibrary GetProcAddressForCaller CreateFileA CreateFileW CreateFileMappingA
CreateFileMappingW MapViewOfFile UnmapViewOfFile CloseHandle ReadFile WriteFile SetFilePointer
GetFileSize GetFileSizeEx FindFirstFileA FindFirstFileW FindNextFileA FindNextFileW FindClose
GetFileAttributesA GetFileAttributesW SetFileAttributesA DeleteFileA DeleteFileW MoveFileA
MoveFileW CopyFileA CopyFileW CreateDirectoryA CreateDirectoryW RemoveDirectoryA
GetLogicalDrives GetDriveTypeA GetVolumeInformationA GetDiskFreeSpaceExA
RegOpenKeyExA RegOpenKeyExW RegQueryValueExA RegQueryValueExW RegSetValueExA RegCloseKey
RegCreateKeyExA RegEnumKeyExA RegDeleteKeyA RegDeleteValueA
CreateProcessA CreateProcessW WinExec ShellExecuteA ShellExecuteW ShellExecuteExW
CreateThread ExitThread ResumeThread SuspendThread TerminateThread WaitForSingleObject
WaitForMultipleObjects CreateEventA CreateEventW SetEvent ResetEvent CreateMutexA
CreateMutexW ReleaseMutex OpenMutexA OpenSemaphoreA CreateSemaphoreW ReleaseSemaphore
EnterCriticalSection LeaveCriticalSection InitializeCriticalSection DeleteCriticalSection
malloc free calloc realloc memcpy memmove memset memcmp strlen strcpy strncpy strcat
strncat strcmp strncmp strchr strrchr strstr sprintf snprintf printf swprintf
GetWindowTextA GetWindowTextW SetWindowTextA MessageBoxA MessageBoxW MessageBoxExA
FindWindowA FindWindowW FindWindowExA FindWindowExW EnumWindows EnumChildWindows
GetForegroundWindow SetForegroundWindow ShowWindow HideWindow MoveWindow SetWindowPos
GetWindowRect GetClientRect ClientToScreen ScreenToClient GetCursorPos SetCursorPos
GetAsyncKeyState GetKeyState GetKeyboardState keybd_event mouse_event SendInput
GetSystemMetrics GetSystemDirectoryA GetWindowsDirectoryA GetTempPathA GetTempFileNameA
GetCommandLineA GetCommandLineW GetEnvironmentVariableA GetEnvironmentVariableW
SetEnvironmentVariableA ExpandEnvironmentStringsA GetFullPathNameA GetModuleFileNameA
GetModuleFileNameW GetShortPathNameA GetLongPathNameA GetFileTitleA
CoInitialize CoUninitialize CoCreateInstance CoTaskMemAlloc CoTaskMemFree
OleInitialize OleUninitialize StringFromCLSID CLSIDFromString
WSAStartup WSACleanup socket connect send recv sendto recvfrom bind listen accept
closesocket shutdown select htonl ntohl htons ntohs inet_addr inet_ntoa gethostbyname
getaddrinfo freeaddrinfo gethostname getpeername getsockname setsockopt getsockopt
ioctlsocket D3D11CreateDevice D3D11CreateDeviceAndSwapChain D3D10CreateDevice
Direct3DCreate9 D3DX11CreateShaderResourceViewFromFileA D3DCompile D3DCompileFromFile
SwapBuffers wglCreateContext wglMakeCurrent wglGetCurrentDC wglGetProcAddress
glBegin glEnd glClear glClearColor glViewport glMatrixMode glLoadIdentity
NtOpenFile NtReadFile NtWriteFile NtClose NtQueryInformationFile NtSetInformationFile
NtQuerySystemInformation NtQueryInformationProcess NtSetInformationThread
NtUnmapViewOfSection NtAllocateVirtualMemory NtFreeVirtualMemory NtProtectVirtualMemory
NtCreateSection NtMapViewOfSection NtOpenProcess NtOpenThread NtSuspendThread
NtResumeThread NtTerminateProcess NtQueryVirtualMemory NtDuplicateObject NtWaitForSingleObject
RtlInitUnicodeString RtlFreeUnicodeString RtlAllocateHeap RtlFreeHeap RtlReAllocateHeap
RtlUnwind RtlAddVectoredExceptionHandler RtlRemoveVectoredExceptionHandler
LdrLoadDll LdrGetProcedureAddress LdrGetDllHandle NtDelayExecution NtYieldExecution
IsDebuggerPresent CheckRemoteDebuggerPresent OutputDebugStringA OutputDebugStringW
GetProcAddress GetProcessHeap HeapAlloc HeapFree HeapReAlloc HeapCreate HeapDestroy
GlobalAlloc GlobalFree GlobalLock GlobalUnlock GlobalMemoryStatus GlobalMemoryStatusEx
LocalAlloc LocalFree LocalLock LocalUnlock
TlsAlloc TlsFree TlsGetValue TlsSetValue GetThreadLocale GetThreadDesktop
SetThreadDesktop GetProcessWindowStation OpenWindowStation OpenDesktop
GetUserObjectInformationW GetUserObjectInformationA SetProcessDPIAware SetProcessDPIAwareness
GetDpiForWindow AdjustWindowRect AdjustWindowRectEx CreateWindowExA CreateWindowExW
DestroyWindow DefWindowProcA DefWindowProcW DispatchMessageA DispatchMessageW
GetMessageA GetMessageW PeekMessageA PeekMessageW PostMessageA PostMessageW SendMessageA
SendMessageW TranslateMessage PostQuitMessage RegisterClassA RegisterClassW
UnregisterClassA GetClassInfoA GetClassInfoW CreateDialogParamA DialogBoxParamW
EndDialog SetDlgItemTextA GetDlgItemTextA CheckDlgButton IsDlgButtonChecked
ImmAssociateContext ImmAssociateContextEx ImmGetContext ImmReleaseContext ImmGetCompositionStringW
GetCPInfo GetACP GetOEMCP MultiByteToWideChar WideCharToMultiByte LCMapStringA LCMapStringW
GetLocaleInfoA GetLocaleInfoW GetUserDefaultLCID GetSystemDefaultLCID GetUserDefaultLangID
IsValidCodePage IsValidLocale EnumSystemLocalesA EnumSystemLocalesW EnumSystemFirmwareTables
GetSystemFirmwareTable GetTimeFormatA GetTimeFormatW GetDateFormatA GetDateFormatW
FileTimeToSystemTime SystemTimeToFileTime GetLocalTime GetSystemTime GetSystemTimeAsFileTime
SetLocalTime SetSystemTime CompareFileTime GetTimeZoneInformation SetTimeZoneInformation
VerSetConditionMask VerQueryValueA GetFileVersionInfoA GetFileVersionInfoSizeA
PathFileExistsA PathRemoveFileSpecA PathStripPathA PathAppendA PathCombineA
SHGetFolderPathA SHGetSpecialFolderPathA SHGetKnownFolderPath
IsIconic IsZoomed GetWindowLongA GetWindowLongW SetWindowLongA SetWindowLongW
GetWindowThreadProcessId GetParent GetAncestor GetTopWindow GetWindow GetNextWindow
SetTimer KillTimer SetWindowsHookExA SetWindowsHookExW UnhookWindowsHookEx CallNextHookEx
GetMessageExtraInfo GetDoubleClickTime SwapMouseButton SetCursor LoadCursorA LoadIconA
LoadImageA DrawIconEx FillRect FrameRect InvalidateRect UpdateWindow RedrawWindow
GetDC GetWindowDC ReleaseDC DeleteDC CreateCompatibleDC CreateCompatibleBitmap
SelectObject DeleteObject GetObjectA BitBlt StretchBlt SetPixelV GetPixel
CreateFontA CreateFontIndirectA SetBkColor SetTextColor SetTextColorW TextOutA TextOutW
ExtTextOutA GetTextExtentPoint32A BeginPaint EndPaint GetClientRect
SetConsoleTextAttribute GetStdHandle WriteConsoleA WriteConsoleW SetConsoleCtrlHandler
AllocConsole FreeConsole AttachConsole GetConsoleWindow ReadConsoleInputA
FlushInstructionCache GetCurrentActCtx CreateActCtxA ActivateActCtx DeactivateActCtx
SetUnhandledExceptionFilter UnhandledExceptionFilter SetErrorMode GetLastError
SetLastError FormatMessageA FormatMessageW AddVectoredExceptionHandler
RaiseException try except memcpy_s strncpy_s strcpy_s
pow sqrt sin cos tan atan atan2 exp log log10 floor ceil fabs rand srand time clock
_beginthreadex _endthreadex _errno _initterm _XcptFilter acrt_iob_func
__CxxFrameHandler RtlCaptureContext RtlLookupFunctionEntry RtlVirtualUnwind
abort exit _exit _cexit _c_exit onexit signal raise longjmp setjmp
GetUserNameA GetUserNameW GetComputerNameA GetComputerNameW LookupAccountNameA
GetTokenInformation OpenProcessToken OpenThreadToken GetUserNameExA
ConvertSidToStringSidA ConvertStringSidToSidA EqualSid GetLengthSid
AdjustTokenPrivileges LookupPrivilegeValueA ImpersonateSelf RevertToSelf
CreateToolhelp32Snapshot Process32First Process32FirstW Process32Next Process32NextW
Thread32First Thread32Next Module32First Module32Next Module32FirstW Module32NextW
K32GetModuleInformation K32EnumProcesses K32GetProcessMemoryInfo K32GetModuleBaseNameW
EnumProcessModules EnumProcessModulesEx GetPerformanceInfo GetProcessMemoryInfo
WTSSendMessageW WTSQuerySessionInformation WTSEnumerateSessions ProcessIdToSessionId
WTSGetActiveConsoleSessionId ExitWindowsEx LockWorkStation
SfcIsFileProtected SfcFileException Wow64DisableWow64FsRedirection Wow64RevertWow64FsRedirection
GetWriteWatch ResetWriteWatch MapUserPhysicalPages Scans for
sbiedll.dll SbieDll_BoxedDriveIsAdmin SbieApi_QueryProcessInfo'''.split())
sozluk = sorted(s for s in sozluk if 3 <= len(s) <= 60)
print(f"sözlük: {len(sozluk)} aday isim")

# ---------- 3) İNVERSİYON: SEED çözücü ----------
def seed_tersine_coz(enc, plain, uzunluk_kontrol=True):
    """plain[i] ^ enc[i] akışından SEED'i tersine çöz.
    Kısıt: rol32(S, i%32)&0xFF == ((plain[i]^enc[i]) - i) & 0xFF.
    rol32(S,r) düşük baytının j. biti = S'nin ((j-r) mod 32). biti.
    Dönüş: (SEED | None, serbest_bit_sayısı)."""
    L = len(plain)
    bits = {}
    for i in range(L + (1 if uzunluk_kontrol else 0)):
        p = plain[i] if i < L else 0   # sonlandırıcı: plain[L]=0
        if i >= len(enc):
            return None, 32
        k = ((p ^ enc[i]) - i) & 0xFF
        r = i % 32
        for b in range(8):
            bitno = (b - r) % 32
            v = (k >> b) & 1
            if bitno in bits:
                if bits[bitno] != v:
                    return None, 32
            else:
                bits[bitno] = v
    seed = sum(v << j for j, v in bits.items())
    return seed, 32 - len(bits)


# KONTROL: gerçek isimde saldırı doğru SEED'i bulmalı
def uyumlu_mu(enc, plain, seed):
    """belirlenen kısıt bitlerinin hepsi seed ile uyumlu mu?"""
    L = len(plain)
    for i in range(L + 1):
        p = plain[i] if i < L else 0
        if i >= len(enc):
            return True
        k = ((p ^ enc[i]) - i) & 0xFF
        r = i % 32
        for b in range(8):
            if ((k >> b) & 1) != ((seed >> ((b - r) % 32)) & 1):
                return False
    return True


KONTROL_OK = True
for va, sec, nm, uz in gercek[:10]:
    o = va2off(va)
    enc = data[o:o + 90]
    if not uyumlu_mu(enc, nm.encode(), SEED):
        KONTROL_OK = False
        print(f"  KONTROL HATASI: {nm} SEED=0x37A93A62 ile uyumsuz!")
if KONTROL_OK:
    print("[KONTROL] tersine-çözüm kısıtları 10 gerçek isimde SEED=0x37A93A62 ile TUTARLI ✓")
# tam-uzunlukta tam geri kazanım da doğrula (≥24 karakterli gerçek isim)
for va, sec, nm, uz in gercek:
    if len(nm) >= 24:
        o = va2off(va)
        s, serbest = seed_tersine_coz(data[o:o + 90], nm.encode())
        print(f"[KONTROL-TAM] {nm[:28]:<30} → geri kazanılan SEED = {hex(s) if s is not None else None} (serbest {serbest})")
        break

# ---------- 4) A) gürültü kayıtlarında sözlük saldırısı ----------
print("\n=== A) SÖZLÜK İNVERSİYONU (165 gürültü kaydı) ===")
hits = []
for va, sec, nm, uz in gurultu:
    o = va2off(va)
    pencere = data[o - 24:o + 96]      # önce: 00-önekli alternatif başlangıçlar
    baslangiclar = [24]                 # kayıt VA'sı (pencere içinde)
    for d in range(1, 25):              # VA'dan önceki 00-sonrası ofsetler
        if 24 - d - 1 >= 0 and pencere[24 - d - 1] == 0:
            baslangiclar.append(24 - d)
    for b0 in set(baslangiclar):
        enc = pencere[b0:b0 + 80]
        for ad in sozluk:
            if len(ad) + 1 > len(enc) or ad == nm:
                continue
            s, serbest = seed_tersine_coz(enc, ad.encode())
            if s is None:
                continue
            # doğrula: SEED ile tam şifre çöz → çözüm tam olarak 'ad' olmalı
            KEY = key_stream(s, 80)
            d_list = bytearray()
            bozuk = False
            for i in range(79):
                d2 = KEY[i] ^ enc[i]
                if d2 == 0:
                    break
                if not (0x20 < d2 < 0x7f):
                    bozuk = True
                    break
                d_list.append(d2)
            if not bozuk and d_list and bytes(d_list).decode('latin-1') == ad:
                hits.append(dict(va=hex(va), bas=hex(va + b0 - 24), isim=ad,
                                 seed=hex(s), serbest_bit=serbest,
                                 tarama_isimi=nm))
print(f"  isabet: {len(hits)}")
for h in hits[:25]:
    print(f"    {h['va']} → {h['isim']:<28} SEED={h['seed']} (serbest {h['serbest_bit']} bit)")
# tohum dağılımı — isabetler tek bir aile SEED'inde mi kümeeleniyor?
if hits:
    print('  SEED dağılımı:', Counter(h['seed'] for h in hits).most_common(10))

# ---------- 5) B) adres/sıra-bağımlı SEED ----------
print("\n=== B) ADRES/SIRA-BAĞIMLI SEED VARYANTLARI ===")
VARYANT = {
    'SEED^VA': lambda va, ix: SEED ^ va,
    'SEED+VA': lambda va, ix: (SEED + va) & M32,
    'SEED^RVA': lambda va, ix: SEED ^ (va - BASE),
    'SEED^idx': lambda va, ix: SEED ^ ix,
    'SEED+idx': lambda va, ix: (SEED + ix) & M32,
    'rol(SEED,idx)': lambda va, ix: rol32(SEED, ix & 31),
    'SEED^(VA>>2)': lambda va, ix: SEED ^ (va >> 2),
    'SEED^(VA>>4)': lambda va, ix: SEED ^ (va >> 4),
    '~SEED^VA': lambda va, ix: (~SEED) ^ va & M32,
    'byteswap(SEED)^VA': lambda va, ix: (struct.unpack('<I', struct.pack('>I', SEED))[0] ^ va) & M32,
}


def yazdirilabilir(adet):
    """SEED ile kayıtta çözülen yazdırılabilir uzunluk (0-terminator'e kadar)"""
    sifre = data[o:o + 64]
    out = bytearray()
    for i in range(63):
        d = ((rol32(sd, i) & 0xFF) + i) & 0xFF ^ sifre[i]
        if d == 0:
            return bytes(out).decode('latin-1')
        if not (0x20 < d < 0x7f):
            return None
        out.append(d)
    return None


for etiket, fn in VARYANT.items():
    isabet = 0
    orn = None
    for ix, (va, sec, nm, uz) in enumerate(gurultu):
        o = va2off(va)
        sd = fn(va, ix)
        r = yazdirilabilir(0) if False else None
        out = bytearray()
        ok = True
        sifre = data[o:o + 64]
        for i in range(63):
            d = ((rol32(sd, i) & 0xFF) + i) & 0xFF ^ sifre[i]
            if d == 0:
                break
            if not (0x20 < d < 0x7f):
                ok = False
                break
            out.append(d)
        if ok and len(out) >= 4:
            isabet += 1
            if not orn:
                orn = bytes(out).decode('latin-1')
    print(f"  {etiket:22s}: {isabet}/165 kayıtta ≥4 yazdırılabilir"
          + (f"  (örn: {orn!r})" if orn else ""))

# ---------- 6) C) sıra-kaymalı KDF ----------
print("\n=== C) SIRA-KAYMALI KDF (akış indeksi i+o) ===")
kayma_isabet = Counter()
for va, sec, nm, uz in gurultu:
    o = va2off(va)
    sifre = data[o:o + 48]
    for shift in range(0, 2048):
        out = bytearray()
        ok = True
        for i in range(24):
            d = (((rol32(SEED, i + shift) & 0xFF) + (i + shift)) & 0xFF) ^ sifre[i]
            if d == 0:
                break
            if not (0x20 < d < 0x7f):
                ok = False
                break
            out.append(d)
        if ok and len(out) >= 5:
            kayma_isabet[shift] += 1
top = kayma_isabet.most_common(8)
print(f"  kayma adayları (≥5 yazdırılabilir üreten): {top}")
if top and top[0][1] >= 3:
    s0 = top[0][0]
    print(f"  *** kayma {s0} için örnekler:")
    gos = 0
    for va, sec, nm, uz in gurultu:
        o = va2off(va)
        sifre = data[o:o + 48]
        out = bytearray()
        ok = True
        for i in range(24):
            d = (((rol32(SEED, i + s0) & 0xFF) + (i + s0)) & 0xFF) ^ sifre[i]
            if d == 0:
                break
            if not (0x20 < d < 0x7f):
                ok = False
                break
            out.append(d)
        if ok and len(out) >= 5 and gos < 10:
            print(f"    {hex(va)} → {bytes(out).decode('latin-1')!r}")
            gos += 1

# ---------- 7) hızlı sabit-SEED adayları ----------
print("\n=== D) SABİT SEED ADAYLARI ===")
adaylar = [SING_SEED, ~SEED & M32,
           struct.unpack('<I', struct.pack('>I', SEED))[0],
           SEED ^ 0xFFFFFFFF, SEED + 1, SEED - 1,
           0xD7C7E520, 0x28381ADF,  # el-sıkışma final/not
           SEED ^ SING_SEED, SEED + SING_SEED & M32,
           0x37A93A62 ^ 0xA5A5A5A5, 0xDEADBEEF, 0xCAFEBABE, 0x13371337]
for sd in adaylar:
    isabet = 0
    orn = None
    for va, sec, nm, uz in gurultu:
        o = va2off(va)
        sifre = data[o:o + 64]
        out = bytearray()
        ok = True
        for i in range(63):
            d = (((rol32(sd, i) & 0xFF) + i) & 0xFF) ^ sifre[i]
            if d == 0:
                break
            if not (0x20 < d < 0x7f):
                ok = False
                break
            out.append(d)
        if ok and len(out) >= 5:
            isabet += 1
            if not orn:
                orn = bytes(out).decode('latin-1')
    if isabet:
        print(f"  SEED={sd:#010x}: {isabet}/165 (örn: {orn!r})")

json.dump({'v392_1a': {
    'gurultu_sayisi': len(gurultu),
    'sozluk_buyukluk': len(sozluk),
    'sozluk_inversiyon_isabet': hits,
    'kayma_isabet': dict(kayma_isabet.most_common(20)),
}}, open('/home/z/my-project/work/v380/v392_1a_sonuc.json', 'w'),
    ensure_ascii=False, indent=1)
print("\n→ work/v380/v392_1a_sonuc.json")
