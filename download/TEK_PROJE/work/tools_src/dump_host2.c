/* dump_host2.c — V485: HARİCİ izleyici. Hedef süreçte Singularity modülünü bulur,
 * .data aile bölgesini (base+0x17a000, 0xd000) ReadProcessMemory ile anlık görüntüler.
 * DllMain kilitlense bile çalışır (loader kilidine takılmaz).
 * Kullanım: dump_host2.exe <exeAdı|pid> <dllAdı> <etiket>
 * Anlık görüntüler: modül görünür olduktan sonra +0.5/+5/+15/+45/+90 sn.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <tlhelp32.h>
#include <stdio.h>
#include <string.h>
#include <stdarg.h>

#define AILE_OFSET 0x17a000
#define AILE_UZUN  0xd000

static int pid_bul(const char* ad) {
    /* ad sayıysa direkt; değilse süreç tara */
    if (ad[0] >= '0' && ad[0] <= '9') return atoi(ad);
    HANDLE sn = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    PROCESSENTRY32 pe; pe.dwSize = sizeof pe;
    int pid = 0;
    if (Process32First(sn, &pe)) {
        do {
            if (!_stricmp(pe.szExeFile, ad)) { pid = pe.th32ProcessID; break; }
        } while (Process32Next(sn, &pe));
    }
    CloseHandle(sn);
    return pid;
}

static unsigned long modul_bul(DWORD pid, const char* dllAdi) {
    /* süreç modüllerini tara; ismi dllAdi içeren ilk modülün tabanı */
    HANDLE sn = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, pid);
    if (sn == INVALID_HANDLE_VALUE) return 0;
    MODULEENTRY32 me; me.dwSize = sizeof me;
    unsigned long taban = 0;
    if (Module32First(sn, &me)) {
        do {
            if (strstr(me.szModule, dllAdi)) { taban = (unsigned long)me.modBaseAddr; break; }
        } while (Module32Next(sn, &me));
    }
    CloseHandle(sn);
    return taban;
}

static FILE* logf = NULL;
static void kayit(const char* fmt, ...) {
    va_list ap; va_start(ap, fmt);
    vprintf(fmt, ap); va_end(ap); fflush(stdout);
    if (logf) { va_start(ap, fmt); vfprintf(logf, fmt, ap); va_end(ap); fflush(logf); }
}

int main(int argc, char** argv) {
    if (argc < 4) { printf("kullanım: dump_host2 <exe|pid> <dllAdı> <etiket>\n"); return 1; }
    const char* exeAd = argv[1];
    const char* dllAd = argv[2];
    const char* etiket = argv[3];
    char logad[256];
    sprintf(logad, "sdump_log_%s.txt", etiket);
    logf = fopen(logad, "w");

    int pid = pid_bul(exeAd);
    kayit("izleyici pid=%lu hedef=%s dll=%s etiket=%s\n", GetCurrentProcessId(), exeAd, dllAd, etiket);
    if (!pid) { kayit("hedef süreç yok\n"); return 1; }
    HANDLE hp = OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, FALSE, pid);
    if (!hp) { kayit("OpenProcess hata %lu\n", GetLastError()); return 1; }

    /* modülü bekle (en çok 120 sn) */
    unsigned long taban = 0;
    for (int i = 0; i < 240 && !taban; i++) {
        taban = modul_bul(pid, dllAd);
        if (!taban) Sleep(500);
    }
    kayit("modul tabani=0x%lx\n", taban);
    if (!taban) { kayit("MODUL YOK — 60 sn içinde görünmedi\n"); CloseHandle(hp); return 1; }

    unsigned char* onceki = malloc(AILE_UZUN);
    unsigned char* buf = malloc(AILE_UZUN);
    memset(onceki, 0, AILE_UZUN);
    /* V487: sıklaşmış anlık görüntü çizelgesi — menü inşasının ÇÖZME anını
     * yakalamak için erken ölçüm yoğunlaştırıldı (9 nokta). */
    const int bekle[9] = {400, 600, 1000, 2000, 4000, 8000, 15000,
                          45000, 90000};
    int ilk = 1;
    for (int i = 0; i < 9; i++) {
        Sleep(bekle[i]);
        SIZE_T okundu = 0;
        unsigned char* aile = (unsigned char*)(taban + AILE_OFSET);
        MEMORY_BASIC_INFORMATION mbi;
        int tamam = 0;
        if (VirtualQueryEx(hp, aile, &mbi, sizeof mbi) && mbi.State == MEM_COMMIT) {
            tamam = ReadProcessMemory(hp, aile, buf, AILE_UZUN, &okundu);
        }
        int fark_onceki = -1;
        if (tamam && ilk == 0) {
            fark_onceki = 0;
            for (int j = 0; j < AILE_UZUN; j++) if (buf[j] != onceki[j]) fark_onceki++;
        }
        char ad[256];
        sprintf(ad, "sdump_%s_%d.bin", etiket, i + 1);
        FILE* f = tamam ? fopen(ad, "wb") : NULL;
        if (f) { fwrite(buf, 1, AILE_UZUN, f); fclose(f); }
        kayit("anlık %d: okundu=%d (%s) fark_onceki=%d ilk16=",
               i + 1, (int)okundu, tamam ? "OK" : "OKUMA-HATASI", fark_onceki);
        if (tamam) for (int j = 0; j < 16; j++) kayit("%02x", buf[j]);
        kayit("\n");
        if (tamam) { memcpy(onceki, buf, AILE_UZUN); ilk = 0; }
    }
    kayit("BITTI\n");
    CloseHandle(hp);
    return 0;
}
