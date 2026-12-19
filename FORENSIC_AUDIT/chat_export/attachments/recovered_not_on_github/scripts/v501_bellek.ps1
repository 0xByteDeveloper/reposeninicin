# V501 bellek taramasi - loader'in canli bellekte cozulmus stringleri
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;

public static class V501B
{
    [StructLayout(LayoutKind.Sequential)]
    struct MBI { public IntPtr BaseAddress; public IntPtr AllocationBase; public uint AllocationProtect; public IntPtr RegionSize; public uint State; public uint Protect; public uint Type; }

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr OpenProcess(uint a, bool inh, int pid);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool VirtualQueryEx(IntPtr h, IntPtr a, out MBI m, uint len);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, UIntPtr n, out IntPtr okunan);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr h);

    static byte[] Anahtar(string s, bool utf16)
    {
        if (!utf16) return Encoding.ASCII.GetBytes(s);
        byte[] ham = Encoding.Unicode.GetBytes(s);
        return ham;
    }

    static int Bul(byte[] kutu, byte[] desen, int basla)
    {
        for (int i = basla; i <= kutu.Length - desen.Length; i++)
        {
            bool t = true;
            for (int j = 0; j < desen.Length; j++) if (kutu[i + j] != desen[j]) { t = false; break; }
            if (t) return i;
        }
        return -1;
    }

    static string Yazdir(byte[] b, int konum, int boyut)
    {
        StringBuilder sb = new StringBuilder();
        for (int i = konum; i < konum + boyut && i < b.Length; i++)
        {
            char c = (char)b[i];
            if (c >= 32 && c < 127) sb.Append(c);
            else sb.Append('.');
        }
        return sb.ToString();
    }

    public static string Tara(int pid, string ciktiYolu)
    {
        IntPtr h = OpenProcess(0x0410, false, pid);
        if (h == IntPtr.Zero) return "OpenProcess HATA " + Marshal.GetLastWin32Error();
        List<string> satirlar = new List<string>();
        string[] anahtarlarAscii = { "Initialization error", "rror", "nject", "elect", "onfig", "utex", "obware", "etin2", "xinput", "saved_items", ".route", "river", "D3D" };
        IntPtr addr = IntPtr.Zero;
        MBI m = new MBI();
        int bolge = 0;
        while (VirtualQueryEx(h, addr, out m, (uint)Marshal.SizeOf(typeof(MBI))) && addr.ToInt64() < 0x7FFFFFFF)
        {
            addr = (IntPtr)((long)m.BaseAddress + (long)m.RegionSize);
            if (m.State != 0x1000) continue;                       // MEM_COMMIT
            if ((m.Protect & 0x100) != 0) continue;                 // PAGE_GUARD
            if (m.Protect != 0x2 && m.Protect != 0x4 && m.Protect != 0x20 && m.Protect != 0x40 && m.Protect != 0x8 && m.Protect != 0x80) continue;
            if ((m.Type & 0x20000) == 0 && (m.Type & 0x1000000) == 0) continue;  // MEM_PRIVATE or MAPPED
            long rs = (long)m.RegionSize;
            if (rs > 0x2000000) rs = 0x2000000;
            byte[] kutu = new byte[rs];
            IntPtr ok;
            if (!ReadProcessMemory(h, m.BaseAddress, kutu, (UIntPtr)rs, out ok)) continue;
            if ((long)ok < 64) continue;
            Array.Resize(ref kutu, (int)ok);
            // tum bolgeyi ascii string olarak tara (>=8), ilginc kelimeleri filtrele
            int i = 0;
            while (i < kutu.Length - 8)
            {
                int j = i;
                while (j < kutu.Length && kutu[j] >= 32 && kutu[j] < 127) j++;
                if (j - i >= 8)
                {
                    string s = Encoding.ASCII.GetString(kutu, i, j - i);
                    foreach (string a in anahtarlarAscii)
                    {
                        if (s.IndexOf(a, StringComparison.OrdinalIgnoreCase) >= 0)
                        {
                            satirlar.Add(string.Format("[{0:x}+{1:x}] {2}", (long)m.BaseAddress, i, s.Substring(0, Math.Min(s.Length, 200))));
                            break;
                        }
                    }
                }
                i = j + 1;
            }
            // UTF-16 stringler (>= 10 karakter)
            i = 0;
            while (i < kutu.Length - 20)
            {
                int j = i; bool utfok = true; int n = 0;
                while (j + 1 < kutu.Length)
                {
                    char c = (char)(kutu[j] | (kutu[j + 1] << 8));
                    if (c == 0) break;
                    if (c < 32 || c > 126) { utfok = false; break; }
                    j += 2; n++;
                }
                if (utfok && n >= 10)
                {
                    string s = Encoding.Unicode.GetString(kutu, i, j - i);
                    foreach (string a in anahtarlarAscii)
                    {
                        if (s.IndexOf(a, StringComparison.OrdinalIgnoreCase) >= 0)
                        {
                            satirlar.Add(string.Format("[{0:x}+{1:x}] U16: {2}", (long)m.BaseAddress, i, s.Substring(0, Math.Min(s.Length, 200))));
                            break;
                        }
                    }
                }
                i = (j >= i + 2 ? j : i + 2);
            }
            bolge++;
            if (satirlar.Count > 4000) break;
        }
        CloseHandle(h);
        System.IO.File.WriteAllLines(ciktiYolu, satirlar.ToArray());
        return "BOLGE=" + bolge + " SATIR=" + satirlar.Count;
    }
}
"@
Add-Type -TypeDefinition $kaynak -Language CSharp
$p = Get-Process metin2-mobware-v3-loader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Write-Output 'LOADER_YOK'; exit 1 }
Write-Output ("pid=" + $p.Id)
$r = [V501B]::Tara($p.Id, 'C:\Users\Admib\Desktop\mobware_mt2\v501_bellek.txt')
Write-Output $r
Write-Output '=== BELLEK TARAMA TAMAM ==='
