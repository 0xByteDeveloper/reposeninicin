/*
 * ============================================================================
 *  MWH v492 — MOBWARE HIBRIT HOST (D3D9 + D3D11)
 * ============================================================================
 *  Kullanici tasarimi: kopyalamamak DEGIL — genisletmek.
 *
 *  V492 bulgusuyla: MobWare DLL importlari d3d11.dll + d3dx11_43.dll +
 *  D3DCompiler_43.dll + dwmapi.dll → DLL'in ImGui menusu D3D11 uzerinden
 *  ciziliyor (IDXGISwapChain::Present kancasi). Kullanici host'u yalniz
 *  D3D9 kuruyordu → DLL'in aradigi swapchain HIC YOKTU → menü kurulamadi.
 *
 *  Bu host:
 *    1. Sahte Metin2 penceresi (WindowTitle/WindowClass cfg'den — varsayilan
 *       Metin2 / Metin2Window — kullanicinin tasarimi aynen)
 *    2. GERCEK IDirect3DDevice9 (kullanici kodunun aynisi)
 *    3. YENI: ID3D11Device + IDXGISwapChain (Hardware → WARP yedek)
 *       — DLL'in kanca kuracagi swapchain ARTIK VAR
 *    4. Iki vtable (D3D9 + SwapChain/Device/Context D3D11) yedeklenir,
 *       DLL yuklendikten sonra F2 ile degisim taranir
 *    5. F12 → IKI backbuffer'dan da BMP (ss9_*.bmp + ss11_*.bmp)
 *    6. --oto N → her N saniyede otomatik cift-SS (uzaktan kanit icin)
 *    7. --wait / --shot / <dll> argümanlari ayni
 *
 *  Derleme (MinGW-w64 32-bit, tam statik):
 *    i686-w64-mingw32-g++ -std=c++17 -O2 -o mwh_v492.exe main492.cpp \
 *        -ld3d9 -ld3d11 -ldxgi -lgdi32 -luser32 -lcomdlg32 -lshell32 \
 *        -static -static-libgcc -static-libstdc++ -mwindows
 *    (konsol surumu: -mwindows'SIZ derle — CONSOLE_MODE gerekmez)
 * ============================================================================
 */

#define WIN32_LEAN_AND_MEAN
#define UNICODE
#define _UNICODE

#include <windows.h>
#include <d3d9.h>
#include <d3d11.h>
#include <dxgi.h>
#include <commdlg.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cstdlib>
#include <string>
#include <vector>
#include <shellapi.h>
#include <tlhelp32.h>

#define HOST_VERSION   "492-hybrid"
#define DEF_W          1280
#define DEF_H          720
#define VT9_COUNT      120

struct HostConfig {
    wchar_t windowTitle[256];
    wchar_t windowClass[256];
    wchar_t dllPath[MAX_PATH];
    int width, height;
    bool windowed;
    bool verbose;
    int fpsCap;
    bool d3d11On;          /* D3D11 swapchain kurulsun mu (varsayilan EVET) */
};

static LPDIRECT3D9           g_pD3D9     = nullptr;
static LPDIRECT3DDEVICE9     g_pDev9     = nullptr;
static ID3D11Device*         g_pDev11    = nullptr;
static ID3D11DeviceContext*  g_pCtx11    = nullptr;
static IDXGISwapChain*       g_pSC11     = nullptr;
static ID3D11RenderTargetView* g_pRTV11  = nullptr;
static HWND                  g_hWnd      = nullptr;
static HMODULE               g_hTargetDll = nullptr;
static HINSTANCE             g_hInst     = nullptr;
static bool                  g_running   = true;
static HostConfig            g_cfg;

static bool g_shotMode = false;
static int  g_shotFrame = 0;
static bool g_shotSaved = false;
static int  g_otoSn = 0;               /* --oto N: otomatik SS periyodu */
static DWORD g_otoSonTick = 0;

