# v513_kosu - BACKDOOR AVCISI: VMP'nin VMware 0x5658/'VXh' tespitini oldurme
# Kanit zinciri: tum cpuid'ler (EP bandi 3 + kuyruk 47 + tam 264+) olmesine ragmen VM diyalogu
#   h?l? cikiyor ? kontrol cpuid degil ? VMware BACKDOOR (port 0x5658, magic 'VXh' 0x564D5868,
#   'in eax,dx' = 0xED) - web kanitli VMProtect davranisi.
# Silah: 66 BA 58 56 (mov dx,0x5658) bul ? sonraki 64 baytta ED var ? ED'yi 90 (NOP)'la.
#   Backdoor calismaz ? ebx'e cevap yazilmaz ? kontrol "VM DEGIL" gorur ? gecer.
# Ayni taramalar: EP bandi pre-resume + sinyalde kuyruk + 1500ms'de tum VMP bolgesi.
# Devriye kuyruk @10ms + 5sn boyunca hizli mod.
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

public static class V513
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO { public uint cb; public string lpReserved; public string lpDesktop; public string lpTitle; public uint dwX; public uint dwY; public uint dwXSize; public uint dwYSize; public uint dwXCountChars; public uint dwYCountChars; public uint dwFillAttribute; public uint dwFlags; public ushort wShowWindow; public ushort cbReserved2; public IntPtr lpReserved2; public IntPtr hStdInput; public IntPtr hStdOutput; public IntPtr hStdError; }
    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess; public IntPtr hThread; public uint dwProcessId; public uint dwThreadId; }

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcessW(string app, string cmd, IntPtr pa, IntPtr ta, bool inh, uint flags, IntPtr env, string cwd, ref STARTUPINFO si, out PROCESS_INFORMATION pi);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, UIntPtr n, out IntPtr r);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool WriteProcessMemory(IntPtr h, IntPtr a, byte[] b, UIntPtr n, out IntPtr w);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern uint ResumeThread(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern uint SuspendThread(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool VirtualQueryEx(IntPtr h, IntPtr a, out MBI m, uint len);
    [StructLayout(LayoutKind.Sequential)]
    struct MBI { public IntPtr BaseAddress; public IntPtr AllocationBase; public uint AllocationProtect; public IntPtr RegionSize; public uint State; public uint Protect; public uint Type; }
    [DllImport("user32.dll")]
    static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
    delegate bool EnumWindowsProc(IntPtr w, IntPtr l);
    [DllImport("user32.dll")]
    static extern uint GetWindowThreadProcessId(IntPtr w, out uint pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int GetWindowTextW(IntPtr w, StringBuilder sb, int n);
    [DllImport("user32.dll")]
    static extern bool IsWindowVisible(IntPtr w);

    static IntPtr hProc, hThread;
    static uint pid;
    static int toplamA = 0, toplamIlk = 0, toplamDevriye = 0, toplamGec = 0, toplamBD = 0;
    static bool sinyalGordu = false;
    static long msTextIlk = -1, msSinyal = -1, msPencere = -1, msIlkYama = -1;
    static string ilkPencere = "";
    static List<long> rvaList = new List<long>();
    static List<long> bdRvaList = new List<long>();
    static object kilit = new object();

    static bool Batarya(byte[] b, int p)
    {
        int son = Math.Min(b.Length, p + 2 + 64);
        bool eax = false, ebx = false, ecx = false;
        for (int i = p + 2; i + 2 < son; i++)
        {
            if (b[i] == 0x89)
            {
                int m = b[i + 1] & 0xF8;
                if (m == 0x40 && b[i + 2] == 0x0C) eax = true;
                else if (m == 0x58 && b[i + 2] == 0x08) ebx = true;
                else if (m == 0x48 && b[i + 2] == 0x04) ecx = true;
            }
        }
        return eax && ebx && ecx;
    }

    // cpuid (0F A2) + backdoor (66 BA 58 56 ... ED) avcisi - tek gecisli
    static int Tara(long altRva, long ustRva, bool tum, bool bd)
    {
        int say = 0;
        IntPtr addr = IntPtr.Zero; MBI m = new MBI();
        while (VirtualQueryEx(hProc, addr, out m, (uint)Marshal.SizeOf(typeof(MBI))) && addr.ToInt64() < 0x7FFFFFFF)
        {
            long bolgeBaz = (long)m.BaseAddress - 0x400000;
            IntPtr sonraki = (IntPtr)((long)m.BaseAddress + (long)m.RegionSize);
            addr = sonraki;
            if (m.State != 0x1000) continue;
            if (m.Protect != 0x20 && m.Protect != 0x40) continue;
            if (bolgeBaz >= ustRva || (bolgeBaz + (long)m.RegionSize) <= altRva) continue;
            if ((long)m.BaseAddress < 0x400000) continue;
            long rs = (long)m.RegionSize; if (rs > 0x2000000) continue;
            long tBas = Math.Max(bolgeBaz, altRva);
            long tSon = Math.Min(bolgeBaz + rs, ustRva);
            if (tSon - tBas < 8) continue;
            byte[] kutu = new byte[tSon - tBas]; IntPtr ok;
            if (!ReadProcessMemory(hProc, (IntPtr)(0x400000 + tBas), kutu, (UIntPtr)(tSon - tBas), out ok)) continue;
            Array.Resize(ref kutu, (int)ok);
            for (int i = 0; i + 1 < kutu.Length; i++)
            {
                if (kutu[i] == 0x0F && kutu[i + 1] == 0xA2 && (tum || Batarya(kutu, i)))
                {
                    byte[] yama = { 0x31, 0xC9 };
                    if (WriteProcessMemory(hProc, (IntPtr)(0x400000 + tBas + i), yama, (UIntPtr)2, out ok))
                    { say++; lock (kilit) { rvaList.Add(tBas + i); } }
                }
                // BACKDOOR: mov dx,0x5658 (66 BA 58 56) ? 64 bayt icinde ED ? ED'yi NOP'la
                if (bd && i + 4 < kutu.Length && kutu[i] == 0x66 && kutu[i + 1] == 0xBA && kutu[i + 2] == 0x58 && kutu[i + 3] == 0x56)
                {
                    lock (kilit) { bdRvaList.Add(tBas + i); }
                    int son2 = Math.Min(kutu.Length, i + 4 + 64);
                    for (int j = i + 4; j < son2; j++)
                    {
                        if (kutu[j] == 0xED)
                        {
                            byte[] nop = { 0x90 };
                            if (WriteProcessMemory(hProc, (IntPtr)(0x400000 + tBas + j), nop, (UIntPtr)1, out ok))
                            { say++; lock (kilit) { toplamBD++; bdRvaList.Add(tBas + j); } }
                            break;
                        }
                    }
                }
            }
        }
        return say;
    }

    static bool NonZero(long rva)
    {
        byte[] b4 = new byte[4]; IntPtr ok;
        if (!ReadProcessMemory(hProc, (IntPtr)(0x400000 + rva), b4, (UIntPtr)4, out ok)) return false;
        return ok.ToInt64() == 4 && (b4[0] != 0 || b4[1] != 0);
    }

    static bool BolumNonZero(long[] noktalar)
    {
        foreach (long n in noktalar) if (NonZero(n)) return true;
        return false;
    }

    static long[] T = { 0x401000, 0x440000, 0x480000 };
    static long[] R = { 0x90000, 0x98000, 0xa0000 };
    static long[] D = { 0xb7000, 0xb8000 };

    static string Pencereler()
    {
        StringBuilder son = new StringBuilder();
        EnumWindows(delegate(IntPtr w, IntPtr l)
        {
            uint p;
            GetWindowThreadProcessId(w, out p);
            if (p == pid && IsWindowVisible(w))
            {
                StringBuilder sb = new StringBuilder(256);
                GetWindowTextW(w, sb, 256);
                string t = sb.ToString();
                if (t.Length > 0) { if (son.Length > 0) son.Append("; "); son.Append(t); }
            }
            return true;
        }, IntPtr.Zero);
        return son.ToString();
    }

    public static string Kos(string exe, string cwd)
    {
        STARTUPINFO si = new STARTUPINFO(); si.cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO));
        PROCESS_INFORMATION pi;
        if (!CreateProcessW(exe, null, IntPtr.Zero, IntPtr.Zero, false, 0x4, IntPtr.Zero, cwd, ref si, out pi))
            return "CreateProcess HATA " + Marshal.GetLastWin32Error();
        hProc = pi.hProcess; hThread = pi.hThread; pid = pi.dwProcessId;
        long t0 = DateTime.UtcNow.Ticks / 10000;

        // FAZ A - EP-stub bandi: kill-all cpuid + backdoor
        toplamA = Tara(0x7ba000, 0x7c0000, true, true);

        ResumeThread(hThread);

        // devriye: kuyruk [0x7c0000,0x894500] @10ms (ilk 5sn) sonra 50ms - cpuid+backdoor
        Thread dev = new Thread(() => { long bas = DateTime.UtcNow.Ticks / 10000; while (true) { try { if (sinyalGordu) { int c = Tara(0x7c0000, 0x894500, true, true); if (c > 0) lock (kilit) { toplamDevriye += c; } } } catch { } long gec = DateTime.UtcNow.Ticks / 10000 - bas; Thread.Sleep(gec < 5000 ? 10 : 50); } });
        dev.IsBackground = true; dev.Start();

        // poller: 5-nokta sinyal + pencere isareti (+1500ms pencere izleme)
        bool sinyal = false;
        for (int i = 0; i < 30000; i++)
        {
            if (msTextIlk < 0 && NonZero(0x401000)) msTextIlk = DateTime.UtcNow.Ticks / 10000 - t0;
            if (!sinyal && BolumNonZero(T) && BolumNonZero(R) && BolumNonZero(D))
            { sinyal = true; sinyalGordu = true; msSinyal = DateTime.UtcNow.Ticks / 10000 - t0; }
            if (msPencere < 0 && (i % 10) == 0)
            {
                string p = Pencereler();
                if (p.Length > 0) { msPencere = DateTime.UtcNow.Ticks / 10000 - t0; ilkPencere = p; }
            }
            if (sinyal && msSinyal > 0 && (DateTime.UtcNow.Ticks / 10000 - t0) > msSinyal + 1000) break;
            Thread.Sleep(2);
        }
        int fazIlk = 0, g1 = 0, g2 = 0;
        if (sinyal)
        {
            SuspendThread(hThread);
            fazIlk = Tara(0xb9000, 0x8a5000, true, true);    // ORTA bolge dahil (akista dikkat) - kill-all + backdoor
            ResumeThread(hThread);
            msIlkYama = DateTime.UtcNow.Ticks / 10000 - t0; toplamIlk = fazIlk;
            Thread.Sleep(500);
            SuspendThread(hThread);
            g1 = Tara(0xb9000, 0x8a5000, true, true);        // tum VMP bolgesi
            g2 = Tara(0x1000, 0xb9000, false, false);       // hedefler - batarya
            ResumeThread(hThread);
            lock (kilit) { toplamGec = g1 + g2; }
        }
        return "PID=" + pid + " fazA=" + toplamA + " msTextIlk=" + msTextIlk + " msSinyal=" + msSinyal
             + " msIlkYama=" + msIlkYama + " ilkYama=" + toplamIlk + " msPencere=" + msPencere
             + " ilkPenc=[" + ilkPencere + "] gecYama=" + toplamGec + " backdoorEd=" + toplamBD;
    }

    public static int Toplam() { lock (kilit) { return toplamA + toplamIlk + toplamDevriye + toplamGec; } }
    public static int Backdoor() { lock (kilit) { return toplamBD; } }

    public static bool Yasiyor()
    {
        try { Process p = Process.GetProcessById((int)pid); return !p.HasExited; } catch { return false; }
    }

    public static string Rvalar()
    {
        lock (kilit)
        {
            if (rvaList.Count == 0) return "-";
            int bas = Math.Max(0, rvaList.Count - 60);
            var sb = new StringBuilder();
            for (int i = bas; i < rvaList.Count; i++) { if (sb.Length > 0) sb.Append(','); sb.Append("0x" + rvaList[i].ToString("x")); }
            return "(" + rvaList.Count + " adet) " + sb.ToString();
        }
    }

    public static string BdRvalar()
    {
        lock (kilit)
        {
            if (bdRvaList.Count == 0) return "-";
            var sb = new StringBuilder();
            foreach (long r in bdRvaList) { if (sb.Length > 0) sb.Append(','); sb.Append("0x" + r.ToString("x")); }
            return "(" + bdRvaList.Count + " adet) " + sb.ToString();
        }
    }
}
"@
$ErrorActionPreference = 'Continue'
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
$L = "$PCD\v513_kosu.log"
"=== V513 KOSU $(Get-Date -Format 'HH:mm:ss') ===" | Set-Content -Encoding UTF8 $L
function Yaz($m) { "$(Get-Date -Format 'HH:mm:ss')  $m" | Add-Content -Encoding UTF8 $L }
try {
    Add-Type -TypeDefinition $kaynak -Language CSharp
    Yaz "kosu basliyor: 2-check avcisi - kuyruk devriyesi + sinyal+1000ms orta-bolge atomik yamasi"
    $r = [V513]::Kos("$PCD\metin2-mobware-v3-loader.exe", $PCD)
    Yaz "SONUC: $r"
    $oncekiPenc = ""
    for ($i = 1; $i -le 20; $i++) {
        Start-Sleep 15
        $top = 0; $canli = $false; $penc = ""; $bd = 0
        try { $top = [V513]::Toplam(); $canli = [V513]::Yasiyor(); $penc = [V513]::Pencereler(); $bd = [V513]::Backdoor() } catch {}
        if ($penc -ne $oncekiPenc) { Yaz ("t+" + ($i*15) + "sn PENCERE-DEGISIKLIGI: [" + $penc + "]"); $oncekiPenc = $penc }
        Yaz ("t+" + ($i*15) + "sn toplamYama=" + $top + " backdoor=" + $bd + " canli=" + $canli + " penc=[" + $penc + "]")
        if (-not $canli) { break }
    }
    Yaz ("RVAlar: " + [V513]::Rvalar())
    Yaz ("BD-RVAlar: " + [V513]::BdRvalar())
} catch {
    Yaz ("HATA: " + $_.Exception.Message + " @ " + $_.InvocationInfo.ScriptLineNumber)
}
Yaz "=== V513 BITTI ==="
