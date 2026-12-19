# V501 hedefli bellek dump - verilen adres civarini string olarak yazdir
param([string]$hex = '0x19b40a0', [int]$geri = 1536, [int]$ileri = 1536)
$ad = [IntPtr][int]$hex
$kaynak = @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class V501D
{
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr OpenProcess(uint a, bool inh, int pid);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, UIntPtr n, out IntPtr ok);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr h);
    public static string Dump(int pid, IntPtr ad, int geri, int ileri)
    {
        IntPtr h = OpenProcess(0x0410, false, pid);
        if (h == IntPtr.Zero) return "OpenProcess HATA";
        IntPtr baz = (IntPtr)(ad.ToInt64() - geri);
        int boy = geri + ileri;
        byte[] b = new byte[boy];
        IntPtr ok;
        if (!ReadProcessMemory(h, baz, b, (UIntPtr)boy, out ok)) { CloseHandle(h); return "READ HATA " + Marshal.GetLastWin32Error(); }
        Array.Resize(ref b, (int)ok);
        StringBuilder sb = new StringBuilder();
        int i = 0;
        while (i < b.Length)
        {
            int j = i;
            while (j < b.Length && b[j] >= 32 && b[j] < 127) j++;
            if (j - i >= 4) sb.AppendLine("A+" + i.ToString("x") + " | " + Encoding.ASCII.GetString(b, i, j - i));
            i = j + 1;
        }
        i = 0;
        while (i < b.Length - 4)
        {
            int j = i; bool u16 = true; int n = 0;
            while (j + 1 < b.Length)
            {
                char c = (char)(b[j] | (b[j + 1] << 8));
                if (c == 0) break;
                if (c < 32 || c > 126) { u16 = false; break; }
                j += 2; n++;
            }
            if (u16 && n >= 4) sb.AppendLine("U+" + i.ToString("x") + " | " + Encoding.Unicode.GetString(b, i, j - i));
            i += (j > i ? 2 : 1);
        }
        CloseHandle(h);
        return sb.ToString();
    }
}
"@
Add-Type -TypeDefinition $kaynak -Language CSharp
$p = Get-Process metin2-mobware-v3-loader -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Write-Output 'LOADER_YOK'; exit 1 }
Write-Output ("pid=" + $p.Id)
$r = [V501D]::Dump($p.Id, $ad, $geri, $ileri)
Write-Output $r
Write-Output '=== DUMP TAMAM ==='
