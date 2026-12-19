/* kalkan.c — ZBX V491: anti-kapanis + anti-anti-debug + form/havuz kalkani (32-bit).
 * V491 DÜZELTME (kullanici sahasindan kanit): kancalar=kapali modunda A10 ölüm-parkı da
 * kurulmuyordu → Mobware deneyinde süreç korumasız ölüyordu (3-4 sn).
 * Yeni cfg: park=acik|kapali (varsayılan ACIK) — A10 (12 kanca) + A18 (2 kanca)
 * temiz modda DA kurulur; log/izleme kancaları (A3a/A3c) kapalı kalır.
 *
 * V490 eklentileri (kullanici emri: "kapattiran/hataya yonelten surecleri kontrol
 * altina al — VMP 3.5.1 kaynak koduna bakabildigine gore"):
 *   A17: TF+DR TUZAGI NOYTRALIZASYONU — VMP 3.5.1 loader.cc:2438-2456:
 *        VMP TF bayragini kurar → int1 (STATUS_SINGLE_STEP) → kendi __except
 *        filtresinde Dr0|Dr1|Dr2|Dr3 okur → doluysa 'cracker' → LOADER_ERROR.
 *        VEH first-handler oldugumuz icin once BIZ geceriz: DR'leri sifirla +
 *        TF'yi temizle → VMP filtresi TEMIZ kayitlar gorur → tuzak etkisiz.
 *        (V488'in 'DR0 kurulumu aninda olduruyor' bulgusunun tam karsit-onlemi.)
 *   A18: NtSetInformationThread(ThreadHideFromDebugger) YUT +
 *        NtQueryInformationProcess(DebugPort/DebugObjectHandle/DebugFlags)
 *        cikis-tampon sifirlama (loader.cc:1810-1830 kontrolleri dogal gecer)
 *
 * V489 eklentileri (korunuyor):
 *   A9 : temiz PEB (BeingDebugged/NtGlobalFlag) — VMP loader.cc:1798 kontrolu dogal gecer
 *   A10: TAM olum-yolu parki — RaiseFailFastException, RtlExitUserProcess,
 *        RtlReportSilentProcessExit, NtRaiseHardError, FatalAppExitA, abort
 *        (V488'in yakalanamayan ~30sn olum yolu icin — park + tum thread EIP dokumu)
 *   A11: EIP izleyici — olum ani kaniti (thread'lerin son EIP'leri)
 *   A12: ImGui form tarayicisi — ID == ImHashStr(Name) canli tarama
 *        (UniversalMVPUIAlgorithm yaklasimi; CRC32-LUT + CRC32C/SSE varyantlari)
 *   A13: havuz dokumcu — hedef .data sayfa-farki delta + tam dump
 *        (menu insasi decryptor'u tetikler → S-kutusu cikarim verisi)
 *   A14: cfg-bahce — [0x400000,0x1630000) oyun-istemci tarama araligina
 *        tum aralik bahce dikimi (ESI/EDX kanit: tarama basi/sonu)
 *   + kancalar=kapali modu (Themida/Mobware temiz: hicbir bayt yamasi yok)
 *   + VEH: tarayici RVA bolgesinde her-crash kayit dokumu + kalkan_taradi.txt
 *
 * Onceki asamalar: A1 inject-stack, A2 hedef listesi, A3a log-kanca, A3b refcount,
 * A3c izleme, A4 guard-kanca, A5 watchdog, A6 crash-guard VEH, A7 tarayici-HWBP
 * (kullanilmiyor — VMP DR-denetimi olum sebebi, kanitli), A8 otomatik bahce.
 *
 * Log: tools\logs\kalkan_<pid>.log
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "imza_bahce.h"  /* V488: otomatik bahçe */
#include <tlhelp32.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <stdlib.h>

typedef LONG  ZBXNTSTATUS;

/* V485: donus adresi GERCEKTEN calistirilabilir mi? (VirtualQuery sayfa korumasi)
 * V484 olum zinciri: +12284C bir VERI sayfasi cikti; [ESP]'den donus adresi
 * sanilip atlaninca CALISTIRMA hatasi oldu, zincirleme kurtarma ve sessiz olum.
 * Bu kontrol donusu yalniz EXECUTE korumali sayfalara izin verir. */
static int adres_calisabilir(DWORD a)
{
    if (a < 0x10000 || a >= 0x80000000) return 0;
    MEMORY_BASIC_INFORMATION mbi;
    if (!VirtualQuery((void*)(size_t)a, &mbi, sizeof(mbi))) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    DWORD p = mbi.Protect & 0xFF;
    return (p == PAGE_EXECUTE || p == PAGE_EXECUTE_READ ||
            p == PAGE_EXECUTE_READWRITE || p == PAGE_EXECUTE_WRITECOPY);
}
typedef HMODULE (WINAPI *PFN_LoadLibraryA)(LPCSTR);
typedef HMODULE (WINAPI *PFN_LoadLibraryW)(LPCWSTR);
typedef FARPROC (WINAPI *PFN_GetProcAddress)(HMODULE, LPCSTR);
typedef BOOL    (WINAPI *PFN_FreeLibrary)(HMODULE);
typedef VOID    (WINAPI *PFN_FreeLibExitThread)(HMODULE, DWORD);
typedef ZBXNTSTATUS (WINAPI *PFN_LdrUnloadDll)(HMODULE);
typedef VOID    (WINAPI *PFN_ExitProcess)(UINT);
typedef BOOL    (WINAPI *PFN_TerminateProcess)(HANDLE, UINT);
/* A3c izleme API'leri */
typedef HANDLE (WINAPI *PFN_CreateEventA)(void*, BOOL, BOOL, LPCSTR);
typedef HANDLE (WINAPI *PFN_CreateEventW)(void*, BOOL, BOOL, LPCWSTR);
typedef HANDLE (WINAPI *PFN_OpenEventA)(DWORD, BOOL, LPCSTR);
typedef HANDLE (WINAPI *PFN_OpenEventW)(DWORD, BOOL, LPCWSTR);
typedef HANDLE (WINAPI *PFN_CreateMutexA)(void*, BOOL, LPCSTR);
typedef HANDLE (WINAPI *PFN_OpenMutexA)(DWORD, BOOL, LPCSTR);
typedef HWND   (WINAPI *PFN_FindWindowA)(LPCSTR, LPCSTR);
typedef HWND   (WINAPI *PFN_FindWindowW)(LPCWSTR, LPCWSTR);
typedef HANDLE (WINAPI *PFN_CreateFileA)(LPCSTR, DWORD, DWORD, void*, DWORD, DWORD, HANDLE);
typedef DWORD  (WINAPI *PFN_WaitForSingleObject)(HANDLE, DWORD);
typedef LONG   (WINAPI *PFN_RegOpenKeyExA)(void*, LPCSTR, DWORD, DWORD, void*);
typedef LONG   (WINAPI *PFN_LdrLoadDll)(PWSTR, void*, void*, void*);
typedef LONG   (WINAPI *PFN_NtTerminateProcess)(HANDLE, LONG);

/* ---- ileri bildirimler (V488) ---- */
static void OLAY(const char* asama, const char* fmt, ...);
#define V488_MAXHEDEF 16
struct V488Hedef { DWORD base; };
/* ================= V488: A7 tarayıcı HWBP izleyicisi + A8 otomatik bahçe ================= */
static DWORD g_tarayiciRva = 0;          /* cfg tarayici_rva=5cda0 (hedef DLL RVA'sı) */
static DWORD g_tarayiciAdres = 0;        /* base+rva — çalışma anında */
static volatile LONG g_tarayiciKilit = 0;
static DWORD g_tarayiciVurus = 0;        /* kaç kez girildi */
static DWORD g_bahceDikildi = 0;
static unsigned long g_v488Slot[IMZA_SLOT_SAYI];
static unsigned char  g_v488Arena[IMZA_SLOT_SAYI * IMZA_ARENA_ADIM];

/* A8: bahçeyi [bas,son) aralığına dik — tarayıcı ilk kez vurunca çağrılır */
static void v488_bahce_dik(DWORD bas, DWORD son);
static void v488_hwbp_kur(void);




#define MAXHEDEF 8
#define REFSAY 6

static char g_logYol[MAX_PATH];
static char g_binDir[MAX_PATH];      /* tools\bin */
static char g_kokDir[MAX_PATH];      /* tools\ */

/* A1: DllMain'de yakalanan stack */
static void*   g_attachStack[32];
static WORD    g_attachAdet = 0;
static DWORD   g_attachTick = 0;

/* modul haritasi */
struct ModAralik { DWORD base; DWORD son; char ad[262]; };
static struct ModAralik g_mod[512];
static int g_modSay = 0;

/* hedefler */
struct Hedef { char yol[MAX_PATH]; char ad[262]; HMODULE handle; DWORD base; DWORD son; int ref; int alarm; int asil; DWORD yukTid; };
static struct Hedef g_hedef[MAXHEDEF];
static int g_hedefSay = 0;
static DWORD g_kalkanBase, g_kalkanSon;
static char g_kalkanAd[262];
static int g_modAsili = 0;            /* 1 = hedef DllMain'i asili — modul haritasi tazeleme RISKLI */

/* kancalar */
struct Kanca {
    const char* mod; const char* ad;
    void* gercekFonk; BYTE orijinal5[5]; void* tramp;
    void* guard;
    unsigned long cagri, engel, logla;
};
static struct Kanca k_llA, k_llW, k_gpa, k_free, k_flet, k_ldr, k_exit, k_term;
static struct Kanca k_ceA, k_ceW, k_oeA, k_oeW, k_cmA, k_omA, k_fwA, k_fwW, k_cfA, k_wso, k_rko, k_lld, k_ntp;

/* ---------------- A6: crash-guard durumu ---------------- */
static DWORD g_crashSay = 0, g_crashKurtar = 0, g_crashGec = 0;
static int   g_crashModCanli = 1;      /* cfg mod=canli(1)|teshis(0) */
static DWORD g_karaEsik = 3;          /* cfg kara_esik=N */
static int   g_stealth = 1;           /* V484 cfg stealth=acik(1)|kapali(0): inline kancalar KAPALI */
static int   g_cikisGuard = 0;        /* V486 cfg cikis_guard=acik(1): stealth icinde SADECE A4 kurulur */
static int   g_genelKoruma = 0;       /* V487 cfg genel_koruma=acik: sistem modülleri dışındaki TÜM bölgeler koruma altında */
static int   g_guvenliOkuma = 0;      /* V487 cfg guvenli_okuma=acik: serbest sayfaya erişimde sıfır sayfa bağla, sürdür */
static int   g_hedefYukle = 1;        /* V487 cfg hedef_yukle=kapali: hedef adları koruma için kaydedilir ama yüklenmez */
static DWORD g_sayfaBagla = 0;        /* V487: güvenli-okuma ile bağlanan sayfa sayısı */
static DWORD g_iptalSay = 0;          /* V487c: toplam IPTAL (hız limiti) */
static DWORD g_iptalTid = 0;          /* V487c: son IPTAL yığının thread'i */
static DWORD g_iptalAyni = 0;         /* V487c: AYNI thread'de ardışık IPTAL sayısı */
static DWORD g_iptalLimit = 300;         /* V492: cfg iptal_limit=N (eski sabit 16 — menü inşası derine inemezdi) */
static DWORD g_vehIci = 0;            /* VEH yeniden-giris kilidi */
static volatile LONG g_vehKilit = 0;  /* RVA tablosu spin-kilidi */
static DWORD g_sonHaritaTick = 0;     /* V487: VEH içi harita tazeleme kısıcı */
static BYTE  g_yedekYigin[4][16384];  /* V487: yığın taşıması kurtarma yığınları */
static volatile LONG g_yiginIdx = 0;
struct CrashRva { char mod[64]; DWORD rva; DWORD sayi; int karaYazildi; };
static struct CrashRva g_crashRva[256];
static int g_crashRvaSay = 0;
static char g_karaYol[MAX_PATH];
static DWORD g_hostBase = 0, g_hostSon = 0;   /* host exe bolgesi (VEH dislama listesi) */

/* ---------------- V489: yeni asama durumlari ---------------- */
static struct Kanca k_rffe, k_rtlExit, k_rspe, k_nhe, k_fae, k_abort1, k_abort2;
static int   g_kancalarKapali = 0;      /* V489 cfg kancalar=kapali: log/izleme kancalari YOK (Themida temiz mod) */
static int   g_parkAcik = 1;            /* V491 cfg park=acik|kapali: A10 olum-parki + A18, kancalar=kapali olsa bile kurulur */
static DWORD g_bahceBas = 0x400000;    /* V489 cfg bahce_bas — oyun-istemci tarama araligi basi (ESI kaniti) */
static DWORD g_bahceSon = 0x1630000;   /* V489 cfg bahce_son — EDX kaniti */
static int   g_bahceAcik = 1;          /* cfg bahce=kapali → dikilmez */
static DWORD g_eipMs = 250;            /* A11 EIP izleyici donemi (0=kapali) — V489c: 500→250 (ölüm anı sıklığı) */
static int   g_eipIzleyici = 1;
static DWORD g_imguiMs = 5000;        /* A12 form tarama donemi */
static int   g_imguiTara = 1;
static DWORD g_havuzBas = 0x17A000;   /* A13: Singularity .data RVA basi */
static DWORD g_havuzSon = 0x766000;   /* A13: .data sonu (.fyb0 oncesi) */
static DWORD g_havuzMs = 5000;        /* A13 delta donemi (0=kapali) */
static char  g_taradiYol[MAX_PATH];   /* tarama-madenciligi kanit dosyasi */
static int   g_wow64Kapi = 1;          /* V489b cfg wow64_kapi=kapali → A15 kurulmaz */
static void tum_threadler_dok(void);   /* ileri tanim (A10 park kullaniyor) */
static DWORD modul_boyut(HMODULE m);   /* ileri tanim (A12/A13 kullaniyor) */


/* TEB stack sinirlari (x86 FS: [0x04]=StackBase, [0x08]=StackLimit) */
static DWORD fsdword(DWORD ofs)
{
    DWORD v;
    __asm__ __volatile__("mov %%fs:(%1), %0" : "=r"(v) : "r"(ofs));
    return v;
}

/* ---------------- log ---------------- */
static void OLAY(const char* asama, const char* fmt, ...)
{
    va_list ap; char b[1200];
    SYSTEMTIME st; GetLocalTime(&st);
    int n = sprintf(b, "%02u:%02u:%02u.%03u [T%04lX] %s ",
        st.wHour, st.wMinute, st.wSecond, st.wMilliseconds,
        (unsigned long)GetCurrentThreadId(), asama ? asama : "-");
    va_start(ap, fmt); _vsnprintf(b + n, sizeof(b) - n - 2, fmt, ap); va_end(ap);
    strcat(b, "\n");
    FILE* f = fopen(g_logYol, "a");
    if (f) { fputs(b, f); fclose(f); }
}

static void log_kur(void)
{
    char dll[MAX_PATH];
    GetModuleFileNameA((HMODULE)g_kalkanBase ? (HMODULE)g_kalkanBase : GetModuleHandleA(NULL), dll, sizeof(dll));
    /* kullanilan: kalkan'in kendisi */
    HMODULE ben = GetModuleHandleA(NULL);
    GetModuleFileNameA(ben, dll, sizeof(dll));
    char* k = strrchr(dll, '\\'); if (k) *k = 0;    /* tools\bin */
    strcpy(g_binDir, dll);
    strcpy(g_kalkanAd, k ? k + 1 : "kalkan.dll");
    char* b = strrchr(dll, '\\'); if (b) *b = 0;
    strcpy(g_kokDir, dll);                          /* tools */
    char logs[MAX_PATH]; sprintf(logs, "%s\\logs", dll);
    CreateDirectoryA(logs, NULL);
    sprintf(g_logYol, "%s\\kalkan_%lu.log", logs, (unsigned long)GetCurrentProcessId());
}

/* ---------------- modul haritasi ---------------- */
static void harita_yenile(void)
{
    g_modSay = 0;
    HANDLE h = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, 0);
    if (h == INVALID_HANDLE_VALUE) return;
    MODULEENTRY32 me; me.dwSize = sizeof(me);
    if (Module32First(h, &me)) do {
        if (g_modSay >= 512) break;
        g_mod[g_modSay].base = (DWORD)(size_t)me.modBaseAddr;
        g_mod[g_modSay].son = g_mod[g_modSay].base + me.modBaseSize;
        strncpy(g_mod[g_modSay].ad, me.szModule, 260);
        g_modSay++;
    } while (Module32Next(h, &me));
    CloseHandle(h);
}

static const char* kime_ait(DWORD addr, DWORD* rva)
{
    for (int i = 0; i < g_modSay; i++)
        if (addr >= g_mod[i].base && addr < g_mod[i].son) {
            if (rva) *rva = addr - g_mod[i].base;
            return g_mod[i].ad;
        }
    if (rva) *rva = addr;
    return "?bellek";
}

/* MENU tespiti: adres hedef bolgesinde MI, yoksa modul ADI hedef
 * adlarindan biri MI (ilk DllMain sirasinda modul haritasi tazedir) */
static int hedefBolgesi_mi(DWORD addr);   /* ileri tanim */
static int yukleyici_mi(void)
{
    DWORD ben = GetCurrentThreadId();
    for (int i = 0; i < g_hedefSay; i++)
        if (g_hedef[i].yukTid == ben) return 1;
    return 0;
}
/* cagirani coz: haritada yoksa (taze yuklenen DLL'in DllMain'i!) tazele —
 * yukleyici thread'i loader kilidini zaten tutuyor (ayni thread -> reentrant guvenli) */
static const char* cagiran_coz(DWORD ra, DWORD* rva)
{
    const char* mod = kime_ait(ra, rva);
    if (mod[0] == '?' && (!g_modAsili || yukleyici_mi())) {
        harita_yenile();
        mod = kime_ait(ra, rva);
    }
    return mod;
}
static int menu_mi(DWORD addr)
{
    if (hedefBolgesi_mi(addr)) return 1;
    DWORD rva = 0;
    const char* ad = cagiran_coz(addr, &rva);
    if (ad && ad[0] != '?')
        for (int i = 0; i < g_hedefSay; i++)
            if (_stricmp(ad, g_hedef[i].ad) == 0) return 1;
    return 0;
}

static DWORD geri_adres(void)      /* guard cagiranin donus adresi */
{
    return (DWORD)(size_t)__builtin_return_address(0);
}

/* stack dökumu — frame'leri modul!rva olarak yazar */
static void stack_yaz(const char* baslik, void** frames, WORD adet)
{
    OLAY("STACK", "%s (%u kare):", baslik, adet);
    for (WORD i = 0; i < adet; i++) {
        DWORD a = (DWORD)(size_t)frames[i];
        DWORD rva = 0;
        const char* mod = kime_ait(a, &rva);
        OLAY("STACK", "  #%02u %08lX  %s!+%06lX", i, (unsigned long)a, mod, (unsigned long)rva);
    }
}

