#!/usr/bin/env python3
# v503 — MENÜ NEREDE? Loader vs DLL kesin analiz
# Soru: cheat menüsü metin2-mobware-v3.dll'de mi, loader.exe'de mi (Form2+pipe hipotezi)?
import pefile, re, sys, hashlib

DOSYALAR = {
    "LOADER_UNPACKED": "/home/z/my-project/download/metin2-mobware-v3-loader.UNPACKED.exe",
    "DLL_UNPACKED":    "/home/z/my-project/download/metin2-mobware-v3.dll.UNPACKED.dll",
    "LOADER_ORIG":     "/home/z/my-project/download/metin2-mobware-v3-loader.ORIGINAL.exe",
}

ANAHTARLAR = {
    "PIPE (boru haberlesmesi)": [
        r"pipe", r"\\\\\.\\", r"CreateNamedPipe", r"WaitNamedPipe", r"CallNamedPipe",
        r"PeekNamedPipe", r"ConnectNamedPipe", r"DisconnectNamedPipe",
        r"SetNamedPipeHandleState", r"TransactNamedPipe", r"NamedPipe",
    ],
    "PENCERE YARATMA (kendi UI'si)": [
        r"RegisterClass", r"CreateWindow", r"CreateDialog", r"DialogBox",
        r"ShowWindow", r" wndclass", r"WndClass", r"WindowClass", r"#32770",
    ],
    "INJECTOR API'leri": [
        r"CreateRemoteThread", r"WriteProcessMemory", r"VirtualAllocEx",
        r"OpenProcess", r"NtCreateThreadEx", r"QueueUserAPC", r"SetWindowsHookEx",
    ],
    "D3D/DXGI (oyun içi render)": [
        r"d3d11", r"dxgi", r"D3D11CreateDevice", r"IDXGISwapChain", r"Present",
        r"CreateDXGIFactory", r"Direct3D", r"kiero",
    ],
    "IMGUI izleri": [
        r"imgui", r"ImGui", r"stb_truetype", r"ImVec", r"Dear ImGui", r"imgui_ctx",
    ],
    "HOTKEY / menü açma": [
        r"GetAsyncKeyState", r"VK_INSERT", r"RegisterHotKey", r"hotkey", r"INSERT",
        r"F12", r"VK_F1", r"MapVirtualKey",
    ],
    "METIN/MOBWARE kimligi": [
        r"metin2", r"Metin2", r"METIN2", r"mobware", r"MobWare", r"mobware_mt2",
        r"wom_", r"metin2client",
    ],
    "LOADER UI metinleri (Form/combo)": [
        r"Form1", r"Form2", r"ComboBox", r"ListBox", r"Button", r"Inject",
        r"Refresh", r"msft", r"mscoree", r"BSJB", r"_CorExeMain", r"System\.Windows\.Forms",
    ],
    "TRAY / bildirim": [
        r"Shell_NotifyIcon", r"tray", r"NOTIFYICON",
    ],
    "IPC (loader<->DLL haberlesme)": [
        r"CreateFileMapping", r"MapViewOfFile", r"WM_COPYDATA", r"COPYDATA",
        r"CreateEvent", r"CreateMutex", r"WSAStartup", r"socket", r"connect",
        r"127\.0\.0\.1", r"localhost",
    ],
    "HOOK motoru": [
        r"imagehlp", r"SymInitialize", r"detour", r"Detour", r"MinHook", r"hook",
    ],
}

def strings_dosyadan(yol, minlen=5):
    veri = open(yol, "rb").read()
    ascii_re = re.compile(rb"[\x20-\x7e]{%d,}" % minlen)
    utf16_re = re.compile(rb"(?:[\x20-\x7e]\x00){%d,}" % minlen)
    out = []
    for m in ascii_re.finditer(veri):
        out.append((m.start(), "a", m.group().decode("ascii", "ignore")))
    for m in utf16_re.finditer(veri):
        out.append((m.start(), "w", m.group().decode("utf-16-le", "ignore")))
    return veri, out

def bolum_adi(rva, pe):
    for s in pe.sections:
        if s.contains_rva(rva):
            return s.Name.decode(errors="ignore").rstrip("\x00")
    return "?"

