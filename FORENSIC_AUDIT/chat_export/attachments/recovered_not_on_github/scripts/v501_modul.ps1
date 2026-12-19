# V501 modul envanteri - loader'in yuklu modulleri listele
$kaynak = @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;

public static class V501M
{
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr OpenProcess(uint a, bool inh, int pid);
    [DllImport("psapi.dll", SetLastError = true)]
    static extern bool EnumProcessModulesEx(IntPtr h, IntPtr[] m, uint cb, out uint needed, uint flag);
    [DllImport("psapi.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern uint GetModuleFileNameExW(IntPtr h, IntPtr m, StringBuilder sb, uint size);
    [DllImport("psapi.dll", SetLastError = true)]
    static extern bool GetModuleInformation(IntPtr h, IntPtr m, out MODULEINFO mi, uint cb);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool CloseHandle(IntPtr h);

    [StructLayout(LayoutKind.Sequential)]
    struct MODULEINFO { public IntPtr Base; public uint Size; public IntPtr Entry; }

    public static string Liste(int pid)
    {
        IntPtr h = OpenProcess(0x0410, false, pid);
        if (h == IntPtr.Zero) return "OpenProcess HATA";
        IntPtr[] dizi = new IntPtr[512];
        uint gerek;
        if (!EnumProcessModulesEx(h, dizi, (uint)IntPtr.Size * 512, out gerek, 3)) { CloseHandle(h); return "Enum HATA " + Marshal.GetLastWin32Error(); }
        uint n = gerek / (uint)IntPtr.Size;
        if (n > 512) n = 512;
        StringBuilder sb = new StringBuilder();
        for (uint i = 0; i < n; i++)
        {
            StringBuilder isim = new StringBuilder(300);
            GetModuleFileNameExW(h, dizi[i], isim, 300);
            MODULEINFO mi;
            GetModuleInformation(h, dizi[i], out mi, (uint)Marshal.SizeOf(typeof(MODULEINFO)));
            string s = isim.ToString();
            sb.AppendLine(string.Format("{0,8:x} {1,8:x} {2}", (long)mi.Base, mi.Size, s.Length > 60 ? s.Substring(s.Length - 60) : s));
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
$r = [V501M]::Liste($p.Id)
Write-Output $r
Write-Output '=== MODUL TAMAM ==='
