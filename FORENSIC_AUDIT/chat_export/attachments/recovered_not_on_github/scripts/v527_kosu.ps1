# v527_kosu - KOZFULL-32 v2: native-64bit-context mimarisi (KozDbg KozWow64 yolu)
#   DR0 = 64-bit ntdll!NtQueryInformationProcess  (heaven's-gate debug-port bakisi!)
#   DR1 = 32-bit kernel32!GetSystemFirmwareTable  (KozVM 394 firmware tarayici)
#   DR2 = 32-bit ntdll!NtSetInformationThread      (ThreadHideFromDebugger)
#   DR3 = 32-bit ntdll!NtQuerySystemInformation    (KdDebuggerInformation)
# Hepsinde native Get/SetThreadContext (64-bit CONTEXT) - tek gorunum, iki mod:
#   64-bit isap: RIP==qip64 -> RCX/RDX/R8/R9 argumanlari, 64-bit geri-sarma
#   32-bit isap: RIP alt-32 == fw/sit/qsi -> RSP+4.. yigin argumanlari, 32-bit geri-sarma
# V525.exe uzerinde: CPUID kesik + disk-CRC tablosu duzeltilmis + cookie sahtelemesi.

$logu = "C:\Users\Admib\Desktop\mobware_mt2\v527_kosu.log"
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;

