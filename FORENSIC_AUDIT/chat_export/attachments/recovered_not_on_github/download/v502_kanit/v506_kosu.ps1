# v506_kosu — SIRIRI YOK, 2 ASAMALI ATOMIK YAMA (v505 dersleriyle)
# DERSLER:
#  1) TarAra araligi asla kisitlamiyordu — [0x7ba000,0x7c0000] "bandi" bile tum 0xb9000-0x8a5000
#     exec bolgesini taradi → 66 akis-içi yanlis-pozitif yamalandi → error 2 (4 kez tekrarlandi!).
#     FIX: bolgeyi [max(baz,alt), min(baz+rs,ust)] penceresine KIRP — sadece o baytlar taranir.
#  2) Bellek haritasi: .text 0x1000-0x8f000 pr=20 (bastan exec, sifir dolu) — unpack oraya yaziyor.
#     .rdata 0x8f000+0x28000 pr=2, .data 0xb7000+0x2000 pr=8, .dumbass 0xb9000-0x8a5000 pr=20.
#  3) Temiz kousu: unpack temiz → VM mesaji unpack SONRASI geliyor → yamalar unpack sonrasi/asi.
# ASAMALAR:
#  A) On-yama YOK. Devriye [0x1000,0xb9000] @10ms — .text'e yazilan bataryalari aninda yamalar (guvenli:
#     hedef bolgeler; akis 0xb9000+ bolgesinde, asla dokunmaz).
#  B) "Tum hedefler yazildi" sinyali (.text 3 nokta + .rdata 3 nokta + .data 2 nokta nonzero) =
#     akislar tukenmis → Suspend → TUM goruntu [0x1000,0x8a5000] yama → Resume (atomik).
#  C) Sonra devriye [0x1000,0x8a5000] @50ms (kuyruk mutasyonlari icin).
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

public static class V506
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
    static int toplamB = 0;
    static bool tamam = false;
    static long msTextIlk = -1, msSinyal = -1;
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

    // CERRAHI: sadece [altRva, ustRva] penceresindeki baytlari tara/yamala
    static int TarAra(long altRva, long ustRva)
    {
        int say = 0;
        IntPtr addr = IntPtr.Zero; MBI m = new MBI();
        while (VirtualQueryEx(hProc, addr, out m, (uint)Marshal.SizeOf(typeof(MBI))) && addr.ToInt64() < 0x7FFFFFFF)
        {
            long bolgeBaz = (long)m.BaseAddress - 0x400000;
            IntPtr sonraki = (IntPtr)((long)m.BaseAddress + (long)m.RegionSize);
            addr = sonraki;
            if (m.State != 0x1000) continue;
            if (m.Protect != 0x20 && m.Protect != 0x40) continue;   // sadece exec
            if (bolgeBaz >= ustRva || (bolgeBaz + (long)m.RegionSize) <= altRva) continue;
            if ((long)m.BaseAddress < 0x400000) continue;
            long rs = (long)m.RegionSize; if (rs > 0x2000000) continue;
            // KIRPMA: tarama penceresi = bolgenin aralikla kesisimi
            long tBas = Math.Max(bolgeBaz, altRva);
            long tSon = Math.Min(bolgeBaz + rs, ustRva);
            if (tSon - tBas < 68) continue;
            byte[] kutu = new byte[tSon - tBas]; IntPtr ok;
            if (!ReadProcessMemory(hProc, (IntPtr)(0x400000 + tBas), kutu, (UIntPtr)(tSon - tBas), out ok)) continue;
            Array.Resize(ref kutu, (int)ok);
            for (int i = 0; i + 2 <= kutu.Length; i++)
            {
                if (kutu[i] == 0x0F && kutu[i + 1] == 0xA2 && Batarya(kutu, i))
                {
                    byte[] yama = { 0x31, 0xC9, 0x90 };
                    if (WriteProcessMemory(hProc, (IntPtr)(0x400000 + tBas + i), yama, (UIntPtr)3, out ok))
                    { say++; lock (kilit) { rvaList.Add(tBas + i); } }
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

    public static string Kos(string exe, string cwd)
    {
        STARTUPINFO si = new STARTUPINFO(); si.cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO));
        PROCESS_INFORMATION pi;
        if (!CreateProcessW(exe, null, IntPtr.Zero, IntPtr.Zero, false, 0x4, IntPtr.Zero, cwd, ref si, out pi))
            return "CreateProcess HATA " + Marshal.GetLastWin32Error();
        hProc = pi.hProcess; hThread = pi.hThread; pid = pi.dwProcessId;
        long t0 = DateTime.UtcNow.Ticks / 10000;

        ResumeThread(hThread);   // ON-YAMA YOK — akislar temiz

        // devriye A: hedefler [0x1000, 0xb9000] @10ms (akis bolgesine asla dokunmaz)
        Thread dev = new Thread(() => { while (true) { try { int y = tamam ? TarAra(0x1000, 0x8a5000) : TarAra(0x1000, 0xb9000); if (y > 0) lock (kilit) { toplamB += y; } } catch { } Thread.Sleep(tamam ? 50 : 10); } });
        dev.IsBackground = true; dev.Start();

        // sinyal bekle: tum hedefler nonzero (= tum akislar tukenmis), 60 sn pencere
        bool sinyal = false;
        for (int i = 0; i < 60000; i++)
        {
            if (msTextIlk < 0 && NonZero(0x401000)) msTextIlk = DateTime.UtcNow.Ticks / 10000 - t0;
            if (BolumNonZero(T) && BolumNonZero(R) && BolumNonZero(D))
            { sinyal = true; msSinyal = DateTime.UtcNow.Ticks / 10000 - t0; break; }
            Thread.Sleep(1);
        }
        if (sinyal)
        {
            Thread.Sleep(30);
            SuspendThread(hThread);
            int n = TarAra(0x1000, 0x8a5000);   // tum goruntu — akis tukenmis, artik guvenli
            ResumeThread(hThread);
            tamam = true;
            lock (kilit) { toplamB += n; }
        }
        return "PID=" + pid + " sinyal=" + sinyal + " msTextIlk=" + msTextIlk + " msSinyal=" + msSinyal + " fazB=" + toplamB;
    }

    public static int Toplam() { lock (kilit) { return toplamB; } }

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
$L = "$PCD\v506_kosu.log"
"=== V506 KOSU $(Get-Date -Format 'HH:mm:ss') ===" | Set-Content -Encoding UTF8 $L
function Yaz($m) { "$(Get-Date -Format 'HH:mm:ss')  $m" | Add-Content -Encoding UTF8 $L }
try {
    Add-Type -TypeDefinition $kaynak -Language CSharp
    Yaz "kosu basliyor: on-yama YOK, 2 asamali atomik yama (hedef-devriye + tamamlaninca tum-goruntu)"
    $r = [V506]::Kos("$PCD\metin2-mobware-v3-loader.exe", $PCD)
    Yaz "SONUC: $r"
    for ($i = 1; $i -le 14; $i++) {
        Start-Sleep 15
        $top = 0; $canli = $false; $penc = ""
        try { $top = [V506]::Toplam(); $canli = [V506]::Yasiyor(); $penc = [V506]::Pencereler() } catch {}
        Yaz ("t+" + ($i*15) + "sn toplamYama=" + $top + " canli=" + $canli + " penc=[" + $penc + "]")
        if (-not $canli) { break }
    }
    Yaz ("RVAlar: " + [V506]::Rvalar())
} catch {
    Yaz ("HATA: " + $_.Exception.Message + " @ " + $_.InvocationInfo.ScriptLineNumber)
}
Yaz "=== V506 BITTI ==="
