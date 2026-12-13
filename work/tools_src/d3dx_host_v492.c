/* d3dx_host.c — ZBX V491: D3DX panel host (D3D9 + D3D11), 32-bit i386.
 * V491 DÜZELTMELER (kullanıcı saha kanıtlarına göre):
 *   1) D3D11 SAYDAM PANEL HATASI: V490 döngüsünde D3D11 tarafında Clear YOKTU —
 *      yalnız Present çağrılıyordu → DISCARD backbuffer tanımsız içerik = saydam/
 *      çöp görüntü. Çözüm: GetBuffer(0)→ID3D11RenderTargetView→her karede
 *      ClearRenderTargetView (0xFF000000 alfa ile) + OMSetRenderTargets.
 *   2) D3D9 paneli iki renk arasında yavaş geçiş yapar — döngünün yaşadığı SS'ten
 *      bile görünür (menü inşası devam ederken kanıt akışı).
 *   3) OTOMATİK SS: ZBX_OTO_SS (varsayılan 20 sn) — her iki panel diske düşer;
 *      kullanıcı tuşlara basmasa da menü kanıtı toplanır.
 * Derleyici: zig cc -target x86-windows-gnu.
 * V487 YENİ: İMZA BAHÇESİ — Singularity'nin .rdata'sındaki 55 IDA imzası
 *          host .text'inde barındırılır; imza tarayıcısı ana modülü taradığı
 *          için ('Main module: %s (0x%X)' logu) imzalar BURADA bulunur →
 *          +0x75361 imza-bulunamadı NULL-zinciri çökmesi yaşanmaz, menü inşası
 *          sürer (havuz decryptor'unun tetiklendiği yol).
 * V483-k: SetWindowTextA kaldirildi (supheli: olum her zaman 'CIHAZ ACILAMADI'
 *          logundan SONRA; V483-f yalniz longjmp erken-cikisiyla yasadı) +
 *          ASAMA-2b ara logu ile olum noktasi kesin ayristirilir.
 *          + WM_KEYDOWN tuş logu (kancanın tuş yutma kanıtı) + CTRL+F12 çıkış.
 * Her asama loglanir: tools\logs\host_<pid>.log
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <tlhelp32.h>
#include <dxgi.h>
#include <d3d9.h>
#include <d3d11.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <stdlib.h>
#include <setjmp.h>
#include "imza_bahce.h"

/* ---- d3dx tipleri (elle — import kutuphanesi yok, dinamik cozulur) ---- */
typedef struct { float x, y, z, w; } ZBXVEC4;
typedef struct { float m[4][4]; } ZBXMAT;
typedef ZBXVEC4* (WINAPI *PFN_V4T)(ZBXVEC4*, const ZBXVEC4*, const ZBXMAT*);
typedef HRESULT (WINAPI *PFN_SRV11)(void*, LPCSTR, void*, void*, void*, void*);
typedef HRESULT (WINAPI *PFN_COMPILE)(LPCVOID, SIZE_T, LPCSTR, const void*,
                                      void*, LPCSTR, LPCSTR, UINT, UINT,
                                      void**, void**);

static char g_logYol[MAX_PATH];
static char g_kokDir[MAX_PATH];   /* tools\ */
static HWND g_hw9, g_hw11;
static IDirect3DDevice9* g_dev9;
static IDXGISwapChain* g_sc11;
static ID3D11Device* g_dev11;
static ID3D11DeviceContext* g_ctx11;
static ID3D11RenderTargetView* g_rtv11;    /* V491: saydam panel düzeltmesi — Clear hedefi */
static const GUID ZIID_TEX2D =              /* IID_ID3D11Texture2D (zig/mingw d3d11.h:5667'den) */
  {0x6f15aaf2,0xd208,0x4e89,{0x9a,0xb4,0x48,0x95,0x35,0xd3,0x4f,0x9c}};
static const FLOAT g_rtRenkA[4] = {0.09f, 0.14f, 0.24f, 1.0f};  /* koyu mavi, alfa=1 */
static const FLOAT g_rtRenkB[4] = {0.16f, 0.12f, 0.08f, 1.0f};  /* koyu kahve, alfa=1 */
static PFN_V4T  g_v4t;
static PFN_SRV11 g_srv11;
static PFN_COMPILE g_compile;
static unsigned long g_kare, g_kare9, g_kare11;
static int g_hata9, g_hata11;
static volatile LONG g_d3d11Koruma = 0;   /* 1 = setjmp kuruldu, patlarsa longjmp */
static volatile LONG g_swapKoruma = 0;   /* V484b: swapchain adiminda C++ EH (0xE06D7363) de yakalanir */
static volatile LONG g_frameKoruma = 0;  /* V492b: dongu ici D3D11 kare korumasi */
static int g_d3d11Kapali = 0;            /* V492b: patlarsa D3D11 kare akisi kalici kapatilir */
static jmp_buf g_frame_jmp;
static void* g_vehH = NULL;
static jmp_buf g_d3d11_jmp;
static const char* g_d3d11_adim = "?";   /* patlama anında hangi adım */

/* IID'ler (dxgi.h — zig mingw başlıklarıyla doğrulandı) */
static const GUID ZIID_DXGIDEVICE =
  {0x54ec77fa,0x1377,0x44e6,{0x8c,0x32,0x88,0xfd,0x5f,0x44,0xc8,0x4c}};
static const GUID ZIID_DXGIFACTORY =
  {0x7b7166ec,0x21c7,0x44ae,{0xb2,0x1a,0xc9,0xae,0x32,0x1a,0xe3,0x69}};

static const char* tus_ad(unsigned int vk)
{
    switch (vk) {
    case 0x2D: return "INSERT"; case 0x24: return "HOME";  case 0x23: return "END";
    case 0x2E: return "DELETE"; case 0x70: return "F1";    case 0x71: return "F2";
    case 0x7A: return "F11";    case 0x7B: return "F12";   case 0x1B: return "ESC";
    case 0x0D: return "ENTER";  case 0x20: return "SPACE"; case 0x11: return "CTRL";
    case 0x10: return "SHIFT";  case 0x25: return "SOL";   case 0x27: return "SAG";
    default: return "diger";
    }
}

/* ---------------- log ---------------- */
static void LOG(const char* fmt, ...)
{
    va_list ap;
    char buf[1024];
    SYSTEMTIME st;
    GetLocalTime(&st);
    int n = sprintf(buf, "%02u:%02u:%02u.%03u [T%04lX] ",
                    st.wHour, st.wMinute, st.wSecond, st.wMilliseconds,
                    (unsigned long)GetCurrentThreadId());
    va_start(ap, fmt);
    _vsnprintf(buf + n, sizeof(buf) - n - 2, fmt, ap);
    va_end(ap);
    strcat(buf, "\n");
    FILE* f = fopen(g_logYol, "a");
    if (f) { fputs(buf, f); fclose(f); }
    OutputDebugStringA(buf);
}