/* ---- D3D9 vtable yedek (kullanici tasarimi) ---- */
#define VT9_RESET       16
#define VT9_PRESENT     17
#define VT9_BEGINSCENE  41
#define VT9_ENDSCENE    42
static void* g_vt9Orig[VT9_COUNT] = { 0 };
static void** g_pVt9 = nullptr;

/* ---- D3D11 vtable yedekleri (swapchain + device + context) ---- */
static void* g_vtSC11[24]  = { 0 };
static void* g_vtDev11[24] = { 0 };
static void* g_vtCtx11[24] = { 0 };
static void** g_pVtSC11 = nullptr, ** g_pVtDev11 = nullptr, ** g_pVtCtx11 = nullptr;

static std::vector<std::wstring> g_baseModules;

static void Log(const char* f, ...) {
    va_list a; va_start(a, f);
    printf("[H492] "); vprintf(f, a); printf("\n"); fflush(stdout);
}
static void LogW(const wchar_t* f, ...) {
    va_list a; va_start(a, f);
    printf("[H492] "); vwprintf(f, a); wprintf(L"\n"); fflush(stdout);
}

/* ------------------------------------------------------------------ cfg */
static void SetDef() {
    wcscpy(g_cfg.windowTitle, L"Metin2");
    wcscpy(g_cfg.windowClass, L"Metin2Window");
    g_cfg.dllPath[0] = 0;
    g_cfg.width = DEF_W; g_cfg.height = DEF_H;
    g_cfg.windowed = true; g_cfg.verbose = true;
    g_cfg.fpsCap = 60; g_cfg.d3d11On = true;
}
static void LoadCfg(const wchar_t* exePath) {
    SetDef();
    wchar_t p[MAX_PATH]; wcscpy(p, exePath);
    wchar_t* s = wcsrchr(p, L'\\'); if (s) *(s + 1) = 0;
    wcscat(p, L"config.ini");
    FILE* f = _wfopen(p, L"r");
    if (!f) return;
    char line[1024];
    while (fgets(line, sizeof(line), f)) {
        char k[128], v[512];
        if (sscanf(line, " %127[^=]=%511[^\n]", k, v) == 2) {
            wchar_t w[512]; MultiByteToWideChar(CP_UTF8, 0, v, -1, w, 512);
            if (!strcmp(k, "WindowTitle")) wcscpy(g_cfg.windowTitle, w);
            else if (!strcmp(k, "WindowClass")) wcscpy(g_cfg.windowClass, w);
            else if (!strcmp(k, "DLLPath")) wcscpy(g_cfg.dllPath, w);
            else if (!strcmp(k, "Width")) g_cfg.width = atoi(v);
            else if (!strcmp(k, "Height")) g_cfg.height = atoi(v);
            else if (!strcmp(k, "Windowed")) g_cfg.windowed = atoi(v) != 0;
            else if (!strcmp(k, "FPSCap")) g_cfg.fpsCap = atoi(v);
            else if (!strcmp(k, "D3D11")) g_cfg.d3d11On = atoi(v) != 0;
        }
    }
    fclose(f);
}

