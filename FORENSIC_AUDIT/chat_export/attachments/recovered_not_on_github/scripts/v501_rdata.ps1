# v501 rdata dump - loader imaj .rdata bolgesindeki tum stringleri doka
param([string]$hex = '0x48f1000', [int]$boy = 5120)
$kaynak = @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class V501F
{
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr OpenProcess(uint a, bool inh, int pid);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] b, UIntPtr n, out IntPtr ok);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr h);
    public static string Dump(int pid, IntPtr ad, int boy)
    {
        IntPtr h = OpenProcess(0x0410, false, pid);
        if (h == IntPtr.Zero) return "OpenProcess HATA";
        byte[] b = new byte[boy]; IntPtr ok;
        if (!ReadProcessMemory(h, ad, b, (UIntPtr)boy, out ok)) { CloseHandle(h); return "READ HATA " + Marshal.GetLastWin32Error(); }
        Array.Resize(ref b, (int)ok);
        StringBuilder sb = new StringBuilder();
        int i = 0;
        while (i < b.Length)
        {
            int j = i;
            while (j < b.Length && b[j] >= 32 && b[j] < 127) j++;
            if (j - i >= 4) sb.AppendLine("A+" + i.ToString("x4") + " | " + Encoding.ASCII.GetString(b, i, j - i));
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
            if (u16 && n >= 5)
                sb.AppendLine("U+" + i.ToString("x4") + " | " + Encoding.Unicode.GetString(b, i, j - i));
            if (j <= i) i += 2; else i = j + 2;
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
$r = [V501F]::Dump($p.Id, [IntPtr][int]$hex, $boy)
Write-Output $r
Write-Output '=== RDATA TAMAM ==='