static void simdi_stack_yaz(const char* baslik, unsigned derinlik)
{
    void* fr[32]; WORD n = 0;
    typedef WORD (WINAPI *PFN_RtlCaptureStackBackTrace)(ULONG, ULONG, void**, ULONG*);
    static PFN_RtlCaptureStackBackTrace rtl = 0;
    if (!rtl) rtl = (PFN_RtlCaptureStackBackTrace)(void*)
        GetProcAddress(GetModuleHandleA("ntdll.dll"), "RtlCaptureStackBackTrace");
    if (rtl) n = rtl(0, derinlik, fr, NULL);
    stack_yaz(baslik, fr, n);
}

/* ---------------- benim mi? ---------------- */
static int benimHedef_mi(HMODULE h)
{
    if (!h) return 0;
    DWORD a = (DWORD)(size_t)h;
    for (int i = 0; i < g_hedefSay; i++)
        if (a == g_hedef[i].base) return 1;
    if (a >= g_kalkanBase && a < g_kalkanSon) return 1;
    return 0;
}
static int hedefBolgesi_mi(DWORD addr)
{
    for (int i = 0; i < g_hedefSay; i++)
        if (addr >= g_hedef[i].base && addr < g_hedef[i].base + (g_hedef[i].son - g_hedef[i].base))
            return 1;
    return 0;
}

/* cagiranin etiketi: MENU / KALKAN / SISTEM */
static const char* cagiran_etiket(DWORD* rva, char* modBuf, int bufLen)
{
    DWORD ra = geri_adres();
    static char etiket[300];
    const char* mod = kime_ait(ra, rva);
    if (mod[0] == '?') {          /* yeni yuklenen modul? haritayi tazele */
        if (!g_modAsili) {        /* asilma sirasinda snapshot olmaz (loader kilidi) */
            harita_yenile();
            mod = kime_ait(ra, rva);
        }
    }
    strncpy(modBuf, mod, bufLen);
    int menu = hedefBolgesi_mi(ra);
    int kalkan = (ra >= g_kalkanBase && ra < g_kalkanSon);
    sprintf(etiket, "%s!+%06lX (%s)", mod, (unsigned long)*rva,
            menu ? "MENU" : (kalkan ? "KALKAN" : "SISTEM"));
    return etiket;
}

/* ---------------- guard'lar ---------------- */
static HMODULE WINAPI gu_LoadLibraryA(LPCSTR ad)
{
    k_llA.cagri++;
    DWORD ra = geri_adres();
    DWORD rva = 0;
    const char* mod = cagiran_coz(ra, &rva);
    int menu = hedefBolgesi_mi(ra) || (mod[0] != '?' && menu_mi(ra));
    int kalkan = (ra >= g_kalkanBase && ra < g_kalkanSon);
    if (menu || kalkan || (g_modAsili && mod[0] == '?')) {
        k_llA.logla++;
        OLAY("MENU-LOG", "LoadLibraryA(\"%s\") cagiran=%s!+%06lX (%s)",
             ad ? ad : "(null)", mod, (unsigned long)rva,
             menu ? "MENU" : (kalkan ? "KALKAN" : "TAZE-DLL (DllMain icinden)"));
    }
    return ((PFN_LoadLibraryA)k_llA.tramp)(ad);
}
static HMODULE WINAPI gu_LoadLibraryW(LPCWSTR ad)
{
    k_llW.cagri++;
    DWORD ra = geri_adres();
    DWORD rva = 0;
    const char* mod = cagiran_coz(ra, &rva);
    int menu = hedefBolgesi_mi(ra) || (mod[0] != '?' && menu_mi(ra));
    int kalkan = (ra >= g_kalkanBase && ra < g_kalkanSon);
    if (menu || kalkan || (g_modAsili && mod[0] == '?')) {
        k_llW.logla++;
        char a[262]; WideCharToMultiByte(CP_ACP, 0, ad ? ad : L"", -1, a, sizeof(a), 0, 0);
        OLAY("MENU-LOG", "LoadLibraryW(L\"%s\") cagiran=%s!+%06lX (%s)", a, mod, (unsigned long)rva,
             menu ? "MENU" : (kalkan ? "KALKAN" : "TAZE-DLL (DllMain icinden)"));
    }
    return ((PFN_LoadLibraryW)k_llW.tramp)(ad);
}
static FARPROC WINAPI gu_GetProcAddress(HMODULE m, LPCSTR ad)
{
    k_gpa.cagri++;
    DWORD ra = geri_adres();
    DWORD rva = 0;
    const char* mod = cagiran_coz(ra, &rva);
    int menu = hedefBolgesi_mi(ra) || (mod[0] != '?' && menu_mi(ra));
    int kalkan = (ra >= g_kalkanBase && ra < g_kalkanSon);
    if (menu || kalkan || (g_modAsili && mod[0] == '?')) {
        k_gpa.logla++;
        char modAd[262] = "?";
        if (m) GetModuleFileNameA(m, modAd, sizeof(modAd));
        OLAY("MENU-LOG", "GetProcAddress(\"%s\") hedefModul=%s cagiran=%s!+%06lX (%s)",
             ad ? ad : "(null)", modAd, mod, (unsigned long)rva,
             menu ? "MENU" : (kalkan ? "KALKAN" : "TAZE-DLL (DllMain icinden)"));
    }
    return ((PFN_GetProcAddress)k_gpa.tramp)(m, ad);
}
static BOOL WINAPI gu_FreeLibrary(HMODULE h)
{
    k_free.cagri++;
    DWORD rva = 0; char mod[262];
    const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
    if (benimHedef_mi(h)) {
        k_free.engel++;
        char ad[262] = "?";
        GetModuleFileNameA(h, ad, sizeof(ad));
        OLAY("GUARD", "FreeLibrary ENGELLENDI h=%p (%s) cagiran=%s — DLL CALISIR durumda", h, ad, et);
        simdi_stack_yaz("FreeLibrary cagri stack'i", 12);
        return TRUE;
    }
    return ((PFN_FreeLibrary)k_free.tramp)(h);
}
static VOID WINAPI gu_FreeLibExitThread(HMODULE h, DWORD kod)
{
    k_flet.cagri++;
    DWORD rva = 0; char mod[262];
    const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
    if (benimHedef_mi(h)) {
        k_flet.engel++;
        char ad[262] = "?";
        GetModuleFileNameA(h, ad, sizeof(ad));
        OLAY("GUARD", "FreeLibraryAndExitThread ENGELLENDI h=%p (%s) kod=%lu cagiran=%s — yalnizca thread cikar, DLL kalir",
             h, ad, (unsigned long)kod, et);
        simdi_stack_yaz("FreeLibExitThread cagri stack'i", 12);
        ExitThread(kod);   /* unload atlandi */
    }
    ((PFN_FreeLibExitThread)k_flet.tramp)(h, kod);
}
static ZBXNTSTATUS WINAPI gu_LdrUnloadDll(HMODULE h)
{
    k_ldr.cagri++;
    if (benimHedef_mi(h)) {
        k_ldr.engel++;
        DWORD rva = 0; char mod[262];
        const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
        OLAY("GUARD", "LdrUnloadDll ENGELLENDI h=%p cagiran=%s — STATUS_SUCCESS sahte donduruldu", h, et);
        return 0;
    }
    return ((PFN_LdrUnloadDll)k_ldr.tramp)(h);
}
static VOID WINAPI gu_ExitProcess(UINT k)
{
    k_exit.cagri++;
    DWORD rva = 0; char mod[262];
    const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
    OLAY("GUARD", "ExitProcess(%u) ENGELLENDI cagiran=%s — surec park ediliyor", k, et);
    simdi_stack_yaz("ExitProcess cagri stack'i", 14);
    int tur = 0;
    for (;;) { Sleep(15000); if (++tur % 5 == 0)
        OLAY("GUARD", "ExitProcess hala engelli (%d. tur)", tur); }
}
static BOOL WINAPI gu_TerminateProcess(HMODULE h, UINT k)
{
    k_term.cagri++;
    if ((HANDLE)h == GetCurrentProcess()) {
        DWORD rva = 0; char mod[262];
        const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
        OLAY("GUARD", "TerminateProcess(kendi) ENGELLENDI kod=%u cagiran=%s", k, et);
        int tur = 0;
        for (;;) { Sleep(15000); if (++tur % 5 == 0)
            OLAY("GUARD", "TerminateProcess hala engelli (%d. tur)", tur); }
    }
    return ((PFN_TerminateProcess)k_term.tramp)((HANDLE)h, k);
}

/* V482-i: Themida/VMP anti-tamper kernel32'yi BYPAS eder — dogrudan
 * ntdll!NtTerminateProcess cagirir (h=NULL mevcut surec demek). Park et. */
static LONG WINAPI gu_NtTerminateProcess(HANDLE h, LONG kod)
{
    k_ntp.cagri++;
    if (h == NULL || h == GetCurrentProcess()) {
        DWORD rva = 0; char mod[262];
        const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
        OLAY("GUARD", "NtTerminateProcess(ENGELLENDI %s kod=0x%08lX) cagiran=%s — surec park ediliyor, DLL kalir",
             h == NULL ? "(NULL=kendi)" : "(kendi)", (unsigned long)kod, et);
        simdi_stack_yaz("NtTerminateProcess cagri stack'i (kim olduruyor?)", 12);
        int tur = 0;
        for (;;) { Sleep(15000); if (++tur % 5 == 0)
            OLAY("GUARD", "NtTerminateProcess hala engelli (%d. tur)", tur); }
    }
    return ((PFN_NtTerminateProcess)k_ntp.tramp)(h, kod);
}

/* ---------------- V489b: A15 WOW64 syscall kapısı ---------------- */
static void park_ve_dok(const char* kim, const char* detay);   /* ileri tanım (aşağıda tanımlı) */
/* Ölüm yolu kanıtı: hiçbir guard tetiklenmeden sessiz ölüm = doğrudan
 * syscall (VMP 'ScatteredSyscalls') — export kancasını atlayan yol.
 * x86 WOW64'te tüm syscall'lar `call fs:[0xC0]` (TEB->WOW32Reserved)
 * üzerinden wow64cpu'ya düşer. Kapı: her thread'in TEB+0xC0'sunu bizim
 * 32-bit stub'umuza yönlendir; stub EAX'taki syscall nosunu süzer —
 * NtTerminateProcess SSN'si → PARK (export kancasını atlayan yol KAPALI),
 * diğer hepsi → orijinal stub'a şeffaf jmp. Modül baytı YAMALANMAZ. */
static DWORD* g_gateHist = 0;      /* A16: 512 slotlu syscall histogramı */
static BYTE* g_gate = 0;          /* RWX kapı kodu */
static DWORD g_gateOrig = 0;      /* orijinal fs:[0xC0] değeri */
static DWORD g_ssnTerm = 0;       /* NtTerminateProcess SSN */
static int    g_gateKur = 0;
static DWORD g_gateTebYamali = 0; /* kaç thread'in TEB'i yamalandı */

typedef ZBXNTSTATUS (WINAPI *PFN_NtQueryInformationThread)(HANDLE, ULONG, PVOID, ULONG, PVOID*);
static PFN_NtQueryInformationThread g_nqit = 0;

static void gate_park(void)
{
    DWORD rva = 0; char mod[262];
    DWORD ra = geri_adres();
    const char* m = kime_ait(ra, &rva);
    OLAY("A15", "WOW64-KAPISI: NtTerminateProcess DOĞRUDAN-SYSCALL ÇAĞRILDI — export kancasını atlayan yol YAKALANDI (SSN=%lu) cagiran=%s!+%06lX",
         (unsigned long)g_ssnTerm, m, (unsigned long)rva);
    (void)mod;
    park_ve_dok("WOW64-kapısı NtTerminateProcess", "doğrudan syscall ölüm yolu");
}

/* TEB adresi (thread başına) — NtQueryInformationThread(0) ThreadBasicInformation
 * DÜZELTME V489c: sınıf 0'dı (9 değil — 9 DİĞER sınıftır, çağrı başarısız oluyordu) */
static DWORD teb_adres(HANDLE t)
{
    if (!g_nqit) g_nqit = (PFN_NtQueryInformationThread)(void*)
        GetProcAddress(GetModuleHandleA("ntdll.dll"), "NtQueryInformationThread");
    if (!g_nqit) return 0;
    unsigned char tbi[32];
    memset(tbi, 0, sizeof(tbi));
    ZBXNTSTATUS st = g_nqit(t, 0 /*ThreadBasicInformation*/, tbi, sizeof(tbi), NULL);
    if (st != 0) return 0;
    DWORD teb = *(DWORD*)(tbi + 4);   /* {ExitStatus, TebBaseAddress, ClientId...} */
    if (teb < 0x10000 || teb > 0x7FFE0000) return 0;
    /* tutarlılık: TEB+0x18 (self) kendisini göstermeli */
    DWORD self = 0;
    if (ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)(teb + 0x18), &self, 4, NULL)
        && self == teb) return teb;
    return 0;
}

static void teb_kapi_uygula(HANDLE t)
{
    DWORD teb = teb_adres(t);
    if (!teb || !g_gateKur) return;
    DWORD* slot = (DWORD*)(size_t)(teb + 0xC0);
    DWORD mevcut = 0;
    if (!ReadProcessMemory(GetCurrentProcess(), slot, &mevcut, 4, NULL)) return;
    if (mevcut == (DWORD)(size_t)g_gate) return;   /* zaten bizim */
    if (mevcut != g_gateOrig) {
        OLAY("A15", "TEB anomalisi: thread TEB=%08lX fs:[C0]=%08lX (beklenen %08lX) — VMP/Themida kendi geçişini kurmuş olabilir",
             (unsigned long)teb, (unsigned long)mevcut, (unsigned long)g_gateOrig);
    }
    if (SuspendThread(t) != (DWORD)-1) {
        DWORD yazildi = 0;
        if (WriteProcessMemory(GetCurrentProcess(), slot, &g_gate, 4, &yazildi) && yazildi == 4)
            g_gateTebYamali++;
        ResumeThread(t);
    }
}

static void wow64_kapi_kur(void)
{
    if (g_gateKur) return;
    /* SSN okuma: ntdll stub ilk 5 baytı B8 ssn32; kendi kancamız takılıysa
     * (E9) kanca_kur'un kaydettiği orijinal5 kopyasından. Sağlamlık: ssn<=0x4000. */
    BYTE ilk5[5] = {0};
    BYTE* stub = (BYTE*)(size_t)GetProcAddress(GetModuleHandleA("ntdll.dll"), "NtTerminateProcess");
    if (stub) memcpy(ilk5, stub, 5);
    if (stub && ilk5[0] == 0xB8)
        g_ssnTerm = *(DWORD*)(size_t)(ilk5 + 1);
    else if (k_ntp.tramp && k_ntp.orijinal5[0] == 0xB8)
        g_ssnTerm = *(DWORD*)(&k_ntp.orijinal5[1]);
    if (!g_ssnTerm) {
        OLAY("A15", "SSN okunamadı (stub=%p ilk=%02X) — kapı ATLANDI", stub, stub ? ilk5[0] : 0);
        return;
    }
    if (g_ssnTerm > 0x4000)
        OLAY("A15", "SSN ŞÜPHELİ: %lu (>0x4000) — stub baytları %02X %02X %02X %02X %02X — doğrulama için A16 histogramına bakılacak",
             (unsigned long)g_ssnTerm, ilk5[0], ilk5[1], ilk5[2], ilk5[3], ilk5[4]);
    /* 1) kendi TEB'imizden orijinal geçit değerini oku */
    DWORD teb = fsdword(0x18);
    if (!teb) { OLAY("A15", "TEB okunamadı — kapı ATLANDI"); return; }
    g_gateOrig = *(DWORD*)(size_t)(teb + 0xC0);
    if (g_gateOrig < 0x10000) {
        OLAY("A15", "fs:[0xC0]=%08lX — WOW64 geçişi yok (yerel x86?), kapı ATLANDI", (unsigned long)g_gateOrig);
        return;
    }
    /* 2) kapı kodu (RWX) — A16 syscall HISTOGRAMI dahil:
       0:  FF 04 85 <abs>    inc dword [eax*4+abs]   ; her syscall'ı say (A16 iz)
       7:  3D <ssn>          cmp eax, ssn
      12:  74 07              je +7 → park@21
      14:  FF 25 <abs>        jmp dword ptr [g+21?]    ; orijinale şeffaf geçiş
      21:  E9 <rel32>         jmp gate_park
      26:  <orijinal dword>   slot
      30:  <512*4 histogram tablosu> */
    g_gate = (BYTE*)VirtualAlloc(NULL, 2100, MEM_COMMIT, PAGE_EXECUTE_READWRITE);
    if (!g_gate) { OLAY("A15", "kapı belleği yok — ATLANDI"); return; }
    g_gateHist = (DWORD*)(g_gate + 30);
    g_gate[0] = 0xFF; g_gate[1] = 0x04; g_gate[2] = 0x85; *(DWORD*)(g_gate + 3) = (DWORD)(size_t)g_gateHist;
    g_gate[7] = 0x3D; *(DWORD*)(g_gate + 8) = g_ssnTerm;
    g_gate[12] = 0x74; g_gate[13] = 0x07;
    g_gate[14] = 0xFF; g_gate[15] = 0x25; *(DWORD*)(g_gate + 16) = (DWORD)(size_t)(g_gate + 26);
    g_gate[21] = 0xE9; *(DWORD*)(g_gate + 22) = (int)((DWORD)(size_t)&gate_park - ((DWORD)(size_t)g_gate + 26));
    *(DWORD*)(g_gate + 26) = g_gateOrig;
    *(DWORD*)(size_t)(teb + 0xC0) = (DWORD)(size_t)g_gate;
    g_gateTebYamali = 1;
    g_gateKur = 1;
    /* 3) tüm mevcut thread'lerin TEB'ini yamala */
    DWORD pid = GetCurrentProcessId(); DWORD benim = GetCurrentThreadId();
    HANDLE h = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    int kurulan = 0;
    if (h != INVALID_HANDLE_VALUE) {
        THREADENTRY32 te; te.dwSize = sizeof(te);
        if (Thread32First(h, &te)) do {
            if (te.th32OwnerProcessID != pid || te.th32ThreadID == benim) continue;
            HANDLE t = OpenThread(THREAD_SUSPEND_RESUME | THREAD_QUERY_INFORMATION, FALSE, te.th32ThreadID);
            if (!t) continue;
            if (SuspendThread(t) != (DWORD)-1) {
                DWORD teb2 = teb_adres(t);
                if (teb2) {
                    DWORD* slot = (DWORD*)(size_t)(teb2 + 0xC0);
                    DWORD mevcut = 0;
                    if (ReadProcessMemory(GetCurrentProcess(), slot, &mevcut, 4, NULL)
                        && mevcut == g_gateOrig) {
                        DWORD yaz = 0;
                        if (WriteProcessMemory(GetCurrentProcess(), slot, &g_gate, 4, &yaz) && yaz == 4) { kurulan++; g_gateTebYamali++; }
                    } else if (mevcut != (DWORD)(size_t)g_gate) {
                        OLAY("A15", "thread %lu fs:[C0]=%08lX beklenmedik — kendi geçişi kurulmuş",
                             (unsigned long)te.th32ThreadID, (unsigned long)mevcut);
                    }
                }
                ResumeThread(t);
            }
            CloseHandle(t);
        } while (Thread32Next(h, &te));
        CloseHandle(h);
    }
    OLAY("A15", "WOW64 syscall KAPISI kuruldu: SSN(NtTerminateProcess)=%lu orijinal-geçit=%08lX kapı=%08lX +%d thread — doğrudan-syscall NtTerminateProcess artık PARK EDİLİR + A16 syscall-histogram aktif (ölüm anı izi)",
         (unsigned long)g_ssnTerm, (unsigned long)g_gateOrig, (unsigned long)(size_t)g_gate, kurulan);
}

