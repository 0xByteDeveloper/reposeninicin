/*
 * ============================================================================
 *  MWH v495 — MOBWARE HİBRİT HOST + HESAPLANAN-İNİŞ YAKALAYICI + GERÇEK-İMZA BAHÇESİ
 * ============================================================================
 *  V494 üzerine V495 eklemeleri (V493 raporu §7 engel haritasının uygulanışı):
 *
 *  1) GERÇEK-İMZA BAHÇESİ: DLL'in init'i oyun-istemci bölgesinde (0x400000..0x1630000)
 *     49 ADET GERÇEK deseni (metin2-mobware-v3.UNPACKED.dll .rdata'dan çıkarıldı:
 *     ETERPACKMANAGER_INSTANCE, NETWORKSTREAM_INSTANCE, ... RVA_SetCameraMaxDistance)
 *     tarar. Bahçe desenleri 0x10000'lik adımlarla tüm bölgeye dikilir → taramalar
 *     NULL döndürmez → null-çökme zinciri KÖKTEN kesilir.
 *     Joker kuralları (V487 kanıtlanmış): E8/E9 sonrası 4'lü joker → RELRET
 *     (çağrılırsa ret-kayığına düşer), diğer 4'lüler → SLOT işaretçisi (256 baytlık
 *     sıfır-arena'ya işaret eder → alan okumaları güvenli). Bahçe sayfası
 *     PAGE_EXECUTE_READWRITE → çağrılırsa desen akışı ret ile temiz biter.
 *
 *  2) YENİ-PENCERE İZLEYİCİ: DLL kendi ImGui penceresini/overlay'ini açarsa
 *     süreç-içi pencere listesi anında günlüğe düşer (menü-inşa kanıtı).
 *
 *  V494 mirası: D3D9+D3D11 hibrit, 0x042bb869 sabit + hesaplanan-iniş yakalayıcı,
 *  kontrat kaydı (EBX/ESI/EDX/EDI/EBP+akış dökümü), bölge harita/dump, vtable
 *  kancaları, F2/F12 + --oto çift-SS.
 *
 *  --bekle N : DLL yüklemeden önce N sn (kalkan enjeksiyonu için)
 *  --dll YOL: yüklenecek DLL (ORİJİNAL önerilir — bütünlük doğal geçer)
 *  --oto N   : N sn'de bir otomatik SS çifti
 */

#define WIN32_LEAN_AND_MEAN
#define UNICODE
#define _UNICODE

#include <windows.h>
#include <d3d9.h>
#include <d3d11.h>
#include <dxgi.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cstdlib>
#include <string>
#include <vector>
#include <shellapi.h>
#include <tlhelp32.h>

#include "imza_bahce_mob.h"      /* V495: 49 GERÇEK MOBWARE imzası (üretici: v495_imza_bahce.py) */

#define HOST_VERSION   "495-bahce"
#define DEF_W          1280
#define DEF_H          720
#define VT9_COUNT      120

#define SIKISMA_ADR    0x042bb869u     /* V402 el-sıkışma adresi */
#define SIKISMA_TABAN  0x042bb000u

/* V495 bahçe bölgesi — DLL'in oyun-istemci tarama aralığı (V493 ESI kanıtı) */
#define BAHCE_BAS      0x00400000u
#define BAHCE_SON      0x01630000u
#define BAHCE_ADIM     0x10000u

struct HostConfig {
    wchar_t windowTitle[256];
    wchar_t windowClass[256];
    wchar_t dllPath[MAX_PATH];
    int width, height;
    bool windowed, verbose;
    int fpsCap, d3d11On, bekleSn;
};

