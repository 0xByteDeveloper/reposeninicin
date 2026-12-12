/* dump_host.c — V485b: 32-bit yükleyici-host (tam yeniden tasarım).
 * Akış:
 *   1) --gecik ms uyu (kalkan enjeksiyonuna yer aç)
 *   2) LoadLibraryA'yi AYRI İPLİKTE başlat (DllMain kilitlense/hang olsa da akış sürer)
 *   3) ana iplik: kendi bellek uzayını VirtualQuery ile tara —
 *      MZ + TimeDateStamp(0x66fba4a9) eşleşen modülü BUL (loader kilidi gerekmez;
 *      DllMain daha sürerken bile görüntü eşlenmiş durumdadır)
 *   4) taban bulununca .data aile bölgesi (base+0x17a000, 0xd000) anlık görüntüleri:
 *      +0.5 / +5 / +15 / +45 / +90 sn — hepsi dl_<etiket>.txt'e de yazılır
 * Argümanlar: dump_host.exe [--gecik N] <dll-yolu> <etiket>
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>
#include <stdlib.h>

#define AILE_OFSET 0x17a000
#define AILE_UZUN  0xd000
#define PE_DAMGA   0x66fba4a9u
#define GORUNTU_BOYUT 0x0140a000u
#define KOK "C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools"

static FILE* logf = NULL;
static LONG WINAPI guart_veh(EXCEPTION_POINTERS* ep) {
    if (ep->ExceptionRecord->ExceptionCode == 0x80000001) return EXCEPTION_CONTINUE_EXECUTION;
    return EXCEPTION_CONTINUE_SEARCH;
}
static volatile HMODULE yukleme_handle = NULL;
static volatile DWORD yukleme_hata = 0;
static char dll_yolu[MAX_PATH];

static void kayit(const char* fmt, ...) {
    va_list ap;
    va_start(ap, fmt); vprintf(fmt, ap); va_end(ap); fflush(stdout);
    if (logf) { va_start(ap, fmt); vfprintf(logf, fmt, ap); va_end(ap); fflush(logf); }
}

static DWORD WINAPI yukleme_ipligi(void* p) {
    kayit("[iplik] LoadLibraryA('%s') başlıyor\n", (char*)p);
    HMODULE h = LoadLibraryA((char*)p);
    yukleme_hata = GetLastError();
    yukleme_handle = h;
    kayit("[iplik] LoadLibraryA dönüş=0x%08x hata=%lu\n", (unsigned)h, yukleme_hata);
    return 0;
}

/* kendi sürecinde MZ+damga eşleşen modülü bul (loader listesi/kilidi GEREKMEZ) */
static unsigned long taban_tara(void) {
    unsigned long adr = 0x00010000;
    unsigned long son = 0x7fff0000;
    while (adr < son) {
        MEMORY_BASIC_INFORMATION mbi;
        if (!VirtualQuery((void*)adr, &mbi, sizeof mbi)) break;
        if (mbi.State == MEM_COMMIT && (mbi.Protect & (PAGE_READONLY|PAGE_READWRITE|PAGE_EXECUTE_READ|PAGE_EXECUTE_READWRITE|PAGE_WRITECOPY|PAGE_EXECUTE_WRITECOPY)) && !(mbi.Protect & (0x100|0x01))) {
            if (mbi.RegionSize >= 0x1000) {
                unsigned short mz = 0;
                unsigned long damga = 0, e_lfanew = 0;
                if (memcmp((void*)adr, "MZ", 2) == 0) {
                    e_lfanew = *(unsigned long*)(adr + 0x3c);
                    if (e_lfanew < 0x400 && *(unsigned long*)(adr + e_lfanew) == 0x4550) {
                        damga = *(unsigned long*)(adr + e_lfanew + 8);
                        unsigned long boyut = *(unsigned long*)(adr + e_lfanew + 24 + 56);
                        if (damga == PE_DAMGA && boyut == GORUNTU_BOYUT) {
                            return adr;
                        }
                    }
                }
            }
        }
        adr = (unsigned long)mbi.BaseAddress + mbi.RegionSize;
        if ((unsigned long)mbi.BaseAddress + mbi.RegionSize <= adr - 1) break;
    }
    return 0;
}

