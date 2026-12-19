# v503_kosu — ORIJINAL loader + KUYRUKSIZ iki fazli dinamik batarya yamasi
# DERS (v502 error 2): CREATE_SUSPENDED aninda bellek = ham dosya eslemesi;
#   .dumbass (0x7c0000+) RX eslenmis LZMA AKIS KAYNAGI — oraya yama = akis bozulumu = error 2.
#   (v502'de fazA=66 = 11 gercek stub + 55 akis-içi yanlis-pozitif.)
# COZUM: Faz A SADECE gercek stub bölgesini (RVA 0x3ba000-0x3e8afd) yamalar.
#   Faz B: 0x401000 nonzero (LZMA progresif yazim basladi) → 30 sn pencere;
#   suspend + 0x1000-0x4a6000 (text/rdata/data — akis yok burada) yama → resume.
#   Devriye: ayni goruntu araligi 50ms ritmi (kuyruk REGIONU ASLA taranmaz).
$kaynak = @"
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;

public static class V503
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

        // FAZ A — SADECE gercek stub: RVA 0x3ba000-0x3e8afd (ham kod, akisa HIC dokunmaz)
        toplamA = TarAra(0x3ba000, 0x3e8afd);

        ResumeThread(hThread);

        // FAZ B — .text unpack baslangicini bekle (0x401000 nonzero), 30 sn pencere
        byte[] alma = new byte[4]; IntPtr ok;
        bool acildi = false;
        for (int i = 0; i < 30000; i++)
        {
            if (ReadProcessMemory(hProc, (IntPtr)0x401000, alma, (UIntPtr)4, out ok) && ok.ToInt64() == 4 && (alma[0] != 0 || alma[1] != 0))
            { acildi = true; break; }
            Thread.Sleep(1);
        }
        string rapor = "PID=" + pid + " fazA=" + toplamA + " textAcildi=" + acildi;
        if (acildi)
        {
            Thread.Sleep(300);                    // nefes: progresif yazima alisma payi
            SuspendThread(hThread);
            toplamB = TarAra(0x1000, 0x4a6000);  // goruntu govdesi — akis kaynaklari DISARIDA
            ResumeThread(hThread);
            rapor += " fazB=" + toplamB;
        }
        // devriye: goruntu govdesi (0x1000-0x4a6000), kuyruk/akis ASLA
        Thread t = new Thread(() => { while (true) { try { int y = TarAra(0x1000, 0x4a6000); if (y > 0) lock (kilit) { toplamB += y; } } catch { } Thread.Sleep(50); } });
        t.IsBackground = true; t.Start();
        return rapor;
    }

    public static int Toplam() { lock (kilit) { return toplamA + toplamB; } }

    public static bool Yasiyor()
    {
        try { Process p = Process.GetProcessById((int)pid); return !p.HasExited; } catch { return false; }
    }
}
"@
$ErrorActionPreference = 'Continue'
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
$L = "$PCD\v503_kosu.log"
"=== V503 KOSU $(Get-Date -Format 'HH:mm:ss') ===" | Set-Content -Encoding UTF8 $L
function Yaz($m) { "$(Get-Date -Format 'HH:mm:ss')  $m" | Add-Content -Encoding UTF8 $L }
try {
    Add-Type -TypeDefinition $kaynak -Language CSharp
    Yaz "kosu basliyor: ORIJINAL loader + kuyruksuz iki fazli yama"
    $r = [V503]::Kos("$PCD\metin2-mobware-v3-loader.exe", $PCD)
    Yaz "SONUC: $r"
    # 150 sn izleme — 15 sn'de bir durum satiri
    for ($i = 1; $i -le 10; $i++) {
        Start-Sleep 15
        $top = 0; $canli = $false
        try { $top = [V503]::Toplam(); $canli = [V503]::Yasiyor() } catch {}
        Yaz ("t+" + ($i*15) + "sn toplamYama=" + $top + " canli=" + $canli)
        if (-not $canli) { break }
    }
    $p = Get-Process metin2-mobware-v3-loader -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($p) { Yaz ("loader pid=" + $p.Id + " baslik=[" + $p.MainWindowTitle + "] canli=" + $p.Responding) } else { Yaz "loader OLMUS" }
} catch {
    Yaz ("HATA: " + $_.Exception.Message + " @ " + $_.InvocationInfo.ScriptLineNumber)
}
Yaz "=== V503 BITTI ==="
