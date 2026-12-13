#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v489 birleştirici: kalkan_v488.c + yeni bloklar → kalkan_v489.c (V489 A9-A14)."""
import re, sys

KOK = '/home/z/my-project/work/tools_src'
kaynak = open(f'{KOK}/kalkan_v488.c', encoding='utf-8').read()
ek = open(f'{KOK}/yeni/v489_ek_blok.c', encoding='utf-8').read()

# ---------- 1) başlık ----------
yeni_baslik = '''/* kalkan.c — ZBX V489: anti-kapanis + anti-anti-debug + form/havuz kalkani (32-bit).
 *
 * V489 eklentileri (kullanici emri: KozDbg + VMP 3.5.1 kaynak bilgisiyle
 * "o adimi tamamla, menuye ulas, kapanmasini engelle, stringleri coz"):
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
 * Log: tools\\logs\\kalkan_<pid>.log
 */'''
kaynak = re.sub(r'/\* kalkan\.c — ZBX V482:.*?\*/\n', lambda m: yeni_baslik + '\n', kaynak, count=1, flags=re.S)
assert 'V489 eklentileri' in kaynak, 'baslik degismedi'

# ---------- 2) yeni global'ler ----------
GLOB = '''static DWORD g_hostBase = 0, g_hostSon = 0;   /* host exe bolgesi (VEH dislama listesi) */

/* ---------------- V489: yeni asama durumlari ---------------- */
static struct Kanca k_rffe, k_rtlExit, k_rspe, k_nhe, k_fae, k_abort1, k_abort2;
static int   g_kancalarKapali = 0;      /* V489 cfg kancalar=kapali: HICBIR inline kanca (Themida temiz mod) */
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
'''
kaynak = kaynak.replace('static DWORD g_hostBase = 0, g_hostSon = 0;   /* host exe bolgesi (VEH dislama listesi) */', GLOB, 1)
assert 'g_taradiYol' in kaynak

# ---------- 3) ek blok A3c oncesine ----------
anchor = '/* ---------------- A3c: izleme guard\'lari (hedef NE istiyor?) ---------------- */'
assert anchor in kaynak
kaynak = kaynak.replace(anchor, ek + '\n' + anchor, 1)

# ---------- 4) VEH: tarayici bolgesinde her-crash kayit dokumu ----------
eski = '''    if (sayi <= 3)
        OLAY("CRASH", "kayitlar: EAX=%08lX EBX=%08lX ECX=%08lX EDX=%08lX ESI=%08lX EDI=%08lX EBP=%08lX ESP=%08lX",
             (unsigned long)cx->Eax, (unsigned long)cx->Ebx, (unsigned long)cx->Ecx,
             (unsigned long)cx->Edx, (unsigned long)cx->Esi, (unsigned long)cx->Edi,
             (unsigned long)cx->Ebp, (unsigned long)cx->Esp);'''
yeni = '''    /* V489: tarayici RVA bolgesi (+074000..+077000) — her crash'te kayit dokumu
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
            fprintf(tf, "eip_rva=%06lX kod=%08lX hedef=%08lX eax=%08lX ebx=%08lX ecx=%08lX edx=%08lX esi=%08lX edi=%08lX esp=%08lX\\n",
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
    }'''
assert eski in kaynak
kaynak = kaynak.replace(eski, yeni, 1)

# ---------- 5) cfg anahtarlari ----------
CFG_ANCHOR = '                } else if (!strncmp(satir, "hedef_yukle=", 12)) {'
assert CFG_ANCHOR in kaynak
CFG_YENI = '''                } else if (!strncmp(satir, "kancalar=", 9)) {
                    g_kancalarKapali = (_stricmp(satir + 9, "kapali") == 0) ? 1 : 0;
                    OLAY("A2-cfg", "kancalar=%s (%s)", satir + 9,
                         g_kancalarKapali ? "HICBIR inline kanca kurulmayacak (Themida temiz mod: VEH+bahce+tarayici+havuz)"
                                          : "kanca kurulumu normal");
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
''' + CFG_ANCHOR
kaynak = kaynak.replace(CFG_ANCHOR, CFG_YENI, 1)

# ---------- 6) cikis_guard: A10 kancalari ----------
K_ANCHOR = '''        kanca_kur(&k_ntp, "ntdll.dll", "NtTerminateProcess", (void*)gu_NtTerminateProcess);
        OLAY("STEALTH+", "cikis_guard=acik'''
assert K_ANCHOR in kaynak
K_YENI = '''        kanca_kur(&k_ntp, "ntdll.dll", "NtTerminateProcess", (void*)gu_NtTerminateProcess);
        /* V489 A10: tam olum-yolu parki — V488'in yakalanamayan ~30sn olumu icin */
        kanca_kur(&k_rffe, "kernel32.dll", "RaiseFailFastException", (void*)gu_RaiseFailFastException);
        kanca_kur(&k_rtlExit, "ntdll.dll", "RtlExitUserProcess", (void*)gu_RtlExitUserProcess);
        kanca_kur(&k_rspe, "ntdll.dll", "RtlReportSilentProcessExit", (void*)gu_RtlReportSilentProcessExit);
        kanca_kur(&k_fae, "kernel32.dll", "FatalAppExitA", (void*)gu_FatalAppExitA);
        kanca_kur(&k_nhe, "ntdll.dll", "NtRaiseHardError", (void*)gu_NtRaiseHardError);
        kanca_kur(&k_abort1, "ucrtbase.dll", "abort", (void*)gu_abort);
        kanca_kur(&k_abort2, "msvcrt.dll", "abort", (void*)gu_abort);
        OLAY("STEALTH+", "cikis_guard=acik'''