static void log_yol_kur(void)
{
    char exe[MAX_PATH];
    GetModuleFileNameA(NULL, exe, sizeof(exe));
    char* k = strrchr(exe, '\\');
    if (k) *k = 0;                       /* ...\tools\bin */
    strcpy(g_kokDir, exe);
    char* b = strrchr(g_kokDir, '\\');   /* ...\tools */
    if (b) *b = 0;
    char logs[MAX_PATH];
    sprintf(logs, "%s\\logs", g_kokDir);
    CreateDirectoryA(logs, NULL);
    sprintf(g_logYol, "%s\\host_%lu.log", logs, (unsigned long)GetCurrentProcessId());
}

/* ---------------- modul anlik goruntusu ---------------- */
static void mod_snapshot_log(const char* etiket)
{
    HANDLE h = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, 0);
    if (h == INVALID_HANDLE_VALUE) { LOG("MOD hata snapshot"); return; }
    MODULEENTRY32 me; me.dwSize = sizeof(me);
    int say = 0;
    LOG("MOD-BASLANGI %s (base, boyut, ad):", etiket);
    if (Module32First(h, &me)) {
        do {
            LOG("  MOD %08lX %08lX %s",
                (unsigned long)(size_t)me.modBaseAddr,
                (unsigned long)me.modBaseSize, me.szModule);
            say++;
        } while (Module32Next(h, &me));
    }
    CloseHandle(h);
    LOG("MOD-SON %s: %d modul", etiket, say);
}

static void* base_of(const char* dll)
{
    return (void*)GetModuleHandleA(dll);
}

/* ---------------- d3dx isinmasi (surum 9_43 / 11_43 / compiler 43) ------- */
static void d3dx_isinma(void)
{
    LOG("ASAMA-3 d3dx isinma basladi");
    /* d3dx9_43 : D3DXVec4Transform — gercek matematik, giris/cikis loglanir */
    HMODULE h9 = LoadLibraryA("d3dx9_43.dll");
    if (!h9) { LOG("  d3dx9_43 YUKLENEMEDI err=%lu", GetLastError()); }
    else {
        g_v4t = (PFN_V4T)GetProcAddress(h9, "D3DXVec4Transform");
        LOG("  d3dx9_43 base=%p D3DXVec4Transform=%p", (void*)h9, (void*)g_v4t);
        if (g_v4t) {
            ZBXMAT m; memset(&m, 0, sizeof(m));
            m.m[0][0] = m.m[1][1] = m.m[2][2] = m.m[3][3] = 1.0f; /* kimlik */
            ZBXVEC4 gir = {1, 2, 3, 4}, cik = {0, 0, 0, 0};
            g_v4t(&cik, &gir, &m);
            LOG("  D3DXVec4Transform kimlik: giris=(1,2,3,4) cikis=(%.1f,%.1f,%.1f,%.1f) %s",
                cik.x, cik.y, cik.z, cik.w,
                (cik.x==1 && cik.y==2 && cik.z==3 && cik.w==4) ? "DOGRU" : "HATA");
        }
    }
    /* d3dx11_43 : SRV-from-file — imza cagrilabilir (NULL'larla E_ beklenir) */
    HMODULE h11 = LoadLibraryA("d3dx11_43.dll");
    if (!h11) { LOG("  d3dx11_43 YUKLENEMEDI err=%lu", GetLastError()); }
    else {
        g_srv11 = (PFN_SRV11)GetProcAddress(h11, "D3DX11CreateShaderResourceViewFromFileA");
        LOG("  d3dx11_43 base=%p SRVFromFile=%p", (void*)h11, (void*)g_srv11);
        if (g_srv11) {
            HRESULT hr = g_srv11(NULL, "yok.dds", NULL, NULL, NULL, NULL);
            LOG("  SRVFromFile(NULL): hr=0x%08lX (E_ beklenir — cagri calisiyor)",
                (unsigned long)hr);
        }
    }
    /* D3DCOMPILER_43 : gercek ps_4_0 derlemesi */
    HMODULE hc = LoadLibraryA("D3DCOMPILER_43.dll");
    if (!hc) { LOG("  D3DCOMPILER_43 YUKLENEMEDI err=%lu", GetLastError()); }
    else {
        g_compile = (PFN_COMPILE)GetProcAddress(hc, "D3DCompile");
        LOG("  D3DCOMPILER_43 base=%p D3DCompile=%p", (void*)hc, (void*)g_compile);
        if (g_compile) {
            static const char* hlsl =
                "float4 PS() : SV_TARGET { return float4(1.0, 0.2, 0.6, 1.0); }";
            void* blob = NULL;
            HRESULT hr = g_compile(hlsl, strlen(hlsl), "ps_kaynak", NULL, NULL,
                                   "PS", "ps_4_0", 0, 0, &blob, NULL);
            unsigned long boyut = 0;
            if (blob) {
                /* ID3DBlob vtable: 3=GetBufferPointer 4=GetBufferSize(tek param, donus=boyut) */
                unsigned long (*gs)(void*) = (void*)((void***)blob)[0][4];
                boyut = gs(blob);
                ((void(*)(void*))((void***)blob)[0][2])(blob); /* Release */
            }
            LOG("  D3DCompile ps_4_0: hr=0x%08lX blob=%p boyut=%lu %s",
                (unsigned long)hr, blob, boyut,
                hr == 0 ? "DOGRU" : "HATA");
        }
    }
}

/* ---------------- D3D9 ---------------- */
static int d3d9_kur(void)
{
    LOG("ASAMA-1 D3D9 kuruluyor");
    HMODULE h = LoadLibraryA("d3d9.dll");
    if (!h) { LOG("  d3d9.dll yok err=%lu", GetLastError()); return 0; }
    IDirect3D9* (WINAPI *olustur)(UINT) =
        (void*)GetProcAddress(h, "Direct3DCreate9");
    if (!olustur) { LOG("  Direct3DCreate9 yok"); return 0; }
    IDirect3D9* d3 = olustur(32);
    if (!d3) { LOG("  Direct3DCreate9(32)=NULL"); return 0; }
    D3DPRESENT_PARAMETERS pp; memset(&pp, 0, sizeof(pp));
    pp.Windowed = TRUE;
    pp.SwapEffect = D3DSWAPEFFECT_DISCARD;
    pp.BackBufferFormat = D3DFMT_UNKNOWN;
    pp.hDeviceWindow = g_hw9;
    HRESULT hr = d3->lpVtbl->CreateDevice(d3, D3DADAPTER_DEFAULT, D3DDEVTYPE_HAL,
        g_hw9, D3DCREATE_SOFTWARE_VERTEXPROCESSING, &pp, &g_dev9);
    if (hr != D3D_OK) {
        LOG("  CreateDevice(SOFTWARE) hr=0x%08lX — MIXED deneniyor", (unsigned long)hr);
        hr = d3->lpVtbl->CreateDevice(d3, D3DADAPTER_DEFAULT, D3DDEVTYPE_HAL,
            g_hw9, D3DCREATE_MIXED_VERTEXPROCESSING, &pp, &g_dev9);
    }
    d3->lpVtbl->Release(d3);
    if (hr != D3D_OK || !g_dev9) {
        LOG("  D3D9 cihaz ACILAMADI hr=0x%08lX", (unsigned long)hr);
        SetWindowTextA(g_hw9, "ZBX D3DX HOST [D3D9] — HATA");
        return 0;
    }
    LOG("  D3D9 cihaz OK dev=%p d3d9.dll base=%p",
        (void*)g_dev9, base_of("d3d9.dll"));
    return 1;
}