/* ---------------- V489c: A16 syscall histogram dökümcü ---------------- */
/* Kapıdan geçen TÜM syscall numaraları sayılır (512 slot). Ölüm anına
 * kadar akan son syscall'ler = yakalanamayan ölüm yolunun kimliği. */
static DWORD WINAPI ssn_izleyici(LPVOID x)
{
    (void)x;
    DWORD onceki[512];
    memset(onceki, 0, sizeof(onceki));
    DWORD tur = 0;
    for (;;) {
        Sleep(3000);
        if (!g_gateKur || !g_gateHist) continue;
        DWORD yeni[512];
        memcpy(yeni, g_gateHist, sizeof(yeni));
        DWORD toplam = 0, turSay = 0, yeniSay = 0;
        for (int i = 0; i < 512; i++) {
            DWORD d = yeni[i] - onceki[i];
            if (yeni[i]) toplam += yeni[i];
            if (d) turSay += d;
        }
        memcpy(onceki, yeni, sizeof(onceki));
        tur++;
        /* en çok akan 12 ssn + yeniler */
        int idx[512]; int n = 0;
        for (int i = 0; i < 512; i++) if (yeni[i]) idx[n++] = i;
        /* kabarcık — küçük */
        for (int i = 0; i < n && i < 30; i++)
            for (int j = i + 1; j < n; j++)
                if (yeni[idx[j]] > yeni[idx[i]]) { int t = idx[i]; idx[i] = idx[j]; idx[j] = t; }
        char b[900]; int o = 0;
        for (int i = 0; i < n && i < 12; i++)
            o += sprintf(b + o, "%s#%X=%lu", i ? " " : "", idx[i], (unsigned long)yeni[idx[i]]);
        OLAY("A16", "tur %lu: toplam syscall=%lu (pencere %lu) | en-çok: %s%s",
             (unsigned long)tur, (unsigned long)toplam, (unsigned long)turSay, b,
             turSay == 0 ? " — SİSTEM DURDU MU? (ölüm anı ipucu)" : "");
    }
    return 0;
}
/* ---------------- V489: A9 temiz PEB ---------------- */
/* KozDbg bilgi: VMP 3.3.1-3.10.1 profilleri 'PEB/debugger flag' kontrolüyle açılır.
 * VMP 3.5.1 kaynağı loader.cc:1798 — peb->BeingDebugged != 0 → mtDebuggerFound → LOADER_ERROR.
 * Hata ayıklayıcı YOK (kalkan bir debugger değil) → değer zaten temiz olmalı;
 * bu adım sigorta + KANIT: neyi ne bulduğumuzu loglar. */
static void temiz_peb(void)
{
    DWORD peb = fsdword(0x30);          /* x86: FS:[0x30] */
    if (!peb || peb < 0x10000 || peb > 0x7FFE0000) {
        OLAY("A9", "PEB okunamadı (fs:30=%08lX) — ATLANDI", (unsigned long)peb);
        return;
    }
    BYTE* b = (BYTE*)peb;
    BYTE beingDbg = b[2];                /* +0x02 BeingDebugged */
    DWORD ntg = *(DWORD*)(b + 0x68);     /* +0x68 NtGlobalFlag (x86) */
    DWORD heap = *(DWORD*)(b + 0x18);    /* +0x18 ProcessHeap */
    if (beingDbg) b[2] = 0;
    if (ntg) *(DWORD*)(b + 0x68) = 0;
    OLAY("A9", "PEB: BeingDebugged=%u→%u NtGlobalFlag=%08lX→0 ProcessHeap=%08lX — temiz (VMP loader.cc-1798 doğal geçer)",
         (unsigned)beingDbg, (unsigned)b[2], (unsigned long)ntg, (unsigned long)heap);
}

/* ---------------- V489: A10 ölüm-yolu parkı ---------------- */
/* V488 dürüst bulgusu: NtTerminate park + çökme-İPTAL sonrası süreç YİNE öldü
 * (yakalanamayan yol). Kalkan bu yolları da PARK eder: log + tüm thread EIP
 * dökümü (kim öldürüyorum kanıtı) + sonsuz uyku. */
static void park_ve_dok(const char* kim, const char* detay)
{
    OLAY("GUARD", "%s PARK EDİLDİ (%s) — ölüm yolu KAPATILDI, süreç yaşıyor", kim, detay);
    simdi_stack_yaz("ölüm-yolu çağrı stack'i (kim öldürmeye çalışıyor?)", 12);
    tum_threadler_dok();
    int tur = 0;
    for (;;) { Sleep(15000); if (++tur % 4 == 0)
        OLAY("GUARD", "%s hâlâ parkta (%d. tur) — süreç YAŞIYOR", kim, tur); }
}
static void WINAPI gu_RaiseFailFastException(void* er, void* cx, DWORD f)
{
    k_rffe.cagri++;
    DWORD rva = 0; char mod[262];
    const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
    OLAY("GUARD", "RaiseFailFastException ÇAĞRILDI cagiran=%s (fast-fail şüphesi YAKALANDI — V489 A10)",
         et);
    (void)er; (void)cx; (void)f;
    park_ve_dok("RaiseFailFastException", "fast-fail yolu");
}
static void WINAPI gu_RtlExitUserProcess(ZBXNTSTATUS kod)
{
    k_rtlExit.cagri++;
    DWORD rva = 0; char mod[262];
    const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
    OLAY("GUARD", "RtlExitUserProcess(%08lX) ÇAĞRILDI cagiran=%s — kullanıcı-çıkışı park ediliyor",
         (unsigned long)kod, et);
    park_ve_dok("RtlExitUserProcess", "son çıkış yolu");
}
static ZBXNTSTATUS WINAPI gu_RtlReportSilentProcessExit(HANDLE h, ZBXNTSTATUS k)
{
    k_rspe.cagri++;
    DWORD rva = 0; char mod[262];
    const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
    OLAY("GUARD", "RtlReportSilentProcessExit(h=%p k=%08lX) ÇAĞRILDI cagiran=%s — sessiz çıkış park ediliyor",
         h, (unsigned long)k, et);
    park_ve_dok("RtlReportSilentProcessExit", "WerFault sessiz ölüm");
    return 0;   /* erişilmez */
}
static ZBXNTSTATUS WINAPI gu_NtRaiseHardError(DWORD a, DWORD b, void* c, DWORD* d, DWORD* e)
{
    k_nhe.cagri++;
    DWORD rva = 0; char mod[262];
    const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
    OLAY("GUARD", "NtRaiseHardError ÇAĞRILDI cagiran=%s — sert hata park ediliyor", et);
    (void)a; (void)b; (void)c; (void)d; (void)e;
    park_ve_dok("NtRaiseHardError", "hard-error diyaloğu");
    return 0;   /* erişilmez */
}
static void WINAPI gu_FatalAppExitA(UINT a, LPCSTR b)
{
    k_fae.cagri++;
    DWORD rva = 0; char mod[262];
    const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
    OLAY("GUARD", "FatalAppExitA('%s') ÇAĞRILDI cagiran=%s", b ? b : "?", et);
    (void)a;
    park_ve_dok("FatalAppExitA", "fatal çıkış");
}
static void WINAPI gu_abort(void)
{
    k_abort1.cagri++;
    DWORD rva = 0; char mod[262];
    const char* et = cagiran_etiket(&rva, mod, sizeof(mod));
    OLAY("GUARD", "abort() ÇAĞRILDI cagiran=%s — CRT ölümü park ediliyor", et);
    park_ve_dok("abort", "CRT abort");
}

/* ---------------- V489: A14 cfg-bahçe (tüm aralığa) ---------------- */
/* V488 bulgusu + bu turun kilit çıkarımı: +075364 çökmesinde ESI=00400000
 * (tarama BAŞI) ve EDX=01630000 (tarama SONU) — tarayıcı, OYUN İSTEMCİSİ
 * bölgesini [0x400000, 0x1630000) tarıyor. Host sürecinde oyun istemcisi yok →
 * hiç imza bulunmaz → NULL → menü inşası tetiklenmez. Çözüm: bahçeyi YÜKLEME
 * ANINDA (hedef enjekte edilmeden ÖNCE) tüm aralığa 64K adımlarla dik.
 * VirtualAlloc ile — tek bayt yama yok (loader.cc LOADER_OPTION_CHECK_PATCH güvencede). */
static void v489_bahce_dik_tumu(DWORD bas, DWORD son)
{
    if (!bas || !son || son <= bas || son - bas > 0x8000000) {
        OLAY("A14", "geçersiz bahçe aralığı %08lX..%08lX — ATLANDI", (unsigned long)bas, (unsigned long)son);
        return;
    }
    for (int i = 0; i < IMZA_SLOT_SAYI; i++) {
        g_v488Slot[i] = (unsigned long)&g_v488Arena[i * IMZA_ARENA_ADIM];
        memset(&g_v488Arena[i * IMZA_ARENA_ADIM], 0, IMZA_ARENA_ADIM);
    }
    DWORD boy = (sizeof(IMZA_BAHCE) + 0xFFF) & ~0xFFFu;
    DWORD dikilen = 0, kacan = 0;
    DWORD ilkDikim = 0;
    for (DWORD taban = (bas & ~0xFFFFu); taban + boy <= son; taban += 0x10000) {
        unsigned char* blok = (unsigned char*)VirtualAlloc((void*)(size_t)taban, boy,
                                        MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
        if (!blok) {
            kacan++;
            if (kacan == 1) {
                DWORD e1 = GetLastError();
                MEMORY_BASIC_INFORMATION mbi; memset(&mbi, 0, sizeof(mbi));
                VirtualQuery((void*)(size_t)taban, &mbi, sizeof(mbi));
                OLAY("A14", "ilk dikim BAŞARISIZ %08lX err=%lu state=%d type=%d protect=%08lX boyut=%lu — kim işgal ediyor?",
                     (unsigned long)taban, (unsigned long)e1, mbi.State, mbi.Type,
                     (unsigned long)mbi.Protect, (unsigned long)mbi.RegionSize);
            }
            continue;
        }
        memcpy(blok, IMZA_BAHCE, sizeof(IMZA_BAHCE));
        for (int k = 0; k < IMZA_ISLEM_SAYI; k++) {
            unsigned long* yer = (unsigned long*)(blok + IMZA_ISLEM[k].ofset);
            if (IMZA_ISLEM[k].tur == 0)
                *yer = (unsigned long)&g_v488Slot[IMZA_ISLEM[k].arg];
            else {
                unsigned long retKayigi = (unsigned long)(blok + IMZA_RET_KAYIK_OFSET);
                unsigned long sonraki = (unsigned long)yer + 4;
                *yer = retKayigi - sonraki;
            }
        }
        if (!dikilen) ilkDikim = taban;
        dikilen++;
    }
    g_bahceDikildi = 1;
    if (!dikilen) {
        /* teşhis: aralığı kim yedi? bölge sayımı */
        DWORD alan = 0, isgal = 0; DWORD turSay = 0;
        DWORD a = bas;
        MEMORY_BASIC_INFORMATION mbi;
        while (a < son && VirtualQuery((void*)(size_t)a, &mbi, sizeof(mbi))) {
            alan += (DWORD)mbi.RegionSize;
            if (mbi.State == MEM_COMMIT) isgal += (DWORD)mbi.RegionSize;
            turSay++;
            DWORD ileri = (DWORD)(size_t)mbi.BaseAddress + (DWORD)mbi.RegionSize;
            if (ileri <= a) break;
            a = ileri;
        }
        OLAY("A14", "DİKİLEMEDİ: 0 blok — aralık %lu bölge, %lu/%lu bayt COMMIT — D3D9/host işgal etmiş; BÜYÜK ihtimal kalkan geç enjekte edildi (host'un D3D init'inden SONRA). Çözüm: kalkanı host BAŞLARKEN enjekte et.",
             (unsigned long)turSay, (unsigned long)isgal, (unsigned long)alan);
    }
    OLAY("A14", "İMZA-BAHÇE TÜM ARALIĞA DİKİLDİ: %lu blok (%lu dolu adrese girilemedi) aralık %08lX..%08lX "
         "64K adım, blok=%lu B, ilki=%08lX — tarayıcı bir sonraki turunda bulacak (menü inşası + havuz çözümü bekle)",
         (unsigned long)dikilen, (unsigned long)kacan, (unsigned long)bas, (unsigned long)son,
         (unsigned long)boy, (unsigned long)ilkDikim);
}

/* ---------------- V489: A11 EIP izleyici (ölüm anı kanıtı) ---------------- */
/* V488 planı: 'watchdog thread EIP dökümü'. Her thread'in EIP'sini izler;
 * değişince loglar. Ölüm anında son EIP'ler = yakalanamayan yolun kimliği. */
struct EipIz { DWORD tid; DWORD sonEip; DWORD sonLogTick; };
static struct EipIz g_eipIz[96];
static DWORD WINAPI eip_izleyici(LPVOID x)
{
    (void)x;
    DWORD pid = GetCurrentProcessId();
    DWORD benim = GetCurrentThreadId();
    for (;;) {
        Sleep(g_eipMs ? g_eipMs : 500);
        HANDLE h = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
        if (h == INVALID_HANDLE_VALUE) continue;
        THREADENTRY32 te; te.dwSize = sizeof(te);
        DWORD simdi = GetTickCount();
        if (Thread32First(h, &te)) do {
            if (te.th32OwnerProcessID != pid || te.th32ThreadID == benim) continue;
            /* EIP izleyici slotu */
            int slot = -1;
            for (int i = 0; i < 96; i++) {
                if (g_eipIz[i].tid == te.th32ThreadID) { slot = i; break; }
                if (g_eipIz[i].tid == 0) { slot = i; g_eipIz[i].tid = te.th32ThreadID; g_eipIz[i].sonEip = 1; g_eipIz[i].sonLogTick = 0; break; }
            }
            if (slot < 0) continue;
            HANDLE t = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT |
                                  THREAD_QUERY_INFORMATION, FALSE, te.th32ThreadID);
            if (!t) continue;
            if (SuspendThread(t) != (DWORD)-1) {
                CONTEXT cx; memset(&cx, 0, sizeof(cx));
                cx.ContextFlags = CONTEXT_CONTROL;   /* NOT: DEBUG_REGISTERS YOK — VMP DR-tuzağına yakalanmamak için */
                if (GetThreadContext(t, &cx)) {
                    if (cx.Eip != g_eipIz[slot].sonEip) {
                        if (simdi - g_eipIz[slot].sonLogTick > 1500) {
                            DWORD rva = 0; const char* mod = kime_ait(cx.Eip, &rva);
                            OLAY("EIP", "thread %lu şurada: %s!+%06lX",
                                 (unsigned long)te.th32ThreadID, mod, (unsigned long)rva);
                            g_eipIz[slot].sonLogTick = simdi;
                        }
                        g_eipIz[slot].sonEip = cx.Eip;
                    }
                }
                /* A15 bakımı: yeni açılan thread'lerin TEB kapisini tazele */
                if (g_gateKur) {
                    DWORD teb2 = teb_adres(t);
                    if (teb2) {
                        DWORD* slot = (DWORD*)(size_t)(teb2 + 0xC0);
                        DWORD mevcut = 0;
                        if (ReadProcessMemory(GetCurrentProcess(), slot, &mevcut, 4, NULL)
                            && mevcut == g_gateOrig) {
                            DWORD yaz = 0;
                            if (WriteProcessMemory(GetCurrentProcess(), slot, &g_gate, 4, &yaz) && yaz == 4)
                                g_gateTebYamali++;
                        }
                    }
                }
                ResumeThread(t);
            }
            CloseHandle(t);
        } while (Thread32Next(h, &te));
        CloseHandle(h);
    }
    return 0;
}

/* ---------------- V489: A12 ImGui pencere tarayıcı ---------------- */
/* UniversalMVPUIAlgorithm yaklaşımı: 'Scans heap using ID == ImHashStr(Name)'.
 * ImGuiWindow: +0x00 char* Name, +0x04 ImGuiID ID (tüm sürümlerde sabit).
 * İki ImHashStr varyantı denenir: CRC32-LUT (0xEDB88320) ve SSE CRC32C
 * (0x82F63B78 — IMGUI_ENABLE_SSE4_2_CRC derlemesi). ### sıfırlama dahil. */
struct BOLGE { DWORD bas, son; };
static struct BOLGE g_rwBolge[4096];
static int g_rwBolgeSay = 0;
static unsigned int g_crc32_lut[256];
static unsigned int g_crc32c_lut[256];
static void crc_lut_yap(void)
{
    static int yapildi = 0;
    if (yapildi) return;
    for (unsigned int i = 0; i < 256; i++) {
        unsigned int c = i, cc = i;
        for (int k = 0; k < 8; k++) {
            c = (c & 1) ? (0xEDB88320u ^ (c >> 1)) : (c >> 1);
            cc = (cc & 1) ? (0x82F63B78u ^ (cc >> 1)) : (cc >> 1);
        }
        g_crc32_lut[i] = c; g_crc32c_lut[i] = cc;
    }
    yapildi = 1;
}
static unsigned int imhash_str(const char* s, int sse, int maxLen)
{
    unsigned int seed = ~0u, crc = seed;
    const unsigned char* d = (const unsigned char*)s;
    int n = 0;
    while (*d && n < maxLen) {
        unsigned char c = *d++;
        n++;
        if (c == '#' && d[0] == '#' && d[1] == '#')
            crc = seed;
        crc = (crc >> 8) ^ (sse ? g_crc32c_lut[(crc & 0xFF) ^ c]
                                 : g_crc32_lut[(crc & 0xFF) ^ c]);
    }
    return ~crc;
}
struct ImWin { char ad[72]; DWORD id; DWORD adrw; DWORD taramaNo; };
static struct ImWin g_imwin[512];
static int g_imwinSay = 0;
static volatile LONG g_imWinYeni = 0;    /* yeni pencere → havuz tam-döküm tetikleyicisi */
static DWORD g_taramaNo = 0;