static LPDIRECT3D9           g_pD3D9     = nullptr;
static LPDIRECT3DDEVICE9     g_pDev9     = nullptr;
static ID3D11Device*         g_pDev11    = nullptr;
static ID3D11DeviceContext*  g_pCtx11    = nullptr;
static IDXGISwapChain*       g_pSC11     = nullptr;
static ID3D11RenderTargetView* g_pRTV11 = nullptr;
static HWND                  g_hWnd      = nullptr;
static HMODULE               g_hTargetDll = nullptr;
static HINSTANCE             g_hInst     = nullptr;
static bool                  g_running   = true;
static HostConfig            g_cfg;
static FILE*                 g_logF      = nullptr;
static volatile LONG         g_sikismaOldu = 0;

static bool g_shotMode = false;
static int  g_shotFrame = 0;
static bool g_shotSaved = false;
static int  g_otoSn = 0;
static DWORD g_otoSonTick = 0;

/* V495: bahçe durumu */
static DWORD g_bahceKopya = 0;
static DWORD g_bahceIlkAdr = 0;

/* ---- D3D9 vtable yedek ---- */
#define VT9_RESET       16
#define VT9_PRESENT     17
#define VT9_BEGINSCENE  41
#define VT9_ENDSCENE    42
static void* g_vt9Orig[VT9_COUNT] = { 0 };
static void** g_pVt9 = nullptr;

/* ---- D3D11 vtable yedekleri ---- */
static void* g_vtSC11[24] = { 0 };
static void* g_vtDev11[24] = { 0 };
static void* g_vtCtx11[24] = { 0 };
static void** g_pVtSC11 = nullptr, ** g_pVtDev11 = nullptr, ** g_pVtCtx11 = nullptr;

static std::vector<std::wstring> g_baseModules;
static void* g_yeniIstikUst = nullptr;

/* V495: süreç-içi pencere kayıtları */
struct WinKayit { HWND h; DWORD pid; char ad[160]; char sinif[80]; };
static WinKayit g_pencereler[512];
static int      g_pencereSay = 0;

/* --------------------------------------------------------------- Log */
static void Log(const char* f, ...) {
    va_list a; va_start(a, f);
    printf("[H495] "); vprintf(f, a); printf("\n"); fflush(stdout);
    if (g_logF) { fprintf(g_logF, "[H495] "); vfprintf(g_logF, f, a); fprintf(g_logF, "\n"); fflush(g_logF); }
}

