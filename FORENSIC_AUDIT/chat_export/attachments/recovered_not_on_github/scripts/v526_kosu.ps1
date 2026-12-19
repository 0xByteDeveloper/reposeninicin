# v526_kosu - KOZFULL-32: KozVM-394 + KozDbg-394 birlesik politikasi (eklenti disinda)
# Model: KozVM (cpuid kesme/firmware returnZero) + KozDbg (anti-debug fake tablosu)
#   github.com/ivanpotatoes/KozVM + KozDbg + KozCRC  ->  kendi aracim (HW-BP, kod bayta dokunma)
# HEDEF: V525.exe (cift-site CPUID kesik + disk-CRC tablosu yeniden kodlanmis)
# Donanim kesmeleri (4 slot, hepsi execute):
#   DR0 = kernel32!GetSystemFirmwareTable -> 0 dondur (KozVM 394: firmware tarayici)
#   DR1 = ntdll!NtQueryInformationProcess  -> DebugPort=0 / DebugObject=0+0xC0000353 / DebugFlags=1
#   DR2 = ntdll!NtSetInformationThread      -> ThreadHideFromDebugger yut (basari dondur, gerceklestirME)
#   DR3 = ntdll!NtQuerySystemInformation    -> SystemKernelDebuggerInformation=0x100
# Ek korumalar: PEB gizli + _NO_DEBUG_HEAP, istisna CONTEXT'lerinde DR0-7 sifirla,
#   taninmayan istisnalar hedefe (DBG_NOT), unpack izleme (.text@0x401000), temiz ayrlma.
# sbiedll.dll yok (dogal) - TitanHide aygiti yok (dogal) - KozVM 394 bataryasi tamam.

$logu = "C:\Users\Admib\Desktop\mobware_mt2\v526_kosu.log"
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;