static int rw_bolge_topla(void)
{
    g_rwBolgeSay = 0;
    DWORD a = 0x10000;
    MEMORY_BASIC_INFORMATION mbi;
    while (a < 0x7FFF0000 && VirtualQuery((void*)(size_t)a, &mbi, sizeof(mbi))) {
        DWORD p = mbi.Protect & 0xFF;
        if (mbi.State == MEM_COMMIT && mbi.Type == MEM_PRIVATE &&
            (p == PAGE_READWRITE || p == PAGE_EXECUTE_READWRITE) &&
            (DWORD)mbi.RegionSize >= 0x1000 && g_rwBolgeSay < 4096) {
            g_rwBolge[g_rwBolgeSay].bas = (DWORD)(size_t)mbi.BaseAddress;
            g_rwBolge[g_rwBolgeSay].son = g_rwBolge[g_rwBolgeSay].bas + (DWORD)mbi.RegionSize;
            g_rwBolgeSay++;
        }
        DWORD yeni = (DWORD)(size_t)mbi.BaseAddress + (DWORD)mbi.RegionSize;
        if (yeni <= a) break;
        a = yeni;
    }
    return g_rwBolgeSay;
}
static int rw_icinde(DWORD a, DWORD* tabanSon)
{
    int lo = 0, hi = g_rwBolgeSay - 1;
    while (lo <= hi) {
        int m = (lo + hi) / 2;
        if (a < g_rwBolge[m].bas) hi = m - 1;
        else if (a >= g_rwBolge[m].son) lo = m + 1;
        else { if (tabanSon) *tabanSon = g_rwBolge[m].son; return 1; }
    }
    return 0;
}
static DWORD WINAPI imgui_tara(LPVOID x)
{
    (void)x;
    crc_lut_yap();
    char pencereYol[MAX_PATH];
    sprintf(pencereYol, "%s\\logs\\imgui_pencere.txt", g_kokDir);
    for (;;) {
        Sleep(g_imguiMs ? g_imguiMs : 5000);
        if (!g_imguiTara) return 0;
        if (!g_hedefSay) continue;
        /* hedef modül yüklendi mi? (hedef_yukle=kapali modunda watchdog doldurur) */
        if (!g_hedef[0].base) {
            HMODULE m = GetModuleHandleA(g_hedef[0].ad);
            if (m) { g_hedef[0].base = (DWORD)(size_t)m; g_hedef[0].son = g_hedef[0].base + modul_boyut(m);
                     OLAY("A12", "hedef modül görüldü: %s base=%08lX", g_hedef[0].ad, (unsigned long)g_hedef[0].base); }
        }
        if (!g_hedef[0].base) continue;
        int bolge = rw_bolge_topla();
        g_taramaNo++;
        int yeni = 0;
        for (int b = 0; b < bolge; b++) {
            for (DWORD W = g_rwBolge[b].bas; W + 8 <= g_rwBolge[b].son; W += 4) {
                DWORD namePtr = *(DWORD*)W;
                if (namePtr < 0x10000 || namePtr >= 0x7FFF0000) continue;
                DWORD sonAd = 0;
                if (!rw_icinde(namePtr, &sonAd)) continue;
                char ad[80]; int n = 0;
                DWORD ust = sonAd < namePtr + 200 ? sonAd : namePtr + 200;
                for (DWORD p = namePtr; p < ust && n < 66; p++, n++) {
                    char ch = *(char*)(size_t)p;
                    if (!ch) break;
                    if (ch < 0x20 || ch > 0x7E) { n = -1; break; }   /* yazdırılabilir ASCII değil */
                    ad[n] = ch;
                }
                if (n < 1 || n > 64) continue;
                ad[n] = 0;
                DWORD id = *(DWORD*)(W + 4);
                if (id != imhash_str(ad, 0, 64) && id != imhash_str(ad, 1, 64)) continue;
                /* BULDUK: ImGuiWindow! */
                int bilinen = 0;
                for (int i = 0; i < g_imwinSay; i++)
                    if (g_imwin[i].adrw == W && g_imwin[i].id == id) { bilinen = 1; break; }
                if (bilinen) continue;
                if (g_imwinSay < 512) {
                    strncpy(g_imwin[g_imwinSay].ad, ad, 70);
                    g_imwin[g_imwinSay].id = id; g_imwin[g_imwinSay].adrw = W;
                    g_imwin[g_imwinSay].taramaNo = g_taramaNo;
                    g_imwinSay++;
                }
                yeni++;
                OLAY("A12", "ImGuiWindow BULUNDU: ad='%s' ID=%08lX W=%08lX (tarama %lu, %d. pencere) — FORM LİSTESİNE EKLENDİ",
                     ad, (unsigned long)id, (unsigned long)W, (unsigned long)g_taramaNo, g_imwinSay);
                FILE* f = fopen(pencereYol, "a");
                if (f) { fprintf(f, "%s\t%08lX\t%08lX\n", ad, (unsigned long)id, (unsigned long)W); fclose(f); }
            }
        }
        if (yeni) {
            InterlockedExchange(&g_imWinYeni, 1);
            OLAY("A12", "tarama %lu: %d YENİ form bulundu (toplam %d) — menü inşası ÇALIŞIYOR, havuz dökümü tetiklendi",
                 (unsigned long)g_taramaNo, yeni, g_imwinSay);
        }
    }
    return 0;
}

/* ---------------- V489: A13 havuz (string pool) dökümcü ---------------- */
/* SIFRELI_STRINGLER evreni hedef .data içinde (Singularity RVA 0x17A000..0x766000,
 * 5.9 MB). Menü inşası decryptor'u çalıştırır → havuz yerinde çözülür.
 * İlk anlık görüntü S0 al; periyodik sayfa-karşılaştır; FARKLI sayfaları
 * havuz_delta_<pid>.bin'e akıt (rva,uzunluk,veri) — S-kutusu çıkarımının
 * ham verisi. Yeni ImGui penceresi görünce tam döküm de yaz. */
static BYTE* g_havuzS0 = NULL;
static volatile LONG g_havuzKilit = 0;
static char g_havuzYol[MAX_PATH], g_havuzTamYol[MAX_PATH];

static DWORD WINAPI havuz_izleyici(LPVOID x)
{
    (void)x;
    /* hedef tabanını bekle */
    DWORD taban = 0;
    for (;;) {
        if (g_hedefSay) {
            if (!g_hedef[0].base) {
                HMODULE m = GetModuleHandleA(g_hedef[0].ad);
                if (m) { g_hedef[0].base = (DWORD)(size_t)m; g_hedef[0].son = g_hedef[0].base + modul_boyut(m); }
            }
            if (g_hedef[0].base) { taban = g_hedef[0].base; break; }
        }
        Sleep(300);
    }
    DWORD rvaBas = g_havuzBas, rvaSon = g_havuzSon;
    DWORD boy = rvaSon - rvaBas;
    g_havuzS0 = (BYTE*)VirtualAlloc(NULL, boy, MEM_COMMIT, PAGE_READWRITE);
    sprintf(g_havuzYol, "%s\\havuz_delta_%lu.bin", g_kokDir, (unsigned long)GetCurrentProcessId());
    sprintf(g_havuzTamYol, "%s\\havuz_tam_%lu.bin", g_kokDir, (unsigned long)GetCurrentProcessId());
    /* S0: ilk anlık görüntü */
    while (InterlockedCompareExchange(&g_havuzKilit, 1, 0)) Sleep(1);
    for (DWORD rva = rvaBas; rva < rvaSon; rva += 0x1000) {
        BYTE* mem = (BYTE*)(size_t)(taban + rva);
        MEMORY_BASIC_INFORMATION mbi;
        if (!VirtualQuery((void*)mem, &mbi, sizeof(mbi)) || mbi.State != MEM_COMMIT) continue;
        DWORD p = mbi.Protect & 0xFF;
        if (p == PAGE_NOACCESS || p == PAGE_GUARD) continue;
        memcpy(g_havuzS0 + (rva - rvaBas), mem, 0x1000);
    }
    InterlockedExchange(&g_havuzKilit, 0);
    OLAY("A13", "havuz S0 alındı: %s!%08lX..%08lX (%lu B tampon %s) — menü inşası sonrası farklar havuz_delta'ya akacak",
         g_hedef[0].ad, (unsigned long)rvaBas, (unsigned long)rvaSon, (unsigned long)boy,
         g_havuzS0 ? "OK" : "HATA");
    /* V489d: S0'ı ANINDA diske yaz — süreç saniyeler içinde ölse bile
     * yüklenme anında çözülmüş stringler elimizde kalır (kritik) */
    {
        FILE* ft = fopen(g_havuzTamYol, "wb");
        if (ft) {
            fwrite(&rvaBas, 4, 1, ft); fwrite(&rvaSon, 4, 1, ft);
            for (DWORD rva = rvaBas; rva < rvaSon; rva += 0x1000) {
                BYTE* mem = (BYTE*)(size_t)(taban + rva);
                MEMORY_BASIC_INFORMATION mbi;
                if (!VirtualQuery((void*)mem, &mbi, sizeof(mbi)) || mbi.State != MEM_COMMIT) continue;
                DWORD p = mbi.Protect & 0xFF;
                if (p == PAGE_NOACCESS || p == PAGE_GUARD) continue;
                DWORD uz = 0x1000;
                fwrite(&rva, 4, 1, ft); fwrite(&uz, 4, 1, ft); fwrite(mem, 1, uz, ft);
            }
            fclose(ft);
            OLAY("A13", "S0 TAM DÖKÜM ANINDA yazıldı: %s — yüklenme-zamanı çözülmüş havuz kanıtı",
                 g_havuzTamYol);
        }
    }
    DWORD toplamFark = 0;
    DWORD tur = 0;
    for (;;) {
        Sleep(g_havuzMs ? g_havuzMs : 5000);
        if (!g_havuzMs) continue;
        DWORD yeniFark = 0;
        while (InterlockedCompareExchange(&g_havuzKilit, 1, 0)) Sleep(1);
        FILE* f = fopen(g_havuzYol, "ab");
        for (DWORD rva = rvaBas; rva < rvaSon; rva += 0x1000) {
            BYTE* mem = (BYTE*)(size_t)(taban + rva);
            MEMORY_BASIC_INFORMATION mbi;
            if (!VirtualQuery((void*)mem, &mbi, sizeof(mbi)) || mbi.State != MEM_COMMIT) continue;
            DWORD p = mbi.Protect & 0xFF;
            if (p == PAGE_NOACCESS || p == PAGE_GUARD) continue;
            if (memcmp(g_havuzS0 + (rva - rvaBas), mem, 0x1000) != 0) {
                DWORD uz = 0x1000;
                if (f) { fwrite(&rva, 4, 1, f); fwrite(&uz, 4, 1, f); fwrite(mem, 1, uz, f); }
                memcpy(g_havuzS0 + (rva - rvaBas), mem, 0x1000);
                yeniFark++; toplamFark++;
            }
        }
        if (f) fclose(f);
        InterlockedExchange(&g_havuzKilit, 0);
        tur++;
        if (yeniFark)
            OLAY("A13", "tur %lu: %lu sayfa DEĞİŞTİ (toplam %lu) — DECRYPTOR ÇALIŞIYOR, havuz_delta'ya yazıldı",
                 (unsigned long)tur, (unsigned long)yeniFark, (unsigned long)toplamFark);
        /* yeni ImGui penceresi → tam döküm */
        if (InterlockedExchange(&g_imWinYeni, 0) || (tur % 12 == 0)) {
            FILE* ft = fopen(g_havuzTamYol, "wb");
            if (ft) {
                fwrite(&rvaBas, 4, 1, ft); fwrite(&rvaSon, 4, 1, ft);
                for (DWORD rva = rvaBas; rva < rvaSon; rva += 0x1000) {
                    BYTE* mem = (BYTE*)(size_t)(taban + rva);
                    MEMORY_BASIC_INFORMATION mbi;
                    if (!VirtualQuery((void*)mem, &mbi, sizeof(mbi)) || mbi.State != MEM_COMMIT) continue;
                    DWORD p = mbi.Protect & 0xFF;
                    if (p == PAGE_NOACCESS || p == PAGE_GUARD) continue;
                    DWORD uz = 0x1000;
                    fwrite(&rva, 4, 1, ft); fwrite(&uz, 4, 1, ft); fwrite(mem, 1, uz, ft);
                }
                fclose(ft);
                OLAY("A13", "TAM DÖKÜM yazıldı: %s (tetik: yeni ImGui penceresi / periyodik) — S-kutusu çıkarımına hazır",
                     g_havuzTamYol);
            }
        }
    }
    return 0;
}
/* ================= V489 SONU ================= */

/* ---------------- A3c: izleme guard'lari (hedef NE istiyor?) ---------------- */
static int izle_mi(void)   /* cagiran ISIMLE hedef/kalkan/taze-DLL mi? (beyaz liste) */
{
    DWORD ra = geri_adres();
    DWORD rva = 0;
    const char* mod = cagiran_coz(ra, &rva);
    if (!mod || mod[0] == '?') return g_modAsili ? 3 : 0;  /* taze DLL govdesi */
    if (g_kalkanAd[0] && _stricmp(mod, g_kalkanAd) == 0) return 2;
    for (int i = 0; i < g_hedefSay; i++)
        if (_stricmp(mod, g_hedef[i].ad) == 0) return 1;
    return 0;   /* sistem modulu (dwmapi/msctf/rpcrt4...) — LOGLAMA (sel onlemi) */
}
static void izle_kim(const char* api_ad, char* buf, int blen)
{
    DWORD ra = geri_adres();
    DWORD rva = 0;
    const char* mod = cagiran_coz(ra, &rva);
    _snprintf(buf, blen, "%s cagiran=%s!+%06lX", api_ad, mod, (unsigned long)rva);
}
static HANDLE WINAPI gu_CreateEventA(void* sa, BOOL manuel, BOOL ilk, LPCSTR ad)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("CreateEventA", kim, sizeof(kim));
        OLAY("IZLE", "CreateEventA(\"%s\" manuel=%d) -> handle kaydi — %s", ad ? ad : "(anonim)", manuel, kim); }
    HANDLE h = ((PFN_CreateEventA)k_ceA.tramp)(sa, manuel, ilk, ad);
    if (m) OLAY("IZLE", "  -> handle=%p", h);
    return h;
}
static HANDLE WINAPI gu_CreateEventW(void* sa, BOOL manuel, BOOL ilk, LPCWSTR ad)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("CreateEventW", kim, sizeof(kim));
        char a[262]; WideCharToMultiByte(CP_ACP, 0, ad ? ad : L"", -1, a, sizeof(a), 0, 0);
        OLAY("IZLE", "CreateEventW(L\"%s\") — %s", a, kim);
        HANDLE h = ((PFN_CreateEventW)k_ceW.tramp)(sa, manuel, ilk, ad);
        OLAY("IZLE", "  -> handle=%p", h);
        return h;
    }
    return ((PFN_CreateEventW)k_ceW.tramp)(sa, manuel, ilk, ad);
}
static HANDLE WINAPI gu_OpenEventA(DWORD erisim, BOOL miras, LPCSTR ad)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("OpenEventA", kim, sizeof(kim));
        OLAY("IZLE", "OpenEventA(\"%s\") — %s  ← DIŞARIDAN olay ariyor", ad ? ad : "?", kim); }
    return ((PFN_OpenEventA)k_oeA.tramp)(erisim, miras, ad);
}
static HANDLE WINAPI gu_OpenEventW(DWORD erisim, BOOL miras, LPCWSTR ad)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("OpenEventW", kim, sizeof(kim));
        char a[262]; WideCharToMultiByte(CP_ACP, 0, ad ? ad : L"", -1, a, sizeof(a), 0, 0);
        OLAY("IZLE", "OpenEventW(L\"%s\") — %s  ← DIŞARIDAN olay ariyor", a, kim); }
    return ((PFN_OpenEventW)k_oeW.tramp)(erisim, miras, ad);
}
static HANDLE WINAPI gu_CreateMutexA(void* sa, BOOL sahibi, LPCSTR ad)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("CreateMutexA", kim, sizeof(kim));
        OLAY("IZLE", "CreateMutexA(\"%s\" sahibi=%d) — %s", ad ? ad : "(anonim)", sahibi, kim); }
    return ((PFN_CreateMutexA)k_cmA.tramp)(sa, sahibi, ad);
}
static HANDLE WINAPI gu_OpenMutexA(DWORD erisim, BOOL miras, LPCSTR ad)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("OpenMutexA", kim, sizeof(kim));
        OLAY("IZLE", "OpenMutexA(\"%s\") — %s  ← DIŞARIDAN mutex ariyor", ad ? ad : "?", kim); }
    return ((PFN_OpenMutexA)k_omA.tramp)(erisim, miras, ad);
}
static HWND WINAPI gu_FindWindowA(LPCSTR sinif, LPCSTR baslik)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("FindWindowA", kim, sizeof(kim));
        OLAY("IZLE", "FindWindowA(sinif=\"%s\", baslik=\"%s\") — %s  ← OYUN PENCERESI ARIYOR",
             sinif ? sinif : "*", baslik ? baslik : "*", kim); }
    return ((PFN_FindWindowA)k_fwA.tramp)(sinif, baslik);
}
static HWND WINAPI gu_FindWindowW(LPCWSTR sinif, LPCWSTR baslik)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("FindWindowW", kim, sizeof(kim));
        char s[130], b[130];
        WideCharToMultiByte(CP_ACP, 0, sinif ? sinif : L"", -1, s, sizeof(s), 0, 0);
        WideCharToMultiByte(CP_ACP, 0, baslik ? baslik : L"", -1, b, sizeof(b), 0, 0);
        OLAY("IZLE", "FindWindowW(sinif=L\"%s\", baslik=L\"%s\") — %s  ← OYUN PENCERESI ARIYOR", s, b, kim); }
    return ((PFN_FindWindowW)k_fwW.tramp)(sinif, baslik);
}
static HANDLE WINAPI gu_CreateFileA(LPCSTR ad, DWORD erisim, DWORD paylas, void* sa,
                                    DWORD olustur, DWORD ozellik, HANDLE sablon)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("CreateFileA", kim, sizeof(kim));
        OLAY("IZLE", "CreateFileA(\"%s\") — %s", ad ? ad : "?", kim); }
    return ((PFN_CreateFileA)k_cfA.tramp)(ad, erisim, paylas, sa, olustur, ozellik, sablon);
}
static DWORD WINAPI gu_WaitForSingleObject(HANDLE h, DWORD ms)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("WaitForSingleObject", kim, sizeof(kim));
        OLAY("IZLE", "WaitForSingleObject(handle=%p, ms=%lu%s) — %s", h, (unsigned long)ms,
             ms == INFINITE ? " (SONSUZ)" : "", kim); }
    return ((PFN_WaitForSingleObject)k_wso.tramp)(h, ms);
}
static LONG WINAPI gu_RegOpenKeyExA(void* kok, LPCSTR alt, DWORD opt, DWORD erisim, void* sonuc)
{
    int m = izle_mi();
    if (m) { char kim[300]; izle_kim("RegOpenKeyExA", kim, sizeof(kim));
        OLAY("IZLE", "RegOpenKeyExA(\"%s\") — %s", alt ? alt : "?", kim); }
    return ((PFN_RegOpenKeyExA)k_rko.tramp)(kok, alt, opt, erisim, sonuc);
}