/* ---------------------------------------------------------------- cfg */
static void SetDef() {
    wcscpy(g_cfg.windowTitle, L"Metin2");
    wcscpy(g_cfg.windowClass, L"Metin2Window");
    g_cfg.dllPath[0] = 0;
    g_cfg.width = DEF_W; g_cfg.height = DEF_H;
    g_cfg.windowed = true; g_cfg.verbose = true;
    g_cfg.fpsCap = 60; g_cfg.d3d11On = 1; g_cfg.bekleSn = 0;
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

/* ------------------------------------------------------------ hex yardımcıları */
static void HexDok(FILE* f, const char* ad, const void* p, unsigned adr, int n) {
    const unsigned char* b = (const unsigned char*)p;
    fprintf(f, "  %s @%08X (%d bayt):\n", ad, adr, n);
    for (int i = 0; i < n; i += 16) {
        fprintf(f, "    %08X: ", adr + i);
        for (int j = 0; j < 16 && i + j < n; j++) fprintf(f, "%02X ", b[i + j]);
        fprintf(f, " | ");
        for (int j = 0; j < 16 && i + j < n; j++) {
            unsigned char c = b[i + j];
            fprintf(f, "%c", (c >= 32 && c < 127) ? c : '.');
        }
        fprintf(f, "\n");
    }
}
static bool OkunabilirMi(const void* p) {
    MEMORY_BASIC_INFORMATION mbi;
    if (!VirtualQuery(p, &mbi, sizeof(mbi))) return false;
    if (mbi.State != MEM_COMMIT) return false;
    DWORD koruma = mbi.Protect & 0xFF;
    if (koruma == PAGE_NOACCESS || koruma == PAGE_GUARD) return false;
    return true;
}

/* ------------------------------------------------- V495: GERÇEK-İMZA BAHÇESİ */
/* slot arenaları: 256 baytlık sıfır nesneler — desendeki 4'lü jokerler
   buralara işaret eder → DLL nesne alanı okusa da sıfır-arena içinde kalır */
static unsigned char  g_mobArena[IMZA_MOB_SLOT_SAYI][IMZA_MOB_ARENA_ADIM];
static unsigned long   g_mobSlot[IMZA_MOB_SLOT_SAYI];

static void BahceDikMob() {
    for (int i = 0; i < IMZA_MOB_SLOT_SAYI; i++) {
        memset(g_mobArena[i], 0, IMZA_MOB_ARENA_ADIM);
        g_mobSlot[i] = (unsigned long)&g_mobArena[i][0];
    }
    DWORD boy = (sizeof(IMZA_MOB_BAHCE) + 0xFFF) & ~0xFFFu;
    int kopyaSlot = 0, kopyaRel = 0;
    /* V495b: uyarlamadi dikim — 64K granul seklinde tara, bos granullere dik;
       host ASLR'e ragmen isgal altinda kalan granuller atlanir */
    for (DWORD taban = BAHCE_BAS; taban + boy <= BAHCE_SON; taban += BAHCE_ADIM) {
        MEMORY_BASIC_INFORMATION mbi;
        if (VirtualQuery((LPCVOID)(size_t)taban, &mbi, sizeof(mbi)) && mbi.State != MEM_FREE) continue;
        unsigned char* blok = (unsigned char*)VirtualAlloc((LPVOID)(size_t)taban, boy,
                                       MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE);
        if (!blok) continue;
        memcpy(blok, IMZA_MOB_BAHCE, sizeof(IMZA_MOB_BAHCE));
        int slot = 0, rel = 0;
        for (int k = 0; k < IMZA_MOB_ISLEM_SAYI; k++) {
            unsigned long* yer = (unsigned long*)(blok + IMZA_MOB_ISLEM[k].ofset);
            if (IMZA_MOB_ISLEM[k].tur == 0) {
                *yer = g_mobSlot[IMZA_MOB_ISLEM[k].arg]; slot++;
            } else {
                unsigned long retKayigi = (unsigned long)(blok + IMZA_MOB_RET_KAYIK_OFSET);
                *yer = retKayigi - ((unsigned long)yer + 4); rel++;
            }
        }
        kopyaSlot = slot; kopyaRel = rel;
        if (!g_bahceIlkAdr) g_bahceIlkAdr = (DWORD)(size_t)blok;
        g_bahceKopya++;
    }
    Log("V495 BAHCE: %d GERÇEK imza (%d bayt) %lu kopya ile %08lX..%08lX aralığına dikildi "
        "(ilk=%08lX, %d slot-%d relret-yama/kopya) — taramalar artık NULL dönmeyecek",
        IMZA_MOB_AD_SAYI, (int)sizeof(IMZA_MOB_BAHCE), (unsigned long)g_bahceKopya,
        (unsigned long)BAHCE_BAS, (unsigned long)BAHCE_SON,
        (unsigned long)g_bahceIlkAdr, kopyaSlot, kopyaRel);
    if (g_logF) {
        fprintf(g_logF, "[BAHCE] imzalar:\n");
        for (int i = 0; i < IMZA_MOB_AD_SAYI && i < 60; i++)
            fprintf(g_logF, "  %2d. %s\n", i + 1, IMZA_MOB_AD[i]);
        fflush(g_logF);
    }
}

/* ------------------------------------------- V495: süreç-içi pencere izleyici */
static BOOL CALLBACK PencereEnumProc(HWND h, LPARAM) {
    DWORD pid = 0;
    GetWindowThreadProcessId(h, &pid);
    if (pid != GetCurrentProcessId()) return TRUE;
    for (int i = 0; i < g_pencereSay; i++) if (g_pencereler[i].h == h) return TRUE;
    if (g_pencereSay >= 512) return TRUE;
    char ad[160] = "", sinif[80] = "";
    GetWindowTextA(h, ad, 159);
    GetClassNameA(h, sinif, 79);
    RECT r; GetWindowRect(h, &r);
    WinKayit k; k.h = h; k.pid = pid;
    strncpy(k.ad, ad, 159); strncpy(k.sinif, sinif, 79);
    g_pencereler[g_pencereSay++] = k;
    Log("YENI PENCERE (süreç-içi): '%s' sinif='%s' boyut=(%ld,%ld %ldx%ld) hwnd=%08lX",
        ad, sinif, r.left, r.top, r.right - r.left, r.bottom - r.top, (unsigned long)(size_t)h);
    return TRUE;
}
static void PencereTara(const char* etiket) {
    int once = g_pencereSay;
    EnumWindows(PencereEnumProc, 0);
    if (g_pencereSay == once) Log("  (%s) yeni pencere yok — toplam %d", etiket, g_pencereSay);
}

/* ------------------------------------------------- 0x400000 bölge dökümü */
static void BolgeDok(const char* etiket, const wchar_t* dosyaAd) {
    SYSTEMTIME st; GetLocalTime(&st);
    wchar_t yol[MAX_PATH];
    if (dosyaAd) swprintf(yol, MAX_PATH, L"%ls_%02d%02d_%02d%02d%02d.bin",
        dosyaAd, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond);
    else yol[0] = 0;
    FILE* bin = dosyaAd ? _wfopen(yol, L"wb") : nullptr;
    FILE* f = g_logF;
    if (!f) { printf("[H495] BolgeDok: log yok!\n"); return; }
    fprintf(f, "\n===== BOLGE DOKUMU %s [%02d:%02d:%02d] 0x%08X..0x%08X =====\n",
            etiket, st.wHour, st.wMinute, st.wSecond, BAHCE_BAS, BAHCE_SON);
    unsigned adr = BAHCE_BAS;
    unsigned dumpToplam = 0;
    while (adr < BAHCE_SON) {
        MEMORY_BASIC_INFORMATION mbi;
        if (!VirtualQuery((LPCVOID)adr, &mbi, sizeof(mbi))) break;
        unsigned son = (unsigned)mbi.BaseAddress + (unsigned)mbi.RegionSize;
        fprintf(f, "  %08X..%08X  durum=%s boyut=%lu korunum=%08X tur=%s\n",
                (unsigned)mbi.BaseAddress, son,
                mbi.State == MEM_COMMIT ? "COMMIT" : (mbi.State == MEM_RESERVE ? "RESERVE" : "FREE"),
                (unsigned long)mbi.RegionSize, mbi.Protect,
                mbi.Type == MEM_IMAGE ? "IMAGE" : (mbi.Type == MEM_MAPPED ? "MAPPED" : (mbi.Type == MEM_PRIVATE ? "PRIVATE" : "?")));
        adr = son;
    }
    fprintf(f, "  (bolge dokumu tamam — dump dosyasi V495'te atlandi, bolge BILINEN)\n");
    fflush(f);
    if (bin) fclose(bin);
}

/* ------------------------------------------------------ vtable taramaları */
static void Vt9Tara() {
    if (!g_pDev9) { Log("  D3D9 yok — atla"); return; }
    void** cur = *(void***)g_pDev9;
    bool any = false;
    if (cur != g_pVt9) { Log("D3D9 vtable ADRESI degisti! %p -> %p", g_pVt9, cur); g_pVt9 = cur; any = true; }
    for (int i = 0; i < VT9_COUNT; i++) {
        if (cur[i] != g_vt9Orig[i]) { Log("KANCA9! vtable[%d]: %p -> %p", i, g_vt9Orig[i], cur[i]); any = true; }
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

/* ------------------------------------------------------------ BMP yaz */
static void LogW(const wchar_t* f, ...) {
    va_list a; va_start(a, f);
    printf("[H495] "); vwprintf(f, a); wprintf(L"\n"); fflush(stdout);
}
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
            const BYTE* px = srcRow + x * 4;
            if (bgra) { dstRow[x * 3 + 0] = px[0]; dstRow[x * 3 + 1] = px[1]; dstRow[x * 3 + 2] = px[2]; }
            else      { dstRow[x * 3 + 0] = px[2]; dstRow[x * 3 + 1] = px[1]; dstRow[x * 3 + 2] = px[0]; }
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

/* ------------------------------------------- D3D9 SS */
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
/* ------------------------------------------- D3D11 SS */
static void SS_D3D11() {
    if (!g_pSC11 || !g_pDev11 || !g_pCtx11) { Log("SS11: D3D11 yok"); return; }
    ID3D11Texture2D* back = nullptr;
    if (FAILED(g_pSC11->GetBuffer(0, __uuidof(ID3D11Texture2D), (void**)&back))) { Log("SS11: GetBuffer basarisiz"); return; }
    D3D11_TEXTURE2D_DESC d; back->GetDesc(&d);
    D3D11_TEXTURE2D_DESC sd = d;
    sd.Usage = D3D11_USAGE_STAGING; sd.BindFlags = 0;
    sd.CPUAccessFlags = D3D11_CPU_ACCESS_READ; sd.MiscFlags = 0;
    ID3D11Texture2D* st = nullptr;
    if (FAILED(g_pDev11->CreateTexture2D(&sd, nullptr, &st))) { Log("SS11: staging olusmadi"); back->Release(); return; }
    g_pCtx11->CopyResource(st, back);
    D3D11_MAPPED_SUBRESOURCE mr;
    if (SUCCEEDED(g_pCtx11->Map(st, 0, D3D11_MAP_READ, 0, &mr))) {
        BmpYaz24(L"ss11", d.Width, d.Height, mr.RowPitch, (const BYTE*)mr.pData, false);
        g_pCtx11->Unmap(st, 0);
    } else Log("SS11: Map basarisiz");
    st->Release(); back->Release();
}

/* ==================================================================
 *  EL-SIKIŞMA YAKALAYICI — 0x042bb869 (+ hesaplanan iniş)
 * ================================================================== */
extern "C" void __cdecl sikisma_kayit(const unsigned int* fr);
extern "C" void host_devam_govde(void);

static void CatcherYerlestir(unsigned hedefAdr, const char* etiket) {
    unsigned sayfa = hedefAdr & 0xFFFFF000u;
    if (!g_yeniIstikUst) {
        unsigned char* istik = (unsigned char*)VirtualAlloc(nullptr, 0x40000, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
        g_yeniIstikUst = istik ? (istik + 0x40000 - 0x400) : nullptr;
        Log("taze yigit: %p", g_yeniIstikUst);
    }
    void* pg = VirtualAlloc((LPVOID)sayfa, 0x2000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (!pg) { Log("!!! YAKALAYICI [%s] @0x%08X kurulamadi — hata %lu (bolge mevcut)", etiket, hedefAdr, GetLastError()); return; }
    unsigned char* S = (unsigned char*)hedefAdr;
    int p = 0;
    S[p++] = 0x60; S[p++] = 0x9C; S[p++] = 0x54;
    S[p++] = 0xE8;
    *(int*)(S + p) = (int)((char*)sikisma_kayit - (char*)(S + p + 4));
    p += 4;
    S[p++] = 0x83; S[p++] = 0xC4; S[p++] = 0x04;
    S[p++] = 0x9D; S[p++] = 0x61;
    if (g_yeniIstikUst) {
        S[p++] = 0xBC;
        *(unsigned*)(S + p) = (unsigned)(size_t)g_yeniIstikUst; p += 4;
    }
    S[p++] = 0xE9;
    *(int*)(S + p) = (int)((char*)host_devam_govde - (char*)(S + p + 4));
    p += 4;
    Log("YAKALAYICI [%s] kuruldu: 0x%08X (sayfa 0x%08X) — stub %d bayt", etiket, hedefAdr, sayfa, p);
    if (g_logF) { HexDok(g_logF, "yakalayici-stub", S, hedefAdr, p); }
}
static void CatcherKur() { CatcherYerlestir(SIKISMA_ADR, "sabit-0x042bb869"); }

/* ---- kayit cercevesi: [fr+0]=EFLAGS, +4 EDI, +8 ESI, +12 EBP, +16 OrigESP,
 *      +20 EBX, +24 EDX, +28 ECX, +32 EAX ---- */
extern "C" void __cdecl sikisma_kayit(const unsigned int* fr) {
    if (InterlockedExchange(&g_sikismaOldu, 1)) { /* zaten oldu */ }
    FILE* f = g_logF;
    if (!f) f = fopen("el_sikisma_v495.txt", "a");
    if (!f) return;
    SYSTEMTIME st; GetLocalTime(&st);
    unsigned espVM = fr[4];
    unsigned esi = fr[2], ebp = fr[3], ebx = fr[5], edx = fr[6], ecx = fr[7], eax = fr[8], edi = fr[1];
    fprintf(f, "\n######## EL-SIKISMA YAKALANDI [%02d:%02d:%02d] ########\n",
            st.wHour, st.wMinute, st.wSecond);
    fprintf(f, "KONTRAT (V402 sozlesmesi karsilastirmasi):\n");
    fprintf(f, "  EAX = 0x%08X   (beklenen 0)\n", eax);
    fprintf(f, "  EBX = 0x%08X   (V402: 0x8ab6b572 yuvarlanan anahtar)\n", ebx);
    fprintf(f, "  ECX = 0x%08X   (V402: delta 0xf36f0eea)\n", ecx);
    fprintf(f, "  EDX = 0x%08X   (V402: hash2 0x28381adf)\n", edx);
    fprintf(f, "  ESI = 0x%08X   (V402: akis konumu — kalan VM bayt-kodu burada)\n", esi);
    fprintf(f, "  EDI = 0x%08X   (V402: is-listesi)\n", edi);
    fprintf(f, "  EBP = 0x%08X   (V402: 0x042bb869)\n", ebp);
    fprintf(f, "  ESP(VM) = 0x%08X\n", espVM);
    fprintf(f, "  EFLAGS = 0x%08X\n", fr[0]);
    if (OkunabilirMi((void*)espVM)) HexDok(f, "VM-yigit", (void*)espVM, espVM, 64);
    if (OkunabilirMi((void*)(esi - 32))) {
        HexDok(f, "AKIS-BOLGESI (kalan bayt-kod — ESI cevresi)", (void*)(esi - 32), esi - 32, 128);
        if (OkunabilirMi((void*)esi) && OkunabilirMi((void*)(esi + 0xFFF))) {
            FILE* akis = fopen("akis_v495.bin", "wb");
            if (akis) { fwrite((void*)esi, 1, 0x1000, akis); fclose(akis); }
        }
    }
    fflush(f);
    /* menü-inşa kanıtı: pencere + vtable + SS */
    PencereTara("el-sikisma");
    Vt9Tara(); Vt11Tara();
    SS_D3D9(); SS_D3D11();
    if (f != g_logF) fclose(f);
}

/* ---- host devam govdesi: el-sikisma sonrasi init thread'i burada calisir ---- */
extern "C" void host_devam_govde(void) {
    Log(">>> HOST-DEVAM: init thread'i el-sikismadan sonra kontrolu devraldi");
    Log(">>> (DLL'in init VM'i bitti — menü-inşa gozlemi)");
    PencereTara("host-devam");
    Vt9Tara(); Vt11Tara();
    for (int i = 0; i < 36; i++) {          /* ~3 dk gozlem */
        Sleep(5000);
        Log("HOST-DEVAM tur %d", i + 1);
        PencereTara("gozlem");
        Vt9Tara(); Vt11Tara();
        if ((i % 2) == 1) { SS_D3D9(); SS_D3D11(); }
    }
    Log("HOST-DEVAM: gozlem bitti — thread temiz cikiyor");
    ExitThread(0);
}

/* ---------------------------------------------------------- pencere */
static LRESULT CALLBACK WndProc(HWND h, UINT m, WPARAM w, LPARAM l) {
    switch (m) {
    case WM_DESTROY: g_running = false; PostQuitMessage(0); return 0;
    case WM_KEYDOWN:
        switch (w) {
        case VK_ESCAPE: Log("ESC — cikis"); DestroyWindow(h); return 0;
        case VK_F2:
            Log("F2 — D3D9 vtable taramasi:"); Vt9Tara();
            Log("F2 — D3D11 vtable taramasi:"); Vt11Tara();
            PencereTara("F2");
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
    Log("LoadLibraryW cagriliyor — ORIJINAL dosya (bütünlük doğal geçmeli)...");
    g_hTargetDll = LoadLibraryW(yol);
    if (!g_hTargetDll) {
        DWORD e = GetLastError();
        Log("DLL YUKLENEMEDI hata=%lu", e);
        return false;
    }
    Log("DLL yuklendi taban=%p — DllMain calisti", (void*)g_hTargetDll);
    /* V494 cebiri: inis = taban + 0x042BB869 - 0x10000000 (mod 2^32) */
    unsigned taban = (unsigned)(size_t)g_hTargetDll;
    unsigned inis = (unsigned)(taban + SIKISMA_ADR - 0x10000000u);
    Log("V495 hesaplanan inis: taban 0x%08X + 0x042BB869 - 0x10000000 = 0x%08X", taban, inis);
    if (inis != SIKISMA_ADR) CatcherYerlestir(inis, "hesaplanan-inis");
    MODULEENTRY32W me; me.dwSize = sizeof(me);
    HANDLE s = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, GetCurrentProcessId());
    if (s != INVALID_HANDLE_VALUE && Module32FirstW(s, &me)) {
        do { if (me.hModule == g_hTargetDll) { LogW(L"modul: %ls boyut=%lu", me.szExePath, (unsigned long)me.modBaseSize); break; } } while (Module32NextW(s, &me));
        CloseHandle(s);
    }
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
}

static void Dongu() {
    MSG msg = { 0 };
    DWORD frame = 0, fpsT = GetTickCount(), sonPres = GetTickCount(), sonMod = GetTickCount();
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
        if (g_pSC11 && g_pRTV11 && g_pCtx11) {
            const float renk[4] = { 0.07f, 0.09f, 0.16f, 1.0f };
            g_pCtx11->OMSetRenderTargets(1, &g_pRTV11, nullptr);
            g_pCtx11->ClearRenderTargetView(g_pRTV11, renk);
            g_pSC11->Present(1, 0);       /* DLL'in Present kancasi varsa menü burada */
        }
        frame++;
        DWORD n = GetTickCount();
        if (n - fpsT >= 5000) {
            Log("FPS: %.1f (%u frame / %lu ms)", frame * 1000.0f / (n - fpsT), frame, n - fpsT);
            frame = 0; fpsT = n;
        }
        if (g_otoSn > 0 && n - g_otoSonTick >= (DWORD)g_otoSn * 1000) {
            g_otoSonTick = n; Log("--oto: periyodik SS cifti"); SS_D3D9(); SS_D3D11(); PencereTara("oto");
        }
        if (n - sonMod >= 2000) {
            sonMod = n;
            auto cur = ModulListe();
            for (auto& m : cur) {
                bool bil = false;
                for (auto& b : g_baseModules) if (!_wcsicmp(m.c_str(), b.c_str())) { bil = true; break; }
                if (!bil) {
                    LogW(L"!!! YENI MODUL: %ls", m.c_str());
                    g_baseModules.push_back(m);
                    Log("Yeni modul sonrasi taramalar:");
                    Vt9Tara(); Vt11Tara(); PencereTara("yeni-modul");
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
    g_logF = fopen("mwh_v495_log.txt", "a");
    Log("=================================================");
    Log("  MWH v495 — HIBRIT HOST + GERCEK-IMZA BAHCESI + YAKALAYICI");
    Log("  hedef: menü-inşa izi — DLL yüklemesi ORIJINAL dosyadan");
    Log("=================================================");
    wchar_t exe[MAX_PATH]; GetModuleFileNameW(nullptr, exe, MAX_PATH);
    LoadCfg(exe);

    bool wait = false;
    int argc = 0; LPWSTR* av = CommandLineToArgvW(GetCommandLineW(), &argc);
    if (av && argc > 1) {
        for (int i = 1; i < argc; i++) {
            if (!_wcsicmp(av[i], L"--wait") || !_wcsicmp(av[i], L"-w")) wait = true;
            else if (!_wcsicmp(av[i], L"--shot") || !_wcsicmp(av[i], L"-s")) g_shotMode = true;
            else if (!_wcsicmp(av[i], L"--oto")) { if (i + 1 < argc) { g_otoSn = _wtoi(av[i + 1]); i++; } }
            else if (!_wcsicmp(av[i], L"--bekle")) { if (i + 1 < argc) { g_cfg.bekleSn = _wtoi(av[i + 1]); i++; } }
            else if (!_wcsicmp(av[i], L"--dll")) { if (i + 1 < argc) { wcscpy(g_cfg.dllPath, av[i + 1]); i++; } }
            else if (av[i][0] != L'-') { wcscpy(g_cfg.dllPath, av[i]); }
        }
    }
    if (av) LocalFree(av);

    /* ---- 1) YAKALAYICI + BAHÇE önce kurulur (her şeyden önce) ---- */
    CatcherKur();
    BahceDikMob();                    /* V495: gerçek-imza bahçesi */
    BolgeDok("acilis-bahce", nullptr);

    if (!PencereKur(hi)) return 1;
    if (!D3D9Kur()) return 1;
    if (g_cfg.d3d11On) D3D11Kur(); else Log("D3D11 cfg ile kapatildi");
    g_baseModules = ModulListe();
    Log("Baz moduller: %d", (int)g_baseModules.size());
    PencereTara("acilis");

    /* ---- 2) kalkan enjeksiyon penceresi ---- */
    if (g_cfg.bekleSn > 0) {
        Log("--bekle %d sn: kalkan enjeksiyonu icin pencere", g_cfg.bekleSn);
        for (int s = 0; s < g_cfg.bekleSn; s++) { Sleep(1000); Log("  beklenen %d/%d", s + 1, g_cfg.bekleSn); }
    }

    /* ---- 3) DLL yukle (ORIJINAL) ---- */
    if (g_cfg.dllPath[0]) DLLYukle(g_cfg.dllPath);
    else Log("DLL yok — enjeksiyonla yuklenir (--wait kipi)");
    PencereTara("dll-sonrasi");
    BolgeDok("dll-sonrasi-bolge", nullptr);

    Dongu();
    Log("Temizlik...");
    if (g_pRTV11) g_pRTV11->Release();
    if (g_pSC11) g_pSC11->Release();
    if (g_pCtx11) g_pCtx11->Release();
    if (g_pDev11) g_pDev11->Release();
    if (g_pDev9) g_pDev9->Release();
    if (g_pD3D9) g_pD3D9->Release();
    if (g_hWnd) DestroyWindow(g_hWnd);
    if (g_logF) fclose(g_logF);
    Log("cikis tamam");
    return 0;
}
