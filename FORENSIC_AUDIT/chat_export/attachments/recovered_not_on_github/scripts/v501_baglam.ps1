# V501 string baglami cikarici - 'Initialization error' bulup +-3KB string dök
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;

public static class V501E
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

    static void BolgeDok(byte[] kutu, long baz, int konum, int geri, int ileri, List<string> cikti)
    {
        int b = Math.Max(0, konum - geri), e = Math.Min(kutu.Length, konum + ileri);
        int i = b;
        while (i < e)
        {
            int j = i;
            while (j < e && kutu[j] >= 32 && kutu[j] < 127) j++;
            if (j - i >= 4)
            {
                string s = Encoding.ASCII.GetString(kutu, i, j - i);
                cikti.Add(string.Format("A[{0:x}+{1:x}] {2}", baz, i, s.Substring(0, Math.Min(s.Length, 300))));
            }
            i = j + 1;
        }
        i = b;
        while (i < e - 3)
        {
            int j = i; bool u16 = true; int n = 0;
            while (j + 1 < e)
            {
                char c = (char)(kutu[j] | (kutu[j + 1] << 8));
                if (c == 0) break;
                if (c < 32 || c > 126) { u16 = false; break; }
                j += 2; n++;
            }
            if (u16 && n >= 4)
            {
                string s = Encoding.Unicode.GetString(kutu, i, j - i);
                cikti.Add(string.Format("U[{0:x}+{1:x}] {2}", baz, i, s.Substring(0, Math.Min(s.Length, 300))));
            }
            i += (j > i ? 2 : 1);
        }
    }

    public static string Tara(int pid, string hedef, string ciktiYolu)
    {
        IntPtr h = OpenProcess(0x0410, false, pid);
        if (h == IntPtr.Zero) return "OpenProcess HATA";
        byte[] hedefA = Encoding.ASCII.GetBytes(hedef);
        byte[] hedefU = Encoding.Unicode.GetBytes(hedef);
        List<string> cikti = new List<string>();
        IntPtr addr = IntPtr.Zero; MBI m = new MBI();
        int bulundu = 0;
        while (VirtualQueryEx(h, addr, out m, (uint)Marshal.SizeOf(typeof(MBI))) && addr.ToInt64() < 0x7FFFFFFF)
        {
            addr = (IntPtr)((long)m.BaseAddress + (long)m.RegionSize);
            if (m.State != 0x1000) continue;
            if ((m.Protect & 0x100) != 0) continue;
            if (m.Protect != 0x2 && m.Protect != 0x4 && m.Protect != 0x20 && m.Protect != 0x40 && m.Protect != 0x8 && m.Protect != 0x80) continue;
            if ((m.Type & 0x20000) == 0 && (m.Type & 0x1000000) == 0) continue;
            long rs = (long)m.RegionSize; if (rs > 0x2000000) rs = 0x2000000;
            byte[] kutu = new byte[rs]; IntPtr ok;
            if (!ReadProcessMemory(h, m.BaseAddress, kutu, (UIntPtr)rs, out ok)) continue;
            Array.Resize(ref kutu, (int)ok);
            for (int i = 0; i + hedefA.Length <= kutu.Length; i++)
            {
                bool tA = true;
                for (int j = 0; j < hedefA.Length; j++) if (kutu[i + j] != hedefA[j]) { tA = false; break; }
                bool tU = false;
                if (i + hedefU.Length <= kutu.Length)
                {
                    tU = true;
                    for (int j = 0; j < hedefU.Length; j++) if (kutu[i + j] != hedefU[j]) { tU = false; break; }
                }
                if (tA || tU)
                {
                    bulundu++;
                    cikti.Add(string.Format("### BULDU {0} @ [{1:x}+{2:x}]", tA ? "A" : "U", (long)m.BaseAddress, i));
                    BolgeDok(kutu, (long)m.BaseAddress, i, 3072, 3072, cikti);
                }
            }
            if (bulundu > 8) break;
        }
        CloseHandle(h);
        System.IO.File.WriteAllLines(ciktiYolu, cikti.ToArray());
        return "BULUNDU=" + bulundu + " SATIR=" + cikti.Count;
    }
}
"@
Add-Type -TypeDefinition $kaynak -Language CSharp
$p = Get-Process metin2-mobware-v3-loader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Write-Output 'LOADER_YOK'; exit 1 }
Write-Output ("pid=" + $p.Id)
$r = [V501E]::Tara($p.Id, 'Initialization error', 'C:\Users\Admib\Desktop\mobware_mt2\v501_baglam.txt')
Write-Output $r
Write-Output '=== BAGLAM TAMAM ==='