kaynak = kaynak.replace(K_ANCHOR, K_YENI, 1)

# ---------- 7) kancalar=kapali sarmali ----------
C_ANCHOR = '''    if (g_stealth && g_cikisGuard) {
        /* V487 DÜZELTME:'''
assert kaynak.count(C_ANCHOR) == 1
kaynak = kaynak.replace(C_ANCHOR, '''    if (g_kancalarKapali) {
        OLAY("KANCA", "kancalar=kapali — HICBIR inline kanca kurulmadi (Themida temiz mod): VEH + bahce + A12 tarayici + A13 havuz aktif");
    } else
    ''' + C_ANCHOR, 1)

# ---------- 8) A9 + A14 cagrilari (A6 VEH oncesi) ----------
V_ANCHOR = '    /* A6: crash-guard VEH — hedefler YUKLENMEDEN kurulmali'
assert V_ANCHOR in kaynak
V_YENI = '''    /* V489: A9 temiz PEB + A14 bahceyi SIMDI dik (hedef enjekte edilmeden ONCE) */
    sprintf(g_taradiYol, "%s\\\\logs\\\\kalkan_taradi.txt", g_kokDir);
    temiz_peb();
    if (g_bahceAcik && g_bahceBas && g_bahceSon)
        v489_bahce_dik_tumu(g_bahceBas, g_bahceSon);

''' + V_ANCHOR
kaynak = kaynak.replace(V_ANCHOR, V_YENI, 1)

# ---------- 9) A11/A12/A13 thread'leri (A5 watchdog oncesi) ----------
T_ANCHOR = '    /* A5: watchdog */'
assert T_ANCHOR in kaynak
T_YENI = '''    /* V489b: A15 WOW64 syscall kapisi — kancalardan SONRA (SSN orijinal5'ten okunur) */
    if (g_wow64Kapi) wow64_kapi_kur();

    /* V489c: A16 syscall histogram dökümcü */
    if (g_wow64Kapi) CreateThread(NULL, 0, ssn_izleyici, NULL, 0, NULL);

    /* V489: A11 EIP izleyici + A12 ImGui form tarayici + A13 havuz dokumcu */
    if (g_eipIzleyici && g_eipMs) CreateThread(NULL, 0, eip_izleyici, NULL, 0, NULL);
    if (g_imguiTara && g_imguiMs) CreateThread(NULL, 0, imgui_tara, NULL, 0, NULL);
    if (g_havuzMs) CreateThread(NULL, 0, havuz_izleyici, NULL, 0, NULL);

''' + T_ANCHOR
kaynak = kaynak.replace(T_ANCHOR, T_YENI, 1)

# ---------- 10) watchdog: hedef_yukle=kapali modunda taban doldur ----------
W_ANCHOR = '''        for (int i = 0; i < g_hedefSay; i++) {
            struct Hedef* h = &g_hedef[i];
            HMODULE m = GetModuleHandleA(h->ad);
            if (!m && h->handle) {'''
assert W_ANCHOR in kaynak
W_YENI = '''        for (int i = 0; i < g_hedefSay; i++) {
            struct Hedef* h = &g_hedef[i];
            HMODULE m = GetModuleHandleA(h->ad);
            if (m && !h->base && !h->handle) {   /* V489: hedef_yukle=kapali modunda taban dolunur (A12/A13/VEH icin) */
                h->base = (DWORD)(size_t)m; h->son = h->base + modul_boyut(m);
                OLAY("A5", "hedef modul haritada goruldu: %s base=%08lX..%08lX (A12/A13 aktif)",
                     h->ad, (unsigned long)h->base, (unsigned long)h->son);
            }
            if (!m && h->handle) {'''
kaynak = kaynak.replace(W_ANCHOR, W_YENI, 1)

# ---------- 11) banner ----------
B_ANCHOR = 'OLAY("BANNER", "ZBX kalkan V487 (A6 VEH: isim+genel koruma · güvenli-okuma · yığın-taşması kurtarma · refcount + watchdog; inline kancalar stealth=%d)'
assert B_ANCHOR in kaynak
kaynak = kaynak.replace(B_ANCHOR, 'OLAY("BANNER", "ZBX kalkan V489 (A9 temiz-PEB · A10 tam ölüm-parkı · A11 EIP-izleyici · A12 ImGui-form-tarayıcı · A13 havuz-dökümcü · A14 cfg-bahçe · A6 VEH · refcount + watchdog; inline kancalar stealth=%d kancalar=%d)', 1)
# banner parametre sayisi: +1 (kancalar) — printf cagrisina g_kancalarKapali ekle
kaynak = kaynak.replace('''         g_stealth, (unsigned long)GetCurrentProcessId(),''',
'''         g_stealth, g_kancalarKapali, (unsigned long)GetCurrentProcessId(),''', 1)

open(f'{KOK}/kalkan_v489.c', 'w', encoding='utf-8').write(kaynak)
print('kalkan_v489.c yazıldı:', len(kaynak), 'bayt,', kaynak.count(chr(10)), 'satır')
