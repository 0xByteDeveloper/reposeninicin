# v523_kosu - KOZVM-32 TEKNIGI (eklenti disinda) - PC PORTU
# Model: KozVM/src/plugin.cpp + cpuid_discovery.h (Ivan Kozlovsky, GPLv2)
# VMP 3.9.4 VM-kontrol CPUID'leri canli kosuda DR donanim kesmesiyle yakalanir,
# sonuclar degistirilir - KOD BAYTLARINA DOKUNULMAZ (VMP oz-butunlugu saglam).
# Noktalar (tezgahtaki canli-emulasyon kanitindan):
#   SITE1 = VA 0x007d164a (RVA 0x3d164a) - leaf-1  (0F A2 dosyada-sabit)
#   SITE2 = VA 0x00b1a33d (RVA 0x71a33d) - vendor 0x40000000 (0F A2 dosyada-sabit)
#   SITE3 = kernel32!GetSystemFirmwareTable - firmware tarayicisini gecersiz kil (0 dondur)
# Politika:
#   leaf-1  -> ECX bit31=0   ("hipervizor yok" - tezgahta KANITLANMIS gecen yol)
#   vendor  -> "Microsoft Hv" + max 0x40000003 (KozVM tam politikasi)
#   (cift guvenlik: iki VMP mantigina da uygun)

$logu = "C:\Users\Admib\Desktop\mobware_mt2\v523_kosu.log"
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;