int main(int argc, char** argv) {
    const char* dll = KOK "\\dlls\\Singularity.vmp.dll";
    const char* etiket = "vmp";
    int gecik = 0;
    int i;
    for (i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--gecik") && i + 1 < argc) { gecik = atoi(argv[++i]); }
        else if (!dll || i == 1) { }
    }
    /* konumsal: --gecik çiftleri atlandıktan sonra ilk serbest = dll, ikincisi = etiket */
    const char* serbest[8]; int ns = 0;
    for (i = 1; i < argc && ns < 8; i++) {
        if (!strcmp(argv[i], "--gecik")) { i++; continue; }
        serbest[ns++] = argv[i];
    }
    if (ns >= 1) dll = serbest[0];
    if (ns >= 2) etiket = serbest[1];
    strncpy(dll_yolu, dll, sizeof dll_yolu - 1);

    char logad[256];
    sprintf(logad, KOK "\\dl_%s.txt", etiket);
    logf = fopen(logad, "w");
    kayit("dump_host pid=%lu hedef=%s etiket=%s gecik=%d\n", GetCurrentProcessId(), dll, etiket, gecik);
    AddVectoredExceptionHandler(1, guart_veh);
    if (gecik) Sleep(gecik);
    kayit("[ana] yükleme ipliği başlatılıyor\n");

    HANDLE ip = CreateThread(NULL, 0, yukleme_ipligi, dll_yolu, 0, NULL);
    unsigned long taban = 0;
    for (int tur = 0; tur < 120 && !taban; tur++) {
        Sleep(500);
        taban = taban_tara();
    }
    kayit("[ana] taban=0x%08x (yükleme handle=0x%08x hata=%lu)\n",
          taban, (unsigned)yukleme_handle, yukleme_hata);
    if (!taban) { kayit("TABAN YOK — 60 sn içinde eşlenmedi\n"); return 1; }

    unsigned char* onceki = malloc(AILE_UZUN);
    unsigned char* buf = malloc(AILE_UZUN);
    memset(onceki, 0, AILE_UZUN);
    const int bekle[5] = {500, 4500, 10000, 30000, 45000};
    int ilk = 1;
    for (int s = 0; s < 5; s++) {
        Sleep(bekle[s]);
        const unsigned char* aile = (const unsigned char*)(taban + AILE_OFSET);
        MEMORY_BASIC_INFORMATION mbi;
        int tamam = 0;
        if (VirtualQuery(aile, &mbi, sizeof mbi) && mbi.State == MEM_COMMIT) {
            memcpy(buf, aile, AILE_UZUN);
            tamam = 1;
        }
        int fark_onceki = -1;
        if (tamam && !ilk) {
            fark_onceki = 0;
            for (int j = 0; j < AILE_UZUN; j++) if (buf[j] != onceki[j]) fark_onceki++;
        }
        char ad[256];
        sprintf(ad, KOK "\\sdump_%s_%d.bin", etiket, s + 1);
        FILE* f = tamam ? fopen(ad, "wb") : NULL;
        if (f) { fwrite(buf, 1, AILE_UZUN, f); fclose(f); }
        kayit("anlık %d: %s fark_onceki=%d ilk16=", s + 1, tamam ? "OK" : "HATA", fark_onceki);
        if (tamam) { for (int j = 0; j < 16; j++) kayit("%02x", buf[j]); }
        kayit("\n");
        if (tamam) { memcpy(onceki, buf, AILE_UZUN); ilk = 0; }
    }
    kayit("BITTI (yükleme ipliği: handle=0x%08x hata=%lu)\n",
          (unsigned)yukleme_handle, yukleme_hata);
    return 0;
}