/* LdrLoadDll: tum yuklemelerin GERCEK girisi — kernel32'yi atlayan (VMP stub'lari)
 * cagrilarda bile burada gorunur. UNICODE_STRING: {WORD uzun, WORD kapasite, PWSTR tampon} */
struct ZBXUNI { unsigned short uzun, enFazla; wchar_t* tampon; };
static LONG WINAPI gu_LdrLoadDll(PWSTR yol, void* bayrak, void* modulAdi, void* cikis)
{
    char ad[300] = "?";
    struct ZBXUNI* u = (struct ZBXUNI*)modulAdi;
    if (u && u->tampon && u->uzun && u->uzun < 500)
        WideCharToMultiByte(CP_ACP, 0, u->tampon, u->uzun / sizeof(wchar_t), ad, sizeof(ad) - 1, 0, 0);
    {
        DWORD ra = geri_adres(); DWORD rva = 0;
        const char* mod = cagiran_coz(ra, &rva);
        OLAY("IZLE", "LdrLoadDll(\"%s\") cagiran=%s!+%06lX", ad, mod, (unsigned long)rva);
    }
    return ((PFN_LdrLoadDll)k_lld.tramp)(yol, bayrak, modulAdi, cikis);
}

/* ---------------- A6: crash-guard VEH ---------------- */
/* kara liste dosyasina bir kez yaz (esik asildiginda) */
static void kara_yaz(const char* mod, DWORD rva, DWORD kod, const char* tur, DWORD hedefAd)
{
    FILE* f = fopen(g_karaYol, "a");
    if (!f) return;
    fprintf(f, "%s!+%06lX  kod=%08lX %s hedefAdres=%08lX  — crash veren fonksiyon (calismasi iptal ediliyor)\n",
            mod, (unsigned long)rva, (unsigned long)kod, tur, (unsigned long)hedefAd);
    fclose(f);
}

/* sistem modülü mü? (bunların hataları koruma DIŞI — sadece log) */
static int sistem_modulu_mu(const char* ad)
{
    static const char* S[] = {
        "ntdll.dll", "kernel32.dll", "kernelbase.dll", "user32.dll",
        "gdi32.dll", "gdi32full.dll", "ucrtbase.dll", "msvcrt.dll",
        "msvcp_win.dll", "combase.dll", "rpcrt4.dll", "shcore.dll",
        "imm32.dll", "win32u.dll", "sechost.dll", "bcryptprimitives.dll",
        "sspicli.dll", "cryptbase.dll", "profapi.dll", "dwmapi.dll",
        "uxtheme.dll", "msctf.dll", "ole32.dll", "oleaut32.dll",
        "advapi32.dll", "shlwapi.dll", "ws2_32.dll", "wldap32.dll",
        "d3d9.dll", "d3d11.dll", "dxgi.dll", "d3d10.dll", "d3d10_1.dll",
        "d3dx9_43.dll", "d3dx11_43.dll", "d3dcompiler_43.dll",
        "vm3dum.dll", "vm3dum_10.dll", "vm3dum_loader.dll", "dxcore.dll",
        "windows.storage.dll", "cfgmgr32.dll", "powrprof.dll",
        "msimg32.dll", "winmm.dll", "version.dll", "setupapi.dll",
        "d3dx_host.exe", "zbx_inject.exe", "dump_host2.exe", 0 };
    if (!ad || ad[0] == '?') return 0;
    for (int i = 0; S[i]; i++)
        if (_stricmp(ad, S[i]) == 0) return 1;
    return 0;
}

/* "crash veren fonksiyon calismasin": patlayan fonksiyonu govdesinin ortasinda
 * IPTAL eder — donus adresine atlar, EAX=0 birakir. Cagiran NULL/0 alir,
 * surec yasamaya devam eder. Pointer'i olmayan (oyun baglami yok) her fonksiyon
 * boylece hic isletilmeden biter. */
/* ---------------- V490: A17 TF+DR TUZAGI NOYTRALIZASYONU ----------------
 * VMP 3.5.1 loader.cc:2438-2456'nin tam karsi-onlemi:
 * tuzak: TF kur → int1 → __except filtresi DR0-3 oku → dolu = olum.
 * kalkan: int1'i once yakala → DR0-3=0 + TF=0 + RF=1 → devam.
 * VMP filtresi artik __except'e hic ulasmaz (CONTINUE_EXECUTION ile zincir kesilir). */
static DWORD g_a17Vurus = 0;
static int a17_tf_dr_noytral(CONTEXT* cx)
{
    DWORD tf = cx->EFlags & 0x100;          /* bit 8 = TF */
    DWORD dr = cx->Dr0 | cx->Dr1 | cx->Dr2 | cx->Dr3;
    if (!tf && !dr) return 0;               /* tuzağa dair iz yok */
    cx->Dr0 = cx->Dr1 = cx->Dr2 = cx->Dr3 = 0;
    cx->Dr6 = 0;
    cx->Dr7 = 0;
    cx->EFlags &= ~0x100u;                   /* TF temizle */
    cx->EFlags |= 0x10000u;                  /* RF: ayni talimat tekrar tetiklemesin */
    g_a17Vurus++;
    OLAY("A17", "TF+DR TUZAGI NOYTRALIZASYONU #%lu: eip=%08lX TF=%lu DR=%08lX — "
         "DR0-3 sifirlandi + TF temizlendi (VMP 3.5.1 loader.cc:2438 tuza etkisiz)",
         (unsigned long)g_a17Vurus, (unsigned long)cx->Eip,
         (unsigned long)(tf ? 1 : 0), (unsigned long)dr);
    return 1;
}

/* ---------------- V490: A18 anti-anti-debug katmanlari ----------------
 * loader.cc:1798 (BeingDebugged→A9 zaten temiz), :1810-1830 (ProcessDebugPort
 * dogrudan syscall — debugger YOKSA deger 0 doner; kalkan debugger degil).
 * A18: ThreadHideFromDebugger(0x11) cagrisini yut + debug-sinifi
 * NtQueryInformationProcess cikisini sifirla — kanca modu acikken. */
typedef ZBXNTSTATUS (WINAPI *PFN_NtSetInformationThread)(HANDLE, ULONG, void*, ULONG);
typedef ZBXNTSTATUS (WINAPI *PFN_NtQueryInformationProcess)(HANDLE, ULONG, void*, ULONG, ULONG*);
static struct Kanca k_nsit, k_nqip;   /* V490 A18 */
static DWORD g_a18Hide = 0, g_a18Qip = 0;

static ZBXNTSTATUS WINAPI gu_NtSetInformationThread(HANDLE t, ULONG c, void* in, ULONG ln)
{
    if (c == 0x11 /*ThreadHideFromDebugger*/) {
        g_a18Hide++;
        OLAY("A18", "NtSetInformationThread(ThreadHideFromDebugger) YUTULDU #%lu — "
             "VMP gizlenme cagrisi etkisiz (STATUS_SUCCESS donduruldu)",
             (unsigned long)g_a18Hide);
        return 0;
    }
    return ((PFN_NtSetInformationThread)k_nsit.tramp)(t, c, in, ln);
}

static ZBXNTSTATUS WINAPI gu_NtQueryInformationProcess(HANDLE p, ULONG c, void* out, ULONG ln, ULONG* rl)
{
    ZBXNTSTATUS s = ((PFN_NtQueryInformationProcess)k_nqip.tramp)(p, c, out, ln, rl);
    if (c == 7 /*ProcessDebugPort*/ || c == 30 /*ProcessDebugObjectHandle*/ || c == 31 /*ProcessDebugFlags*/) {
        g_a18Qip++;
        if (out) *(DWORD*)out = (c == 31) ? 1 : 0;   /* DebugFlags=1: debug edilmiyor */
        if (rl) *rl = 4;
        OLAY("A18", "NtQueryInformationProcess(sinif=%lu) cikisi SIFIRLANDI — "
             "VMP loader.cc:1810-1830 debug-kontrolu temiz gecer", (unsigned long)c);
        return 0;
    }
    return s;
}

static LONG WINAPI zbx_veh(PEXCEPTION_POINTERS ep)
{
    EXCEPTION_RECORD* er = ep->ExceptionRecord;
    CONTEXT* cx = ep->ContextRecord;
    DWORD eip = cx->Eip;

    /* ---- V490 A17: int1 (STATUS_SINGLE_STEP) — TF+DR tuzaği nötralizasyonu ----
     * A7 tarayıcı-adres eşleşmesi hariç (o yol kendi işini yapıyor) */
    if (er->ExceptionCode == 0x80000004) {
        if (!(g_tarayiciAdres && eip == g_tarayiciAdres)) {
            if (a17_tf_dr_noytral(cx))
                return EXCEPTION_CONTINUE_EXECUTION;
        }
    }

    /* V488 A7: DR0 yürütme kesme noktası = tarayıcı girişi → kayıtları logla, RF ile sürdür */
    if (er->ExceptionCode == 0x80000004 /* STATUS_SINGLE_STEP */ && g_tarayiciAdres &&
        eip == g_tarayiciAdres) {
        DWORD thisPtr = 0, aralikBas = 0, aralikSon = 0, esp4 = 0, esp8 = 0, espC = 0;
        DWORD esp_ = cx->Esp;
        ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)(esp_+4), &thisPtr, 4, NULL);
        ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)(esp_+8), &esp8, 4, NULL);
        ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)(esp_+12), &espC, 4, NULL);
        ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)esp_, &esp4, 4, NULL);
        if (thisPtr > 0x10000 && thisPtr < 0x80000000) {
            ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)(thisPtr+4), &aralikBas, 4, NULL);
            ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)(thisPtr+8), &aralikSon, 4, NULL);
        }
        g_tarayiciVurus++;
        if (InterlockedExchange(&g_tarayiciKilit, 0) == 0 || g_tarayiciVurus <= 8)
            OLAY("A7", "TARAYICI GIRDI #%lu: this=%08lX this+4=%08lX this+8=%08lX "
                 "[esp+4]=%08lX [esp+8]=%08lX [esp+C]=%08lX [esp]=%08lX ECX=%08lX EDX=%08lX EAX=%08lX",
                 (unsigned long)g_tarayiciVurus, (unsigned long)thisPtr,
                 (unsigned long)aralikBas, (unsigned long)aralikSon,
                 (unsigned long)esp8, (unsigned long)espC, (unsigned long)esp4,
                 (unsigned long)esp4, (unsigned long)cx->Ecx, (unsigned long)cx->Edx,
                 (unsigned long)cx->Eax);
        /* ilk geçerli aralıkta bahçeyi dik (A8) */
        if (!g_bahceDikildi && aralikBas > 0x10000 && aralikSon > aralikBas && aralikSon - aralikBas < 0x20000000)
            v488_bahce_dik(aralikBas, aralikSon);
        cx->EFlags |= 0x10000;   /* RF: bir sonraki talimat kesme noktasını tekrar tetiklemesin */
        return EXCEPTION_CONTINUE_EXECUTION;
    }

    /* 1) yalnizca ilk sans + isledigimiz istisna turleri
     *    V487: YIĞIN TAŞMASI (0xC00000FD) artık kapsamda — sessiz ölüm YOK */
    if (er->ExceptionFlags & (EXCEPTION_UNWINDING | EXCEPTION_EXIT_UNWIND | EXCEPTION_TARGET_UNWIND))
        return EXCEPTION_CONTINUE_SEARCH;
    if (er->ExceptionCode != EXCEPTION_ACCESS_VIOLATION &&
        er->ExceptionCode != EXCEPTION_IN_PAGE_ERROR &&
        er->ExceptionCode != EXCEPTION_ILLEGAL_INSTRUCTION &&
        er->ExceptionCode != EXCEPTION_PRIV_INSTRUCTION &&
        er->ExceptionCode != EXCEPTION_INT_DIVIDE_BY_ZERO &&
        er->ExceptionCode != EXCEPTION_DATATYPE_MISALIGNMENT &&
        er->ExceptionCode != 0xC00000FD)   /* STATUS_STACK_OVERFLOW */
        return EXCEPTION_CONTINUE_SEARCH;

    /* 2) patlayan yer nerede?
     *    V487 DÜZELTME: koruma artık ÜÇ yoldan tanınır —
     *    (a) kayıtlı hedef bölgesi, (b) modül ADI cfg hedeflerinden biri
     *    (dışarıdan enjekte edilmiş olsa bile), (c) genel_koruma=acik ise
     *    sistem modülleri/kalkan/host DIŞI her yer (VMP VM yığınları dahil).
     *    Kapsam dışı geçişler artık SESSİZ DEĞİL — 'GEC' satırıyla loglanır. */
    DWORD rvaBak = 0;
    const char* modBak = kime_ait(eip, &rvaBak);
    if (modBak && modBak[0] == '?') {
        /* harita bayat olabilir: en fazla 2 sn'de bir tazele */
        DWORD simdi = GetTickCount();
        if (simdi - g_sonHaritaTick > 2000) {
            g_sonHaritaTick = simdi;
            harita_yenile();
            modBak = kime_ait(eip, &rvaBak);
        }
    }
    int hedefBolge = hedefBolgesi_mi(eip);
    int hedefAdli = 0;
    if (!hedefBolge && modBak && modBak[0] != '?')
        for (int i = 0; i < g_hedefSay; i++)
            if (_stricmp(modBak, g_hedef[i].ad) == 0) { hedefAdli = 1; break; }
    int kalkanda = (eip >= g_kalkanBase && eip < g_kalkanSon);
    int hostta = (g_hostBase && eip >= g_hostBase && eip < g_hostSon);
    if (!hedefBolge && !hedefAdli) {
        if (kalkanda || hostta) return EXCEPTION_CONTINUE_SEARCH;
        int sistem = sistem_modulu_mu(modBak);
        if (!g_modAsili && !g_genelKoruma) {
            OLAY("GEC", "kod=%08lX eip=%08lX (%s!+%06lX) — kapsam dışı (hedef kayıtlı değil, genel_koruma kapalı) — sonraki handlere",
                 (unsigned long)er->ExceptionCode, (unsigned long)eip,
                 modBak ? modBak : "?", (unsigned long)rvaBak);
            return EXCEPTION_CONTINUE_SEARCH;
        }
        if (sistem && !g_modAsili) {
            OLAY("GEC", "kod=%08lX eip=%08lX (%s!+%06lX) — SİSTEM modülü koruma dışı — sonraki handlere",
                 (unsigned long)er->ExceptionCode, (unsigned long)eip,
                 modBak ? modBak : "?", (unsigned long)rvaBak);
            return EXCEPTION_CONTINUE_SEARCH;
        }
        /* yukleme sirasi ya da genel koruma: yakala (asagida islem gorur) */
    }
    if (g_vehIci) return EXCEPTION_CONTINUE_SEARCH;   /* biz patlarsak karismayiz */
    g_vehIci = 1;

    /* 2b) V487: GÜVENLİ-OKUMA/YAZMA — erişim ihlali SERBEST sayfaya ise
     *     sıfır sayfa bağla ve İŞLEME DEVAM ET (IPTAL yok — menü inşası sürer).
     *     Yazma-korumalı sayfaya yazım → sayfayı RW yap ve devam. Tavan: 256. */
    if (g_guvenliOkuma &&
        (er->ExceptionCode == EXCEPTION_ACCESS_VIOLATION ||
         er->ExceptionCode == EXCEPTION_IN_PAGE_ERROR) &&
        er->NumberParameters >= 2 &&
        (er->ExceptionInformation[0] == 0 || er->ExceptionInformation[0] == 1)) {
        DWORD erisilen = (DWORD)er->ExceptionInformation[1];
        if (erisilen >= 0x10000 && erisilen < 0x80000000 && g_sayfaBagla < 256) {
            MEMORY_BASIC_INFORMATION mbi;
            int iyiyse = 0;
            if (VirtualQuery((void*)(size_t)erisilen, &mbi, sizeof(mbi))) {
                if (mbi.State == MEM_FREE) {
                    DWORD blok = erisilen & 0xFFFF0000;   /* 64K ayırma tanecikliği */
                    if (VirtualAlloc((void*)(size_t)blok, 0x10000,
                                     MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE))
                        iyiyse = 1;
                } else if (mbi.State == MEM_RESERVE) {
                    if (VirtualAlloc((void*)(size_t)(erisilen & 0xFFFFF000), 0x1000,
                                     MEM_COMMIT, PAGE_READWRITE))
                        iyiyse = 1;
                } else if (mbi.State == MEM_COMMIT &&
                           er->ExceptionInformation[0] == 1) {
                    /* yazma koruması: sayfayı RW yap */
                    DWORD eskik = 0;
                    if (VirtualProtect((void*)(size_t)(erisilen & 0xFFFFF000), 0x1000,
                                       PAGE_EXECUTE_READWRITE, &eskik))
                        iyiyse = 1;
                }
            }
            if (iyiyse) {
                g_sayfaBagla++;
                OLAY("SAYFA", "güvenli-erisim: %08lX için sayfa bağlandı/koruma açıldı (%lu.) — yürütme SÜRÜYOR (fonksiyon iptal edilmedi)",
                     (unsigned long)erisilen, (unsigned long)g_sayfaBagla);
                g_vehIci = 0;
                return EXCEPTION_CONTINUE_EXECUTION;
            }
        }
    }

    /* 3) stack siniri dogrula — [ESP] donus adresi adayi
     *    V487: yığın taşmasında [ESP] guard sayfasında olabilir — çift-hata
     *    önlemi için güvenli okuma (RPM) kullan; esp'yi YEDEK yığına taşı. */
    DWORD stackBase = fsdword(0x04), stackLimit = fsdword(0x08);
    DWORD esp = cx->Esp;
    int yiginTasmasi = (er->ExceptionCode == 0xC00000FD);
    int espSaglam = (esp >= stackLimit + 8 && esp < stackBase);
    DWORD retAd = 0;
    if (yiginTasmasi) {
        DWORD v = 0;
        if (ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)esp, &v, 4, NULL))
            retAd = v;
        /* yedek yığına geç — taşan yığın terk edilir, süreç yaşar */
        LONG k = InterlockedIncrement(&g_yiginIdx) & 3;
        cx->Esp = (DWORD)(g_yedekYigin[k] + sizeof(g_yedekYigin[k]) - 64);
        espSaglam = 0;   /* eski yığın artık kullanılmaz — tarama yapma */
    } else {
        retAd = espSaglam ? *(DWORD*)esp : 0;
    }

    /* 4) kim, nerede, neye takildi */
    DWORD rva = 0; const char* mod = kime_ait(eip, &rva);
    const char* tur = "?";
    if (er->ExceptionCode == EXCEPTION_ACCESS_VIOLATION || er->ExceptionCode == EXCEPTION_IN_PAGE_ERROR)
        tur = (er->ExceptionInformation[0] == 0) ? "OKUMA" :
              (er->ExceptionInformation[0] == 1) ? "YAZMA" : "CALISTIRMA";
    DWORD hedefAd = (er->NumberParameters >= 2) ? (DWORD)er->ExceptionInformation[1] : 0;

    /* 5) RVA sayaci (spin-kilitli) */
    while (InterlockedCompareExchange(&g_vehKilit, 1, 0)) Sleep(0);
    struct CrashRva* cr = NULL;
    for (int i = 0; i < g_crashRvaSay; i++)
        if (g_crashRva[i].rva == rva && _stricmp(g_crashRva[i].mod, mod) == 0) { cr = &g_crashRva[i]; break; }
    if (!cr && g_crashRvaSay < 256) {
        cr = &g_crashRva[g_crashRvaSay++];
        strncpy(cr->mod, mod, 63); cr->mod[63] = 0;
        cr->rva = rva; cr->sayi = 0; cr->karaYazildi = 0;
    }
    if (cr) cr->sayi++;
    DWORD sayi = cr ? cr->sayi : 1;
    InterlockedExchange(&g_vehKilit, 0);

    g_crashSay++;
    OLAY("CRASH", "kod=%08lX %s eip=%s!+%06lX hedefAdres=%08lX (%s) [%lu. kez]%s",
         (unsigned long)er->ExceptionCode, tur, mod, (unsigned long)rva,
         (unsigned long)hedefAd,
         ((er->ExceptionCode == EXCEPTION_ACCESS_VIOLATION) && hedefAd < 0x10000)
             ? "NULL/bozuk POINTER — oyun baglami yok" : "gecersiz adres",
         (unsigned long)sayi,
         yiginTasmasi ? " — YIĞIN TAŞMASI (yedek yığına geçildi)" : "");
    /* V487c: kayıt dökümü — +0x75361'de EAX = imza-taramasının BULDUĞU adres,
     * +0x75364'te EAX = [G+1] (bulunan yerin işareti). Teşhis için kritik. */
    /* V489: tarayici RVA bolgesi (+074000..+077000) — her crash'te kayit dokumu
     * + kalkan_taradi.txt madencilik kaydi (tarama araligi/EAX-EDX kanitlari). */
    int tarayiciBolge = (hedefBolge || hedefAdli) && rva >= 0x74000 && rva < 0x77000;
    if (sayi <= 3 || tarayiciBolge)
        OLAY("CRASH", "kayitlar: EAX=%08lX EBX=%08lX ECX=%08lX EDX=%08lX ESI=%08lX EDI=%08lX EBP=%08lX ESP=%08lX",
             (unsigned long)cx->Eax, (unsigned long)cx->Ebx, (unsigned long)cx->Ecx,
             (unsigned long)cx->Edx, (unsigned long)cx->Esi, (unsigned long)cx->Edi,
             (unsigned long)cx->Ebp, (unsigned long)cx->Esp);
    if (tarayiciBolge && g_taradiYol[0]) {
        FILE* tf = fopen(g_taradiYol, "a");
        if (tf) {
            fprintf(tf, "eip_rva=%06lX kod=%08lX hedef=%08lX eax=%08lX ebx=%08lX ecx=%08lX edx=%08lX esi=%08lX edi=%08lX esp=%08lX\n",
                    (unsigned long)rva, (unsigned long)er->ExceptionCode, (unsigned long)hedefAd,
                    (unsigned long)cx->Eax, (unsigned long)cx->Ebx, (unsigned long)cx->Ecx,
                    (unsigned long)cx->Edx, (unsigned long)cx->Esi, (unsigned long)cx->Edi,
                    (unsigned long)cx->Esp);
            fclose(tf);
        }
        /* V489c: tarayıcı-nesne dökümü — ECX/EBX/ESI'nin işaret ettiği bellek
         * (ECX = tarayıcı nesnesi: this+4/this+8 = tarama aralığı kanıtı) */
        {
            DWORD kaynaklar[3] = { cx->Ecx, cx->Ebx, cx->Esi };
            const char* adlar[3] = { "ECX", "EBX", "ESI" };
            for (int q = 0; q < 3; q++) {
                DWORD a = kaynaklar[q];
                if (a < 0x10000 || a > 0x7FFF0000) continue;
                DWORD buf[16];
                if (ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)a, buf, 64, NULL)) {
                    OLAY("CRASH", "  [%s]=%08lX bellek: %08lX %08lX %08lX %08lX %08lX %08lX %08lX %08lX",
                         adlar[q], (unsigned long)a,
                         (unsigned long)buf[0], (unsigned long)buf[1], (unsigned long)buf[2], (unsigned long)buf[3],
                         (unsigned long)buf[4], (unsigned long)buf[5], (unsigned long)buf[6], (unsigned long)buf[7]);
                }
            }
        }
    }
    if (sayi <= 3)
        simdi_stack_yaz("crash aninda stack (fonksiyon nereden cagrildi)", 10);

    /* 6) kara liste: esik asildiysa dosyaya yaz */
    if (cr && !cr->karaYazildi && sayi >= g_karaEsik) {
        cr->karaYazildi = 1;
        kara_yaz(mod, rva, er->ExceptionCode, tur, hedefAd);
        OLAY("KARA", "%s!+%06lX kara listeye alindi (%lu kez crash) — iptal modu surekli", mod,
             (unsigned long)rva, (unsigned long)sayi);
    }

    /* 7) kurtarma: donus adresi taninir bir modulde mi? (V485: + EXECUTE sayfa dogrulamasi) */
    DWORD retRva = 0; const char* retMod = retAd ? kime_ait(retAd, &retRva) : "?";
    if (retAd && !adres_calisabilir(retAd)) {   /* V485: veri sayfasi — donus adresi DEGIL */
        retAd = 0; retMod = "?";
    }
    if (retAd && retMod[0] == '?' && !g_modAsili) {  /* yeni yuklenen modul? tek tazeleme */
        harita_yenile();
        retMod = kime_ait(retAd, &retRva);
    }
    /* V482-h: VMP/Themida OZEL YIGIN kullaniyor olabilir — [ESP] yolu basarisizsa
     * yigini tara: hedef modulune (ya da ntdll disi module) ilk isaret edeni bul */
    if ((!retAd || retMod[0] == '?') && espSaglam) {
        DWORD rva2 = 0;
        const char* enIyi = NULL; DWORD enIyiAd = 0, enIyiRva = 0;
        for (DWORD a = esp; a < esp + 0x180; a += 4) {
            DWORD v = 0;
            if (!ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)a, &v, 4, NULL)
                || v <= 0x10000 || v >= 0x80000000 || v == eip) continue;
            const char* m2 = kime_ait(v, &rva2);
            if (m2[0] == '?') continue;
            if (!adres_calisabilir(v)) continue;       /* V485: sadece calistirilabilir adaylar */
            if (hedefBolgesi_mi(v)) {          /* hedef govdesi — en iyi aday */
                enIyi = m2; enIyiAd = v; enIyiRva = rva2;
                retAd = v;
                /* bu degerin yigin konumu: ESP'yi oraya tasi */
                cx->Esp = a + 4;
                break;
            }
            if (!enIyi && _stricmp(m2, "ntdll.dll") != 0) {  /* ntdll=istisna dagitici, atla */
                enIyi = m2; enIyiAd = v; enIyiRva = rva2;
                retAd = v;
                cx->Esp = a + 4;
            }
        }
        if (enIyi) {
            retMod = enIyi; retRva = enIyiRva;
            OLAY("IPTAL", "ozel-yigin tespiti (VMP/Themida): donus adresi yigin taramasiyla bulundu");
        }
    }
    if (g_crashModCanli && retAd && retMod[0] != '?' && adres_calisabilir(retAd)) {  /* V485 son kapı */
        /* V487c: IPTAL hız limiti — aynı thread'de 16 ardışık İPTAL = init
         * zinciri çökmüş demektir; temiz thread çıkışı yap (kaskad yığın
         * bozulması + sert ölüm önlenir, SÜREÇ YAŞAR). */
        DWORD benimTid = GetCurrentThreadId();
        if (benimTid == g_iptalTid) g_iptalAyni++; else { g_iptalTid = benimTid; g_iptalAyni = 1; }
        g_iptalSay++;
        if (g_iptalAyni > g_iptalLimit) {
            OLAY("IPTAL-SINIR", "aynı thread'de %lu İPTAL (%lu. toplam) — thread temiz çıkıyor, süreç YAŞAR",
                 (unsigned long)g_iptalAyni, (unsigned long)g_iptalSay);
            g_vehIci = 0;
            ExitThread(1);   /* temiz thread ölümü — süreç devam */
        }
        g_crashKurtar++;
        if (cx->Esp == esp)               /* yedek tarama tasimadiysa normal cek */
            cx->Esp = esp + 4;            /* donus adresi yiginndan cekildi */
        cx->Eip = retAd;          /* fonksiyonun kalan govdesi ATLANIR */
        cx->Eax = 0;              /* cagiran 0/NULL alir */
        OLAY("IPTAL", "%s!+%06lX calismadan sonlandirildi — cagiran %s!+%06lX'e 0 dondu (crash veren fonksiyon calismaz)",
             mod, (unsigned long)rva, retMod, (unsigned long)retRva);
        g_vehIci = 0;
        return EXCEPTION_CONTINUE_EXECUTION;
    }
    g_crashGec++;
    OLAY("CRASH", "kurtarma yok (donus adresi taninmadi%s) — sonraki handlere birakildi",
         g_crashModCanli ? "" : ", mod=teshis");
    g_vehIci = 0;
    return EXCEPTION_CONTINUE_SEARCH;
}