/* ------------------------------------------------------------- BMP yaz */
static void BmpYaz24(const wchar_t* onek, DWORD w, DWORD h, LONG pitch,
                     const BYTE* pBits, bool bgra) {
    DWORD rowSize = ((w * 3 + 3) / 4) * 4;
    DWORD dataSize = rowSize * h, fileSize = 54 + dataSize;
    BYTE* bmp = (BYTE*)calloc(fileSize, 1);
    if (!bmp) return;
    BITMAPFILEHEADER* bf = (BITMAPFILEHEADER*)bmp;
    BITMAPINFOHEADER* bi = (BITMAPINFOHEADER*)(bmp + 14);
    bf->bfType = 0x4D42; bf->bfSize = fileSize; bf->bfOffBits = 54;
    bi->biSize = 40; bi->biWidth = w; bi->biHeight = h;
    bi->biPlanes = 1; bi->biBitCount = 24; bi->biCompression = 0;
    for (DWORD y = 0; y < h; y++) {
        const BYTE* srcRow = pBits + (size_t)(h - 1 - y) * pitch;
        BYTE* dstRow = bmp + 54 + y * rowSize;
        for (DWORD x = 0; x < w; x++) {
            const BYTE* px = srcRow + x * 4;    /* 32-bit piksel */
            if (bgra) {          /* D3D9 A8R8G8B8 = BGRA bayt sirasi */
                dstRow[x * 3 + 0] = px[0]; dstRow[x * 3 + 1] = px[1]; dstRow[x * 3 + 2] = px[2];
            } else {             /* D3D11 R8G8B8A8 = RGBA bayt sirasi */
                dstRow[x * 3 + 0] = px[2]; dstRow[x * 3 + 1] = px[1]; dstRow[x * 3 + 2] = px[0];
            }
        }
    }
    SYSTEMTIME st; GetLocalTime(&st);
    wchar_t yol[MAX_PATH];
    swprintf(yol, MAX_PATH, L"%ls_%02d%02d_%02d%02d%02d.bmp",
             onek, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond);
    FILE* f = _wfopen(yol, L"wb");
    if (f) { fwrite(bmp, 1, fileSize, f); fclose(f); LogW(L"SS kaydedildi: %ls", yol); }
    free(bmp);
}

/* ------------------------------------------- D3D9 SS (kullanici yontemi) */
static void SS_D3D9() {
    if (!g_pDev9) { Log("SS9: D3D9 cihaz yok"); return; }
    IDirect3DSurface9* bb = nullptr;
    if (FAILED(g_pDev9->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &bb))) { Log("SS9: backbuffer yok"); return; }
    D3DSURFACE_DESC d; bb->GetDesc(&d);
    D3DLOCKED_RECT lr; IDirect3DSurface9* sys = nullptr; bool ok = false;
    if (SUCCEEDED(bb->LockRect(&lr, nullptr, D3DLOCK_READONLY))) ok = true;
    else if (SUCCEEDED(g_pDev9->CreateOffscreenPlainSurface(d.Width, d.Height, d.Format,
                D3DPOOL_SYSTEMMEM, &sys, nullptr)) &&
             SUCCEEDED(g_pDev9->GetRenderTargetData(bb, sys)) &&
             SUCCEEDED(sys->LockRect(&lr, nullptr, D3DLOCK_READONLY))) {
        ok = true; Log("SS9: SYSTEMMEM yedek kullanildi");
    }
    if (ok) {
        BmpYaz24(L"ss9", d.Width, d.Height, lr.Pitch, (BYTE*)lr.pBits, true);
        if (sys) { sys->UnlockRect(); sys->Release(); } else bb->UnlockRect();
    } else Log("SS9: LockRect basarisiz");
    bb->Release();
}

/* ------------------------------------------- D3D11 SS (staging -> Map) */
static void SS_D3D11() {
    if (!g_pSC11 || !g_pDev11 || !g_pCtx11) { Log("SS11: D3D11 yok"); return; }
    ID3D11Texture2D* back = nullptr;
    if (FAILED(g_pSC11->GetBuffer(0, __uuidof(ID3D11Texture2D), (void**)&back))) {
        Log("SS11: GetBuffer basarisiz"); return;
    }
    D3D11_TEXTURE2D_DESC d; back->GetDesc(&d);
    D3D11_TEXTURE2D_DESC sd = d;
    sd.Usage = D3D11_USAGE_STAGING; sd.BindFlags = 0;
    sd.CPUAccessFlags = D3D11_CPU_ACCESS_READ; sd.MiscFlags = 0;
    ID3D11Texture2D* st = nullptr;
    if (FAILED(g_pDev11->CreateTexture2D(&sd, nullptr, &st))) {
        Log("SS11: staging olusmadi"); back->Release(); return;
    }
    g_pCtx11->CopyResource(st, back);
    D3D11_MAPPED_SUBRESOURCE mr;
    if (SUCCEEDED(g_pCtx11->Map(st, 0, D3D11_MAP_READ, 0, &mr))) {
        BmpYaz24(L"ss11", d.Width, d.Height, mr.RowPitch, (const BYTE*)mr.pData, false);
        g_pCtx11->Unmap(st, 0);
    } else Log("SS11: Map basarisiz");
    st->Release(); back->Release();
}

