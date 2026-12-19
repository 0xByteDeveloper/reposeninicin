# v501 tam heap dokumu - loader'in cozulmus string havuzu (tam, filtresiz)
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;

public static class V501T
{
    [StructLayout(LayoutKind.Sequential)]
    struct MBI { public IntPtr BaseAddress; public IntPtr AllocationBase; public uint AllocationProtect; public IntPtr RegionSize; public uint State; public uint Protect; public uint Type; }

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr OpenProcess(uint a, bool inh, int pid);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool VirtualQueryEx(IntPtr h, IntPtr a, out MBI m, uint len);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, UIntPtr n, out IntPtr ok);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr h);

    public static string Tara(int pid, string ciktiYolu)
    {
        IntPtr h = OpenProcess(0x0410, false, pid);
        if (h == IntPtr.Zero) return "OpenProcess HATA";
        List<string> satir = new List<string>();
        IntPtr addr = IntPtr.Zero; MBI m = new MBI();
        while (VirtualQueryEx(h, addr, out m, (uint)Marshal.SizeOf(typeof(MBI))) && addr.ToInt64() < 0x7FFFFFFF)
        {
            IntPtr sonraki = (IntPtr)((long)m.BaseAddress + (long)m.RegionSize);
            addr = sonraki;
            if (m.State != 0x1000) continue;
            if (m.Protect != 0x2 && m.Protect != 0x4 && m.Protect != 0x20 && m.Protect != 0x40 && m.Protect != 0x8 && m.Protect != 0x80) continue;
            if ((m.Type & 0x20000) == 0 && (m.Type & 0x1000000) == 0) continue;
            if ((long)m.BaseAddress == 0xcf0000) continue;                // ana stack atla
            if (m.BaseAddress.ToInt64() >= 0x400000) continue;            // imaj ve ustu atla
            long rs = (long)m.RegionSize;
            byte[] kutu = new byte[rs]; IntPtr ok;
            if (!ReadProcessMemory(h, m.BaseAddress, kutu, (UIntPtr)rs, out ok)) continue;
            Array.Resize(ref kutu, (int)ok);
            int i = 0;
            while (i < kutu.Length)
            {
                int j = i;
                while (j < kutu.Length && kutu[j] >= 32 && kutu[j] < 127) j++;
                if (j - i >= 6)
                    satir.Add(string.Format("[{0:x}+{1:x}] {2}", (long)m.BaseAddress, i,
                        Encoding.ASCII.GetString(kutu, i, j - i).Substring(0, Math.Min(j - i, 200))));
                i = j + 1;
            }
            if (satir.Count > 6000) break;
        }
        CloseHandle(h);
        System.IO.File.WriteAllLines(ciktiYolu, satir.ToArray());
        return "SATIR=" + satir.Count;
    }
}
"@
Add-Type -TypeDefinition $kaynak -Language CSharp
$p = Get-Process metin2-mobware-v3-loader -ErrorAction SilentlyContinue | Sort-Object WS -Descending | Select-Object -First 1
if (-not $p) { Write-Output 'LOADER_YOK'; exit 1 }
Write-Output ("pid=" + $p.Id)
$r = [V501T]::Tara($p.Id, 'C:\Users\Admib\Desktop\mobware_mt2\v501_tam.txt')
Write-Output $r
Write-Output '=== TAMAM ==='