/* ---------------- kanca kurulumu ---------------- */

/* ---- V482-c: asilma teslisi — bloke thread'in EIP + yiginini doker ---- */
static void thread_stack_dok(DWORD tid, const char* baslik)
{
    HANDLE t = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT |
                          THREAD_QUERY_INFORMATION, FALSE, tid);
    if (!t) { OLAY("ASILMA", "thread %lu acilamadi err=%lu", (unsigned long)tid, GetLastError()); return; }
    if (SuspendThread(t) == (DWORD)-1) { CloseHandle(t); return; }
    CONTEXT cx; memset(&cx, 0, sizeof(cx));
    cx.ContextFlags = CONTEXT_CONTROL | CONTEXT_INTEGER;
    if (GetThreadContext(t, &cx)) {
        DWORD rva = 0; const char* mod = kime_ait(cx.Eip, &rva);
        OLAY("ASILMA", "%s: thread %lu EIP=%08lX %s!+%06lX  (koşu tam burada bekliyor)",
             baslik, (unsigned long)tid, (unsigned long)cx.Eip, mod, (unsigned long)rva);
        /* ham dword'lar: bekleme HANDLE'i ve timeout degeri burada gorunur */
        DWORD ham[8];
        if (ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)cx.Esp, ham, sizeof(ham), NULL)) {
            OLAY("ASILMA", "  [ESP..] %08lX %08lX %08lX %08lX %08lX %08lX %08lX %08lX",
                 (unsigned long)ham[0], (unsigned long)ham[1], (unsigned long)ham[2], (unsigned long)ham[3],
                 (unsigned long)ham[4], (unsigned long)ham[5], (unsigned long)ham[6], (unsigned long)ham[7]);
        }
        int bulundu = 0;
        DWORD esp = cx.Esp;
        for (DWORD a = esp; a < esp + 0x600 && bulundu < 24; a += 4) {
            DWORD v = 0;
            if (ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)a, &v, 4, NULL)
                && v > 0x10000 && v < 0x80000000) {
                const char* m2 = kime_ait(v, &rva);
                if (m2[0] != '?') {
                    OLAY("ASILMA", "  yigin %08lX -> %s!+%06lX", (unsigned long)v, m2, (unsigned long)rva);
                    bulundu++;
                }
            }
        }
    } else OLAY("ASILMA", "thread %lu baglami alinamadi err=%lu", (unsigned long)tid, GetLastError());
    ResumeThread(t);
    CloseHandle(t);
}

/* V482-d: surecteki TUM thread'lerin kisa dökumu — olikilit (deadlock) topolojisi */
static void tum_threadler_dok(void)
{
    DWORD pid = GetCurrentProcessId();
    DWORD benim = GetCurrentThreadId();
    HANDLE h = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    if (h == INVALID_HANDLE_VALUE) { OLAY("ASILMA", "thread anlik goruntusu alinamadi"); return; }
    THREADENTRY32 te; te.dwSize = sizeof(te);
    int say = 0;
    if (Thread32First(h, &te)) do {
        if (te.th32OwnerProcessID != pid || te.th32ThreadID == benim) continue;
        if (say >= 16) break;
        HANDLE t = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT |
                              THREAD_QUERY_INFORMATION, FALSE, te.th32ThreadID);
        if (!t) continue;
        if (SuspendThread(t) != (DWORD)-1) {
            CONTEXT cx; memset(&cx, 0, sizeof(cx));
            cx.ContextFlags = CONTEXT_CONTROL;
            if (GetThreadContext(t, &cx)) {
                DWORD rva = 0; const char* mod = kime_ait(cx.Eip, &rva);
                OLAY("ASILMA", "  [tum-thread] %lu EIP=%08lX %s!+%06lX",
                     (unsigned long)te.th32ThreadID,
                     (unsigned long)cx.Eip, mod, (unsigned long)rva);
                /* ilk 5 yigin degeri */
                int bulundu = 0;
                for (DWORD a = cx.Esp; a < cx.Esp + 0x300 && bulundu < 5; a += 4) {
                    DWORD v = 0;
                    if (ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)a, &v, 4, NULL)
                        && v > 0x10000 && v < 0x80000000) {
                        const char* m2 = kime_ait(v, &rva);
                        if (m2[0] != '?') {
                            OLAY("ASILMA", "    yigin %08lX -> %s!+%06lX", (unsigned long)v, m2, (unsigned long)rva);
                            bulundu++;
                        }
                    }
                }
            }
            ResumeThread(t);
        }
        CloseHandle(t);
        say++;
    } while (Thread32Next(h, &te));
    CloseHandle(h);
    OLAY("ASILMA", "[tum-thread] toplam dokulen: %d", say);
}

/* PE basligindan SizeOfImage (asili modulun boyutu icin — snapshot riskli) */
static DWORD modul_boyut(HMODULE m)
{
    BYTE* b = (BYTE*)m;
    if (IsBadReadPtr(b, 0x1000)) return 0x100000;
    DWORD e = *(DWORD*)(b + 0x3C);
    if (e == 0 || e > 0x400) return 0x100000;
    DWORD boyut = *(DWORD*)(b + e + 0x50);
    return boyut ? boyut : 0x100000;
}

/* V482-c: hedef yukleyici — kendi thread'inde, ana init bloklanmasin */
static DWORD WINAPI yukleyici(LPVOID p)
{
    int i = (int)(size_t)p;
    struct Hedef* h = &g_hedef[i];
    for (int r = 0; r < REFSAY; r++) {
        HMODULE m = LoadLibraryA(h->yol);
        if (!m) {
            OLAY("A3", "  ref%d HATA LoadLibrary=0 err=%lu (DllMain cokmus olabilir)", r, GetLastError());
            break;
        }
        h->handle = m; h->ref = r + 1;
        if (r == 0)
            OLAY("A3", "  ref%d ILK YUKLEME OK handle=%p — DllMain TAMAMLANDI", r, (void*)m);
        else if (r == REFSAY - 1)
            OLAY("A3", "  ref%d kilit tamam (refcount +%d)", r, h->ref);
    }
    return 0;
}
static int kanca_kur(struct Kanca* k, const char* mod, const char* ad, void* guard)
{
    memset(k, 0, sizeof(*k));
    k->mod = mod; k->ad = ad; k->guard = guard;
    HMODULE m = GetModuleHandleA(mod);
    if (!m) m = LoadLibraryA(mod);
    if (!m) { OLAY("KANCA", "%s!%s: modul yok — ATLANDI", mod, ad); return 0; }
    k->gercekFonk = (void*)GetProcAddress(m, ad);
    if (!k->gercekFonk) { OLAY("KANCA", "%s!%s: adres yok — ATLANDI", mod, ad); return 0; }

    /* forwarder cozumu: FF 25 <mutlak32> = jmp [adres] — kernel32 onebellek stub'lari
     * gercek islev kernelbase'de; kancayi ORAYA tak (butun cagiranlar oradan gecer) */
    {
        BYTE* ff = (BYTE*)k->gercekFonk;
        for (int i = 0; i < 4 && ff[0] == 0xFF && ff[1] == 0x25; i++) {
            DWORD slot = *(DWORD*)(ff + 2);
            DWORD hedef = 0;
            if (!ReadProcessMemory(GetCurrentProcess(), (void*)(size_t)slot, &hedef, 4, NULL)
                || hedef < 0x10000) break;
            OLAY("KANCA", "%s!%s: yonlendirme %08lX -> %08lX (gercek islev orada)",
                 mod, ad, (unsigned long)(size_t)ff, (unsigned long)hedef);
            k->gercekFonk = (void*)(size_t)hedef;
            ff = (BYTE*)k->gercekFonk;
        }
    }

    BYTE* f = (BYTE*)k->gercekFonk;
    BYTE ilk = f[0];
    DWORD geri = (DWORD)(size_t)guard - ((DWORD)(size_t)f + 5);
    void* tramp = NULL;

    if (ilk == 0xE9) {
        /* thunk: jmp hedef — tramp = duzeltilmis E9 */
        DWORD hedef = (DWORD)(size_t)f + 5 + *(int*)(f + 1);
        tramp = VirtualAlloc(NULL, 16, MEM_COMMIT, PAGE_EXECUTE_READWRITE);
        if (tramp) {
            BYTE* t = (BYTE*)tramp;
            t[0] = 0xE9;
            *(int*)(t + 1) = (int)(hedef - ((DWORD)(size_t)t + 5));
            *(DWORD*)(t + 5) = 0; /* yedek */
        }
    } else if (f[0] == 0x8B && f[1] == 0xFF && f[2] == 0x55 && f[3] == 0x8B && f[4] == 0xEC) {
        /* klasik prolog: mov edi,edi; push ebp; mov ebp,esp — 5 bayt TAM */
        tramp = VirtualAlloc(NULL, 32, MEM_COMMIT, PAGE_EXECUTE_READWRITE);
        if (tramp) {
            BYTE* t = (BYTE*)tramp;
            memcpy(t, f, 5);
            t[5] = 0xE9;
            *(int*)(t + 6) = (int)(((DWORD)(size_t)f + 5) - ((DWORD)(size_t)t + 10));
        }
    } else if (f[0] == 0x55 && f[1] == 0x8B && f[2] == 0xEC) {
        /* push ebp; mov ebp,esp; + 2 bayt — konumdan bagimsiz oldugu surence guvenli
         * (orn. ExitProcess: 55 8B EC 6A FF = push ebp; mov ebp,esp; push -1) */
        tramp = VirtualAlloc(NULL, 32, MEM_COMMIT, PAGE_EXECUTE_READWRITE);
        if (tramp) {
            BYTE* t = (BYTE*)tramp;
            memcpy(t, f, 5);
            t[5] = 0xE9;
            *(int*)(t + 6) = (int)(((DWORD)(size_t)f + 5) - ((DWORD)(size_t)t + 10));
        }
    } else if (f[0] == 0xB8) {
        /* mov eax, <imm32> — ntdll SYSCALL STUB'u (NtTerminateProcess vb.)
         * ilk 5 bayt tam bir talimat — konumdan bagimsiz, tasinabilir */
        tramp = VirtualAlloc(NULL, 32, MEM_COMMIT, PAGE_EXECUTE_READWRITE);
        if (tramp) {
            BYTE* t = (BYTE*)tramp;
            memcpy(t, f, 5);
            t[5] = 0xE9;
            *(int*)(t + 6) = (int)(((DWORD)(size_t)f + 5) - ((DWORD)(size_t)t + 10));
        }
    } else {
        OLAY("KANCA", "%s!%s: bilinmeyen prolog (%02X %02X %02X %02X %02X) — ATLANDI (guvenlik)",
              mod, ad, f[0], f[1], f[2], f[3], f[4]);
        return 0;
    }
    if (!tramp) { OLAY("KANCA", "%s!%s: tramp yok — ATLANDI", mod, ad); return 0; }

    DWORD eski = 0;
    VirtualProtect(f, 5, PAGE_EXECUTE_READWRITE, &eski);
    memcpy(k->orijinal5, f, 5);
    f[0] = 0xE9;
    *(int*)(f + 1) = (int)geri;
    VirtualProtect(f, 5, eski, &eski);
    FlushInstructionCache(GetCurrentProcess(), f, 5);
    k->tramp = tramp;
    OLAY("KANCA", "%s!%s kuruldu fonk=%08lX tramp=%08lX guard=%08lX",
         mod, ad, (unsigned long)(size_t)k->gercekFonk,
         (unsigned long)(size_t)tramp, (unsigned long)(size_t)guard);
    return 1;
}