public static class V523
{
    // ---- yapi/ham Win32 ----
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO { public uint cb; public string lpReserved, lpDesktop, lpTitle; public uint dwX, dwY, dwXSize, dwYSize, dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags; public ushort wShowWindow, cbReserved2; public IntPtr lpReserved2, hStdInput, hStdOutput, hStdError; }
    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess, hThread; public uint dwProcessId, dwThreadId; }
    [StructLayout(LayoutKind.Sequential)]
    struct PBI { public IntPtr r1; public IntPtr Peb; public IntPtr r2, r3, pid, r4; }
    [StructLayout(LayoutKind.Sequential)]
    struct MODBASE { public IntPtr h; }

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
    static extern bool GetThreadContext(IntPtr t, byte[] ctx);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool SetThreadContext(IntPtr t, byte[] ctx);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool Wow64GetThreadContext(IntPtr t, byte[] ctx);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool Wow64SetThreadContext(IntPtr t, byte[] ctx);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr h);
    [DllImport("ntdll.dll")]
    static extern int NtQueryInformationProcess(IntPtr h, int c, ref PBI b, int l, IntPtr rl);
    [DllImport("ntdll.dll", EntryPoint = "NtQueryInformationProcess")]
    static extern int NtQueryW64(IntPtr h, int c, out IntPtr outv, int l, IntPtr rl);
    [DllImport("kernel32.dll")]
    static extern bool DebugSetProcessKillOnExit(bool kill);
    [DllImport("kernel32.dll", CharSet = CharSet.Ansi)]
    static extern IntPtr GetProcAddress(IntPtr h, string n);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern int WaitForSingleObject(IntPtr h, int ms);

    const uint DBG_CONTINUE = 0x00010002, DBG_NOT = 0x80010001;
    const uint CTX_TAM = 0x10000 | 1 | 2 | 0x10;   // i386 + CONTROL + INTEGER + DEBUG

    // x86 CONTEXT ofsetleri (b1..b4)
    const int O_FL = 0x00, O_DR0 = 0x04, O_DR1 = 0x08, O_DR2 = 0x0C, O_DR3 = 0x10, O_DR6 = 0x14, O_DR7 = 0x18;
    const int O_EAX = 0xB0, O_EBX = 0xA4, O_ECX = 0xAC, O_EDX = 0xA8, O_EIP = 0xB8, O_ESP = 0xC4;
    const int CTXBOY = 0x2D0;

    static IntPtr hProc;
    static uint site1 = 0, site2 = 0, fwHit = 0, k3taban = 0, fwAdr = 0;
    static HashSet<uint> drVerildi = new HashSet<uint>();
    static bool drKapali = false;
    static DateTime t0 = DateTime.UtcNow;
    static int evtN = 0;
    static int sonEIPSn = 0;
    static uint anaTid = 0;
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

    static bool DrA(uint tid, bool loglu)
    {
        if (drKapali) return false;
        IntPtr th = OpenThread(0x1F03FF, false, tid);
        if (th == IntPtr.Zero) return false;
        var c = new byte[CTXBOY];
        B4(c, O_FL, CTX_TAM);
        bool ok = false;
        if (Wow64GetThreadContext(th, c))
        {
            B4(c, O_DR0, 0x007d164a);
            B4(c, O_DR1, 0x00b1a33d);
            if (fwAdr != 0) B4(c, O_DR2, fwAdr);
            B4(c, O_DR7, (uint)(0x3 | (fwAdr != 0 ? 0x4 : 0)));
            ok = Wow64SetThreadContext(th, c);
            if (ok)
            {
                var r = new byte[CTXBOY];
                B4(r, O_FL, CTX_TAM);
                if (Wow64GetThreadContext(th, r))
                {
                    uint dr7 = O4(r, O_DR7), dr0 = O4(r, O_DR0);
                    if (dr7 == 0 || dr0 != 0x007d164a) ok = false;
                    if (loglu) L("  DR kurulumu: geri-okuma DR0=0x" + dr0.ToString("x") + " DR7=0x" + dr7.ToString("x") + (ok ? " OK" : " GECERSIZ"));
                }
            }
        }
        if (ok) drVerildi.Add(tid);
        CloseHandle(th);
        return ok;
    }

    static void DrA(uint tid) { DrA(tid, false); }

    static void DrKapat(uint tid)
    {
        IntPtr th = OpenThread(0x1F03FF, false, tid);
        if (th == IntPtr.Zero) return;
        var c = new byte[CTXBOY];
        B4(c, O_FL, CTX_TAM);
        if (Wow64GetThreadContext(th, c))
        {
            B4(c, O_DR7, 0); B4(c, O_DR0, 0); B4(c, O_DR1, 0); B4(c, O_DR2, 0);
            Wow64SetThreadContext(th, c);
        }
        CloseHandle(th);
    }

    static void PEBGizle()
    {
        IntPtr peb32;
        if (NtQueryW64(hProc, 26 /*ProcessWow64Information*/, out peb32, 8, IntPtr.Zero) == 0 && peb32 != IntPtr.Zero)
        {
            WP(peb32.ToInt64() + 2, new byte[1]);          // BeingDebugged = 0
            WP(peb32.ToInt64() + 0x68, new byte[4]);      // NtGlobalFlag = 0
            L("WOW64 PEB @" + peb32.ToString("X") + " gizlendi");
        }
        else L("WOW64 PEB bulunamadi");
    }

    // kernel32 tabanini bul (hedef surecinde) ve GetSystemFirmwareTable adresini coz
    static void FwAdrCoz()
    {
        try
        {
            // ana modul tabanini PEB+8'den al, sonra zinciri tara
            IntPtr peb32;
            if (NtQueryW64(hProc, 26, out peb32, 8, IntPtr.Zero) != 0 || peb32 == IntPtr.Zero) return;
            byte[] p6 = new byte[4];
            if (!RP(peb32.ToInt64() + 0x0C, p6)) return;   // Ldr
            long ldr = BitConverter.ToInt32(p6, 0);
            // InLoadOrderModuleList: Ldr+0x0C(head) -> ilk kayit: ana modul, ikincisi genelde ntdll, ucuncusu kernel32
            byte[] e = new byte[4];
            if (!RP(ldr + 0x0C, e)) return;
            long cur = BitConverter.ToInt32(e, 0);
            string[] adAday = new string[3];
            long[] taban = new long[3];
            for (int i = 0; i < 3 && cur != 0 && cur != (ldr + 0x0C); i++)
            {
                taban[i] = -1;
                byte[] kay = new byte[0x38];
                if (!RP(cur, kay)) break;
                long dtaban = BitConverter.ToInt32(kay, 0x18);
                long adBuf = BitConverter.ToInt32(kay, 0x2C);   // BaseDllName.Buffer (+0x28 yapinin kendisi)
                ushort adLen = BitConverter.ToUInt16(kay, 0x28);
                if (dtaban > 0 && adBuf > 0 && adLen > 0 && adLen < 128)
                {
                    byte[] u = new byte[adLen];
                    RP(adBuf, u);
                    string nm = Encoding.Unicode.GetString(u).ToLower();
                    adAday[i] = nm; taban[i] = dtaban;
                }
                cur = BitConverter.ToInt32(kay, 0);
            }
            long k32 = 0;
            for (int i = 0; i < 3; i++) if (adAday[i] == "kernel32.dll") k32 = taban[i];
            if (k32 == 0) { L("kernel32 bulunamadi (ldr taramasi) - fw kesmesi atlandi"); return; }
            k3taban = (uint)k32;
            byte[] h = new byte[0x1000];
            if (!RP(k32, h)) return;
            int pe = BitConverter.ToInt32(h, 0x3C);
            int expRva = BitConverter.ToInt32(h, pe + 0x78);
            if (expRva == 0) return;
            byte[] ex = new byte[40];
            if (!RP(k32 + expRva, ex)) return;
            uint nAd = BitConverter.ToUInt32(ex, 0x18), tAd = BitConverter.ToUInt32(ex, 0x20), tOrd = BitConverter.ToUInt32(ex, 0x24);
            byte[] adlar = new byte[(int)nAd * 4];
            if (!RP(k32 + tAd, adlar)) return;
            byte[] ordl = new byte[(int)nAd * 2];
            if (!RP(k32 + tOrd, ordl)) return;
            uint fonkTab = BitConverter.ToUInt32(ex, 0x1C);
            for (uint i = 0; i < nAd; i++)
            {
                uint nrva = BitConverter.ToUInt32(adlar, (int)(i * 4));
                byte[] nm = new byte[48];
                RP(k32 + nrva, nm);
                int z = Array.IndexOf(nm, (byte)0); if (z <= 0) continue;
                if (Encoding.ASCII.GetString(nm, 0, z) == "GetSystemFirmwareTable")
                {
                    uint ordr = BitConverter.ToUInt16(ordl, (int)(i * 2));
                    byte[] ft = new byte[4];
                    RP(k32 + fonkTab + ordr * 4, ft);
                    fwAdr = (uint)(k32 + BitConverter.ToUInt32(ft, 0));
                    L("kernel32@" + k32.ToString("X") + " -> GetSystemFirmwareTable@" + fwAdr.ToString("X"));
                    return;
                }
            }
            L("GetSystemFirmwareTable export'u bulunamadi");
        }
        catch (Exception exn) { L("FwAdrCoz hata: " + exn.Message); }
    }

    public static int Kos(string exe, int bekleSn)
    {
        lw = new System.IO.StreamWriter(@"C:\Users\Admib\Desktop\mobware_mt2\v523_kosu.log", false);
        lw.AutoFlush = true;
        var si = new STARTUPINFO { cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO)) };
        PROCESS_INFORMATION pi;
        L("v523 KOZVM-32: " + exe + " (DR0=0x7d164a DR1=0xb1a33d, PEB gizli, firmware=0)");
        string ortam = "_NO_DEBUG_HEAP=1\0";
        byte[] ortamB = Encoding.ASCII.GetBytes(ortam + "\0");
        IntPtr ortamP = Marshal.AllocHGlobal(ortamB.Length);
        Marshal.Copy(ortamB, 0, ortamP, ortamB.Length);
        if (!CreateProcessW(null, "\"" + exe + "\"", IntPtr.Zero, IntPtr.Zero, false, 0x2, ortamP, System.IO.Path.GetDirectoryName(exe), ref si, out pi))
        { L("CreateProcess HATA " + Marshal.GetLastWin32Error()); lw.Close(); return 1; }
        hProc = pi.hProcess;
        DebugSetProcessKillOnExit(false);   // ayrimda loader YASASIN
        L("pid=" + pi.dwProcessId);
        anaTid = pi.dwThreadId;

        var ev = new byte[176];
        bool ilk = true, cik = false, drTemizlendi = false;
        DateTime sonKontrol = DateTime.UtcNow;
        int ret = 0;
        while (!cik)
        {
            if (!WaitForDebugEvent(ev, 2000))
            {
                if ((DateTime.UtcNow - t0).TotalSeconds > sonEIPSn + 5)
                {
                    sonEIPSn = (int)(DateTime.UtcNow - t0).TotalSeconds;
                    IntPtr th = OpenThread(0x1F03FF, false, anaTid);
                    if (th != IntPtr.Zero)
                    {
                        var c = new byte[CTXBOY];
                        B4(c, O_FL, CTX_TAM);
                        if (Wow64GetThreadContext(th, c))
                        {
                            uint eip = O4(c, O_EIP), esp = O4(c, O_ESP), eax = O4(c, O_EAX);
                            byte[] kb = new byte[12];
                            RP(eip, kb);
                            byte[] yigin = new byte[64];
                            RP(esp, yigin);
                            StringBuilder sb = new StringBuilder();
                            for (int yi = 0; yi < 16; yi++) sb.Append(BitConverter.ToUInt32(yigin, yi * 4).ToString("x8") + " ");
                            L("[EIP izle t+" + sonEIPSn + "s] EIP=0x" + eip.ToString("x8") + " ESP=0x" + esp.ToString("x") + " EAX=0x" + eax.ToString("x") + " kod=" + BitConverter.ToString(kb).Replace("-", ""));
                            L("   yigin: " + sb.ToString());
                            byte[] t1 = new byte[16];
                            RP(0x401000, t1);
                            byte[] t2 = new byte[16];
                            RP(0x007d164a, t2);
                            L("   .text@0x401000: " + BitConverter.ToString(t1).Replace("-", "") + " | site1@0x7d164a: " + BitConverter.ToString(t2).Replace("-", ""));
                        }
                        CloseHandle(th);
                    }
                }
                if ((DateTime.UtcNow - t0).TotalSeconds > bekleSn) { L("sure bitti (" + bekleSn + "s)"); break; }
                continue;
            }
            uint kod = BitConverter.ToUInt32(ev, 0);
            uint pid = BitConverter.ToUInt32(ev, 4), tid = BitConverter.ToUInt32(ev, 8);
            if (evtN < 6) L("EVT#" + evtN + " kod=" + kod + " pid=" + pid + " tid=" + tid + " bayt=" + BitConverter.ToString(ev, 0, 56).Replace("-", ""));
            evtN++;
            uint durum = DBG_CONTINUE;

            if (kod == 3) // EXCEPTION
            {
                uint exk = BitConverter.ToUInt32(ev, 16);
                long adrs = BitConverter.ToInt32(ev, 32);
                if (ilk)
                {
                    ilk = false;
                    L("ilk kesme (kod 0x" + exk.ToString("x") + " @" + adrs.ToString("X") + ") - PEB + DR kuruluyor");
                    PEBGizle();
                    FwAdrCoz();
                    DrA(tid, true);
                }
                else if (exk == 0x80000004) // SINGLE_STEP = DR kesmesi
                {
                    IntPtr th = OpenThread(0x1F03FF, false, tid);
                    var c = new byte[CTXBOY];
                    B4(c, O_FL, CTX_TAM);
                    Wow64GetThreadContext(th, c);
                    uint eip = O4(c, O_EIP), eax = O4(c, O_EAX), ecx = O4(c, O_ECX);
                    if (eip == 0x007d164a)
                    {
                        if (eax == 1) { B4(c, O_ECX, ecx & 0x7fffffff); site1++; }
                        B4(c, O_EIP, eip + 2);
                        Wow64SetThreadContext(th, c);
                        sonKontrol = DateTime.UtcNow;
                        L("*** SITE1 cpuid leaf=" + eax.ToString("x") + " ECX=" + ecx.ToString("x8") + " -> bit31=0");
                    }
                    else if (eip == 0x00b1a33d)
                    {
                        if (eax == 0x40000000)
                        {
                            B4(c, O_EAX, 0x40000003);
                            B4(c, O_EBX, 0x7263694d); B4(c, O_ECX, 0x666f736f); B4(c, O_EDX, 0x76482074);
                        }
                        B4(c, O_EIP, eip + 2);
                        Wow64SetThreadContext(th, c);
                        site2++;
                        sonKontrol = DateTime.UtcNow;
                        L("*** SITE2 cpuid vendor -> 'Microsoft Hv'");
                    }
                    else if (fwAdr != 0 && eip == fwAdr)
                    {
                        uint sp = O4(c, O_ESP);
                        byte[] rb = new byte[4];
                        RP(sp, rb);
                        B4(c, O_EAX, 0);
                        B4(c, O_ESP, sp + 4 + 0x10);   // stdcall 4 arg
                        B4(c, O_EIP, BitConverter.ToUInt32(rb, 0));
                        Wow64SetThreadContext(th, c);
                        fwHit++;
                        L("*** FIRMWARE GetSystemFirmwareTable -> 0 (sbt." + fwHit + ")");
                    }
                    else durum = DBG_NOT;   // VMP SEH halleder
                    CloseHandle(th);
                }
                else
                {
                    durum = DBG_NOT;
                    L("istisna 0x" + exk.ToString("x") + " @" + adrs.ToString("X") + " -> hedefe birakildi");
                }
            }
            else if (kod == 2) DrA(tid, evtN < 10);          // CREATE_THREAD
            else if (kod == 1 && !drKapali)                  // CREATE_PROCESS (32-bit dunya geldi)
            {
                if (DrA(tid, true)) L("  CREATE_PROCESS sonrasi DR yeniden kuruldu (tid=" + tid + ")");
            }
            else if (kod == 5) { L("surec cikis kod=" + BitConverter.ToInt32(ev, 16)); cik = true; }
            else if (kod == 6) { /* EXIT_THREAD */}
            ContinueDebugEvent(pid, tid, durum);
            // kontrol gectikten 5s sonra DR'leri kaldir (sonraki cpuid'ler gerceklessin)
            if (site1 >= 1 && site2 >= 1 && !drTemizlendi && (DateTime.UtcNow - sonKontrol).TotalSeconds > 5)
            {
                drTemizlendi = true;
                drKapali = true;
                foreach (uint t in drVerildi) DrKapat(t);
                L("- kontrol gecti: DR'ler kaldirildi (tam hiz) -");
            }
            if ((DateTime.UtcNow - t0).TotalSeconds > bekleSn) { L("bekleme suresi doldu - surec birakiyor"); break; }
        }
        L("ozet: site1=" + site1 + " site2=" + site2 + " firmware=" + fwHit);
        try { lw.Close(); } catch { }
        return ret;
    }

    public static int Main(string[] a)
    {
        if (a.Length < 2) { Console.WriteLine("kullanim: v523 <exe> <bekle-sn>"); return 2; }
        return Kos(a[0], int.Parse(a[1]));
    }
}
"@

try {
  Add-Type -TypeDefinition $kaynak -Language CSharp
} catch {
  $_.Exception.Message | Out-File "$logu.err" -Encoding utf8
  "COMPILE HATA" | Out-File "$logu.err" -Append -Encoding utf8
  exit 1
}
$hedef = if ($args.Count -gt 0) { $args[0] } else { "C:\Users\Admib\Desktop\mobware_mt2\metin2-mobware-v3-loader.exe" }
[V523]::Kos($hedef, 60) | Out-Null
Write-Host "v523 bitti - log: $logu"