/* ---------------------------------------------------------- pencere */
static void Vt9Tara();
static void Vt11Tara();

static LRESULT CALLBACK WndProc(HWND h, UINT m, WPARAM w, LPARAM l) {
    switch (m) {
    case WM_DESTROY: g_running = false; PostQuitMessage(0); return 0;
    case WM_KEYDOWN:
        switch (w) {
        case VK_ESCAPE: Log("ESC — cikis"); DestroyWindow(h); return 0;
        case VK_F2:
            Log("F2 — D3D9 vtable taramasi:"); Vt9Tara();
            Log("F2 — D3D11 vtable taramasi:"); Vt11Tara();
            return 0;
        case VK_F12: SS_D3D9(); SS_D3D11(); return 0;
        }
        break;
    case WM_CLOSE: DestroyWindow(h); return 0;
    }
    return DefWindowProcW(h, m, w, l);
}

static bool PencereKur(HINSTANCE hi) {
    WNDCLASSEXW wc = { 0 };
    wc.cbSize = sizeof(wc); wc.style = CS_HREDRAW | CS_VREDRAW;
    wc.lpfnWndProc = WndProc; wc.hInstance = hi;
    wc.hCursor = LoadCursor(nullptr, IDC_ARROW);
    wc.hbrBackground = (HBRUSH)GetStockObject(BLACK_BRUSH);
    wc.lpszClassName = g_cfg.windowClass;
    if (!RegisterClassExW(&wc)) { Log("sinif kaydi basarisiz"); return false; }
    RECT r = { 0, 0, g_cfg.width, g_cfg.height };
    AdjustWindowRect(&r, WS_OVERLAPPEDWINDOW, FALSE);
    g_hWnd = CreateWindowExW(0, g_cfg.windowClass, g_cfg.windowTitle,
        WS_OVERLAPPEDWINDOW, CW_USEDEFAULT, CW_USEDEFAULT,
        r.right - r.left, r.bottom - r.top, nullptr, nullptr, hi, nullptr);
    if (!g_hWnd) { Log("pencere olusmadi"); return false; }
    ShowWindow(g_hWnd, SW_SHOW); UpdateWindow(g_hWnd);
    LogW(L"Pencere: '%ls' (class '%ls') %dx%d", g_cfg.windowTitle,
         g_cfg.windowClass, g_cfg.width, g_cfg.height);
    return true;
}

