# v502_kosu — ORIJINAL loader + iki fazli dinamik batarya yamasi
# Faz A (suspended): stub-basi (RVA 0x3ba000-0x3e8afd) bataryalari yamala (LZMA akisina dokunmaz)
# Faz B (unpack sonrasi): tum goruntudeki bataryalari yamala (akis artik tuketilmis)
$kaynak = @"
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;

public static class V502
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
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr h);

    static IntPtr hProc, hThread;
    static uint pid;
    static int toplamA = 0, toplamB = 0;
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

    // altRva..ustRva arasindaki butun exec bolgelerde batarya yamala
    static int TarAra(long altRva, long ustRva)
    {
        int say = 0;
        IntPtr addr = IntPtr.Zero; MBI m = new MBI();
        while (VirtualQueryEx(hProc, addr, out m, (uint)Marshal.SizeOf(typeof(MBI))) && addr.ToInt64() < 0x7FFFFFFF)
        {
            IntPtr sonraki = (IntPtr)((long)m.BaseAddress + (long)m.RegionSize);
            addr = sonraki;
            if (m.State != 0x1000) continue;
            if (m.Protect != 0x20 && m.Protect != 0x40) continue;   // exec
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
                    if (WriteProcessMemory(hProc, (IntPtr)((long)m.BaseAddress + i), yama, (UIntPtr)3, out ok)) say++;
                }
            }
        }
        return say;
    }

    public static string Kos(string exe, string cwd)
    {
        STARTUPINFO si = new STARTUPINFO(); si.cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO));
        PROCESS_INFORMATION pi;
        if (!CreateProcessW(exe, null, IntPtr.Zero, IntPtr.Zero, false, 0x4, IntPtr.Zero, cwd, ref si, out pi))
            return "CreateProcess HATA " + Marshal.GetLastWin32Error();
        hProc = pi.hProcess; hThread = pi.hThread; pid = pi.dwProcessId;

        // FAZ A — stub basi: RVA 0x3ba000-0x3e8afd
        toplamA = TarAra(0x3ba000, 0x3e8afd);
        // FAZ A2 — mutasyon kuyrugu RVA 0x7c0000-0x894500 (LZMA kaynaklari disi, dikkatli: 0x7c2122+ guvenli gorunen kisim)
        // (kuyruk akis-2 kaynaginin 0x7b3796-0x7ba000 civarina dokunmamak icin 0x7c0000'dan itibaren)
        int kuyruk = TarAra(0x7c0000, 0x894500);
        toplamA += kuyruk;

        ResumeThread(hThread);

        // FAZ B — .text unpack'ini bekle (0x401000 nonzero), sonra suspend + tam tarama
        byte[] alma = new byte[4]; IntPtr ok;
        bool acildi = false;
        for (int i = 0; i < 6000; i++)
        {
            if (ReadProcessMemory(hProc, (IntPtr)0x401000, alma, (UIntPtr)4, out ok) && ok.ToInt64() == 4 && (alma[0] != 0 || alma[1] != 0))
            { acildi = true; break; }
            Thread.Sleep(1);
        }
        string rapor = "PID=" + pid + " fazA=" + toplamA + " textAcildi=" + acildi;
        if (acildi)
        {
            Thread.Sleep(30);                     // fixups icin ufak nefes
            SuspendThread(hThread);
            toplamB = TarAra(0x1000, 0x4a6000);   // tum goruntu (akis tuketilmis, guvenli)
            ResumeThread(hThread);
            rapor += " fazB=" + toplamB;
        }
        // arka plan: kalan ikinci kusaklar icin dusuk ritimli devriye
        Thread t = new Thread(() => { while (true) { try { int y = TarAra(0x1000, 0x4a6000); if (y > 0) lock (kilit) { toplamB += y; } } catch { } Thread.Sleep(50); } });
        t.IsBackground = true; t.Start();
        return rapor;
    }

    public static int Toplam() { lock (kilit) { return toplamA + toplamB; } }
}
"@
$ErrorActionPreference = 'Continue'
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
$L = "$PCD\v502_kosu.log"
"=== V502 KOSU $(Get-Date -Format 'HH:mm:ss') ===" | Set-Content -Encoding UTF8 $L
function Yaz($m) { "$(Get-Date -Format 'HH:mm:ss')  $m" | Add-Content -Encoding UTF8 $L }
try {
    Add-Type -TypeDefinition $kaynak -Language CSharp
    Yaz "kosu basliyor: ORIJINAL loader + iki fazli yama"
    $r = [V502]::Kos("$PCD\metin2-mobware-v3-loader.exe", $PCD)
    Yaz "SONUC: $r"
    Start-Sleep 150
    Yaz ("150sn sonr: toplamYama=" + [V502]::Toplam())
    $p = Get-Process metin2-mobware-v3-loader -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($p) { Yaz ("loader pid=" + $p.Id + " baslik=[" + $p.MainWindowTitle + "] canli=" + $p.Responding) } else { Yaz "loader OLMUS" }
} catch {
    Yaz ("HATA: " + $_.Exception.Message + " @ " + $_.InvocationInfo.ScriptLineNumber)
}
Yaz "=== V502 BITTI ==="