public static class V526
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO { public uint cb; public string lpReserved, lpDesktop, lpTitle; public uint dwX, dwY, dwXSize, dwYSize, dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags; public ushort wShowWindow, cbReserved2; public IntPtr lpReserved2, hStdInput, hStdOutput, hStdError; }
    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess, hThread; public uint dwProcessId, dwThreadId; }
    [StructLayout(LayoutKind.Sequential)]
    struct PBI { public IntPtr r1; public IntPtr Peb; public IntPtr r2, r3, pid, r4; }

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
    static extern bool Wow64GetThreadContext(IntPtr t, byte[] ctx);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool Wow64SetThreadContext(IntPtr t, byte[] ctx);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr h);
    [DllImport("ntdll.dll", EntryPoint = "NtQueryInformationProcess")]
    static extern int NtQueryW64(IntPtr h, int c, out IntPtr outv, int l, IntPtr rl);
    [DllImport("kernel32.dll")]
    static extern bool DebugSetProcessKillOnExit(bool kill);
    [DllImport("kernel32.dll")]
    static extern bool DebugActiveProcessStop(uint pid);

    const uint DBG_CONTINUE = 0x00010002, DBG_NOT = 0x80010001;
    const uint CTX_TAM = 0x10000 | 1 | 2 | 0x10;
    const int O_FL = 0x00, O_DR0 = 0x04, O_DR1 = 0x08, O_DR2 = 0x0C, O_DR3 = 0x10, O_DR6 = 0x14, O_DR7 = 0x18;
    const int O_EAX = 0xB0, O_EBX = 0xA4, O_ECX = 0xAC, O_EDX = 0xA8, O_EIP = 0xB8, O_ESP = 0xC4;
    const int CTXBOY = 0x2D0;
    const uint DR7_4X = 0x00000055;   // 4 execute-BP (L0..L3)

    static IntPtr hProc;
    static uint pid_;
    static uint fwAdr, qipAdr, sitAdr, qsiAdr;
    static bool drBekliyor = false;
    static HashSet<uint> drVerildi = new HashSet<uint>();
    static DateTime t0 = DateTime.UtcNow;
    static int evtN = 0;
    static int adimN = 0;
    static void Adim(string s)
    {
        // sessiz firtina gozlemi: her 200. olayda ozet
    }
    static uint anaTid = 0;
    static bool unpacked = false;
    static DateTime unpackAn = DateTime.UtcNow;
    static int fwHit = 0, qip7 = 0, qip1E = 0, qip1F = 0, sit11 = 0, qsi23 = 0, letThrough = 0, excPass = 0, drCtxTemiz = 0, cookie = 0;
    static System.IO.StreamWriter lw;

    static void L(string s)
    {
        try { lw.WriteLine("[{0,7:F2}] {1}", (DateTime.UtcNow - t0).TotalSeconds, s); lw.Flush(); } catch { }
        Console.WriteLine(s);
    }
    static void B4(byte[] b, int o, uint v) { b[o] = (byte)v; b[o + 1] = (byte)(v >> 8); b[o + 2] = (byte)(v >> 16); b[o + 3] = (byte)(v >> 24); }
    static uint O4(byte[] b, int o) { return (uint)(b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)); }
    static bool RP(long a, byte[] b) { IntPtr r; return ReadProcessMemory(hProc, a, b, (UIntPtr)b.Length, out r); }
    static bool WP(long a, byte[] b) { IntPtr w; return WriteProcessMemory(hProc, a, b, (UIntPtr)b.Length, out w); }
    static uint R32(long a) { var b = new byte[4]; RP(a, b); return O4(b, 0); }
    static bool W32(long a, uint v) { var b = new byte[4]; B4(b, 0, v); return WP(a, b); }

    // ---- export coz: hedef surecinde (32-bit) modul tabanindan fonksiyon adresi ----
    static long ModTaban(string aranan)
    {
        IntPtr peb32;
        if (NtQueryW64(hProc, 26, out peb32, 8, IntPtr.Zero) != 0 || peb32 == IntPtr.Zero) return 0;
        long ldr = R32(peb32.ToInt64() + 0x0C);
        if (ldr == 0) return 0;
        long cur = R32(ldr + 0x0C);
        for (int i = 0; i < 10 && cur != 0 && cur != (ldr + 0x0C); i++)
        {
            var kay = new byte[0x38];
            if (!RP(cur, kay)) break;
            long dtaban = BitConverter.ToInt32(kay, 0x18);
            long adBuf = BitConverter.ToInt32(kay, 0x30);   // BaseDllName.Buffer (32-bit LDR: +0x30)
            ushort adLen = BitConverter.ToUInt16(kay, 0x2C);   // BaseDllName.Length (+0x2C)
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
        IntPtr peb32;
        NtQueryW64(hProc, 26, out peb32, 8, IntPtr.Zero);
        long peb = peb32.ToInt64();
        var t1 = new byte[8];
        bool r1 = RP(0x400000, t1);
        var pebB = new byte[0x80];
        bool r2 = RP(peb, pebB);
        L("[diag] RP(0x400000)=" + r1 + " = " + BitConverter.ToString(t1) + " | RP(peb@0x" + peb.ToString("x") + ")=" + r2);
        if (r2) L("[diag] PEB ilk 0x40: " + BitConverter.ToString(pebB, 0, 0x40));
        long ldr = r2 ? BitConverter.ToInt32(pebB, 0x0C) : 0;
        L("[diag] ldr=0x" + ldr.ToString("x"));
        if (ldr == 0) { L("[diag] LDR yok - koruma kurulamadi"); return; }
        long cur = R32(ldr + 0x0C);
        for (int i = 0; i < 8 && cur != 0 && cur != (ldr + 0x0C); i++)
        {
            var kay = new byte[0x38];
            if (!RP(cur, kay)) { L("[diag] kayit " + i + " okunamadi @0x" + cur.ToString("x")); break; }
            long dtaban = BitConverter.ToInt32(kay, 0x18);
            long adBuf = BitConverter.ToInt32(kay, 0x30);
            ushort adLen = BitConverter.ToUInt16(kay, 0x2C);
            string nm = "?";
            if (adBuf > 0 && adLen > 0 && adLen < 200)
            {
                var u = new byte[adLen];
                RP(adBuf, u);
                nm = Encoding.Unicode.GetString(u);
            }
            L("[diag] LDR#" + i + " base=0x" + dtaban.ToString("x") + " len=" + adLen + " buf=0x" + adBuf.ToString("x") + " nm=" + nm);
            cur = BitConverter.ToInt32(kay, 0);
        }
        long k32 = ModTaban("kernel32");
        long ntd = ModTaban("ntdll");
        fwAdr = k32 != 0 ? ExportAdr(k32, "GetSystemFirmwareTable") : 0;
        qipAdr = ntd != 0 ? ExportAdr(ntd, "NtQueryInformationProcess") : 0;
        sitAdr = ntd != 0 ? ExportAdr(ntd, "NtSetInformationThread") : 0;
        qsiAdr = ntd != 0 ? ExportAdr(ntd, "NtQuerySystemInformation") : 0;
        L(string.Format("koruma adresleri: fw=0x{0:x} qip=0x{1:x} sit=0x{2:x} qsi=0x{3:x} (k32=0x{4:x} ntd=0x{5:x})",
            fwAdr, qipAdr, sitAdr, qsiAdr, k32, ntd));
    }

    static bool DrA(uint tid, bool loglu)
    {
        IntPtr th = OpenThread(0x1F03FF, false, tid);
        if (th == IntPtr.Zero) return false;
        var c = new byte[CTXBOY];
        B4(c, O_FL, CTX_TAM);
        bool ok = false;
        if (Wow64GetThreadContext(th, c))
        {
            if (fwAdr != 0) B4(c, O_DR0, fwAdr);
            if (qipAdr != 0) B4(c, O_DR1, qipAdr);
            if (sitAdr != 0) B4(c, O_DR2, sitAdr);
            if (qsiAdr != 0) B4(c, O_DR3, qsiAdr);
            B4(c, O_DR7, DR7_4X);
            ok = Wow64SetThreadContext(th, c);
        }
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
            B4(c, O_FL, CTX_TAM);
            if (Wow64GetThreadContext(th, c))
            {
                B4(c, O_DR7, 0); B4(c, O_DR0, 0); B4(c, O_DR1, 0); B4(c, O_DR2, 0); B4(c, O_DR3, 0);
                Wow64SetThreadContext(th, c);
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
            L("WOW64 PEB @" + peb32.ToString("X") + " gizlendi (BeingDebugged=0, NtGlobalFlag=0)");
        }
    }

    // stdcall geri-sarma: EAX=status, ESP += retBayt, EIP = donus adresi
    static void GeriSar(byte[] c, uint status, uint retBayt)
    {
        uint sp = O4(c, O_ESP);
        uint ret = R32(sp);
        B4(c, O_EAX, status);
        B4(c, O_ESP, sp + 4 + retBayt);
        B4(c, O_EIP, ret);
    }

    // istisna CONTEXT'ini BUL ve DR0-7 sifirla (KozDbg: saved-context DR gizleme).
    // SIKI dogrulama: gercek istisna CONTEXT'i canli DR'lerin anlik kopyasidir
    // (DR7=0x55 ve Dr0=fwAdr bizim kurulumumuzun parmak izi) - yanlis eslesme imkansizi yakin.
    static void IstisnaCtxDrGizle(uint esp)
    {
        try
        {
            if (fwAdr == 0) return;   // kurulum yok -> DR gizlenecek sey de yok
            for (int aday = 0; aday < 4; aday++)
            {
                long ptr = R32(esp + aday * 4);
                if (ptr < 0x10000 || ptr > 0x7FFFFFFF) continue;
                var b = new byte[0x1C];
                if (!RP(ptr, b)) continue;
                uint flags = O4(b, 0);
                if ((flags & 0x10000) == 0 || (flags & ~0x1003Fu) != 0) continue;   // gecerli i386 CONTEXT bayraklari
                uint dr0 = O4(b, 4), dr7 = O4(b, 0x18);
                if (dr7 != DR7_4X) continue;                       // bizim parmak izimiz
                if (dr0 != fwAdr) continue;                          // canli kopya dogrulamasi
                var sifir = new byte[0x18];                          // Dr0..Dr7 (CONTEXT+4..+0x18)
                WP(ptr + 4, sifir);
                drCtxTemiz++;
                return;
            }
        }
        catch { }
    }

    public static int Kos(string exe, int bekleSn)
    {
        lw = new System.IO.StreamWriter(@"C:\Users\Admib\Desktop\mobware_mt2\v526_kosu.log", false);
        lw.AutoFlush = true;
        var si = new STARTUPINFO { cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO)) };
        PROCESS_INFORMATION pi;
        L("v526 KOZFULL-32: " + exe + "  (fw=DR0, QIP=DR1, SIT=DR2, QSI=DR3)");
        string ortam = "_NO_DEBUG_HEAP=1";
        byte[] ortamB = Encoding.ASCII.GetBytes(ortam + "\0\0\0");
        IntPtr ortamP = Marshal.AllocHGlobal(ortamB.Length);
        Marshal.Copy(ortamB, 0, ortamP, ortamB.Length);
        if (!CreateProcessW(null, "\"" + exe + "\"", IntPtr.Zero, IntPtr.Zero, false, 0x2, ortamP, System.IO.Path.GetDirectoryName(exe), ref si, out pi))
        { L("CreateProcess HATA " + Marshal.GetLastWin32Error()); lw.Close(); return 1; }
        hProc = pi.hProcess;
        pid_ = pi.dwProcessId;
        DebugSetProcessKillOnExit(false);
        L("pid=" + pid_ + " (ayrilista YASASIN)");
        anaTid = pi.dwThreadId;

        var ev = new byte[176];
        bool ilk = true, cik = false;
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
                    if (sn % 15 == 0)
                        L(string.Format("[izle t+{0}s] .text={1:x8} unpack={2} fw={3} qip7={4} qip1E={5} qip1F={6} sit11={7} qsi23={8} let={9} exc={10}",
                            sn, t1, unpacked, fwHit, qip7, qip1E, qip1F, sit11, qsi23, letThrough, excPass));
                }
                if (unpacked && (DateTime.UtcNow - unpackAn).TotalSeconds > 25)
                { L("unpack sonrasi 25s doldu - temiz ayrlma"); break; }
                if ((DateTime.UtcNow - t0).TotalSeconds > bekleSn) { L("sure bitti (" + bekleSn + "s) - ayrlma"); break; }
                continue;
            }
            uint kod = BitConverter.ToUInt32(ev, 0);
            uint pid = BitConverter.ToUInt32(ev, 4), tid = BitConverter.ToUInt32(ev, 8);
            if (evtN < 6) L("EVT#" + evtN + " kod=" + kod + " tid=" + tid);
            evtN++;
            if (evtN % 200 == 0)
            {
                uint t1 = R32(0x401000);
                L(string.Format("[olay {0}] kod={1} tid={2} .text={3:x8} fw={4} qip7={5} qip1E={6} qip1F={7} sit11={8} qsi23={9} cookie={10} let={11} exc={12}",
                    evtN, kod, tid, t1, fwHit, qip7, qip1E, qip1F, sit11, qsi23, cookie, letThrough, excPass));
                if (!unpacked && t1 != 0) { unpacked = true; unpackAn = DateTime.UtcNow; L("*** UNPACK! .text@0x401000 = " + t1.ToString("x8")); }
            }
            if (drBekliyor)
            {
                drBekliyor = false;
                L("[ertelenmis DR kurulumu] tid=" + tid);
                DrA(tid, true);
                L("[ertelenmis DR kurulumu BITTI]");
            }
            uint durum = DBG_CONTINUE;

            if (kod == 1)  // EXCEPTION_DEBUG_EVENT (dogru harita: 1=EXCEPTION)
            {
                uint exk = BitConverter.ToUInt32(ev, 16);      // ExceptionCode (64-bit cagiranda birlesim @16 hizali)
                long adrs = BitConverter.ToInt32(ev, 32);       // ExceptionAddress
                if (ilk && (exk == 0x80000003 || exk == 0x4000001F))   // 0x4000001F = STATUS_WX86_BREAKPOINT (32-bit baslangic BP)
                {
                    // WOW64: ilk BP 64-bit ntdll'den (32-bit Ldr yok), ikincisi ntdll32'den (Ldr hazir)
                    IntPtr peb32x;
                    NtQueryW64(hProc, 26, out peb32x, 8, IntPtr.Zero);
                    long ldrx = R32(peb32x.ToInt64() + 0x0C);
                    if (ldrx == 0)
                    {
                        L("BP-64 (Ldr=0 henuz) - 32-bit baslangic BP bekleniyor...");
                    }
                    else
                    {
                        ilk = false;
                        L("32-BIT BASLANGIC BP (Ldr=0x" + ldrx.ToString("x") + ") - KURULUM");
                        PEBGizle();
                        KorumaKur();
                        drBekliyor = true;   // DR kurulumunu sonraki olaya ertele (32-bit BP'de set kilitlenebiliyor)
                        L("kurulum tamam - DR kurulumu sonraki olaya ertelendi");
                    }
                    durum = DBG_CONTINUE;   // baslangic BP'leri islenmis sayilir
                }
                else if (exk == 0x4000001F) durum = DBG_CONTINUE;   // WX86 bilgi olayi: asla hedefe birakma
                else if (exk == 0x80000004 || exk == 0x4000001E)  // DR / TF (WOW64'da DR isabetleri 0x4000001E gelir!)
                {
                    IntPtr th = OpenThread(0x1F03FF, false, tid);
                    var c = new byte[CTXBOY];
                    B4(c, O_FL, CTX_TAM);
                    Adim("DR-isap GET oncesi tid=" + tid);
                    bool gOK = Wow64GetThreadContext(th, c);
                    Adim("DR-isap GET " + (gOK ? "OK" : "HATA"));
                    uint eip = O4(c, O_EIP), fl = O4(c, O_FL);
                    if (eip == fwAdr && fwAdr != 0)
                    {
                        GeriSar(c, 0, 0x10);   // 4 arg stdcall, EAX=0
                        Adim("fw fake SET oncesi");
                        Wow64SetThreadContext(th, c);
                        Adim("fw fake SET sonrasi");
                        fwHit++;
                        if (fwHit <= 3) L("*** FIRMWARE -> 0 (sbt." + fwHit + ")");
                    }
                    else if (eip == qipAdr && qipAdr != 0)
                    {
                        uint sp = O4(c, O_ESP);
                        uint h = R32(sp + 4), cls = R32(sp + 8), buf = R32(sp + 12);
                        if (letThrough < 6) L("[let qip] cls=0x" + cls.ToString("x") + " h=0x" + h.ToString("x") + " buf=0x" + buf.ToString("x"));
                        if (cls == 7) { W32(buf, 0); GeriSar(c, 0, 0x14); qip7++; if (qip7 <= 3) L("*** QIP DebugPort -> 0"); }
                        else if (cls == 0x1E) { W32(buf, 0); GeriSar(c, 0xC0000353, 0x14); qip1E++; if (qip1E <= 3) L("*** QIP DebugObjectHandle -> 0 / PORT_NOT_SET"); }
                        else if (cls == 0x1F) { W32(buf, 1); GeriSar(c, 0, 0x14); qip1F++; if (qip1F <= 3) L("*** QIP DebugFlags -> 1"); }
                        else if (cls == 0x1A)   // ProcessCookie: TF-dansi WOW64 gecisini bozar -> SAHTELE (basari + cookie)
                        {
                            W32(buf, 0x2A7D3E4F); GeriSar(c, 0, 0x14); cookie++;
                            if (cookie <= 3) L("*** QIP ProcessCookie -> 0x2A7D3E4F (sbt." + cookie + ")");
                        }
                        else
                        {
                            B4(c, O_FL, fl | 0x100);  // TF: gercek cagriyi tek-adim atlat
                            Wow64SetThreadContext(th, c);
                            letThrough++;
                        }
                    }
                    else if (eip == sitAdr && sitAdr != 0)
                    {
                        uint sp = O4(c, O_ESP);
                        uint cls = R32(sp + 8);
                        if (letThrough < 6) L("[let sit] cls=0x" + cls.ToString("x"));
                        if (cls == 0x11) { GeriSar(c, 0, 0x10); sit11++; if (sit11 <= 3) L("*** SIT ThreadHideFromDebugger -> yutuldu (basari)"); }
                        else { B4(c, O_FL, fl | 0x100); Wow64SetThreadContext(th, c); letThrough++; }
                    }
                    else if (eip == qsiAdr && qsiAdr != 0)
                    {
                        uint sp = O4(c, O_ESP);
                        uint cls = R32(sp + 4), buf = R32(sp + 8);
                        if (letThrough < 6) L("[let qsi] cls=0x" + cls.ToString("x") + " buf=0x" + buf.ToString("x"));
                        if (cls == 0x23)
                        {
                            var w = new byte[2] { 0x00, 0x01 };  // KdDebugger verisi (KozDbg politikasi)
                            WP(buf, w);
                            GeriSar(c, 0, 0x10);
                            qsi23++; if (qsi23 <= 3) L("*** QSI KernelDebuggerInfo -> 0x100");
                        }
                        else { B4(c, O_FL, fl | 0x100); Wow64SetThreadContext(th, c); letThrough++; }
                    }
                    else
                    {
                        // bizim TF atlatma-adimimiz mi? (EIP = BP+5 civari, TF set)
                        if ((fl & 0x100) != 0 && ((eip == fwAdr + 5) || (eip == qipAdr + 5) || (eip == sitAdr + 5) || (eip == qsiAdr + 5) ||
                            (eip > fwAdr && eip < fwAdr + 24) || (eip > qipAdr && eip < qipAdr + 24) || (eip > sitAdr && eip < sitAdr + 24) || (eip > qsiAdr && eip < qsiAdr + 24)))
                        {
                            B4(c, O_FL, fl & ~0x100u);  // TF temizle, devam
                            Wow64SetThreadContext(th, c);
                        }
                        else durum = DBG_NOT;  // hedefin kendi DR/TF istisnasi
                    }
                    CloseHandle(th);
                }
                else
                {
                    // taninmayan istisna: CONTEXT'teki DR'leri gizle + hedefe birak (KozDbg: teslimat)
                    IntPtr th = OpenThread(0x1F03FF, false, tid);
                    var c = new byte[CTXBOY];
                    B4(c, O_FL, CTX_TAM);
                    if (Wow64GetThreadContext(th, c)) IstisnaCtxDrGizle(O4(c, O_ESP));
                    CloseHandle(th);
                    durum = DBG_NOT;
                    excPass++;
                    if (excPass <= 8 || excPass % 50 == 0) L("istisna 0x" + exk.ToString("x") + " @" + adrs.ToString("X") + " -> hedefe (ctx-DR temiz " + drCtxTemiz + ")");
                }
            }
            else if (kod == 2) DrA(tid);          // CREATE_THREAD_DEBUG_EVENT
            else if (kod == 3) { /* CREATE_PROCESS: kurulum ilk istisnada (DLL'ler yuklendikten sonra) */ }
            else if (kod == 5) { L("surec cikis kod=" + BitConverter.ToInt32(ev, 20)); cik = true; }  // EXIT_PROCESS: dwExitCode (birlesim @16+4)
            else if (kod == 6) { /* LOAD_DLL */ }
            Adim("ContinueDebugEvent oncesi (kod=" + kod + ")");
            ContinueDebugEvent(pid, tid, durum);
            Adim("ContinueDebugEvent sonrasi");
            if (cik) break;
        }
        // temiz ayrlma: DR temizle + debugger'dan kop
        DrTemizle();
        try { DebugActiveProcessStop(pid_); L("debugger ayirildi - surec yasiyor (pid=" + pid_ + ")"); } catch (Exception e) { L("ayrlma hatasi: " + e.Message); }
        L(string.Format("OZET: unpack={0} fw={1} qip7={2} qip1E={3} qip1F={4} sit11={5} qsi23={6} cookie={7} let={8} exc={9} ctxDR={10}",
            unpacked, fwHit, qip7, qip1E, qip1F, sit11, qsi23, cookie, letThrough, excPass, drCtxTemiz));
        try { lw.Close(); } catch { }
        return 0;
    }

    public static int Main(string[] a)
    {
        if (a.Length < 2) { Console.WriteLine("kullanim: v526 <exe> <bekle-sn>"); return 2; }
        return Kos(a[0], int.Parse(a[1]));
    }
}
"@

