# v499_kosu.ps1 — V499 KOŞU MOTORU
# - metin2-mobware-v3-loader.VM499.exe (statik yamalı: 66 cpuid→xor ecx,ecx)
#   CREATE_SUSPENDED ile başlatılır; C# yamalayıcı, açılım sırasında beliren
#   YENİ çalıştırılabilir bölgelerdeki bataryaları (0F A2 + üçlü-kayıt deseni)
#   anında 31 C9'a çevirir (25 ms tarama ritmi).
# - Süreç, pencere, 'metin2-mobware-v3.dll' modül izlemesi log'a yazılır.
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

public static class V499
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO { public uint cb; public string lpReserved; public string lpDesktop; public string lpTitle; public uint dwX; public uint dwY; public uint dwXSize; public uint dwYSize; public uint dwXCountChars; public uint dwYCountChars; public uint dwFillAttribute; public uint dwFlags; public ushort wShowWindow; public ushort cbReserved2; public IntPtr lpReserved2; public IntPtr hStdInput; public IntPtr hStdOutput; public IntPtr hStdError; }
    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess; public IntPtr hThread; public uint dwProcessId; public uint dwThreadId; }
    [StructLayout(LayoutKind.Sequential)]
    struct MEMORY_BASIC_INFORMATION { public IntPtr BaseAddress; public IntPtr AllocationBase; public uint AllocationProtect; public IntPtr RegionSize; public uint State; public uint Protect; public uint Type; }
    [StructLayout(LayoutKind.Sequential)]
    struct MODULEINFO { public IntPtr lpBaseOfDll; public uint SizeOfImage; public IntPtr EntryPoint; }

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcessW(string app, string cmd, IntPtr pa, IntPtr ta, bool inh, uint flags, IntPtr env, string cwd, ref STARTUPINFO si, out PROCESS_INFORMATION pi);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool VirtualQueryEx(IntPtr h, IntPtr a, out MEMORY_BASIC_INFORMATION m, uint len);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, UIntPtr n, out IntPtr r);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool WriteProcessMemory(IntPtr h, IntPtr a, byte[] b, UIntPtr n, out IntPtr w);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern uint ResumeThread(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool EnumProcessModulesEx(IntPtr h, IntPtr[] m, uint cb, out uint needed, uint flag);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetModuleInformation(IntPtr h, IntPtr m, out MODULEINFO mi, uint cb);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern uint GetModuleFileNameExW(IntPtr h, IntPtr m, StringBuilder sb, uint size);
    [DllImport("user32.dll")]
    static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
    delegate bool EnumWindowsProc(IntPtr w, IntPtr l);
    [DllImport("user32.dll")]
    static extern uint GetWindowThreadProcessId(IntPtr w, out uint pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int GetWindowTextW(IntPtr w, StringBuilder sb, int n);
    [DllImport("user32.dll")]
    static extern bool IsWindowVisible(IntPtr w);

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

    static bool Atlanti(IntPtr a)  // sistem modülü mü? (exe + mobware DLL hariç hepsi atlanır)
    {
        IntPtr[] dizi = new IntPtr[512];
        uint gerek;
        if (!EnumProcessModulesEx(hProc, dizi, (uint)IntPtr.Size * 512, out gerek, 3)) return false;
        uint n = gerek / (uint)IntPtr.Size;
        for (uint i = 0; i < n && i < 512; i++)
        {
            if (dizi[i] == a) continue;
            MODULEINFO mi;
            if (GetModuleInformation(hProc, dizi[i], out mi, (uint)Marshal.SizeOf(typeof(MODULEINFO))))
                if ((long)a >= (long)mi.lpBaseOfDll && (long)a < (long)mi.lpBaseOfDll + mi.SizeOfImage)
                {
                    StringBuilder sb = new StringBuilder(300);
                    GetModuleFileNameExW(hProc, dizi[i], sb, 300);
                    string ad = sb.ToString().ToLower();
                    if (ad.Contains("mobware")) return false;   // mobware DLL taranır
                    return true;                                  // sistem modülü → atla
                }
        }
        return false;
    }

    static int Tarama()
    {
        int yama = 0;
        IntPtr a = IntPtr.Zero;
        MEMORY_BASIC_INFORMATION mbi;
        byte[] xor2 = new byte[] { 0x31, 0xC9 };
        uint mbiBoyut = (uint)Marshal.SizeOf(typeof(MEMORY_BASIC_INFORMATION));
        while (VirtualQueryEx(hProc, a, out mbi, mbiBoyut))
        {
            long boy = (long)mbi.RegionSize;
            bool exec = (mbi.Protect == 0x10 || mbi.Protect == 0x20 || mbi.Protect == 0x40 || mbi.Protect == 0x80);
            if (mbi.State == 0x1000 && exec && boy <= 0x2000000 && !Atlanti(mbi.BaseAddress))
            {
                byte[] buf = new byte[boy];
                IntPtr ok;
                if (ReadProcessMemory(hProc, mbi.BaseAddress, buf, (UIntPtr)(uint)boy, out ok))
                {
                    for (int p = 0; p + 66 < buf.Length; p++)
                        if (buf[p] == 0x0F && buf[p + 1] == 0xA2 && Batarya(buf, p))
                        {
                            IntPtr y;
                            if (WriteProcessMemory(hProc, (IntPtr)((long)mbi.BaseAddress + p), xor2, (UIntPtr)2, out y)) yama++;
                        }
                }
            }
            long sonraki = (long)mbi.BaseAddress + boy;
            if (sonraki <= (long)a) break;
            a = (IntPtr)sonraki;
        }
        return yama;
    }

    static void Dongu()
    {
        while (true)
        {
            try { int y = Tarama(); if (y > 0) lock (kilit) { toplam += y; } } catch { }
            Thread.Sleep(25);
        }
    }

    public static string Kos(string exe, string cwd)
    {
        STARTUPINFO si = new STARTUPINFO(); si.cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO));
        PROCESS_INFORMATION pi;
        if (!CreateProcessW(exe, null, IntPtr.Zero, IntPtr.Zero, false, 0x4 /*CREATE_SUSPENDED*/, IntPtr.Zero, cwd, ref si, out pi))
            return "CreateProcess HATA " + Marshal.GetLastWin32Error();
        hProc = pi.hProcess; pid = pi.dwProcessId;
        int ilk = Tarama();
        Thread t = new Thread(Dongu); t.IsBackground = true; t.Start();
        ResumeThread(pi.hThread);
        string rapor = "PID=" + pid + " ilkYama=" + ilk + " ";
        for (int s = 0; s < 300; s++)
        {
            Thread.Sleep(1000);
            bool oldu = false;
            try { Process p = Process.GetProcessById((int)pid); oldu = p.HasExited; } catch { oldu = true; }
            string dll = ModulIcinde("metin2-mobware-v3.dll") ? "DLL=YUKLENDI" : "DLL=yok";
            lock (kilit) { rapor += "|t" + s + " yama=" + toplam + " " + dll + " " + (oldu ? "OLDU" : "canli") + " pencere=[" + Pencereler() + "] "; }
            if (oldu) break;
        }
        return rapor;
    }

    static bool ModulIcinde(string ad)
    {
        IntPtr[] dizi = new IntPtr[512];
        uint gerek;
        if (!EnumProcessModulesEx(hProc, dizi, (uint)IntPtr.Size * 512, out gerek, 3)) return false;
        uint n = gerek / (uint)IntPtr.Size;
        for (uint i = 0; i < n && i < 512; i++)
        {
            StringBuilder sb = new StringBuilder(300);
            GetModuleFileNameExW(hProc, dizi[i], sb, 300);
            if (sb.ToString().ToLower().Contains(ad)) return true;
        }
        return false;
    }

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
}
"@
$ErrorActionPreference = 'Continue'
$LOG = Join-Path $PSScriptRoot 'v499_kosu.log'
"=== V499 KOSU $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Set-Content -Encoding UTF8 $LOG
function L($m) { "$(Get-Date -Format 'HH:mm:ss')  $m" | Add-Content -Encoding UTF8 $LOG }
try {
    Add-Type -TypeDefinition $kaynak -Language CSharp
    $exe = Join-Path $PSScriptRoot 'metin2-mobware-v3-loader.VM499.exe'
    L "kosu basliyor: $exe"
    $r = [V499]::Kos($exe, $PSScriptRoot)
    L "SONUC: $r"
} catch {
    L ("HATA: " + $_.Exception.Message + " @ " + $_.InvocationInfo.ScriptLineNumber)
}
L "=== V499 KOSU BITTI ==="