public static class V527
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO { public uint cb; public string lpReserved, lpDesktop, lpTitle; public uint dwX, dwY, dwXSize, dwYSize, dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags; public ushort wShowWindow, cbReserved2; public IntPtr lpReserved2, hStdInput, hStdOutput, hStdError; }
    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess, hThread; public uint dwProcessId, dwThreadId; }

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcessW(string app, string cmd, IntPtr pa, IntPtr ta, bool inh, uint flags, IntPtr env, string cwd, ref STARTUPINFO si, out PROCESS_INFORMATION pi);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ReadProcessMemory(IntPtr h, long a, byte[] b, UIntPtr n, out IntPtr r);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool WriteProcessMemory(IntPtr h, long a, byte[] b, UIntPtr n, out IntPtr w);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool WaitForDebugEvent(byte[] ev, uint ms);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ContinueDebugEvent(uint pid, uint tid, uint status);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr OpenThread(uint a, bool inh, uint tid);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetThreadContext(IntPtr t, IntPtr ctx);       // NATIVE 64-bit CONTEXT (hizali tampon)
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool SetThreadContext(IntPtr t, IntPtr ctx);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr h);
    [DllImport("ntdll.dll", EntryPoint = "NtQueryInformationProcess")]
    static extern int NtQueryW64(IntPtr h, int c, out IntPtr outv, int l, IntPtr rl);
    [DllImport("kernel32.dll")]
    static extern bool DebugSetProcessKillOnExit(bool kill);
    [DllImport("kernel32.dll")]
    static extern bool DebugActiveProcessStop(uint pid);
    [DllImport("kernel32.dll", CharSet = CharSet.Ansi)]
    static extern IntPtr GetProcAddress(IntPtr h, string n);
    [DllImport("kernel32.dll", CharSet = CharSet.Ansi)]
    static extern IntPtr GetModuleHandleA(string n);

    const uint DBG_CONTINUE = 0x00010002, DBG_NOT = 0x80010001;
    // 64-bit CONTEXT ofsetleri (CONTEXT_AMD64)
    const int N_FL = 0x30, N_DR0 = 0x48, N_DR1 = 0x50, N_DR2 = 0x58, N_DR3 = 0x60, N_DR6 = 0x68, N_DR7 = 0x70;
    const int N_RAX = 0x78, N_RCX = 0x80, N_RDX = 0x88, N_RBX = 0x90, N_RSP = 0x98, N_RBP = 0xA0;
    const int N_RSI = 0xA8, N_RDI = 0xB0, N_R8 = 0xB8, N_R9 = 0xC0, N_RIP = 0xF8;
    const int CTXBOY = 0x4C0;
    const ulong FLG = 0x00100003UL;   // AMD64 | CONTROL | INTEGER
    const ulong FLGD = 0x00100013UL;  // + DEBUG

    static IntPtr hProc;
    static IntPtr ctxBuf = IntPtr.Zero;
    static IntPtr CtxPtr()
    {
        if (ctxBuf == IntPtr.Zero) ctxBuf = Marshal.AllocHGlobal(CTXBOY + 32);
        long a = ctxBuf.ToInt64();
        return (IntPtr)((a + 15) & ~15L);   // 16-bayt hizalama (x64 CONTEXT gereksinimi)
    }
    static bool GetCtx(IntPtr th, byte[] c)
    {
        IntPtr p = CtxPtr();
        if (!GetThreadContext(th, p)) return false;
        Marshal.Copy(p, c, 0, CTXBOY);
        return true;
    }
    static bool SetCtx(IntPtr th, byte[] c)
    {
        IntPtr p = CtxPtr();
        Marshal.Copy(c, 0, p, CTXBOY);
        return SetThreadContext(th, p);
    }
    // istisna CONTEXT'inde DR gizleme (blog kontrol #12: saved-context DR7 toplami != 0 -> red)
    // 32-bit pushed CONTEXT: flags@0, Dr0@4..Dr7@0x18 — canli DR'lerin 32-bit kopyasi
    static void IstisnaCtxDrGizle(uint esp32)
    {
        try
        {
            if (qip32 == 0 && fwAdr == 0) return;
            for (int aday = 0; aday < 5; aday++)
            {
                long ptr = R32(esp32 + aday * 4);
                if (ptr < 0x10000 || ptr > 0x7FFFFFFF) continue;
                var b = new byte[0x1C];
                if (!RP(ptr, b)) continue;
                uint flags = O4(b, 0);
                if ((flags & 0x10000) == 0 || (flags & ~0x1003Fu) != 0) continue;
                uint dr0 = O4(b, 4), dr1 = O4(b, 8), dr7 = O4(b, 0x18);
                if (dr7 != 0x55) continue;
                if (dr0 != qip32 && dr0 != fwAdr && dr0 != sitAdr && dr0 != qsiAdr) continue;
                var sifir = new byte[0x18];
                WP(ptr + 4, sifir);
                return;
            }
        }
            catch { }
    }
    static uint pid_;
    static ulong qip64, fwAdr, sitAdr, qsiAdr;
    static uint qip32 = 0;
    static ulong qipRef64 = 0;
    static HashSet<uint> drVerildi = new HashSet<uint>();
    static DateTime t0 = DateTime.UtcNow;
    static int evtN = 0;
    static uint anaTid = 0;
    static bool unpacked = false, drBekliyor = false, ilk = true;
    static DateTime unpackAn = DateTime.UtcNow;
    static int fwHit = 0, qip7 = 0, qip1E = 0, qip1F = 0, sit11 = 0, qsi23 = 0, cookie = 0, letThrough = 0, excPass = 0;
    static uint sonKod = 0;
    static System.IO.StreamWriter lw;

    static void L(string s)
    {
        try { lw.WriteLine("[{0,7:F2}] {1}", (DateTime.UtcNow - t0).TotalSeconds, s); lw.Flush(); } catch { }
        Console.WriteLine(s);
    }
    static void B4(byte[] b, int o, uint v) { b[o] = (byte)v; b[o + 1] = (byte)(v >> 8); b[o + 2] = (byte)(v >> 16); b[o + 3] = (byte)(v >> 24); }
    static void B8(byte[] b, int o, ulong v) { for (int i = 0; i < 8; i++) b[o + i] = (byte)(v >> (8 * i)); }
    static uint O4(byte[] b, int o) { return (uint)(b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)); }
    static ulong O8(byte[] b, int o) { ulong v = 0; for (int i = 7; i >= 0; i--) v = (v << 8) | b[o + i]; return v; }
    static bool RP(long a, byte[] b) { IntPtr r; return ReadProcessMemory(hProc, a, b, (UIntPtr)b.Length, out r); }
    static bool WP(long a, byte[] b) { IntPtr w; return WriteProcessMemory(hProc, a, b, (UIntPtr)b.Length, out w); }
    static uint R32(long a) { var b = new byte[4]; RP(a, b); return O4(b, 0); }
    static bool W32(long a, uint v) { var b = new byte[4]; B4(b, 0, v); return WP(a, b); }

    // ---- hedef surecinde 32-bit modul tabani + export coz ----
    static long ModTaban(string aranan)
    {
        IntPtr peb32;
        if (NtQueryW64(hProc, 26, out peb32, 8, IntPtr.Zero) != 0 || peb32 == IntPtr.Zero) return 0;
        long ldr = R32(peb32.ToInt64() + 0x0C);
        if (ldr == 0) return 0;
        long cur = R32(ldr + 0x0C);
        for (int i = 0; i < 12 && cur != 0 && cur != (ldr + 0x0C); i++)
        {
            var kay = new byte[0x38];
            if (!RP(cur, kay)) break;
            long dtaban = BitConverter.ToInt32(kay, 0x18);
            long adBuf = BitConverter.ToInt32(kay, 0x30);
            ushort adLen = BitConverter.ToUInt16(kay, 0x2C);
            if (dtaban > 0 && adBuf > 0 && adLen > 0 && adLen < 128)
            {
                var u = new byte[adLen];
                RP(adBuf, u);
                if (Encoding.Unicode.GetString(u).ToLower().Contains(aranan)) return dtaban;
            }
            cur = BitConverter.ToInt32(kay, 0);
        }
        return 0;
    }

    static uint ExportAdr(long mod, string fonk)
    {
        var h = new byte[0x1000];
        if (!RP(mod, h)) return 0;
        int pe = BitConverter.ToInt32(h, 0x3C);
        int expRva = BitConverter.ToInt32(h, pe + 0x78);
        if (expRva == 0) return 0;
        var ex = new byte[40];
        if (!RP(mod + expRva, ex)) return 0;
        uint nAd = BitConverter.ToUInt32(ex, 0x18), tAd = BitConverter.ToUInt32(ex, 0x20), tOrd = BitConverter.ToUInt32(ex, 0x24);
        uint fonkTab = BitConverter.ToUInt32(ex, 0x1C);
        var adlar = new byte[(int)nAd * 4];
        if (!RP(mod + tAd, adlar)) return 0;
        var ordl = new byte[(int)nAd * 2];
        if (!RP(mod + tOrd, ordl)) return 0;
        for (uint i = 0; i < nAd; i++)
        {
            uint nrva = BitConverter.ToUInt32(adlar, (int)(i * 4));
            var nm = new byte[64];
            RP(mod + nrva, nm);
            int z = Array.IndexOf(nm, (byte)0); if (z <= 0) continue;
            if (Encoding.ASCII.GetString(nm, 0, z) == fonk)
            {
                uint ordr = BitConverter.ToUInt16(ordl, (int)(i * 2));
                return (uint)(mod + R32(mod + fonkTab + ordr * 4));
            }
        }
        return 0;
    }

    static void KorumaKur()
    {
        long k32 = ModTaban("kernel32");
        long ntd = ModTaban("ntdll");
        fwAdr = k32 != 0 ? ExportAdr(k32, "GetSystemFirmwareTable") : 0;
        sitAdr = ntd != 0 ? ExportAdr(ntd, "NtSetInformationThread") : 0;
        qsiAdr = ntd != 0 ? ExportAdr(ntd, "NtQuerySystemInformation") : 0;
        qip32 = ntd != 0 ? ExportAdr(ntd, "NtQueryInformationProcess") : 0;
        // 64-bit ntdll (heaven's gate): bizim surecteki adres hedefte de gecerli (ayni oturum ASLR)
        IntPtr nt64 = GetModuleHandleA("ntdll");
        IntPtr p = nt64 != IntPtr.Zero ? GetProcAddress(nt64, "NtQueryInformationProcess") : IntPtr.Zero;
        qip64 = p != IntPtr.Zero ? (ulong)p.ToInt64() : 0;
        // V528: DR0=qip32 (cookie firtinasi + port bataryasi), qip64 REFERANS olarak kalir
        qipRef64 = qip64;
        L(string.Format("koruma: qip64=0x{0:x} fw=0x{1:x} sit=0x{2:x} qsi=0x{3:x}", qip64, fwAdr, sitAdr, qsiAdr));
        // stub dökümü (WOW64 geçiş deseni + SSN) - kapı (gate) kurulumu için
        if (ntd != 0)
        {
            foreach (string fn in new string[] { "NtQueryInformationProcess", "NtSetInformationThread", "NtQuerySystemInformation", "NtQueryInformationThread" })
            {
                uint a = ExportAdr(ntd, fn);
                if (a == 0) continue;
                var sb = new byte[24];
                RP(a, sb);
                L("[stub] " + fn + " @0x" + a.ToString("x") + ": " + BitConverter.ToString(sb).Replace("-", ""));
            }
        }
    }

    // NATIVE 64-bit CONTEXT uzerinden DR kurulumu (tek gercek DR kaydi, iki mod icin)
    static bool DrA(uint tid, bool loglu)
    {
        IntPtr th = OpenThread(0x1F03FF, false, tid);
        if (th == IntPtr.Zero) return false;
        var c = new byte[CTXBOY];
        B4(c, N_FL, (uint)FLGD);
        bool ok = false;
        if (GetCtx(th, c))
        {
            B8(c, N_DR0, qip32);   // V528: qip32 ana gözcü
            B8(c, N_DR1, fwAdr);
            B8(c, N_DR2, sitAdr);
            B8(c, N_DR3, qsiAdr);
            B4(c, N_DR7, 0x55);
            ok = SetCtx(th, c);
            if (!ok && loglu) L("  SetThreadContext HATA " + Marshal.GetLastWin32Error());
        }
        else if (loglu) L("  GetThreadContext HATA " + Marshal.GetLastWin32Error());
        if (ok) drVerildi.Add(tid);
        else if (loglu) L("  DR kurulumu GECERSIZ tid=" + tid);
        CloseHandle(th);
        return ok;
    }
    static void DrA(uint tid) { DrA(tid, false); }

    static void DrTemizle()
    {
        foreach (uint t in drVerildi)
        {
            IntPtr th = OpenThread(0x1F03FF, false, t);
            if (th == IntPtr.Zero) continue;
            var c = new byte[CTXBOY];
            B4(c, N_FL, (uint)FLGD);
            if (GetCtx(th, c))
            {
                for (int i = 0; i < 0x30; i += 8) B8(c, N_DR0 + i, 0);
                B4(c, N_DR7, 0);
                SetCtx(th, c);
            }
            CloseHandle(th);
        }
        L("DR'ler temizlendi (" + drVerildi.Count + " thread)");
    }

    static void PEBGizle()
    {
        IntPtr peb32;
        if (NtQueryW64(hProc, 26, out peb32, 8, IntPtr.Zero) == 0 && peb32 != IntPtr.Zero)
        {
            WP(peb32.ToInt64() + 2, new byte[1]);
            WP(peb32.ToInt64() + 0x68, new byte[4]);
            L("WOW64 PEB @" + peb32.ToString("X") + " gizlendi");
        }
    }

    // 32-bit stdcall geri-sarma (native ctx alt-32'leri uzerinden)
    static void GeriSar32(byte[] c, uint status, uint retBayt)
    {
        uint sp = O4(c, N_RSP);
        uint ret = R32(sp);
        B4(c, N_RAX, status);
        B4(c, N_RSP, sp + 4 + retBayt);
        B4(c, N_RIP, ret);
    }
    // 64-bit geri-sarma: [RSP]->RIP, RSP+=8, RAX=status
    static void GeriSar64(byte[] c, ulong status)
    {
        var rb = new byte[8];
        RP((long)O8(c, N_RSP), rb);
        B8(c, N_RIP, O8(rb, 0));
        B8(c, N_RSP, O8(c, N_RSP) + 8);
        B8(c, N_RAX, status);
    }

    public static int Kos(string exe, int bekleSn)
    {
        lw = new System.IO.StreamWriter(@"C:\Users\Admib\Desktop\mobware_mt2\v527_kosu.log", false);
        lw.AutoFlush = true;
        var si = new STARTUPINFO { cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO)) };
        PROCESS_INFORMATION pi;
        L("v527 KOZFULL-32v2 (native-ctx): " + exe);
        byte[] ortamB = Encoding.ASCII.GetBytes("_NO_DEBUG_HEAP=1\0\0\0");
        IntPtr ortamP = Marshal.AllocHGlobal(ortamB.Length);
        Marshal.Copy(ortamB, 0, ortamP, ortamB.Length);
        if (!CreateProcessW(null, "\"" + exe + "\"", IntPtr.Zero, IntPtr.Zero, false, 0x2, ortamP, System.IO.Path.GetDirectoryName(exe), ref si, out pi))
        { L("CreateProcess HATA " + Marshal.GetLastWin32Error()); lw.Close(); return 1; }
        hProc = pi.hProcess;
        pid_ = pi.dwProcessId;
        DebugSetProcessKillOnExit(false);
        L("pid=" + pid_);
        anaTid = pi.dwThreadId;

        var ev = new byte[176];
        bool cik = false;
        int sonIz = 0;
        while (!cik)
        {
            if (!WaitForDebugEvent(ev, 2000))
            {
                int sn = (int)(DateTime.UtcNow - t0).TotalSeconds;
                if (sn > sonIz + 5)
                {
                    sonIz = sn;
                    uint t1 = R32(0x401000);
                    if (!unpacked && t1 != 0) { unpacked = true; unpackAn = DateTime.UtcNow; L("*** UNPACK! .text@0x401000 = " + t1.ToString("x8")); }
                    L(string.Format("[izle t+{0}s] .text={1:x8} unpack={2} fw={3} qip7={4} qip1E={5} qip1F={6} cookie={7} sit11={8} qsi23={9} let={10} exc={11} evtN={12} sonKod={13}",
                        sn, t1, unpacked, fwHit, qip7, qip1E, qip1F, cookie, sit11, qsi23, letThrough, excPass, evtN, sonKod));
                }
                if (unpacked && (DateTime.UtcNow - unpackAn).TotalSeconds > 30) { L("unpack+30s - ayrlma"); break; }
                if ((DateTime.UtcNow - t0).TotalSeconds > bekleSn) { L("sure bitti - ayrlma"); break; }
                continue;
            }
            uint kod = BitConverter.ToUInt32(ev, 0);
            uint pid = BitConverter.ToUInt32(ev, 4), tid = BitConverter.ToUInt32(ev, 8);
            sonKod = kod;
            if (evtN < 6) L("EVT#" + evtN + " kod=" + kod + " tid=" + tid);
            evtN++;
            if (evtN % 500 == 0)
            {
                uint t1 = R32(0x401000);
                L(string.Format("[olay {0}] kod={1} .text={2:x8} fw={3} qip7={4} qip1E={5} qip1F={6} cookie={7} sit11={8} qsi23={9} let={10} exc={11}",
                    evtN, kod, t1, fwHit, qip7, qip1E, qip1F, cookie, sit11, qsi23, letThrough, excPass));
                if (!unpacked && t1 != 0) { unpacked = true; unpackAn = DateTime.UtcNow; L("*** UNPACK! .text@0x401000 = " + t1.ToString("x8")); }
            }
            if (drBekliyor) { drBekliyor = false; L("[ertelenmis DR kurulumu] tid=" + tid); DrA(tid, true); L("[ertelenmis DR kurulumu BITTI]"); }
            uint durum = DBG_CONTINUE;

            if (kod == 1)  // EXCEPTION
            {
                uint exk = BitConverter.ToUInt32(ev, 16);
                long adrs = BitConverter.ToInt32(ev, 32);
                if (ilk && (exk == 0x80000003 || exk == 0x4000001F))
                {
                    IntPtr peb32x;
                    NtQueryW64(hProc, 26, out peb32x, 8, IntPtr.Zero);
                    long ldrx = R32(peb32x.ToInt64() + 0x0C);
                    if (ldrx == 0) { L("BP-64 (Ldr=0) - 32-bit BP bekleniyor..."); }
                    else
                    {
                        ilk = false;
                        L("32-BIT BASLANGIC BP - KURULUM");
                        PEBGizle();
                        KorumaKur();
                        drBekliyor = true;
                        L("kurulum tamam - DR ertelendi");
                    }
                    durum = DBG_CONTINUE;
                }
                else if (exk == 0x4000001F) durum = DBG_CONTINUE;   // WX86 bilgi olayi
                else if (exk == 0x80000004 || exk == 0x4000001E)    // DR / TF isabetleri
                {
                    IntPtr th = OpenThread(0x1F03FF, false, tid);
                    var c = new byte[CTXBOY];
                    B4(c, N_FL, (uint)FLGD);
                    GetCtx(th, c);
                    IstisnaCtxDrGizle(O4(c, N_RSP));   // her DR/TF olayinda: pushed CONTEXT'teki DR'leri sifirla (#12)
                    ulong rip = O8(c, N_RIP);
                    uint eip32 = (uint)rip;
                    if (qip32 != 0 && eip32 == qip32)       // ===== 32-BIT: NtQueryInformationProcess (batarya) =====
                    {
                        uint sp = O4(c, N_RSP);
                        uint h = R32(sp + 4), cls = R32(sp + 8), buf = R32(sp + 12);
                        if (cls == 7) { W32(buf, 0); GeriSar32(c, 0, 0x14); qip7++; if (qip7 <= 3) L("*** QIP DebugPort -> 0 (sbt." + qip7 + ")"); }
                        else if (cls == 0x1E) { W32(buf, 0); GeriSar32(c, 0xC0000353, 0x14); qip1E++; if (qip1E <= 3) L("*** QIP DebugObjectHandle -> PORT_NOT_SET"); }
                        else if (cls == 0x1F) { W32(buf, 1); GeriSar32(c, 0, 0x14); qip1F++; if (qip1F <= 3) L("*** QIP DebugFlags -> 1"); }
                        else if (cls == 0x1A) { W32(buf, 0x2A7D3E4F); GeriSar32(c, 0, 0x14); cookie++; if (cookie <= 6 || cookie % 5000 == 0) L("*** QIP ProcessCookie sahte (toplam " + cookie + ")"); }
                        else if ((buf & 3) != 0) { GeriSar32(c, 0x80000002, 0x14); if (excPass < 5) L("*** QIP misaligned -> 0x80000002"); }
                        else { durum = DBG_NOT; }   // taninmayan sinif: hedefin SEH'ine (TF dansi YOK)
                        if (durum != DBG_NOT) SetCtx(th, c);
                    }
                    else if (fwAdr != 0 && eip32 == fwAdr)   // ===== 32-BIT: GetSystemFirmwareTable =====
                    {
                        GeriSar32(c, 0, 0x10);
                        SetCtx(th, c);
                        fwHit++;
                        if (fwHit <= 3) L("*** FIRMWARE -> 0 (sbt." + fwHit + ")");
                    }
                    else if (sitAdr != 0 && eip32 == sitAdr) // ===== 32-BIT: NtSetInformationThread =====
                    {
                        uint sp = O4(c, N_RSP);
                        uint cls = R32(sp + 8);
                        if (cls == 0x11) { GeriSar32(c, 0, 0x10); sit11++; if (sit11 <= 3) L("*** SIT ThreadHide -> yutuldu"); }
                        else durum = DBG_NOT;
                        SetCtx(th, c);
                    }
                    else if (qsiAdr != 0 && eip32 == qsiAdr) // ===== 32-BIT: NtQuerySystemInformation =====
                    {
                        uint sp = O4(c, N_RSP);
                        uint cls = R32(sp + 4), buf = R32(sp + 8);
                        if (cls == 0x23)
                        {
                            var w = new byte[2] { 0x00, 0x01 };
                            WP(buf, w);
                            GeriSar32(c, 0, 0x10);
                            qsi23++;
                            if (qsi23 <= 3) L("*** QSI KdDebuggerInfo -> 0x100");
                        }
                        else durum = DBG_NOT;
                        SetCtx(th, c);
                    }
                    else durum = DBG_NOT;   // hedefin kendi TF/DR istisnasi (TF-atlatma dansi KALDIRILDI - cookie sahtesi onu gordu)
                    CloseHandle(th);
                }
                else
                {
                    // VMP'ın sondan gelisen istisnaları: pushed CONTEXT'teki DR'leri gizle (kontrol #12) + hedefe
                    IntPtr th = OpenThread(0x1F03FF, false, tid);
                    var c = new byte[CTXBOY];
                    B4(c, N_FL, (uint)FLG);
                    if (GetCtx(th, c)) IstisnaCtxDrGizle(O4(c, N_RSP));
                    CloseHandle(th);
                    durum = DBG_NOT;
                    excPass++;
                    if (excPass <= 8 || excPass % 100 == 0) L("istisna 0x" + exk.ToString("x") + " @" + adrs.ToString("X") + " -> hedefe (ctx-DR gizlendi)");
                }
            }
            else if (kod == 2) DrA(tid);          // CREATE_THREAD
            else if (kod == 3) { }
            else if (kod == 5) { L("surec cikis kod=" + BitConverter.ToInt32(ev, 20)); cik = true; }
            ContinueDebugEvent(pid, tid, durum);
            if (cik) break;
        }
        DrTemizle();
        try { DebugActiveProcessStop(pid_); L("debugger ayirildi - surec yasiyor (pid=" + pid_ + ")"); } catch (Exception e) { L("ayrlma hatasi: " + e.Message); }
        L(string.Format("OZET: unpack={0} fw={1} qip7={2} qip1E={3} qip1F={4} cookie={5} sit11={6} qsi23={7} let={8} exc={9}",
            unpacked, fwHit, qip7, qip1E, qip1F, cookie, sit11, qsi23, letThrough, excPass));
        try { lw.Close(); } catch { }
        return 0;
    }

    public static int Main(string[] a)
    {
        if (a.Length < 2) { Console.WriteLine("kullanim: v527 <exe> <bekle-sn>"); return 2; }
        return Kos(a[0], int.Parse(a[1]));
    }
}
"@

# C# kaynagi csc.exe ile derle (tam hata ciktisi icin)
$csYol = "$logu.cs"
$kaynak | Out-File $csYol -Encoding UTF8
$csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
& $csc /nologo /t:library /out:"$logu.dll" $csYol 2>&1 | Out-File "$logu.csc.err" -Encoding utf8
if ($LASTEXITCODE -ne 0) {
  "CSC HATA (kod $LASTEXITCODE):" | Out-File "$logu.err" -Encoding utf8
  Get-Content "$logu.csc.err" | Out-File "$logu.err" -Append -Encoding utf8
  exit 1
}
try { [Reflection.Assembly]::LoadFrom("$logu.dll") | Out-Null } catch { $_.Exception.Message | Out-File "$logu.err" -Encoding utf8; exit 1 }
$hedef = if ($args.Count -gt 0) { $args[0] } else { "C:\Users\Admib\Desktop\mobware_mt2\metin2-mobware-v3-loader.V525.exe" }
$bekle = if ($args.Count -gt 1) { [int]$args[1] } else { 300 }
[V527]::Kos($hedef, $bekle) | Out-Null
Write-Host "v527 bitti - log: $logu"
