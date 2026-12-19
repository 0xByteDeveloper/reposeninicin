# v501_kosu2 - battery yamalayici + loader stdout/stderr dosyaya
$kaynak = @"
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;

public static class V501K
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO { public uint cb; public string lpReserved; public string lpDesktop; public string lpTitle; public uint dwX; public uint dwY; public uint dwXSize; public uint dwYSize; public uint dwXCountChars; public uint dwYCountChars; public uint dwFillAttribute; public uint dwFlags; public ushort wShowWindow; public ushort cbReserved2; public IntPtr lpReserved2; public IntPtr hStdInput; public IntPtr hStdOutput; public IntPtr hStdError; }
    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess; public IntPtr hThread; public uint dwProcessId; public uint dwThreadId; }
    [StructLayout(LayoutKind.Sequential)]
    struct SECURITY_ATTRIBUTES { public int nLength; public IntPtr lpSecurityDescriptor; public int bInheritHandle; }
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
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr CreateFileW(string ad, uint erisim, uint paylas, ref SECURITY_ATTRIBUTES guv, uint olus, uint bayrak, IntPtr sablon);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool SetHandleInformation(IntPtr h, uint duz, uint deger);

    static IntPtr hProc;
    static uint pid;
    static int toplam = 0;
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

    static int Tarama()
    {
        int say = 0;
        IntPtr addr = IntPtr.Zero; MBI m = new MBI();
        while (VirtualQueryEx(hProc, addr, out m, (uint)Marshal.SizeOf(typeof(MBI))) && addr.ToInt64() < 0x7FFFFFFF)
        {
            IntPtr sonraki = (IntPtr)((long)m.BaseAddress + (long)m.RegionSize);
            addr = sonraki;
            if (m.State != 0x1000) continue;
            if (m.Protect != 0x20 && m.Protect != 0x40) continue;
            if (m.BaseAddress.ToInt64() < 0x400000 || sonraki.ToInt64() > 0x4A6000) continue;  // sadece loader imaji
            long rs = (long)m.RegionSize; if (rs > 0x2000000) continue;
            byte[] kutu = new byte[rs]; IntPtr ok;
            if (!ReadProcessMemory(hProc, m.BaseAddress, kutu, (UIntPtr)rs, out ok)) continue;
            Array.Resize(ref kutu, (int)ok);
            for (int i = 0; i + 2 <= kutu.Length; i++)
            {
                if (kutu[i] == 0x0F && kutu[i + 1] == 0xA2 && Batarya(kutu, i))
                {
                    byte[] yama = { 0x31, 0xC9, 0x90 };
                    if (WriteProcessMemory(hProc, (IntPtr)((long)m.BaseAddress + i), yama, (UIntPtr)3, out ok)) say++;
                }
            }
        }
        return say;
    }

    public static string Kos(string exe, string cwd, string logYolu)
    {
        SECURITY_ATTRIBUTES sa = new SECURITY_ATTRIBUTES();
        sa.nLength = Marshal.SizeOf(typeof(SECURITY_ATTRIBUTES)); sa.bInheritHandle = 1;
        IntPtr hOut = CreateFileW(logYolu, 0x40000000, 0x00000001, ref sa, 2 /*CREATE_ALWAYS*/, 0x80 /*NORMAL_ATTRIBUTES*/, IntPtr.Zero);
        IntPtr hErr = CreateFileW(logYolu + ".err", 0x40000000, 0x00000001, ref sa, 2, 0x80, IntPtr.Zero);
        SetHandleInformation(hOut, 1, 1);
        SetHandleInformation(hErr, 1, 1);
        STARTUPINFO si = new STARTUPINFO(); si.cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO));
        si.dwFlags = 0x100; si.hStdOutput = hOut; si.hStdError = hErr;
        PROCESS_INFORMATION pi;
        if (!CreateProcessW(exe, null, IntPtr.Zero, IntPtr.Zero, true, 0x4, IntPtr.Zero, cwd, ref si, out pi))
            return "CreateProcess HATA " + Marshal.GetLastWin32Error();
        hProc = pi.hProcess; pid = pi.dwProcessId;
        int ilk = Tarama();
        Thread t = new Thread(() => { while (true) { try { int y = Tarama(); if (y > 0) lock (kilit) { toplam += y; } } catch { } Thread.Sleep(25); } });
        t.IsBackground = true; t.Start();
        ResumeThread(pi.hThread);
        string rapor = "PID=" + pid + " ilkYama=" + ilk;
        return rapor;
    }
}
"@
$ErrorActionPreference = 'Continue'
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
$L = "$PCD\v501_kosu2.log"
"=== V501 KOSU2 $(Get-Date -Format 'HH:mm:ss') ===" | Set-Content -Encoding UTF8 $L
function Yaz($m) { "$(Get-Date -Format 'HH:mm:ss')  $m" | Add-Content -Encoding UTF8 $L }
try {
    Add-Type -TypeDefinition $kaynak -Language CSharp
    Yaz "kosu basliyor"
    $r = [V501K]::Kos("$PCD\metin2-mobware-v3-loader.exe", $PCD, "$PCD\v501_ldr.log")
    Yaz "SONUC: $r"
    Start-Sleep 120
    Yaz "120sn bitti - arka plan yamalayici artik kapaniyor"
} catch {
    Yaz ("HATA: " + $_.Exception.Message + " @ " + $_.InvocationInfo.ScriptLineNumber)
}
Yaz "=== KOSU2 BITTI ==="