/* ---------------- V491: ölüm-parkı kurulumu (temiz modda DA çağrılır) ----------------
 * A10 (12 kanca) + A18 (2 kanca): ExitProcess / TerminateProcess / NtTerminateProcess /
 * RaiseFailFastException / RtlExitUserProcess / RtlReportSilentProcessExit / FatalAppExitA /
 * NtRaiseHardError / abort×2 + NtSetInformationThread(ThreadHide yut) + NtQueryInformationProcess.
 * V490 hatası: bu blok YALNIZ stealth+cikis_guard dalındaydı → kancalar=kapali (Mobware temiz
 * mod) deneyinde süreç korumasız ölüyordu. V491: park=acik (varsayılan) → temiz modda da kurulur. */
static void olum_parki_kur(void)
{
    kanca_kur(&k_exit, "kernel32.dll", "ExitProcess", (void*)gu_ExitProcess);
    kanca_kur(&k_term, "kernel32.dll", "TerminateProcess", (void*)gu_TerminateProcess);
    kanca_kur(&k_ntp, "ntdll.dll", "NtTerminateProcess", (void*)gu_NtTerminateProcess);
    kanca_kur(&k_rffe, "kernel32.dll", "RaiseFailFastException", (void*)gu_RaiseFailFastException);
    kanca_kur(&k_rtlExit, "ntdll.dll", "RtlExitUserProcess", (void*)gu_RtlExitUserProcess);
    kanca_kur(&k_rspe, "ntdll.dll", "RtlReportSilentProcessExit", (void*)gu_RtlReportSilentProcessExit);
    kanca_kur(&k_fae, "kernel32.dll", "FatalAppExitA", (void*)gu_FatalAppExitA);
    kanca_kur(&k_nhe, "ntdll.dll", "NtRaiseHardError", (void*)gu_NtRaiseHardError);
    kanca_kur(&k_abort1, "ucrtbase.dll", "abort", (void*)gu_abort);
    kanca_kur(&k_abort2, "msvcrt.dll", "abort", (void*)gu_abort);
    kanca_kur(&k_nsit, "ntdll.dll", "NtSetInformationThread", (void*)gu_NtSetInformationThread);
    kanca_kur(&k_nqip, "ntdll.dll", "NtQueryInformationProcess", (void*)gu_NtQueryInformationProcess);
    OLAY("A10", "tam olum-parki kuruldu (12 kanca) — kullanici emri: olum yollari %100 kontrol");
    OLAY("A18", "anti-anti-debug kancalari kuruldu: NtSetInformationThread(ThreadHide yut) + NtQueryInformationProcess(debug-sinif sifirla) — VMP 3.5.1 loader.cc:1810-1830 kontrolleri artik kalkan elinde");
}

/* ---------------- init ---------------- */


/* ================= V488: A7/A8 gövdeleri ================= */
/* V488 izleyici thread: hedefin yüklenmesini bekle → HWBP kur → 2 sn'de bir tazele.
 * TÜM modlarda çalışır (stealth dahil — kanca gerekmez, DR kayıtları yamadir). */
static DWORD WINAPI v488_izleyici(LPVOID x)
{
    (void)x;
    DWORD kurmaTick = 0;
    for (;;) {
        Sleep(500);
        if (!g_tarayiciRva) return 0;
        if (!g_tarayiciAdres) {
            if (g_hedefSay > 0 && g_hedef[0].base) {
                g_tarayiciAdres = g_hedef[0].base + g_tarayiciRva;
                OLAY("A7", "hedef yuklendi: base=%08lX → tarayici=%08lX (RVA %08lX) — HWBP kuruluyor",
                     (unsigned long)g_hedef[0].base, (unsigned long)g_tarayiciAdres,
                     (unsigned long)g_tarayiciRva);
                v488_hwbp_kur();
                kurmaTick = GetTickCount();
            }
        } else if (GetTickCount() - kurmaTick > 2000) {
            kurmaTick = GetTickCount();
            v488_hwbp_kur();
        }
    }
}

static void v488_bahce_dik(DWORD bas, DWORD son)
{
    if (g_bahceDikildi) return;
    if (bas >= son || son - bas > 0x40000000 || bas < 0x10000) {
        OLAY("A8", "bahce dikimi ATLANDI: gecersiz aralik %08lX..%08lX", (unsigned long)bas, (unsigned long)son);
        g_bahceDikildi = 1; return;
    }
    /* arena hazırla (kalkan .data içinde — slot işaretçileri bura) */
    for (int i = 0; i < IMZA_SLOT_SAYI; i++) {
        g_v488Slot[i] = (unsigned long)&g_v488Arena[i * IMZA_ARENA_ADIM];
        memset(&g_v488Arena[i * IMZA_ARENA_ADIM], 0, IMZA_ARENA_ADIM);
    }
    DWORD boy = (sizeof(IMZA_BAHCE) + 0xFFF) & ~0xFFFu;
    DWORD adim = 0x10000;
    for (DWORD taban = (bas & ~0xFFFFu); taban + boy <= son; taban += adim) {
        unsigned char* blok = (unsigned char*)VirtualAlloc((void*)(size_t)taban, boy,
                                        MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
        if (!blok) continue;
        memcpy(blok, IMZA_BAHCE, sizeof(IMZA_BAHCE));
        int slot = 0, rel = 0;
        for (int k = 0; k < IMZA_ISLEM_SAYI; k++) {
            unsigned long* yer = (unsigned long*)(blok + IMZA_ISLEM[k].ofset);
            if (IMZA_ISLEM[k].tur == 0) {
                *yer = (unsigned long)&g_v488Slot[IMZA_ISLEM[k].arg]; slot++;
            } else {
                unsigned long retKayigi = (unsigned long)(blok + IMZA_RET_KAYIK_OFSET);
                unsigned long sonraki = (unsigned long)yer + 4;
                *yer = retKayigi - sonraki; rel++;
            }
        }
        g_bahceDikildi = 1;
        OLAY("A8", "IMZA-BAHCE araliga dikildi: yer=%08lX boy=%lu (aralik %08lX..%08lX) "
             "%d slot-yama %d rel-ret-yama — sonraki tarama turunda bulunmasi beklenir",
             (unsigned long)(size_t)blok, (unsigned long)boy,
             (unsigned long)bas, (unsigned long)son, slot, rel);
        return;
    }
    OLAY("A8", "bahce dikilemedi: %08lX..%08lX icinde VirtualAlloc yeri yok (tampon dolu?)",
         (unsigned long)bas, (unsigned long)son);
    g_bahceDikildi = 1;
}

/* A7: DR0 = tarayıcı adresi — TÜM thread'lere uygula (yeni açılanlar dahil, periyodik) */
static void v488_hwbp_kur(void)
{
    if (!g_tarayiciAdres) return;
    DWORD pid = GetCurrentProcessId();
    DWORD benim = GetCurrentThreadId();
    HANDLE h = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    if (h == INVALID_HANDLE_VALUE) return;
    THREADENTRY32 te; te.dwSize = sizeof(te);
    int kurulan = 0;
    if (Thread32First(h, &te)) do {
        if (te.th32OwnerProcessID != pid || te.th32ThreadID == benim) continue;
        HANDLE t = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT |
                              THREAD_SET_CONTEXT | THREAD_QUERY_INFORMATION, FALSE, te.th32ThreadID);
        if (!t) continue;
        if (SuspendThread(t) != (DWORD)-1) {
            CONTEXT cx; memset(&cx, 0, sizeof(cx));
            cx.ContextFlags = CONTEXT_DEBUG_REGISTERS;
            if (GetThreadContext(t, &cx)) {
                if (cx.Dr0 != g_tarayiciAdres) {
                    cx.Dr0 = g_tarayiciAdres;
                    cx.Dr7 = (cx.Dr7 & ~0xFu) | 0x1u;   /* DR0 lokal + yürütme (00) */
                    cx.ContextFlags = CONTEXT_DEBUG_REGISTERS;
                    if (SetThreadContext(t, &cx)) kurulan++;
                } else kurulan++;
            }
            ResumeThread(t);
        }
        CloseHandle(t);
    } while (Thread32Next(h, &te));
    CloseHandle(h);
    if (kurulan) OLAY("A7", "HWBP DR0=%08lX %d thread'e kurulu (tarayici girisini izle)",
                      (unsigned long)g_tarayiciAdres, kurulan);
}
/* ================= V488 SONU ================= */