/* ---------------- D3D11 (V483-f kademeli teshis) ---------------- */
/* V484 DÜZELTME: gerçek imza 10 parametredir — SDKVersion(UINT) eksikti!
 * Eksik parametre tüm çağrıları bir kaydırıyordu → daima E_INVALIDARG ve
 * ppContext=çöp → d3d11.dll+0x53674 AV. V483'ün 'D3D11 imkânsız' hükmü
 * bu hataydı (x64 probu standart başlıkla derlendiği için açıldı). */
typedef HRESULT (WINAPI *PFN_D3D11DEV)(void*, int, HMODULE, UINT, const int*,
    UINT, UINT, ID3D11Device**, int*, ID3D11DeviceContext**);

/* IDXGI vtable indeksleri (IUnknown 0-2, DXGIObject 3-6):
 * IDXGIFactory::EnumAdapters=7 ; IDXGIAdapter::GetDesc=8 ;
 * IDXGIDevice::GetAdapter=7 ; IDXGIAdapter::GetParent=6 ;
 * IDXGIFactory::CreateSwapChain=10 (V484 duzeltme: 9=GetWindowAssociation'di —
 * 4-arg stdcall cagrisi 2-param metodla stack'i 8 bayt kaydiriyordu → gecikmis AV) */
static int d3d11_kur(void)
{
    LOG("ASAMA-2 D3D11 kuruluyor (V484: cok-duzeyli FL — SVGA DDI 10.1'de FL 10_1/10_0 acilir)");
    HMODULE h = LoadLibraryA("d3d11.dll");
    if (!h) { LOG("  d3d11.dll yok err=%lu", GetLastError()); return 0; }
    PFN_D3D11DEV dev_olustur = (PFN_D3D11DEV)GetProcAddress(h, "D3D11CreateDevice");
    if (!dev_olustur) { LOG("  D3D11CreateDevice yok"); return 0; }

    /* V484: cok-düzeyli FL listeleri — D3D11 runtime, DDI 10.1 surucude FL 10_1/10_0 AÇAR;
     * DDI 11 olan makinede 11_0 otomatik sevilir (ayni ikili her yerde calisir).
     * V483'teki 'TUM kombinasyonlar E_INVALIDARG/AV' tablosu eski surucu (9.17.9.6)
     * icin dogruydu; 9.17.11.5 ile HW yolu acildi (dx11_guicontrol kaniti). */
    const int dz_tum[] = { 0xb000 /*11_0*/, 0xa100 /*10_1*/, 0xa000 /*10_0*/,
                           0x9300 /*9_3*/,  0x9100 /*9_1*/ };
    const int dz11[] = { 0xb000 /*11_0*/ };
    const int dz9[]  = { 0x9100 /*9_1*/  };
    struct { const char* ad; int tip; UINT bayrak; const int* dz; UINT n; } adimlar[] = {
        {"HW-FLEX 11_0..9_1",   1 /*HARDWARE*/,  0, dz_tum, 5 },
        {"WARP-FLEX 11_0..9_1", 5 /*WARP*/,      0, dz_tum, 5 },
        {"WARP-FL9_1",          5 /*WARP*/,      0, dz9,    1 },
        {"REF-FL11_0",          3 /*REFERENCE*/, 0, dz11,   1 },
    };
    int alinan = 0;
    HRESULT hr = (HRESULT)0x80004005;
    int patladi = setjmp(g_d3d11_jmp);
    if (!patladi) {
        g_d3d11Koruma = 1;
        /* V492c: WARP-ÖNCELİKLİ D3D11 — vm3dum (VMware SVGA) sürücüsünün worker
         * thread'leri swapchain kurulunca ÇÖKÜYOR (3 kez kanıt: süreç ilk karede
         * sessizce ölüyor). WARP = yazılım yolu, sürücü thread'i YOK → stabil.
         * Menü DLL'i için bir D3D11 cihaz (hangi tip olursa) yeterli. */
        g_d3d11_adim = "WARP-oncelikli";
        const int dzW = 0xb000;
        g_dev11 = NULL; g_ctx11 = NULL;
        hr = dev_olustur(NULL, 5 /*WARP*/, NULL, 0, &dzW, 1, D3D11_SDK_VERSION,
                         &g_dev11, &alinan, &g_ctx11);
        LOG("  V492c WARP cihaz hr=0x%08lX dev=%p %s", (unsigned long)hr, (void*)g_dev11,
            (hr == 0 && g_dev11) ? "ACILDI" : "");
        if (hr == 0 && g_dev11) {
            void* dxgiDev = NULL; void* adapter = NULL; void* factory = NULL;
            ((HRESULT (*)(void*, const GUID*, void**))((void***)g_dev11)[0][0])(g_dev11, &ZIID_DXGIDEVICE, &dxgiDev);
            if (dxgiDev) {
                ((HRESULT (*)(void*, void**))((void***)dxgiDev)[0][7])(dxgiDev, &adapter);
                if (adapter)
                    ((HRESULT (*)(void*, const GUID*, void**))((void***)adapter)[0][6])(adapter, &ZIID_DXGIFACTORY, &factory);
                if (factory) {
                    DXGI_SWAP_CHAIN_DESC sc; memset(&sc, 0, sizeof(sc));
                    sc.BufferDesc.Width = 640; sc.BufferDesc.Height = 480;
                    sc.BufferDesc.Format = DXGI_FORMAT_B8G8R8A8_UNORM;
                    sc.SampleDesc.Count = 1;
                    sc.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
                    sc.BufferCount = 2;
                    sc.OutputWindow = g_hw11;
                    sc.Windowed = TRUE;
                    sc.SwapEffect = 3;   /* FLIP_SEQUENTIAL */
                    HRESULT (*createsc)(void*, void*, DXGI_SWAP_CHAIN_DESC*, IDXGISwapChain**) =
                        (void*)((void***)factory)[0][10];
                    g_swapKoruma = 1;
                    HRESULT hr5 = createsc(factory, g_dev11, &sc, &g_sc11);
                    g_swapKoruma = 0;
                    LOG("  V492c WARP swapchain hr=0x%08lX sc=%p %s", (unsigned long)hr5,
                        (void*)g_sc11, (hr5 == 0 && g_sc11) ? "ACILDI — SURUCU YOK, stabil yol" : "");
                }
            }
            if (g_sc11) { g_d3d11Koruma = 0; return 1; }   /* WARP yeterli — HW yoluna GİRME */
        }
        for (int i = 0; i < 4; i++) {
            g_d3d11_adim = adimlar[i].ad;
            g_dev11 = NULL; g_ctx11 = NULL;
            hr = dev_olustur(NULL, adimlar[i].tip, NULL,
                             adimlar[i].bayrak, adimlar[i].dz, adimlar[i].n,
                             D3D11_SDK_VERSION,
                             &g_dev11, &alinan, &g_ctx11);
            LOG("  D3D11CreateDevice[%s] hr=0x%08lX dev=%p %s",
                adimlar[i].ad, (unsigned long)hr, (void*)g_dev11,
                (hr == 0 && g_dev11) ? "ACILDI" : "");
            if (hr == 0 && g_dev11) break;
        }
        /* cihaz acildiysa swap chain'i AYRI kur (IDXGIFactory yolu) */
        if (g_dev11) {
            g_d3d11_adim = "swapchain-factory";
            void* dxgiDev = NULL; void* adapter = NULL; void* factory = NULL;
            /* ID3D11Device::QueryInterface = vtable[0] */
            HRESULT (*qi)(void*, const GUID*, void**) =
                (void*)((void***)g_dev11)[0][0];
            hr = qi(g_dev11, &ZIID_DXGIDEVICE, &dxgiDev);
            LOG("  QI(IDXGIDevice) hr=0x%08lX dxgiDev=%p", (unsigned long)hr, dxgiDev);
            if (hr == 0 && dxgiDev) {
                HRESULT (*getadapter)(void*, void**) = (void*)((void***)dxgiDev)[0][7];
                getadapter(dxgiDev, &adapter);
                LOG("  GetAdapter=%p", adapter);
                if (adapter) {
                    HRESULT (*getparent)(void*, const GUID*, void**) =
                        (void*)((void***)adapter)[0][6];
                    getparent(adapter, &ZIID_DXGIFACTORY, &factory);
                    LOG("  GetParent(IDXGIFactory)=%p", factory);
                    if (factory) {
                        DXGI_SWAP_CHAIN_DESC sc; memset(&sc, 0, sizeof(sc));
                        sc.BufferDesc.Width = 640; sc.BufferDesc.Height = 480;
                        sc.BufferDesc.Format = DXGI_FORMAT_B8G8R8A8_UNORM;
                        sc.SampleDesc.Count = 1;
                        sc.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
                        sc.BufferCount = 2;              /* V492: FLIP b2 — sanal sürücüde stabil yol */
                        sc.OutputWindow = g_hw11;
                        sc.Windowed = TRUE;
                        sc.SwapEffect = 3;              /* FLIP_SEQUENTIAL — DISCARD kararsız çıktı */
                        HRESULT (*createsc)(void*, void*, DXGI_SWAP_CHAIN_DESC*,
                                            IDXGISwapChain**) =
                            (void*)((void***)factory)[0][10];
                        g_swapKoruma = 1;   /* V484b: C++ istisna korumasi sadece bu cagri icin */
                        hr = createsc(factory, g_dev11, &sc, &g_sc11);
                        g_swapKoruma = 0;
                        LOG("  CreateSwapChain hr=0x%08lX sc=%p",
                            (unsigned long)hr, (void*)g_sc11);
                    }
                }
            }
        }
        g_d3d11Koruma = 0;
    } else {
        hr = (HRESULT)0x80004005;
        if (g_dev11)
            LOG("  D3D11 SWAPCHAIN KURULUMU PATLADI (adim=%s) ama CIHAZ ACIK — pencere CIHAZ modunda",
                g_d3d11_adim);
        else
            LOG("  D3D11 CIHAZ PATLADI (adim=%s, VEH longjmp kurtardi)", g_d3d11_adim);
    }
    if (!g_dev11) {
        LOG("  D3D11 CIHAZ ACILAMADI — pencere HATA modunda (SetWindowTextA V483-k'da atlandi)");
        LOG("  D3D11-KOD-YOLU-1 d3d11_kur return oncesi");
        return 0;
    }
    if (!g_sc11 && g_dev11) {
        /* V492: swapchain alternatifleri — VMware SVGA (vm3dum DDI10) sürücüsünde
         * klasik DISCARD BufferCount=1 C++ istisnası (E06D7363) atıyor.
         * FLIP model (BufferCount=2) DWM yolunda çoğu sürücüde çalışır. */
        struct { const char* ad; UINT etk; UINT sayi; UINT kullanim; } vr[] = {
            {"DISCARD b1 (klasik)", 0, 1, DXGI_USAGE_RENDER_TARGET_OUTPUT},
            {"FLIP_DISCARD b2",     4, 2, 0},
            {"DISCARD b2",          0, 2, DXGI_USAGE_RENDER_TARGET_OUTPUT},
        };
        for (int v = 0; v < 3 && !g_sc11; v++) {
            void* factory = NULL; void* adapter = NULL; void* dxgiDev = NULL;
            HRESULT (*qi)(void*, const GUID*, void**) = (void*)((void***)g_dev11)[0][0];
            qi(g_dev11, &ZIID_DXGIDEVICE, &dxgiDev);
            if (dxgiDev) {
                ((HRESULT (*)(void*, void**))((void***)dxgiDev)[0][7])(dxgiDev, &adapter);
                if (adapter) {
                    ((HRESULT (*)(void*, const GUID*, void**))((void***)adapter)[0][6])(adapter, &ZIID_DXGIFACTORY, &factory);
                    if (factory) {
                        DXGI_SWAP_CHAIN_DESC sc; memset(&sc, 0, sizeof(sc));
                        sc.BufferDesc.Width = 640; sc.BufferDesc.Height = 480;
                        sc.BufferDesc.Format = DXGI_FORMAT_B8G8R8A8_UNORM;
                        sc.SampleDesc.Count = 1;
                        sc.BufferUsage = vr[v].kullanim ? vr[v].kullanim : DXGI_USAGE_RENDER_TARGET_OUTPUT;
                        sc.BufferCount = vr[v].sayi;
                        sc.OutputWindow = g_hw11;
                        sc.Windowed = TRUE;
                        sc.SwapEffect = vr[v].etk;
                        HRESULT (*createsc)(void*, void*, DXGI_SWAP_CHAIN_DESC*, IDXGISwapChain**) =
                            (void*)((void***)factory)[0][10];
                        g_swapKoruma = 1;
                        HRESULT hr2 = createsc(factory, g_dev11, &sc, &g_sc11);
                        g_swapKoruma = 0;
                        LOG("  V492 swapchain alternatif [%s] hr=0x%08lX sc=%p %s",
                            vr[v].ad, (unsigned long)hr2, (void*)g_sc11,
                            (hr2 == 0 && g_sc11) ? "ACILDI" : "");
                    }
                }
            }
        }
        /* V492 son çare: WARP cihaz + swapchain (yazılım yol — sürücüden bağımsız) */
        if (!g_sc11) {
            PFN_D3D11DEV dev_olustur2 = (PFN_D3D11DEV)GetProcAddress(GetModuleHandleA("d3d11.dll"), "D3D11CreateDevice");
            const int dz = 0x9300; int alinan2 = 0;
            ID3D11Device* wdev = NULL; ID3D11DeviceContext* wctx = NULL;
            g_d3d11_adim = "warp-swapchain";
            int patladi2 = setjmp(g_d3d11_jmp);
            if (!patladi2) {
                g_d3d11Koruma = 1;
                HRESULT hr3 = dev_olustur2(NULL, 5 /*WARP*/, NULL, 0, &dz, 1,
                                            D3D11_SDK_VERSION, &wdev, &alinan2, &wctx);
                if (hr3 == 0 && wdev) {
                    void* factory = NULL; void* adapter = NULL; void* dxgiDev = NULL;
                    ((HRESULT (*)(void*, const GUID*, void**))((void***)wdev)[0][0])(wdev, &ZIID_DXGIDEVICE, &dxgiDev);
                    if (dxgiDev) {
                        ((HRESULT (*)(void*, void**))((void***)dxgiDev)[0][7])(dxgiDev, &adapter);
                        if (adapter)
                            ((HRESULT (*)(void*, const GUID*, void**))((void***)adapter)[0][6])(adapter, &ZIID_DXGIFACTORY, &factory);
                        if (factory) {
                            DXGI_SWAP_CHAIN_DESC sc; memset(&sc, 0, sizeof(sc));
                            sc.BufferDesc.Width = 640; sc.BufferDesc.Height = 480;
                            sc.BufferDesc.Format = DXGI_FORMAT_B8G8R8A8_UNORM;
                            sc.SampleDesc.Count = 1;
                            sc.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
                            sc.BufferCount = 2;
                            sc.OutputWindow = g_hw11;
                            sc.Windowed = TRUE;
                            sc.SwapEffect = 3 /*FLIP_SEQUENTIAL*/;
                            HRESULT (*createsc)(void*, void*, DXGI_SWAP_CHAIN_DESC*, IDXGISwapChain**) =
                                (void*)((void***)factory)[0][10];
                            g_swapKoruma = 1;
                            HRESULT hr4 = createsc(factory, wdev, &sc, &g_sc11);
                            g_swapKoruma = 0;
                            if (hr4 == 0 && g_sc11) {
                                g_dev11 = wdev; g_ctx11 = wctx;
                                LOG("  V492 WARP swapchain ACILDI — d3d11 kare akisi artik calisir (yazilim yol)",
                            "");
                            }
                        }
                    }
                }
                g_d3d11Koruma = 0;
            }
        }
    }
    if (!g_sc11) {
        LOG("  D3D11 cihaz var ama swapchain yok — pencere CIHAZ modunda (baslik atlandi)");
        return 1;   /* cihaz acik — menü DLL'i için yeterli olabilir */
    }
    /* V491: RTV kur — ClearRenderTargetView ile panelin görünür şekilde boyanması
     * (V490 hatası: Clear yoktu → DISCARD sonrası backbuffer tanımsız → saydam görünüm) */
    {
        ID3D11Texture2D* tex = NULL;
        HRESULT hrg = g_sc11->lpVtbl->GetBuffer(g_sc11, 0, &ZIID_TEX2D, (void**)&tex);
        if (hrg == 0 && tex) {
            hr = g_dev11->lpVtbl->CreateRenderTargetView(g_dev11, (ID3D11Resource*)tex, NULL, &g_rtv11);
            if (g_ctx11 && g_rtv11)
                g_ctx11->lpVtbl->OMSetRenderTargets(g_ctx11, 1, &g_rtv11, NULL);
            LOG("  RTV (V491) kuruldu hr=0x%08lX rtv=%p — D3D11 paneli artık Clear ile boyanır",
                (unsigned long)hr, (void*)g_rtv11);
            tex->lpVtbl->Release(tex);
        } else {
            LOG("  RTV (V491) KURULAMADI GetBuffer hr=0x%08lX — panel Clear'sız kalır",
                (unsigned long)hrg);
        }
    }
    LOG("  D3D11 TAM OK dev=%p swap=%p duzey=0x%X d3d11.dll base=%p",
        (void*)g_dev11, (void*)g_sc11, alinan, base_of("d3d11.dll"));
    return 1;
}