/* --------------------------------------------------------- D3D9 kur */
static bool D3D9Kur() {
    g_pD3D9 = Direct3DCreate9(D3D_SDK_VERSION);
    if (!g_pD3D9) { Log("Direct3DCreate9 basarisiz"); return false; }
    D3DPRESENT_PARAMETERS pp = { 0 };
    pp.Windowed = g_cfg.windowed ? TRUE : FALSE;
    pp.SwapEffect = D3DSWAPEFFECT_DISCARD;
    pp.BackBufferFormat = D3DFMT_A8R8G8B8;
    pp.BackBufferWidth = g_cfg.width; pp.BackBufferHeight = g_cfg.height;
    pp.EnableAutoDepthStencil = TRUE; pp.AutoDepthStencilFormat = D3DFMT_D24S8;
    pp.PresentationInterval = D3DPRESENT_INTERVAL_ONE;
    HRESULT hr = g_pD3D9->CreateDevice(D3DADAPTER_DEFAULT, D3DDEVTYPE_HAL, g_hWnd,
        D3DCREATE_HARDWARE_VERTEXPROCESSING | D3DCREATE_MULTITHREADED, &pp, &g_pDev9);
    if (FAILED(hr))
        hr = g_pD3D9->CreateDevice(D3DADAPTER_DEFAULT, D3DDEVTYPE_HAL, g_hWnd,
            D3DCREATE_SOFTWARE_VERTEXPROCESSING | D3DCREATE_MULTITHREADED, &pp, &g_pDev9);
    if (FAILED(hr)) { Log("D3D9 cihaz basarisiz hr=%08lX", hr); return false; }
    Log("D3D9 cihaz OK dev=%p", (void*)g_pDev9);
    g_pVt9 = *(void***)g_pDev9;
    for (int i = 0; i < VT9_COUNT; i++) g_vt9Orig[i] = g_pVt9[i];
    Log("D3D9 vtable=%p Present=%p EndScene=%p",
        (void*)g_pVt9, g_vt9Orig[VT9_PRESENT], g_vt9Orig[VT9_ENDSCENE]);
    return true;
}

/* --------------------------------------------------------- D3D11 kur */
static bool D3D11Kur() {
    DXGI_SWAP_CHAIN_DESC sd = { 0 };
    sd.BufferCount = 2;
    sd.BufferDesc.Width = g_cfg.width; sd.BufferDesc.Height = g_cfg.height;
    sd.BufferDesc.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
    sd.BufferDesc.RefreshRate.Numerator = 60; sd.BufferDesc.RefreshRate.Denominator = 1;
    sd.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
    sd.OutputWindow = g_hWnd; sd.Windowed = TRUE;
    sd.SwapEffect = DXGI_SWAP_EFFECT_DISCARD; sd.SampleDesc.Count = 1;
    HRESULT hr = D3D11CreateDeviceAndSwapChain(nullptr,
        D3D_DRIVER_TYPE_HARDWARE, nullptr, 0, nullptr, 0,
        D3D11_SDK_VERSION, &sd, &g_pSC11, &g_pDev11, nullptr, &g_pCtx11);
    if (FAILED(hr)) {
        hr = D3D11CreateDeviceAndSwapChain(nullptr, D3D_DRIVER_TYPE_WARP, nullptr, 0,
            nullptr, 0, D3D11_SDK_VERSION, &sd, &g_pSC11, &g_pDev11, nullptr, &g_pCtx11);
        Log("D3D11 WARP yedek hr=%08lX", hr);
    }
    if (FAILED(hr)) { Log("D3D11 kurulamadi hr=%08lX", hr); return false; }
    Log("D3D11 OK dev=%p ctx=%p sc=%p", (void*)g_pDev11, (void*)g_pCtx11, (void*)g_pSC11);
    g_pVtSC11 = *(void***)g_pSC11;  g_pVtDev11 = *(void***)g_pDev11;
    g_pVtCtx11 = *(void***)g_pCtx11;
    for (int i = 0; i < 24; i++) {
        g_vtSC11[i] = g_pVtSC11[i]; g_vtDev11[i] = g_pVtDev11[i]; g_vtCtx11[i] = g_pVtCtx11[i];
    }
    Log("SwapChain vtable=%p Present(index8)=%p", (void*)g_pVtSC11, g_vtSC11[8]);
    /* render target view */
    ID3D11Texture2D* back = nullptr;
    if (SUCCEEDED(g_pSC11->GetBuffer(0, __uuidof(ID3D11Texture2D), (void**)&back))) {
        g_pDev11->CreateRenderTargetView(back, nullptr, &g_pRTV11);
        back->Release();
    }
    if (!g_pRTV11) { Log("RTV olusmadi"); return false; }
    g_pCtx11->OMSetRenderTargets(1, &g_pRTV11, nullptr);
    D3D11_VIEWPORT vp = { 0, 0, (FLOAT)g_cfg.width, (FLOAT)g_cfg.height, 0, 1 };
    g_pCtx11->RSSetViewports(1, &vp);
    return true;
}