def analiz(ad, yol):
    print("=" * 90)
    print(f"### {ad}  —  {yol}")
    veri = open(yol, "rb").read()
    print(f"boyut={len(veri)}  sha256={hashlib.sha256(veri).hexdigest()[:16]}")
    try:
        pe = pefile.PE(yol, fast_load=False)
    except Exception as e:
        print("PE acilamadi:", e); return None

    # --- .NET check
    clr = pe.OPTIONAL_HEADER.DATA_DIRECTORY[14]
    bsjb = veri.find(b"BSJB")
    print(f".NET/CLR: dir_rva={clr.VirtualAddress:#x} dir_boyut={clr.Size}  BSJB={bsjb if bsjb>=0 else 'YOK'}")

    print("bolumler:", ", ".join(
        f"{s.Name.decode(errors='ignore').rstrip(chr(0))}(vsz={s.Misc_VirtualSize:#x},rsz={s.SizeOfRawData:#x})"
        for s in pe.sections))

    # --- imports (girdi sayilari + FONKSIYON ADLARI)
    imp_tab = {}
    print("\n-- IMPORT TABLOSU (fonksiyon adlarıyla) --")
    try:
        for ent in pe.DIRECTORY_ENTRY_IMPORT:
            dll = ent.dll.decode(errors="ignore")
            names = []
            for imp in ent.imports:
                if imp.name:
                    names.append(imp.name.decode(errors="ignore"))
                else:
                    names.append(f"ord{imp.ordinal}")
            imp_tab.setdefault(dll, []).extend(names)
    except Exception as e:
        print("import yok/hata:", e)
    for dll, names in imp_tab.items():
        print(f"{dll}: {', '.join(names[:24])}")

    # --- exports
    print("\n-- EXPORT TABLOSU --")
    if hasattr(pe, "DIRECTORY_ENTRY_EXPORT") and pe.DIRECTORY_ENTRY_EXPORT:
        for sym in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            print("  export:", sym.name.decode(errors="ignore") if sym.name else f"ord{sym.ordinal}")
    else:
        print("  export YOK (yalnız DllMain girişli DLL)")

    # --- TLS
    tls = pe.OPTIONAL_HEADER.DATA_DIRECTORY[9]
    print(f"\nTLS callback dizini: rva={tls.VirtualAddress:#x} boyut={tls.Size}")

    # --- kaynaklar
    print("-- KAYNAKLAR (dialog/menü/stringtable özellikle) --")
    try:
        for t in pe.DIRECTORY_ENTRY_RESOURCE.entries:
            tip = pefile.RESOURCE_TYPE.get(t.id, t.name if t.name else t.id)
            print(f"  RT: {tip}")
    except Exception:
        print("  kaynak yok")

    # --- string tarama
    print("\n-- STRING ANAHTAR TARAMASI --")
    _, strs = strings_dosyadan(yol)
    for kategori, kalıplar in ANAHTARLAR.items():
        hits = {}
        for pat in kalıplar:
            rx = re.compile(pat, re.IGNORECASE)
            for off, tip_k, s in strs:
                if rx.search(s):
                    hits.setdefault(pat, set()).add(s)
        if hits:
            print(f"  [{kategori}]")
            for pat, ss in hits.items():
                ornek = sorted(ss)[:8]
                print(f"    {pat}: {len(ss)} eşsiz -> {ornek[:5]}")
        else:
            print(f"  [{kategori}] — TEMİZ")

    # --- import tablosunda API bazlı kontrol
    print("\n-- IMPORTLARDA KRİTİK API ARAMA --")
    kritik = ["CreateNamedPipeW", "CreateNamedPipeA", "WaitNamedPipe", "ConnectNamedPipe",
              "CreateRemoteThread", "WriteProcessMemory", "VirtualAllocEx", "OpenProcess",
              "RegisterClassExW", "RegisterClassW", "CreateWindowExW", "CreateWindowExA",
              "FindWindowW", "FindWindowA", "GetAsyncKeyState", "SetWindowsHookEx",
              "Shell_NotifyIconA", "DialogBoxParamW", "CreateDialogParamW", "MessageBoxW",
              "D3D11CreateDevice", "CreateDXGIFactory1", "RegisterHotKey", "PostMessageW",
              "SendMessageW", "CreateFontW", "CreateCompatibleDC", "BitBlt", "TextOutW",
              "SetWindowLongW", "MoveWindow", "GetWindowRect", "LoadLibraryW"]
    for dll, names in imp_tab.items():
        for n in names:
            if n in kritik:
                print(f"    {dll}!{n}")

    return pe, veri

def rdata_dump(yol, ad, maks=250):
    """ÖZET: .rdata/.data'daki ANLAMLI stringleri (yazarın gerçek stringleri) dök"""
    print("\n" + "#" * 90)
    print(f"### {ad} .rdata ANLAMLI STRING DÖKÜMÜ")
    pe = pefile.PE(yol)
    veri = open(yol, "rb").read()
    ascii_re = re.compile(rb"[\x20-\x7e]{4,}")
    utf16_re = re.compile(rb"(?:[\x20-\x7e]\x00){4,}")
    for s in pe.sections:
        ad_i = s.Name.decode(errors="ignore").rstrip("\x00")
        if ad_i not in (".rdata", ".data"):
            continue
        bas, boy = s.PointerToRawData, s.SizeOfRawData
        print(f"\n--- bölüm {ad_i} (RVA {s.VirtualAddress:#x}) ---")
        say = 0
        for m in list(ascii_re.finditer(veri[bas:bas+boy])) + list(utf16_re.finditer(veri[bas:bas+boy])):
            ham = m.group()
            t = ham.decode("utf-16-le", "ignore") if b"\x00" in ham else ham.decode("ascii", "ignore")
            harf = sum(c.isalpha() or c in "._\\/: " for c in t) / len(t)
            if harf > 0.6:
                rva = s.VirtualAddress + m.start()
                print(f"  {rva:#08x}: {t[:110]}")
                say += 1
                if say >= maks:
                    print("  ... (kesildi)")
                    break

for ad, yol in DOSYALAR.items():
    try:
        analiz(ad, yol)
    except Exception as e:
        print(f"{ad} HATA: {e}")

rdata_dump(DOSYALAR["LOADER_UNPACKED"], "LOADER_UNPACKED")
rdata_dump(DOSYALAR["DLL_UNPACKED"], "DLL_UNPACKED")
print("\nBITTI")