/* ---------------- pencereler ---------------- */
/* ---------------- V490: F9 PANEL SS KAYDI (PrintWindow → BMP) ----------------
 * Menü/form SS'lerinin kullanıcı eli olmadan diske düşmesi için.
 * Bat orkestrası SendKeys ile menü tuşlarını (INSERT/F12/HOME/END) gönderdikten
 * sonra F9 gönderir → host penceresinin görüntüsü tools\ss_host_*.bmp olur. */
static int ss_sayi = 0;
static void ss_kaydet(HWND hw, const char* etiket)
{
    RECT rc; if (!GetWindowRect(hw, &rc)) return;
    int w = rc.right - rc.left, h = rc.bottom - rc.top;
    if (w <= 0 || h <= 0) return;
    HDC ekran = GetDC(NULL);
    HDC mem = CreateCompatibleDC(ekran);
    HBITMAP bmp = CreateCompatibleBitmap(ekran, w, h);
    HGDIOBJ eski = SelectObject(mem, bmp);
    BOOL ok = PrintWindow(hw, mem, 0x00000002 /*PW_RENDERFULLCONTENT*/);
    if (!ok) ok = BitBlt(mem, 0, 0, w, h, ekran, rc.left, rc.top, SRCCOPY);
    BITMAPINFO bi; memset(&bi, 0, sizeof(bi));
    bi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    bi.bmiHeader.biWidth = w; bi.bmiHeader.biHeight = -h;
    bi.bmiHeader.biPlanes = 1; bi.bmiHeader.biBitCount = 32; bi.bmiHeader.biCompression = 0;
    void* piksel = malloc((size_t)w * h * 4);
    int satir = GetDIBits(mem, bmp, 0, h, piksel, &bi, DIB_RGB_COLORS);
    char yol[MAX_PATH];
    SYSTEMTIME st; GetLocalTime(&st);
    sprintf(yol, "%s\\ss_host_%02u%02u_%02u%02u%02u_%s.bmp",
            g_kokDir, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond, etiket);
    if (satir) {
        BITMAPFILEHEADER bf; memset(&bf, 0, sizeof(bf));
        bf.bfType = 0x4D42; bf.bfOffBits = sizeof(bf) + sizeof(BITMAPINFOHEADER);
        bf.bfSize = bf.bfOffBits + (DWORD)(w * h * 4);
        HANDLE f = CreateFileA(yol, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
        if (f != INVALID_HANDLE_VALUE) {
            DWORD yaz;
            WriteFile(f, &bf, sizeof(bf), &yaz, NULL);
            WriteFile(f, &bi.bmiHeader, sizeof(BITMAPINFOHEADER), &yaz, NULL);
            WriteFile(f, piksel, (DWORD)(w * h * 4), &yaz, NULL);
            CloseHandle(f);
            ss_sayi++;
            LOG("SS KAYDI #%d: %s (%dx%d, %s) — panel görüntüsü diske düştü",
                ss_sayi, yol, w, h, ok ? "PrintWindow" : "BitBlt");
        }
    }
    free(piksel);
    SelectObject(mem, eski); DeleteObject(bmp); DeleteDC(mem); ReleaseDC(NULL, ekran);
}

static LRESULT CALLBACK wndproc(HWND hw, UINT m, WPARAM w, LPARAM l)
{
    switch (m) {
    case WM_CLOSE:
        LOG("PENCERE WM_CLOSE hwnd=%p — gizleniyor (kapatma REDDEDILDI)", (void*)hw);
        ShowWindow(hw, SW_HIDE);
        return 0;
    case WM_KEYDOWN:
        /* inject sonrasi bu logun KESILMESI = kancanin tusu yuttugunun kaniti */
        LOG("TUS vk=0x%02lX (%s) hwnd=%p — host'a ulasti",
            (unsigned long)w, tus_ad((unsigned int)w), (void*)hw);
        if (w == VK_F9) {           /* V490: panel SS kaydı */
            ss_kaydet(hw, "F9");
            return 0;
        }
        if (w == VK_F10) {          /* V490: her iki paneli de kaydet */
            ss_kaydet(g_hw9, "F10d9");
            ss_kaydet(g_hw11, "F10d11");
            return 0;
        }
        if (w == VK_F12 && (GetKeyState(VK_CONTROL) & 0x8000)) {
            LOG("PENCERE CTRL+F12 — cikis istegi (log sonlandi)");
            DestroyWindow(hw);
        }
        return 0;
    default:
        return DefWindowProcA(hw, m, w, l);
    }
}

static HWND pencere(const char* sinif, const char* baslik, int x)
{
    WNDCLASSA wc; memset(&wc, 0, sizeof(wc));
    wc.lpfnWndProc = wndproc;
    wc.hInstance = GetModuleHandleA(NULL);
    wc.lpszClassName = sinif;
    wc.hCursor = LoadCursorA(NULL, (LPCSTR)0x7F00 /*IDC_ARROW*/);
    RegisterClassA(&wc);
    return CreateWindowA(sinif, baslik, WS_OVERLAPPEDWINDOW,
                         x, 120, 640, 480, NULL, NULL, wc.hInstance, NULL);
}

/* ---- gecici VEH zirhi: yalnizca init sirasindaki d3d11 surucu patlamalarina
 * karsi — cagirana 0 dondurur, host yasar. Inject'ten ONCE kaldirilir
 * (faz deneylerinin dogal crash davranisini bozmamak icin). ---- */

/* ODS'siz log (VEH icinde OutputDebugString yine istisna uretir — ozyineleme olmasin) */
static void log_dosya(const char* fmt, ...)
{
    va_list ap; char b[600];
    SYSTEMTIME st; GetLocalTime(&st);
    int n = sprintf(b, "%02u:%02u:%02u.%03u [T%04lX] ",
        st.wHour, st.wMinute, st.wSecond, st.wMilliseconds,
        (unsigned long)GetCurrentThreadId());
    va_start(ap, fmt); _vsnprintf(b + n, sizeof(b) - n - 2, fmt, ap); va_end(ap);
    strcat(b, "\n");
    FILE* f = fopen(g_logYol, "a");
    if (f) { fputs(b, f); fclose(f); }
}

static LONG WINAPI host_veh(PEXCEPTION_POINTERS ep)
{
    /* V492b: dongu ici D3D11 kare korumasi — once (init dislama listesinden bagimsiz) */
    if (g_frameKoruma) {
        DWORD k2 = ep->ExceptionRecord->ExceptionCode;
        if (k2 == 0xE06D7363 /*C++ EH*/ || k2 == EXCEPTION_ACCESS_VIOLATION) {
            if (!(ep->ExceptionRecord->ExceptionFlags & (EXCEPTION_UNWINDING | EXCEPTION_EXIT_UNWIND))) {
                g_frameKoruma = 0;
                log_dosya("FRAME-KORUMA D3D11 kare patlamasi kod=%08lX eip=%08lX — D3D11 kare akisi KAPATILIYOR, D3D9 dongu suruyor",
                    (unsigned long)k2, (unsigned long)ep->ContextRecord->Eip);
                longjmp(g_frame_jmp, 2);
            }
        }
    }
    if (!g_d3d11Koruma && !g_swapKoruma) return EXCEPTION_CONTINUE_SEARCH;
    DWORD kod = ep->ExceptionRecord->ExceptionCode;
    /* YALNIZ ollumcul kodlar — ODS bilgi istisnalari (0x4001xxxx) ve unwind'e DOKUNMA.
     * V484b: swapchain adiminda C++ EH (0xE06D7363) de yakala — CreateSwapChain'in
     * icinden firlayan yakalanamayan C++ istisnasi sureci olduruyordu (Event1000 kaniti) */
    int olumcul = (kod == EXCEPTION_ACCESS_VIOLATION || kod == EXCEPTION_IN_PAGE_ERROR ||
                   kod == EXCEPTION_ILLEGAL_INSTRUCTION || kod == EXCEPTION_PRIV_INSTRUCTION ||
                   kod == EXCEPTION_INT_DIVIDE_BY_ZERO || kod == EXCEPTION_DATATYPE_MISALIGNMENT);
    int cppSwap = (g_swapKoruma && kod == 0xE06D7363);
    if (!olumcul && !cppSwap) return EXCEPTION_CONTINUE_SEARCH;
    if (ep->ExceptionRecord->ExceptionFlags & (EXCEPTION_UNWINDING | EXCEPTION_EXIT_UNWIND))
        return EXCEPTION_CONTINUE_SEARCH;
    log_dosya("VEH-ZIRHI init patlamasi kod=%08lX eip=%08lX (%s) — longjmp ile guvenli noktaya donuluyor",
        (unsigned long)kod, (unsigned long)ep->ContextRecord->Eip,
        cppSwap ? "C++ istisna swapchain adimi" : "olumcul");
    g_d3d11Koruma = 0; g_swapKoruma = 0;
    longjmp(g_d3d11_jmp, 1);   /* donmez — setjmp noktasina atlar */
}

/* ---------------- V487: imza bahçesi kurulumu ----------------
 * IMZA_BAHCE .text içinde; işaretçi koşuları burada yamanır:
 *   SLOT  → &g_imzaSlot[i] (slot → sıfır dolu sahte nesne — [X] geçerli işaretçi)
 *   RELRET→ ret-kayığına rel32 (örnek çağrılırsa anında ret döner)
 * Yama ASLR'den bağımsızdır: adresler ÇALIŞMA ANINDA yazılır. */
static unsigned long g_imzaSlot[IMZA_SLOT_SAYI];
static unsigned char g_imzaArena[IMZA_SLOT_SAYI * IMZA_ARENA_ADIM];

static void imza_bahce_kur(void)
{
    /* slotlar → arena bölgeleri (her imza kendi 256B sahte nesnesini alır) */
    for (int i = 0; i < IMZA_SLOT_SAYI; i++) {
        g_imzaSlot[i] = (unsigned long)&g_imzaArena[i * IMZA_ARENA_ADIM];
        memset(&g_imzaArena[i * IMZA_ARENA_ADIM], 0, IMZA_ARENA_ADIM);
    }
    DWORD eski = 0;
    if (!VirtualProtect((void*)IMZA_BAHCE, sizeof(IMZA_BAHCE),
                        PAGE_READWRITE, &eski)) {
        LOG("IMZA-BAHCE kurulum YAMASI YAPILAMADI (VirtualProtect hata %lu) — bahce ham kalir",
            (unsigned long)GetLastError());
        return;
    }
    int slot = 0, rel = 0;
    for (int k = 0; k < IMZA_ISLEM_SAYI; k++) {
        unsigned long* yer = (unsigned long*)(IMZA_BAHCE + IMZA_ISLEM[k].ofset);
        if (IMZA_ISLEM[k].tur == 0) {
            *yer = (unsigned long)&g_imzaSlot[IMZA_ISLEM[k].arg];
            slot++;
        } else {
            unsigned long retKayigi = (unsigned long)(IMZA_BAHCE + IMZA_RET_KAYIK_OFSET);
            unsigned long sonraki = (unsigned long)yer + 4;
            *yer = retKayigi - sonraki;          /* rel32 → ret kayığı */
            rel++;
        }
    }
    VirtualProtect((void*)IMZA_BAHCE, sizeof(IMZA_BAHCE), eski, &eski);
    FlushInstructionCache(GetCurrentProcess(), (void*)IMZA_BAHCE, sizeof(IMZA_BAHCE));
    LOG("IMZA-BAHCE kuruldu: %d imza · %d slot · %d rel-ret · bahce=%p boy=%lu · arena=%p",
        IMZA_SAYI, slot, rel, (void*)IMZA_BAHCE,
        (unsigned long)sizeof(IMZA_BAHCE), (void*)g_imzaArena);

    /* V487d: ÇOK-ADRESLİ BAHÇE — imza tarayıcısının aralığı ana modüle göre
     * DEĞİL, sabit oyun adreslerine göre olabilir (V487b/c'de .text bahçesi
     * bulunamadı). Bahçe kopyasını oyun-tipik 0x500000..0x1300000 aralığına
     * 0x100000 adımlarla dik — hangi aralık taranırsa taransın imzalar orada.
     * V487d-2: RWX ayırma ACG korumasına takıldı (0 kopya) → PAGE_READWRITE
     * (tarayıcı yalnız OKUR; kanca yazımları RW sayfada çalışır). */
    int dikilen = 0;
    for (unsigned long taban = 0x500000; taban <= 0x1300000; taban += 0x100000) {
        unsigned char* blok = (unsigned char*)VirtualAlloc((void*)taban, 0x10000,
                                        MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
        if (!blok) {
            DWORD h1 = GetLastError();
            blok = (unsigned char*)VirtualAlloc((void*)taban, 0x10000,
                                        MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
            LOG("IMZA-BAHCE kopya %08lX BAŞARISIZ hata=%lu (bir kez daha denendi)",
                (unsigned long)taban, (unsigned long)h1);
            if (!blok)
                continue;
        }
        memcpy(blok, IMZA_BAHCE, sizeof(IMZA_BAHCE));
        /* kopya üstünde işlenenleri YENİDEN yamala (göreli rel32 + slot işaretçileri) */
        for (int k = 0; k < IMZA_ISLEM_SAYI; k++) {
            unsigned long* yer = (unsigned long*)(blok + IMZA_ISLEM[k].ofset);
            if (IMZA_ISLEM[k].tur == 0)
                *yer = (unsigned long)&g_imzaSlot[IMZA_ISLEM[k].arg];
            else {
                unsigned long retKayigi = (unsigned long)(blok + IMZA_RET_KAYIK_OFSET);
                *yer = retKayigi - ((unsigned long)yer + 4);
            }
        }
        dikilen++;
    }
    /* V487f: YIĞIN BAHÇESİ — kesin teşhis: .text bahçesi (0x402xxx) hiç
     * bulunamadı ama sabit-adres ayırmaları 0x500000+ hep ERROR_INVALID_ADDRESS
     * (487) = o bölge SÜREÇ YIĞINI; çökme kayıtlarındaki değişken EDX
     * (0x14E0000..0x1770000) = yığın sonu. Tarayıcı [yığın tabanı, yığın sonu)
     * tarıyor (Metin2'de oyun nesneleri yığında yaşar). Bahçeyi YIĞIN İÇİNE
     * dik: erken HeapAlloc + 2KB adımlarla yüzlerce kopya. */
    {
        unsigned char* blok = (unsigned char*)HeapAlloc(GetProcessHeap(),
                                          HEAP_ZERO_MEMORY, 0x180000);
        if (blok) {
            int adet = 0;
            for (unsigned long ofs = 0; ofs + sizeof(IMZA_BAHCE) <= 0x180000;
                 ofs += 2048) {
                unsigned char* kopya = blok + ofs;
                memcpy(kopya, IMZA_BAHCE, sizeof(IMZA_BAHCE));
                for (int k = 0; k < IMZA_ISLEM_SAYI; k++) {
                    unsigned long* yer = (unsigned long*)(kopya + IMZA_ISLEM[k].ofset);
                    if (IMZA_ISLEM[k].tur == 0)
                        *yer = (unsigned long)&g_imzaSlot[IMZA_ISLEM[k].arg];
                    else {
                        unsigned long retKayigi = (unsigned long)(kopya + IMZA_RET_KAYIK_OFSET);
                        *yer = retKayigi - ((unsigned long)yer + 4);
                    }
                }
                adet++;
            }
            LOG("IMZA-BAHCE yigin: %d kopya @ %p..%p (1.5MB, 2KB adim — yigin tarayicisi icin)",
                adet, (void*)blok, (void*)(blok + 0x180000));
        } else {
            LOG("IMZA-BAHCE yigin HeapAlloc BASARISIZ hata=%lu",
                (unsigned long)GetLastError());
        }
    }
    LOG("IMZA-BAHCE cok-adresli: %d ek kopya dikildi (0x500000..0x1300000, 64KB/adin)",
        dikilen);
}

/* ---------------- WinMain ---------------- */
int WINAPI WinMain(HINSTANCE i, HINSTANCE p, char* c, int n)
{
    log_yol_kur();
    LOG("ZBX d3dx_host V492 — D3D11 Clear + FLIP/WARP swapchain yedekleri + oto-SS + imza bahçesi — pid=%lu exe klasoru=%s",
        (unsigned long)GetCurrentProcessId(), g_kokDir);
    imza_bahce_kur();                       /* V487: enjeksiyondan ONCE hazır ol */
    LOG("  bazi moduller: d3d9=%p d3d11=%p d3dx9_43=%p d3dx11_43=%p D3DCOMPILER_43=%p",
        base_of("d3d9.dll"), base_of("d3d11.dll"), base_of("d3dx9_43.dll"),
        base_of("d3dx11_43.dll"), base_of("D3DCOMPILER_43.dll"));

    g_hw9 = pencere("ZBXHOST9", "ZBX D3DX HOST V491 [D3D9]", 60);
    g_hw11 = pencere("ZBXHOST11", "ZBX D3DX HOST V491 [D3D11]", 740);
    ShowWindow(g_hw9, SW_SHOW); ShowWindow(g_hw11, SW_SHOW);
    LOG("ASAMA-1a pencereler hw9=%p hw11=%p", (void*)g_hw9, (void*)g_hw11);

    mod_snapshot_log("t0");
    g_vehH = (void*)AddVectoredExceptionHandler(1, host_veh);
    g_hata9 = !d3d9_kur();               /* D3D9 her zaman kur (Mobware EndScene kancasi buna bagli) */
    if (getenv("ZBX_D3D11") && getenv("ZBX_D3D11")[0] == '0') {
        LOG("ASAMA-2 ATLANDI (ZBX_D3D11=0) — d3d11 cihazi acilmayacak (kontrol deneyi)");
        g_hata11 = 1;
    } else {
    LOG("ASAMA-2b d3d11 cagriliyor");
    g_hata11 = !d3d11_kur();
    LOG("ASAMA-2c d3d11 bitti hata11=%d — d3dx isinmaya geciliyor", g_hata11);
    }
    d3dx_isinma();
    mod_snapshot_log("t1");
    if (g_vehH) { RemoveVectoredExceptionHandler(g_vehH); g_vehH = NULL;
        LOG("ASAMA-3b init VEH zirhi KALDIRILDI — V492b frame korumasi VEH'i devreye giriyor"); }
    g_vehH = (void*)AddVectoredExceptionHandler(1, host_veh);   /* V492b: dongu ici D3D11 korumasi */

    LOG("ASAMA-4 dongu basliyor (CTRL+F12=cikis, WM_CLOSE=gizle; V492b frame korumasi aktif)");

    static unsigned long sonKalp, kalpKare;   /* V492b: longjmp-guvenli yerlesim */
    sonKalp = GetTickCount();
    kalpKare = 0;
    int frame_patladi = setjmp(g_frame_jmp);   /* V492b: D3D11 kare patlamasi buraya doner */
    if (frame_patladi) {
        g_d3d11Kapali = 1;
        LOG("V492b FRAME-KORUMA: D3D11 kare akisi kapatildi (surucu kararsiz) — d3d9 dongu + host yasar, kanit akisi surer");
    }
    g_frameKoruma = 1;
    for (;;) {
        static MSG m;   /* V492b: setjmp sonrasi longjmp guvenliligi */
        while (PeekMessageA(&m, NULL, 0, 0, PM_REMOVE)) {
            if (m.message == WM_QUIT) goto bitti;
            TranslateMessage(&m); DispatchMessageA(&m);
        }
        /* --- D3D9 karesi: Clear -> BeginScene -> EndScene -> Present ---
         * V491: renk yavaş geçiş — SS'te döngünün yaşadığı görünür */
        if (g_dev9) {
            D3DCOLOR r9 = ((g_kare9 / 240) & 1) ? 0xFF233008 : 0xFF081a30;
            g_dev9->lpVtbl->Clear(g_dev9, 0, NULL, D3DCLEAR_TARGET, r9, 1.0f, 0);
            g_dev9->lpVtbl->BeginScene(g_dev9);
            g_dev9->lpVtbl->EndScene(g_dev9);           /* menu kancalari burada ateslenir */
            g_dev9->lpVtbl->Present(g_dev9, NULL, NULL, NULL, NULL);
            g_kare9++;
        }
        /* --- D3D11 karesi (V491 DÜZELTME + V492b frame korumasi): Clear + Present ---
         * V490'da yalnız Present vardı → backbuffer tanımsız → SAYDAM görünüm;
         * V492b: surucu (vm3dum) Present'te C++ EH atarsa → FRAME-KORUMA VEH longjmp
         * → g_d3d11Kapali=1 → bu blok atlanir, D3D9 dongu + host YASAR */
        if (g_sc11 && !g_d3d11Kapali) {
            if (g_ctx11 && g_rtv11) {
                const FLOAT* r11 = ((g_kare11 / 240) & 1) ? g_rtRenkA : g_rtRenkB;
                g_ctx11->lpVtbl->ClearRenderTargetView(g_ctx11, g_rtv11, r11);
            }
            g_sc11->lpVtbl->Present(g_sc11, 0, 0); g_kare11++;
        }
        g_kare++;

        static DWORD simdi;   /* V492b: longjmp guvenli */
        simdi = GetTickCount();
        if (simdi - sonKalp >= 2000) {
            DWORD dt = simdi - sonKalp;
            unsigned long fps = (unsigned long)((g_kare - kalpKare) * 1000UL / (dt ? dt : 1));
            kalpKare = g_kare; sonKalp = simdi;
            LOG("KALP kare=%lu fps~%lu d3d9_kare=%lu(%s) d3d11_kare=%lu(%s)",
                g_kare, fps, g_kare9, g_hata9 ? "HATA" : "OK",
                g_kare11, g_hata11 ? "HATA" : "OK");
            /* V491: otomatik panel SS — kanıt akışı (ZBX_OTO_SS saniye, 0=kapalı) */
            static unsigned long otoSon = 0;
            static int otoSn = -1;
            if (!otoSon) otoSon = simdi;
            if (otoSn < 0) {
                const char* e = getenv("ZBX_OTO_SS");
                otoSn = e && *e ? atoi(e) : 20;
            }
            if (otoSn > 0 && simdi - otoSon >= (unsigned long)otoSn * 1000UL) {
                otoSon = simdi;
                ss_kaydet(g_hw9, "oto9");
                ss_kaydet(g_hw11, "oto11");
            }
        }
        Sleep(1);
    }
bitti:
    LOG("SONUC d3d9_kare=%lu d3d11_kare=%lu — host kapaniyor", g_kare9, g_kare11);
    if (g_dev9) g_dev9->lpVtbl->Release(g_dev9);
    if (g_sc11) g_sc11->lpVtbl->Release(g_sc11);
    if (g_dev11) g_dev11->lpVtbl->Release(g_dev11);
    if (g_ctx11) g_ctx11->lpVtbl->Release(g_ctx11);
    return 0;
}