/* ------------------------------------------------------ vtable tarama */
static void Vt9Tara() {
    void** cur = *(void***)g_pDev9;
    bool any = false;
    if (cur != g_pVt9) { Log("D3D9 vtable ADRESI degisti! %p -> %p", g_pVt9, cur); g_pVt9 = cur; any = true; }
    for (int i = 0; i < VT9_COUNT; i++) {
        if (cur[i] != g_vt9Orig[i]) {
            Log("KANCA9! vtable[%d]: %p -> %p", i, g_vt9Orig[i], cur[i]);
            any = true;
        }
    }
    if (!any) Log("  D3D9: kanca YOK");
}
static void Vt11Tara() {
    if (!g_pSC11) { Log("  D3D11 yok — atla"); return; }
    void** curSC = *(void***)g_pSC11;
    bool any = false;
    if (curSC != g_pVtSC11) { Log("SC11 vtable ADRESI degisti! %p -> %p", g_pVtSC11, curSC); g_pVtSC11 = curSC; any = true; }
    for (int i = 0; i < 24; i++)
        if (curSC[i] != g_vtSC11[i]) { Log("KANCA11-SC! vtable[%d]: %p -> %p", i, g_vtSC11[i], curSC[i]); any = true; }
    void** curDev = *(void***)g_pDev11;
    for (int i = 0; i < 24; i++)
        if (curDev[i] != g_vtDev11[i]) { Log("KANCA11-DEV! vtable[%d]: %p -> %p", i, g_vtDev11[i], curDev[i]); any = true; }
    void** curCtx = *(void***)g_pCtx11;
    for (int i = 0; i < 24; i++)
        if (curCtx[i] != g_vtCtx11[i]) { Log("KANCA11-CTX! vtable[%d]: %p -> %p", i, g_vtCtx11[i], curCtx[i]); any = true; }
    if (!any) Log("  D3D11: kanca YOK");
}

/* ------------------------------------------------------------ moduller */
static std::vector<std::wstring> ModulListe() {
    std::vector<std::wstring> r;
    HANDLE s = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, GetCurrentProcessId());
    if (s == INVALID_HANDLE_VALUE) return r;
    MODULEENTRY32W me; me.dwSize = sizeof(me);
    if (Module32FirstW(s, &me)) do r.push_back(me.szModule);
    while (Module32NextW(s, &me));
    CloseHandle(s); return r;
}

/* -------------------------------------------------------------- DLL yukle */
static bool DLLYukle(const wchar_t* yol) {
    LogW(L"Yuklenecek DLL: %ls", yol);
    Log("LoadLibraryW cagriliyor...");
    g_hTargetDll = LoadLibraryW(yol);
    if (!g_hTargetDll) {
        DWORD e = GetLastError();
        Log("DLL YUKLENEMEDI hata=%lu (193=64bit 126=yok 127=bagimlilik 5=erisim)", e);
        return false;
    }
    Log("DLL yuklendi handle=%p — DllMain calisti", (void*)g_hTargetDll);
    Sleep(2500);
    Log("DllMain sonrasi vtable taramalari:");
    Vt9Tara(); Vt11Tara();
    return true;
}

