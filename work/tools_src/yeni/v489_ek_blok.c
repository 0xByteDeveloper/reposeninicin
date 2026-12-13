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
