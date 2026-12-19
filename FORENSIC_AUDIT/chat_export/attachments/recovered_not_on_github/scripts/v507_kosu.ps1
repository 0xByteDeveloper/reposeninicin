# v507_kosu — KORUMA-DONGUSU SINYALI ile tam-yama
# DERS (v506): "tum hedefler nonzero" unpack bitti demek degildi — akis cok-gecitli tuketiliyor;
#   219ms'deki atomik tam-yama akisi bozdu → error 2.
# SINYAL (v507): .text korumasi bastan pr=0x20 (exec-read, harita kanitli). Unpacker yazmak
#   icin RW'ya cevirmek ZORUNDA, bitince tekrar 0x20'ye doner.
#   KORUMA DONGUSU: 0x20 → degisik (RW/RWX) → tekrar 0x20 (30ms stabil) = unpack GERCEKTEN bitti.
#   O anda: Suspend → tam goruntu yamasi → Resume (akis artik kesin tuketilmis).
# Devriye: [0x1000,0xb9000] @10ms (hedefler — daima guvenli; .text bataryalarini yazildikca yakalar).
#          sinyalden sonra [0x1000,0x8a5000] @50ms (kuyruk mutasyonlari).
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

public static class V507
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
    static long msTextIlk = -1, msKorumaDegisti = -1, msSinyal = -1;
    static string korumaTarihi = "";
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

    static int Koruma401000(out uint koruma)
    {
        MBI m; koruma = 0;
        if (VirtualQueryEx(hProc, (IntPtr)0x401000, out m, (uint)Marshal.SizeOf(typeof(MBI))) && m.State == 0x1000)
        { koruma = m.Protect; return 1; }
        return 0;
    }

    public static string Kos(string exe, string cwd)
    {
        STARTUPINFO si = new STARTUPINFO(); si.cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO));
        PROCESS_INFORMATION pi;
        if (!CreateProcessW(exe, null, IntPtr.Zero, IntPtr.Zero, false, 0x4, IntPtr.Zero, cwd, ref si, out pi))
            return "CreateProcess HATA " + Marshal.GetLastWin32Error();
        hProc = pi.hProcess; hThread = pi.hThread; pid = pi.dwProcessId;
        long t0 = DateTime.UtcNow.Ticks / 10000;

        uint prIlk; Koruma401000(out prIlk);
        ResumeThread(hThread);   // ON-YAMA YOK

        // devriye A: hedefler @10ms (akis bolgesine asla dokunmaz)
        Thread dev = new Thread(() => { while (true) { try { int y = tamam ? TarAra(0x1000, 0x8a5000) : TarAra(0x1000, 0xb9000); if (y > 0) lock (kilit) { toplamB += y; } } catch { } Thread.Sleep(tamam ? 50 : 10); } });
        dev.IsBackground = true; dev.Start();

        // KORUMA DONGUSU bekle: prIlk -> degisik -> tekrar prIlk (30ms stabil) + nonzero
        bool donguGordu = false, sinyal = false;
        int stabil = 0; string gecenler = "";
        for (int i = 0; i < 60000; i++)
        {
            uint pr;
            if (Koruma401000(out pr) == 0) { Thread.Sleep(1); continue; }
            if (msTextIlk < 0 && NonZero(0x401000)) msTextIlk = DateTime.UtcNow.Ticks / 10000 - t0;
            if (!donguGordu)
            {
                if (pr != prIlk)
                { donguGordu = true; msKorumaDegisti = DateTime.UtcNow.Ticks / 10000 - t0; gecenler += "x" + pr.ToString("x") + " "; }
            }
            else
            {
                if (pr == prIlk && NonZero(0x401000))
                { stabil++; if (stabil >= 30) { sinyal = true; msSinyal = DateTime.UtcNow.Ticks / 10000 - t0; break; } }
                else { stabil = 0; if (pr != prIlk && !gecenler.Contains("x" + pr.ToString("x"))) gecenler += "x" + pr.ToString("x") + " "; }
            }
            Thread.Sleep(1);
        }
        korumaTarihi = "0x" + prIlk.ToString("x") + " -> " + gecenler + "-> 0x" + prIlk.ToString("x");
        if (sinyal)
        {
            Thread.Sleep(20);
            SuspendThread(hThread);
            int n = TarAra(0x1000, 0x8a5000);   // koruma geri dondu → akis kesin tukendi
            ResumeThread(hThread);
            tamam = true;
            lock (kilit) { toplamB += n; }
        }
        return "PID=" + pid + " prIlk=0x" + prIlk.ToString("x") + " donguGordu=" + donguGordu + " sinyal=" + sinyal
             + " msTextIlk=" + msTextIlk + " msKoruma=" + msKorumaDegisti + " msSinyal=" + msSinyal
             + " koruma:" + korumaTarihi + " fazB=" + toplamB;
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
$L = "$PCD\v507_kosu.log"
"=== V507 KOSU $(Get-Date -Format 'HH:mm:ss') ===" | Set-Content -Encoding UTF8 $L
function Yaz($m) { "$(Get-Date -Format 'HH:mm:ss')  $m" | Add-Content -Encoding UTF8 $L }
try {
    Add-Type -TypeDefinition $kaynak -Language CSharp
    Yaz "kosu basliyor: koruma-dongusu sinyali (0x20->RW->0x20 = unpack bitti)"
    $r = [V507]::Kos("$PCD\metin2-mobware-v3-loader.exe", $PCD)
    Yaz "SONUC: $r"
    for ($i = 1; $i -le 14; $i++) {
        Start-Sleep 15
        $top = 0; $canli = $false; $penc = ""
        try { $top = [V507]::Toplam(); $canli = [V507]::Yasiyor(); $penc = [V507]::Pencereler() } catch {}
        Yaz ("t+" + ($i*15) + "sn toplamYama=" + $top + " canli=" + $canli + " penc=[" + $penc + "]")
        if (-not $canli) { break }
    }
    Yaz ("RVAlar: " + [V507]::Rvalar())
} catch {
    Yaz ("HATA: " + $_.Exception.Message + " @ " + $_.InvocationInfo.ScriptLineNumber)
}
Yaz "=== V507 BITTI ==="