/* ------------------------------------------------------------ render */
static void RenkBantlari9() {
    RECT rc; GetClientRect(g_hWnd, &rc);
    int w = rc.right > 0 ? rc.right : 1, h = rc.bottom > 0 ? rc.bottom : 1;
    D3DRECT r;
    int y1 = h * 2 / 5, y2 = h * 3 / 5;
    r.x1 = w * 1 / 8; r.y1 = y1; r.x2 = w * 3 / 8; r.y2 = y2;
    g_pDev9->Clear(1, &r, D3DCLEAR_TARGET, D3DCOLOR_XRGB(255, 40, 40), 1, 0);
    r.x1 = w * 3 / 8; r.x2 = w * 5 / 8;
    g_pDev9->Clear(1, &r, D3DCLEAR_TARGET, D3DCOLOR_XRGB(40, 255, 40), 1, 0);
    r.x1 = w * 5 / 8; r.x2 = w * 7 / 8;
    g_pDev9->Clear(1, &r, D3DCLEAR_TARGET, D3DCOLOR_XRGB(40, 40, 255), 1, 0);
    r.x1 = w * 1 / 8; r.y1 = h * 7 / 10; r.x2 = w * 7 / 8; r.y2 = h * 8 / 10;
    g_pDev9->Clear(1, &r, D3DCLEAR_TARGET, D3DCOLOR_XRGB(230, 230, 230), 1, 0);
}

static void Dongu() {
    MSG msg = { 0 };
    DWORD frame = 0, fpsT = GetTickCount(), sonPres = GetTickCount(),
         sonMod = GetTickCount();
    DWORD aralik = g_cfg.fpsCap > 0 ? (1000 / g_cfg.fpsCap) : 0;
    Log("Render dongusu. [F2=tara] [F12=SS] [ESC=cikis] --oto=%d sn", g_otoSn);
    while (g_running) {
        while (PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE)) {
            TranslateMessage(&msg); DispatchMessageW(&msg);
            if (msg.message == WM_QUIT) g_running = false;
        }
        if (!g_running) break;
        if (aralik > 0) {
            DWORD n = GetTickCount();
            if (n - sonPres < aralik) { Sleep(1); continue; }
            sonPres = n;
        }
        /* ---- D3D9 kare ---- */
        if (g_pDev9) {
            HRESULT c = g_pDev9->TestCooperativeLevel();
            if (c == D3DERR_DEVICELOST) { Sleep(50); continue; }
            g_pDev9->Clear(0, nullptr, D3DCLEAR_TARGET | D3DCLEAR_ZBUFFER,
                           D3DCOLOR_XRGB(30, 30, 46), 1.0f, 0);
            if (g_shotMode) RenkBantlari9();
            g_pDev9->BeginScene();
            g_pDev9->EndScene();
            if (g_shotMode && !g_shotSaved && frame >= 90) {
                g_shotSaved = true; Log("--shot: otomatik SS cifti"); SS_D3D9(); SS_D3D11();
            }
            g_pDev9->Present(nullptr, nullptr, nullptr, nullptr);
        }
        /* ---- D3D11 kare (DLL'in kanca noktasi BURASI) ---- */
        if (g_pSC11 && g_pRTV11 && g_pCtx11) {
            const float renk[4] = { 0.07f, 0.09f, 0.16f, 1.0f };
            g_pCtx11->OMSetRenderTargets(1, &g_pRTV11, nullptr);
            g_pCtx11->ClearRenderTargetView(g_pRTV11, renk);
            g_pSC11->Present(1, 0);       /* DLL'in Present kancasi varsa menü
                                            burada cizilir ve SUNULUR */
        }
        frame++;
        DWORD n = GetTickCount();
        if (n - fpsT >= 5000) {
            Log("FPS: %.1f (%u frame / %lu ms)", frame * 1000.0f / (n - fpsT), frame, n - fpsT);
            frame = 0; fpsT = n;
        }
        /* ---- otomatik SS ---- */
        if (g_otoSn > 0 && n - g_otoSonTick >= (DWORD)g_otoSn * 1000) {
            g_otoSonTick = n; Log("--oto: periyodik SS cifti"); SS_D3D9(); SS_D3D11();
        }
        /* ---- modul izleyici ---- */
        if (n - sonMod >= 2000) {
            sonMod = n;
            auto cur = ModulListe();
            for (auto& m : cur) {
                bool bil = false;
                for (auto& b : g_baseModules) if (!_wcsicmp(m.c_str(), b.c_str())) { bil = true; break; }
                if (!bil) {
                    LogW(L"!!! YENI MODUL: %ls", m.c_str());
                    g_baseModules.push_back(m);
                    Sleep(2500);
                    Log("Yeni modul sonrasi vtable taramalari:");
                    Vt9Tara(); Vt11Tara();
                }
            }
        }
    }
}