# C# kaynagi csc.exe ile derle (Add-Type'in hata listesi bos kaliyor; csc tam satir verir)
$csYol = "$logu.cs"
$kaynak | Out-File $csYol -Encoding UTF8
$csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path $csc)) { $csc = (Get-ChildItem "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe" -ErrorAction SilentlyContinue).FullName }
& $csc /nologo /t:library /out:"$logu.dll" $csYol 2> "$logu.csc.err" | Out-Null
if ($LASTEXITCODE -ne 0) {
  "CSC HATA (kod $LASTEXITCODE):" | Out-File "$logu.err" -Encoding utf8
  Get-Content "$logu.csc.err" | Out-File "$logu.err" -Append -Encoding utf8
  exit 1
}
try { [Reflection.Assembly]::LoadFrom("$logu.dll") | Out-Null } catch { $_.Exception.Message | Out-File "$logu.err" -Encoding utf8; exit 1 }
$hedef = if ($args.Count -gt 0) { $args[0] } else { "C:\Users\Admib\Desktop\mobware_mt2\metin2-mobware-v3-loader.V525.exe" }
$bekle = if ($args.Count -gt 1) { [int]$args[1] } else { 200 }
[V526]::Kos($hedef, $bekle) | Out-Null
Write-Host "v526 bitti - log: $logu"
