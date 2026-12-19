# v505_kosu — ORIJINAL loader + 3 mekanizmalı yama
# DERSLER: v502/v503: 0x3ba000-0x3e8afd = LZMA akis kaynagi (yamala = error 2).
#          TEMIZ koşu: unpack temiz, VM mesaji unpack SONRASI geliyor.
#          EP RVA=0x7bf6f1 → gercek stub bandi 0x7ba000-0x7c0000 (v502 taramadi!).
# MEKANIZMALAR:
#  A) suspended'de SADECE EP-stub bandi [0x7ba000,0x7c0000] (akış-2 0x7ba000'de biter — geometrik guvenli)
#  B) unpack-tamam sinyali: 3-nokta-nonzero (0x401000+0x440000+0x480000) VEYA exec-koruma@0x401000
#     → SuspendThread → TUM goruntu [0x1000,0x8a5000] yama → Resume (atomik, akış artik tükenmis)
#  C) devriye: tamam OLMAADAN [0x1000,0x300000] (text/rdata/data hedefi — daima güvenli) @10ms
#     tamamdan SONRA [0x1000,0x8a5000] @50ms (kuyruk mutasyonlarını yakalar)
#  + RVA listesi loglanır — hangi adreslere yama yapıldığı görünür.
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

public static class V505
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO { public uint cb; public string lpReserved; public string lpDesktop; public string lpTitle; public uint dwX; public uint dwY; public uint dwXSize; public uint dwYSize; public uint dwXCountChars; public uint dwYCountChars; public uint dwFillAttribute; public uint dwFlags; public ushort wShowWindow; public ushort cbReserved2; public IntPtr lpReserved2; public IntPtr hStdInput; public IntPtr hStdOutput; public IntPtr hStdError; }
    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess; public IntPtr hThread; public uint dwProcessId; public uint dwThreadId; }
    [StructLayout(LayoutKind.Sequential)]
    struct MBI { public IntPtr BaseAddress; public IntPtr AllocationBase; public uint AllocationProtect; public IntPtr RegionSize; public uint State; public uint Protect; public uint Type; }

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcessW(string app, string cmd, IntPtr pa, IntPtr ta, bool inh, uint flags, IntPtr env, string cwd, ref STARTUPINFO si, out PROCESS_INFORMATION pi);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool VirtualQueryEx(IntPtr h, IntPtr a, out MBI m, uint len);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, UIntPtr n, out IntPtr r);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool WriteProcessMemory(IntPtr h, IntPtr a, byte[] b, UIntPtr n, out IntPtr w);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern uint ResumeThread(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern uint SuspendThread(IntPtr h);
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
    static int toplamA = 0, toplamB = 0;
    static bool tamam = false;
    static List<long> rvaList = new List<long>();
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

    static int TarAra(long altRva, long ustRva)
    {
        int say = 0;
        IntPtr addr = IntPtr.Zero; MBI m = new MBI();
        while (VirtualQueryEx(hProc, addr, out m, (uint)Marshal.SizeOf(typeof(MBI))) && addr.ToInt64() < 0x7FFFFFFF)
        {
            IntPtr sonraki = (IntPtr)((long)m.BaseAddress + (long)m.RegionSize);
            addr = sonraki;
            if (m.State != 0x1000) continue;
            if (m.Protect != 0x20 && m.Protect != 0x40) continue;   // sadece exec
            long baz = (long)m.BaseAddress - 0x400000;
            if (baz >= ustRva || (baz + (long)m.RegionSize) <= altRva) continue;
            if ((long)m.BaseAddress < 0x400000) continue;
            long rs = (long)m.RegionSize; if (rs > 0x2000000) continue;
            byte[] kutu = new byte[rs]; IntPtr ok;
            if (!ReadProcessMemory(hProc, m.BaseAddress, kutu, (UIntPtr)rs, out ok)) continue;
            Array.Resize(ref kutu, (int)ok);
            for (int i = 0; i + 2 <= kutu.Length; i++)
            {
                if (kutu[i] == 0x0F && kutu[i + 1] == 0xA2 && Batarya(kutu, i))
                {
                    byte[] yama = { 0x31, 0xC9, 0x90 };
                    if (WriteProcessMemory(hProc, (IntPtr)((long)m.BaseAddress + i), yama, (UIntPtr)3, out ok))
                    { say++; lock (kilit) { rvaList.Add(baz + i); } }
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

    static string Harita()
    {
        StringBuilder sb = new StringBuilder();
        IntPtr addr = (IntPtr)0x400000; MBI m = new MBI();
        while ((long)addr < 0xCA5000 && VirtualQueryEx(hProc, addr, out m, (uint)Marshal.SizeOf(typeof(MBI))))
        {
            if (m.State == 0x1000 && (long)m.RegionSize <= 0x2000000)
                sb.Append(string.Format("[0x{0:x}+0x{1:x} pr={2:x}]", (long)addr - 0x400000, (long)m.RegionSize, m.Protect));
            addr = (IntPtr)((long)addr + (long)m.RegionSize);
        }
        return sb.ToString();
    }

    public static string Kos(string exe, string cwd)
    {
        STARTUPINFO si = new STARTUPINFO(); si.cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO));
        PROCESS_INFORMATION pi;
        if (!CreateProcessW(exe, null, IntPtr.Zero, IntPtr.Zero, false, 0x4, IntPtr.Zero, cwd, ref si, out pi))
            return "CreateProcess HATA " + Marshal.GetLastWin32Error();
        hProc = pi.hProcess; hThread = pi.hThread; pid = pi.dwProcessId;
        string harita = Harita();

        // FAZ A — SADECE EP-stub bandi [0x7ba000, 0x7c0000] (akis-2 0x7ba000'de biter)
        toplamA = TarAra(0x7ba000, 0x7c0000);

        ResumeThread(hThread);

        // FAZ B — unpack-tamam sinyali (3-nokta nonzero VEYA exec-koruma), 60 sn pencere
        string sinyal = "YOK"; bool acildi = false;
        MBI mm = new MBI();
        for (int i = 0; i < 60000 && !acildi; i++)
        {
            bool A = NonZero(0x401000) && NonZero(0x440000) && NonZero(0x480000);
            VirtualQueryEx(hProc, (IntPtr)0x401000, out mm, (uint)Marshal.SizeOf(typeof(MBI)));
            bool B = mm.State == 0x1000 && (mm.Protect == 0x20 || mm.Protect == 0x40) && NonZero(0x401000);
            if (A) { acildi = true; sinyal = "3nokta-nonzero"; }
            else if (B) { acildi = true; sinyal = "exec-koruma"; }
            Thread.Sleep(1);
        }
        if (acildi)
        {
            Thread.Sleep(100);
            SuspendThread(hThread);
            toplamB = TarAra(0x1000, 0x8a5000);   // akis tuketildi — tum goruntu guvenli
            ResumeThread(hThread);
            tamam = true;
        }
        // devriye: oncesi guvenli bant @10ms; sonrasi tum goruntu @50ms
        Thread t = new Thread(() => { while (true) { try { int y = tamam ? TarAra(0x1000, 0x8a5000) : TarAra(0x1000, 0x300000); if (y > 0) lock (kilit) { toplamB += y; } } catch { } Thread.Sleep(tamam ? 50 : 10); } });
        t.IsBackground = true; t.Start();
        return "PID=" + pid + " fazA=" + toplamA + " sinyal=" + sinyal + " fazB=" + toplamB + " harita=" + harita;
    }

    public static int Toplam() { lock (kilit) { return toplamA + toplamB; } }

    public static bool Yasiyor()
    {
        try { Process p = Process.GetProcessById((int)pid); return !p.HasExited; } catch { return false; }
    }

    public static string Rvalar()
    {
        lock (kilit)
        {
            if (rvaList.Count == 0) return "-";
            int bas = Math.Max(0, rvaList.Count - 100);
            var sb = new StringBuilder();
            for (int i = bas; i < rvaList.Count; i++) { if (sb.Length > 0) sb.Append(','); sb.Append("0x" + rvaList[i].ToString("x")); }
            return "(" + rvaList.Count + " adet) " + sb.ToString();
        }
    }

    public static string Pencereler()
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
}
"@
$ErrorActionPreference = 'Continue'
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
$L = "$PCD\v505_kosu.log"
"=== V505 KOSU $(Get-Date -Format 'HH:mm:ss') ===" | Set-Content -Encoding UTF8 $L
function Yaz($m) { "$(Get-Date -Format 'HH:mm:ss')  $m" | Add-Content -Encoding UTF8 $L }
try {
    Add-Type -TypeDefinition $kaynak -Language CSharp
    Yaz "kosu basliyor: EP-stub bant + unpack-sonrasi atomik yama"
    $r = [V505]::Kos("$PCD\metin2-mobware-v3-loader.exe", $PCD)
    Yaz "SONUC: $r"
    for ($i = 1; $i -le 14; $i++) {
        Start-Sleep 15
        $top = 0; $canli = $false; $penc = ""
        try { $top = [V505]::Toplam(); $canli = [V505]::Yasiyor(); $penc = [V505]::Pencereler() } catch {}
        Yaz ("t+" + ($i*15) + "sn toplamYama=" + $top + " canli=" + $canli + " penc=[" + $penc + "]")
        if (-not $canli) { break }
    }
    Yaz ("RVAlar: " + [V505]::Rvalar())
} catch {
    Yaz ("HATA: " + $_.Exception.Message + " @ " + $_.InvocationInfo.ScriptLineNumber)
}
Yaz "=== V505 BITTI ==="