int WINAPI WinMain(HINSTANCE hi, HINSTANCE, LPSTR, int) {
    g_hInst = hi;
#ifndef NO_KONSOL
    AllocConsole();
    freopen("CONOUT$", "w", stdout); freopen("CONOUT$", "w", stderr);
    freopen("CONIN$", "r", stdin);
#endif
    SetConsoleOutputCP(65001);
    Log("=================================================");
    Log("  MWH v492 — MobWare HIBRIT HOST (D3D9 + D3D11)");
    Log("  hedef: MobWare DLL'inin D3D11 menü kancasi");
    Log("=================================================");
    wchar_t exe[MAX_PATH]; GetModuleFileNameW(nullptr, exe, MAX_PATH);
    LoadCfg(exe);
    LogW(L"cfg: pencere '%ls' %dx%d D3D11=%d", g_cfg.windowTitle,
         g_cfg.width, g_cfg.height, g_cfg.d3d11On ? 1 : 0);
#if defined(_WIN64)
    Log("UYARI: 64-bit — hedef 32-bit!");
#else
    Log("Bitis: 32-bit (x86)");
#endif
    if (!PencereKur(hi)) return 1;
    if (!D3D9Kur()) return 1;
    if (g_cfg.d3d11On) D3D11Kur(); else Log("D3D11 cfg ile kapatildi");
    g_baseModules = ModulListe();
    Log("Baz moduller: %d", (int)g_baseModules.size());

    bool wait = false;
    int argc = 0; LPWSTR* av = CommandLineToArgvW(GetCommandLineW(), &argc);
    if (av && argc > 1) {
        for (int i = 1; i < argc; i++) {
            if (!_wcsicmp(av[i], L"--wait") || !_wcsicmp(av[i], L"-w")) wait = true;
            else if (!_wcsicmp(av[i], L"--shot") || !_wcsicmp(av[i], L"-s")) g_shotMode = true;
            else if (!_wcsicmp(av[i], L"--oto")) { if (i + 1 < argc) { g_otoSn = _wtoi(av[i + 1]); i++; } }
            else if (av[i][0] != L'-') { wcscpy(g_cfg.dllPath, av[i]); }
        }
    }
    if (av) LocalFree(av);

    if (g_shotMode) Log("--shot oz-test: D3D9 bantlar + D3D11 duz renk + SS cifti");
    if (wait) Log("--wait: DLL bekleniyor (enjeksiyon izleyici aktif)");
    if (g_otoSn > 0) Log("--oto %d: otomatik SS cifti acik", g_otoSn);

    if (g_cfg.dllPath[0]) DLLYukle(g_cfg.dllPath);
    else if (wait || g_shotMode) Log("DLL belirtilmedi — F10 yok (konsol modunda dialog acilmaz)");
    else Log("DLL yok — enjeksiyonla yuklenir (--wait kipi)");

    Dongu();
    Log("Temizlik...");
    if (g_pRTV11) g_pRTV11->Release();
    if (g_pSC11) g_pSC11->Release();
    if (g_pCtx11) g_pCtx11->Release();
    if (g_pDev11) g_pDev11->Release();
    if (g_pDev9) g_pDev9->Release();
    if (g_pD3D9) g_pD3D9->Release();
    if (g_hWnd) DestroyWindow(g_hWnd);
    Log("cikis tamam");
    return 0;
}

#ifdef CONSOLE_MOD
int main() {
    return WinMain(GetModuleHandleW(nullptr), nullptr, GetCommandLineA(), SW_SHOW);
}
#endif