static DWORD WINAPI init(LPVOID x)
{
    log_kur();
    g_kalkanBase = (DWORD)(size_t)GetModuleHandleA(g_kalkanAd[0] ? g_kalkanAd : "kalkan.dll");
    /* kalkan kendi adini bilmeli: modul listesinden EXEsiz bul */
    {
        HANDLE h = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, 0);
        MODULEENTRY32 me; me.dwSize = sizeof(me);
        if (h != INVALID_HANDLE_VALUE) {
            if (Module32First(h, &me)) do {
                char tam[MAX_PATH];
                GetModuleFileNameA((HMODULE)me.modBaseAddr, tam, sizeof(tam));
                HMODULE kendisi = GetModuleHandleA(tam);
                if (kendisi && (void*)kendisi == (void*)me.modBaseAddr && !_stricmp(me.szModule, "kalkan.dll")) {
                    g_kalkanBase = (DWORD)(size_t)me.modBaseAddr;
                    g_kalkanSon = g_kalkanBase + me.modBaseSize;
                    strncpy(g_kalkanAd, me.szModule, 260);
                    break;
                }
            } while (Module32Next(h, &me));
            CloseHandle(h);
        }
    }
    sprintf(g_karaYol, "%s\\logs\\kalkan_kara.txt", g_kokDir);
    {
        HMODULE hexe = GetModuleHandleA(NULL);
        g_hostBase = (DWORD)(size_t)hexe;
        g_hostSon = g_hostBase + modul_boyut(hexe);
    }
    OLAY("BANNER", "ZBX kalkan V491 (V490'dan fark: park=acik — temiz modda A10/A18 de kurulur) (A9 temiz-PEB · A10 tam ölüm-parkı · A11 EIP-izleyici · A12 ImGui-form-tarayıcı · A13 havuz-dökümcü · A14 cfg-bahçe · A6 VEH · refcount + watchdog; inline kancalar stealth=%d kancalar=%d park=%d) — pid=%lu kalkan=%08lX..%08lX host=%08lX..%08lX",
         g_stealth, g_kancalarKapali, g_parkAcik, (unsigned long)GetCurrentProcessId(),
         (unsigned long)g_kalkanBase, (unsigned long)g_kalkanSon,
         (unsigned long)g_hostBase, (unsigned long)g_hostSon);
    harita_yenile();
    OLAY("BANNER", "modul haritasi: %d kayit — yukleme penceresinde kalkan/host disi her crash IPTAL (kullanici emri)", g_modSay);

    /* A1: inject stack */
    if (g_attachAdet)
        stack_yaz("A1: INJECT STACK (DllMain cagrisi buradan geliyor)",
                  g_attachStack, g_attachAdet);
    else
        OLAY("A1", "attach stack yakalanamadi");

    /* A2: hedef listesi + cfg direktifleri (mod= / kara_esik=) */
    {
        char liste[4096] = "";
        char cfg[MAX_PATH];
        sprintf(cfg, "%s\\kalkan.cfg", g_kokDir);
        FILE* f = fopen(cfg, "r");
        if (f) {
            char satir[4096];
            while (fgets(satir, sizeof(satir), f)) {
                char* cr = strchr(satir, '\n'); if (cr) *cr = 0;
                char* cr2 = strchr(satir, '\r'); if (cr2) *cr2 = 0;
                if (!strncmp(satir, "mod=", 4)) {
                    g_crashModCanli = (_stricmp(satir + 4, "canli") == 0) ? 1 : 0;
                    OLAY("A2-cfg", "mod=%s (crash-guard: %s)", satir + 4,
                         g_crashModCanli ? "canli — crash veren fonksiyon IPTAL" : "teshis — sadece log");
                } else if (!strncmp(satir, "kara_esik=", 10)) {
                    g_karaEsik = (DWORD)atol(satir + 10);
                    if (!g_karaEsik) g_karaEsik = 3;
                    OLAY("A2-cfg", "kara_esik=%lu", (unsigned long)g_karaEsik);
                } else if (!strncmp(satir, "stealth=", 8)) {
                    g_stealth = (_stricmp(satir + 8, "kapali") == 0) ? 0 : 1;
                    OLAY("A2-cfg", "stealth=%s (%s)",
                         g_stealth ? "acik" : "kapali",
                         g_stealth ? "inline kancalar YOK — VEH-only koruma (Themida tespitine gorunmezlik)"
                                   : "inline kancalar kurulacak (Themida fast-fail riski)");
                } else if (!strncmp(satir, "tarayici_rva=", 13)) {
                    g_tarayiciRva = strtoul(satir + 13, NULL, 16);
                    OLAY("A7-cfg", "tarayici_rva=%08lX — hedef yüklenince DR0 HWBP kurulacak",
                         (unsigned long)g_tarayiciRva);
                } else if (!strncmp(satir, "cikis_guard=", 12)) {
                    g_cikisGuard = (_stricmp(satir + 12, "acik") == 0) ? 1 : 0;
                    OLAY("A2-cfg", "cikis_guard=%s (%s)",
                         g_cikisGuard ? "acik" : "kapali",
                         g_cikisGuard ? "stealth icinde SADECE cikis-guard kurulur (VMP yuklemesini bozan A3a/A3c YOK)"
                                      : "standart davranis");
                } else if (!strncmp(satir, "genel_koruma=", 13)) {
                    g_genelKoruma = (_stricmp(satir + 13, "acik") == 0) ? 1 : 0;
                    OLAY("A2-cfg", "genel_koruma=%s (%s)",
                         g_genelKoruma ? "acik" : "kapali",
                         g_genelKoruma ? "sistem modülleri/kalkan/host DIŞI her bölge VEH korumasında (VMP VM yığınları dahil)"
                                       : "yalnız kayıtlı hedef bölgeleri korunur");
                } else if (!strncmp(satir, "guvenli_okuma=", 14)) {
                    g_guvenliOkuma = (_stricmp(satir + 14, "acik") == 0) ? 1 : 0;
                    OLAY("A2-cfg", "guvenli_okuma=%s (%s)",
                         g_guvenliOkuma ? "acik" : "kapali",
                         g_guvenliOkuma ? "serbest sayfaya erişimde sıfır sayfa bağlanır, fonksiyon İPTAL EDİLMEZ (menü inşası sürer)"
                                        : "erisim ihlallerinde yalnız IPTAL yolu");
                } else if (!strncmp(satir, "kancalar=", 9)) {
                    g_kancalarKapali = (_stricmp(satir + 9, "kapali") == 0) ? 1 : 0;
                    OLAY("A2-cfg", "kancalar=%s (%s)", satir + 9,
                         g_kancalarKapali ? "log/izleme kancalari YOK — park=acik ise olum-parki YINE kurulur (V491)"
                                          : "kanca kurulumu normal");
                } else if (!strncmp(satir, "iptal_limit=", 12)) {
                    g_iptalLimit = (DWORD)atol(satir + 12);
                    if (!g_iptalLimit) g_iptalLimit = 300;
                    OLAY("A2-cfg", "iptal_limit=%lu (V492 — init thread'i derine insin)", (unsigned long)g_iptalLimit);
                } else if (!strncmp(satir, "park=", 5)) {
                    g_parkAcik = (_stricmp(satir + 5, "kapali") == 0) ? 0 : 1;
                    OLAY("A2-cfg", "park=%s (%s)", g_parkAcik ? "acik" : "kapali",
                         g_parkAcik ? "A10 olum-parki (12 kanca) + A18 anti-antidebug temiz modda DA kurulur (V491 duzeltmesi — 3-4 sn olumun kapanisi)"
                                    : "temiz modda olum-parki da kapali (eski V490 davranisi — surec korumasiz)");
                } else if (!strncmp(satir, "bahce_bas=", 10)) {
                    g_bahceBas = strtoul(satir + 10, NULL, 16);
                    OLAY("A2-cfg", "bahce_bas=%08lX", (unsigned long)g_bahceBas);
                } else if (!strncmp(satir, "bahce_son=", 10)) {
                    g_bahceSon = strtoul(satir + 10, NULL, 16);
                    OLAY("A2-cfg", "bahce_son=%08lX", (unsigned long)g_bahceSon);
                } else if (!strncmp(satir, "bahce=", 6)) {
                    g_bahceAcik = (_stricmp(satir + 6, "kapali") == 0) ? 0 : 1;
                    OLAY("A2-cfg", "bahce=%s (%s)", g_bahceAcik ? "acik" : "kapali",
                         g_bahceAcik ? "A14 dikim aktif" : "bahce dikilmez");
                } else if (!strncmp(satir, "eip_ms=", 7)) {
                    g_eipMs = (DWORD)atol(satir + 7);
                    OLAY("A2-cfg", "eip_ms=%lu (0=kapali)", (unsigned long)g_eipMs);
                } else if (!strncmp(satir, "eip_izleyici=", 13)) {
                    g_eipIzleyici = (_stricmp(satir + 13, "kapali") == 0) ? 0 : 1;
                    OLAY("A2-cfg", "eip_izleyici=%s", g_eipIzleyici ? "acik" : "kapali");
                } else if (!strncmp(satir, "imgui_ms=", 9)) {
                    g_imguiMs = (DWORD)atol(satir + 9);
                    OLAY("A2-cfg", "imgui_ms=%lu", (unsigned long)g_imguiMs);
                } else if (!strncmp(satir, "imgui_tara=", 11)) {
                    g_imguiTara = (_stricmp(satir + 11, "kapali") == 0) ? 0 : 1;
                    OLAY("A2-cfg", "imgui_tara=%s", g_imguiTara ? "acik" : "kapali");
                } else if (!strncmp(satir, "havuz_bas=", 10)) {
                    g_havuzBas = strtoul(satir + 10, NULL, 16);
                    OLAY("A2-cfg", "havuz_bas=%08lX", (unsigned long)g_havuzBas);
                } else if (!strncmp(satir, "havuz_son=", 10)) {
                    g_havuzSon = strtoul(satir + 10, NULL, 16);
                    OLAY("A2-cfg", "havuz_son=%08lX", (unsigned long)g_havuzSon);
                } else if (!strncmp(satir, "havuz_ms=", 9)) {
                    g_havuzMs = (DWORD)atol(satir + 9);
                    OLAY("A2-cfg", "havuz_ms=%lu (0=kapali)", (unsigned long)g_havuzMs);
                } else if (!strncmp(satir, "wow64_kapi=", 11)) {
                    g_wow64Kapi = (_stricmp(satir + 11, "kapali") == 0) ? 0 : 1;
                    OLAY("A2-cfg", "wow64_kapi=%s (%s)", g_wow64Kapi ? "acik" : "kapali",
                         g_wow64Kapi ? "A15 TEB+fs:[C0] kapisi — dogrudan-syscall terminate PARK edilir"
                                     : "A15 kurulmaz");
                } else if (!strncmp(satir, "hedef_yukle=", 12)) {
                    g_hedefYukle = (_stricmp(satir + 12, "kapali") == 0) ? 0 : 1;
                    OLAY("A2-cfg", "hedef_yukle=%s (%s)",
                         g_hedefYukle ? "acik" : "kapali",
                         g_hedefYukle ? "kalkan hedefleri kendisi yükler (A3b)"
                                      : "hedef adları YALNIZ koruma için kaydedilir — yükleme dışarıdan (zbx_inject)");
                } else if (satir[0] && !liste[0]) {
                    strncpy(liste, satir, sizeof(liste) - 1);
                }
            }
            fclose(f);
        }
        DWORD n = GetEnvironmentVariableA("ZBX_KALKAN", liste, sizeof(liste));
        (void)n;
        if (!liste[0]) {
            char* cr2 = strchr(liste, '\r'); if (cr2) *cr2 = 0;
        }
        if (!liste[0]) { OLAY("A2", "hedef listesi BOS — kalkan pasif gozlemde kalir"); }
        else {
            OLAY("A2", "hedef listesi: %s", liste);
            char* kaydet = _strdup(liste);
            char* bag = kaydet;
            while (bag && g_hedefSay < MAXHEDEF) {
                char* nokta = strchr(bag, ';');
                if (nokta) *nokta = 0;
                /* tirnak/space temizligi */
                char* s = bag; while (*s == ' ' || *s == '"') s++;
                char t[MAX_PATH]; strncpy(t, s, sizeof(t) - 1); t[sizeof(t) - 1] = 0;
                char* e = t + strlen(t);
                while (e > t && (e[-1] == ' ' || e[-1] == '"')) *--e = 0;
                if (t[0] && GetFileAttributesA(t) != INVALID_FILE_ATTRIBUTES) {
                    strncpy(g_hedef[g_hedefSay].yol, t, MAX_PATH - 1);
                    const char* ad = strrchr(t, '\\');
                    strncpy(g_hedef[g_hedefSay].ad, ad ? ad + 1 : t, 260);
                    g_hedefSay++;
                } else OLAY("A2", "hedef yok: %s", t);
                bag = nokta ? nokta + 1 : NULL;
            }
            free(kaydet);
            OLAY("A2", "gecerli hedef sayisi: %d", g_hedefSay);
        }
    }

    /* V489: A9 temiz PEB + A14 bahceyi SIMDI dik (hedef enjekte edilmeden ONCE) */
    sprintf(g_taradiYol, "%s\\logs\\kalkan_taradi.txt", g_kokDir);
    temiz_peb();
    if (g_bahceAcik && g_bahceBas && g_bahceSon)
        v489_bahce_dik_tumu(g_bahceBas, g_bahceSon);

    /* A6: crash-guard VEH — hedefler YUKLENMEDEN kurulmali (DllMain patlamalari da yakalanir) */
    {
        void* h = (void*)AddVectoredExceptionHandler(1, zbx_veh);
        OLAY("A6", "crash-guard VEH kuruldu handle=%p mod=%s kara_esik=%lu — "
             "hedef DLL icinde crash veren (pointer'li) fonksiyonlar calismadan iptal edilecek",
             h, g_crashModCanli ? "canli" : "teshis", (unsigned long)g_karaEsik);
    }

    /* V484 STEALTH (kullanici emri: "file corrupted!" cozumunu uygula):
     * Themida API-yamasi kancalarini algiliyor (V482 fast-fail kaniti) ve
     * UNPACKED DLL'lerde "File corrupted!" butunluk kapisini aciyor (V483).
     * ORIJINAL DLL + stealth kalkan = ikisi de YOK. Koruma: VEH crash-guard
     * (A6) + refcount kilidi (A3b) + watchdog (A5) — tek bayt yama yok. */
    if (g_kancalarKapali) {
        if (g_parkAcik) {
            olum_parki_kur();   /* V491: ölüm-parkı temiz modda DA kurulur — 3-4 sn ölümun kapanisi */
            OLAY("KANCA", "kancalar=kapali + park=acik (V491 DUZELTMESI) — olum-parki (A10+A18) KURULDU; log/izleme kancalari YOK → Themida'ya gorunen TEK kanca blogu: olum-parki. VEH + bahce + A12 tarayici + A13 havuz aktif");
        } else {
            OLAY("KANCA", "kancalar=kapali + park=kapali — HICBIR inline kanca kurulmadi (eski V490 temiz mod): VEH + bahce + A12 tarayici + A13 havuz aktif");
        }
    } else
        if (g_stealth && g_cikisGuard) {
        /* V487 DÜZELTME: bu dal V486'da HİÇBİR kanca kurmuyordu (log 'A4 kuruluyor'
         * diyordu ama kod boştu — sessiz ölümün nedenlerinden). Şimdi GERÇEKTEN
         * yalnız ÇIKIŞ-guard'lar kurulur: ExitProcess + TerminateProcess +
         * NtTerminateProcess (park sistemi). LoadLibraryA/GetProcAddress kancaları
         * (VMP yüklemesini bozanlar) HÂLÂ YOK. */
        olum_parki_kur();   /* V491: A10 (12 kanca) + A18 (2 kanca) ortak fonksiyon */
        OLAY("STEALTH+", "cikis_guard=acik (V487 düzeltmesi — eskiden bu dal boştu): "
             "SADECE çıkış-guard kuruldu (ExitProcess/TerminateProcess/NtTerminateProcess park) — "
             "LoadLibrary/GPA kancaları YOK (VMP yüklemesi temiz)");
    } else if (g_stealth) {
        OLAY("STEALTH", "inline kancalar (A3a log + A3c izleme + A4 guard) TOPLUCA ATLANDI — "
             "surecte TEK yamali bayt yok; kalan koruma = VEH crash-guard + refcount + watchdog");
    } else {
    /* A3a: log-kanca (menu cagrilarini kaydet) */
    kanca_kur(&k_llA, "kernel32.dll", "LoadLibraryA", (void*)gu_LoadLibraryA);
    kanca_kur(&k_llW, "kernel32.dll", "LoadLibraryW", (void*)gu_LoadLibraryW);
    kanca_kur(&k_gpa, "kernel32.dll", "GetProcAddress", (void*)gu_GetProcAddress);

    /* A3c: izleme kancalari — hedef NE istiyor? (olay/mutex/pencere/dosya/kayıt) */
    if (g_stealth && g_cikisGuard) { /* V486: yalnız-cikis modunda atla */ }
    else {
    kanca_kur(&k_ceA, "kernel32.dll", "CreateEventA", (void*)gu_CreateEventA);
    kanca_kur(&k_ceW, "kernel32.dll", "CreateEventW", (void*)gu_CreateEventW);
    kanca_kur(&k_oeA, "kernel32.dll", "OpenEventA", (void*)gu_OpenEventA);
    kanca_kur(&k_oeW, "kernel32.dll", "OpenEventW", (void*)gu_OpenEventW);
    kanca_kur(&k_cmA, "kernel32.dll", "CreateMutexA", (void*)gu_CreateMutexA);
    kanca_kur(&k_omA, "kernel32.dll", "OpenMutexA", (void*)gu_OpenMutexA);
    kanca_kur(&k_fwA, "user32.dll", "FindWindowA", (void*)gu_FindWindowA);
    kanca_kur(&k_fwW, "user32.dll", "FindWindowW", (void*)gu_FindWindowW);
    kanca_kur(&k_cfA, "kernel32.dll", "CreateFileA", (void*)gu_CreateFileA);
    kanca_kur(&k_wso, "kernel32.dll", "WaitForSingleObject", (void*)gu_WaitForSingleObject);
    kanca_kur(&k_rko, "advapi32.dll", "RegOpenKeyExA", (void*)gu_RegOpenKeyExA);
    kanca_kur(&k_lld, "ntdll.dll", "LdrLoadDll", (void*)gu_LdrLoadDll);
    OLAY("A3c", "izleme kancalari kuruldu (olay/mutex/pencere/dosya/kayıt + LdrLoadDll)");
    }

    /* A4: guard kancalar — V482-c: HEDEFLERDEN ONCE kurulur
     * (hedef DllMain asilirsa/cokeyse bile anti-kapanis AKTIF kalir) */
    kanca_kur(&k_free, "kernel32.dll", "FreeLibrary", (void*)gu_FreeLibrary);
    kanca_kur(&k_flet, "kernel32.dll", "FreeLibraryAndExitThread", (void*)gu_FreeLibExitThread);
    kanca_kur(&k_ldr, "ntdll.dll", "LdrUnloadDll", (void*)gu_LdrUnloadDll);
    kanca_kur(&k_exit, "kernel32.dll", "ExitProcess", (void*)gu_ExitProcess);
    kanca_kur(&k_term, "kernel32.dll", "TerminateProcess", (void*)gu_TerminateProcess);
    kanca_kur(&k_ntp, "ntdll.dll", "NtTerminateProcess", (void*)gu_NtTerminateProcess);
    /* V488 A7: hedef bölgesi belliyse tarayıcı HWBP'yi ŞİMDİ kur */
    if (g_tarayiciRva && g_hedefSay > 0 && g_hedef[0].base) {
        g_tarayiciAdres = g_hedef[0].base + g_tarayiciRva;
        v488_hwbp_kur();
    }
    OLAY("A4", "guard kancalar tamam (hedeflerden ONCE — koruma her durumda aktif, NtTerminateProcess dahil)");
    }

    /* A3b: hedefleri yukle — V482-c: KENDI THREAD'INDE + ZAMAN ASIMLI
     * (DllMain asilirsa kalkan bloklanmaz; asilma noktasi dokulur)
     * V487: hedef_yukle=kapali ise yükleme YAPILMAZ — hedef adları yalnız
     * VEH isim-koruması için kayıtlıdır (enjeksiyon zbx_inject ile dışarıdan). */
    if (!g_hedefYukle) {
        OLAY("A3b", "hedef_yukle=kapali — yükleme atlandı; %d hedef adı VEH isim-korumasında",
             g_hedefSay);
        g_modAsili = 0;
    } else {
    g_modAsili = 1;
    for (int i = 0; i < g_hedefSay; i++) {
        struct Hedef* h = &g_hedef[i];
        OLAY("A3", "[%d/%d] yukleniyor (zaman asimi 25 sn): %s", i + 1, g_hedefSay, h->yol);
        DWORD tid = 0;
        HANDLE t = CreateThread(NULL, 0, yukleyici, (LPVOID)(size_t)i, 0, &tid);
        h->yukTid = tid;
        DWORD w = t ? WaitForSingleObject(t, 25000) : WAIT_FAILED;
        if (t) CloseHandle(t);
        if (w == WAIT_TIMEOUT) {
            h->asil = 1;
            OLAY("A3", "  ZAMAN ASIMI: DllMain 25 sn'de bitmedi — modul ASILI (loader kilidi kilitli)");
            thread_stack_dok(tid, "DllMain asilma noktasi (koşu nerede?)");
            OLAY("A3", "  --- TUM SUREC THREAD'LERI (olukilit topolojisi) ---");
            tum_threadler_dok();
            /* snapshot riskli — GetModuleHandle + PE boyutu ile taban/bolge al */
            HMODULE m = GetModuleHandleA(h->ad);
            if (m) {
                h->handle = m;
                h->base = (DWORD)(size_t)m;
                h->son = h->base + modul_boyut(m);
                OLAY("A3", "  modul maple yuklendi: base=%08lX boyut=%08lX — KISMİ init; "
                     "kalkan calismaya devam eder, VEH bu bolgeyi korur",
                     (unsigned long)h->base, (unsigned long)(h->son - h->base));
            } else {
                OLAY("A3", "  modul listede yok — yukleme tamamlanmadi; VEH bolgesi bilinmiyor");
            }
        } else {
            /* normal bitti — snapshot'siz taban/boyut */
            if (h->handle) {
                h->base = (DWORD)(size_t)h->handle;
                h->son = h->base + modul_boyut(h->handle);
                OLAY("A3", "  KILIT: %s base=%08lX son=%08lX refcount+=%d — tek FreeLibrary artik dusuremez",
                     h->ad, (unsigned long)h->base, (unsigned long)h->son, h->ref);
            } else {
                OLAY("A3", "  HATA: yuklenemedi (DllMain basarisiz ya da dongu kirildi)");
            }
        }
    }
    g_modAsili = 0;
    }   /* V487: hedef_yukle=acik bloğunun kapanışı */

    /* V489b: A15 WOW64 syscall kapisi — kancalardan SONRA (SSN orijinal5'ten okunur) */
    if (g_wow64Kapi) wow64_kapi_kur();

    /* V489c: A16 syscall histogram dökümcü */
    if (g_wow64Kapi) CreateThread(NULL, 0, ssn_izleyici, NULL, 0, NULL);

    /* V489: A11 EIP izleyici + A12 ImGui form tarayici + A13 havuz dokumcu */
    if (g_eipIzleyici && g_eipMs) CreateThread(NULL, 0, eip_izleyici, NULL, 0, NULL);
    if (g_imguiTara && g_imguiMs) CreateThread(NULL, 0, imgui_tara, NULL, 0, NULL);
    if (g_havuzMs) CreateThread(NULL, 0, havuz_izleyici, NULL, 0, NULL);

    /* A5: watchdog */
    OLAY("A5", "watchdog basladi (500ms dongu)");
    DWORD sonDurum = GetTickCount();
    for (;;) {
        Sleep(500);
        for (int i = 0; i < g_hedefSay; i++) {
            struct Hedef* h = &g_hedef[i];
            HMODULE m = GetModuleHandleA(h->ad);
            if (m && !h->base && !h->handle) {   /* V489: hedef_yukle=kapali modunda taban dolunur (A12/A13/VEH icin) */
                h->base = (DWORD)(size_t)m; h->son = h->base + modul_boyut(m);
                OLAY("A5", "hedef modul haritada goruldu: %s base=%08lX..%08lX (A12/A13 aktif)",
                     h->ad, (unsigned long)h->base, (unsigned long)h->son);
            }
            if (!m && h->handle) {
                h->alarm++;
                OLAY("ALARM", "%s MODUL YOK OLDU — yeniden yukleniyor (%d. alarm)", h->ad, h->alarm);
                HMODULE mm = LoadLibraryA(h->yol);
                if (mm) { h->handle = mm; h->base = (DWORD)(size_t)mm;
                    OLAY("ALARM", "%s GERI YUKLENDI handle=%p", h->ad, (void*)mm); }
                else OLAY("ALARM", "%s geri yuklenemedi err=%lu", h->ad, GetLastError());
            }
        }
        if (GetTickCount() - sonDurum >= 5000) {
            sonDurum = GetTickCount();
            char durum[1024] = "";
            for (int i = 0; i < g_hedefSay; i++) {
                char satir[220];
                sprintf(satir, "%s:%s ", g_hedef[i].ad,
                        GetModuleHandleA(g_hedef[i].ad) ? "VAR" : "YOK");
                strcat(durum, satir);
            }
            OLAY("DURUM", "%s | llA=%lu/%lu gpa=%lu/%lu free=%lu(engel %lu) flet=%lu ldr=%lu(engel %lu) exit=%lu term=%lu | CRASH: toplam=%lu iptal=%lu gecilen=%lu karaRva=%d",
                 durum, k_llA.cagri, k_llA.logla, k_gpa.cagri, k_gpa.logla,
                 k_free.cagri, k_free.engel, k_flet.cagri, k_ldr.cagri, k_ldr.engel,
                 k_exit.cagri, k_term.cagri,
                 (unsigned long)g_crashSay, (unsigned long)g_crashKurtar,
                 (unsigned long)g_crashGec, g_crashRvaSay);
        }
    }
    return 0;
}

/* ---------------- DllMain ---------------- */
BOOL WINAPI DllMain(HINSTANCE hinst, DWORD sebep, LPVOID rezerve)
{
    if (sebep == DLL_PROCESS_ATTACH) {
        /* A1: stack'i BURADA yakala — LoadLibrary zincirinin kendisi */
        typedef WORD (WINAPI *PFN_RtlCaptureStackBackTrace)(ULONG, ULONG, void**, ULONG*);
        PFN_RtlCaptureStackBackTrace rtl = (PFN_RtlCaptureStackBackTrace)(void*)
            GetProcAddress(GetModuleHandleA("ntdll.dll"), "RtlCaptureStackBackTrace");
        if (rtl) g_attachAdet = rtl(1, 24, g_attachStack, NULL);
        g_attachTick = GetTickCount();
        DisableThreadLibraryCalls(hinst);
        CreateThread(NULL, 0, init, NULL, 0, NULL);
        /* V488: A7 izleyici thread — hedef yüklenince DR0 HWBP */
        CreateThread(NULL, 0, v488_izleyici, NULL, 0, NULL);
        return TRUE;
    }
    if (sebep == DLL_PROCESS_DETACH) {
        /* offload sirasinda log yazmayi dene (tek satir) */
        if (g_logYol[0]) {
            FILE* f = fopen(g_logYol, "a");
            if (f) { fprintf(f, "DETACH — kalkan yok ediliyor\n"); fclose(f); }
        }
        return TRUE;
    }
    return TRUE;
}
