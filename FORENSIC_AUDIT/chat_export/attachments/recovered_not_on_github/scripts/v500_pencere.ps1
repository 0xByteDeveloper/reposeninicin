# V500 — tum ust-duzey pencereleri listele (class, pid, process, rect)
Add-Type -TypeDefinition @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WEnum {
  public delegate bool EnumWindowsProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
  [DllImport("user32.dll")] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  public struct RECT { public int L, T, R, B; }
  public static string Listele() {
    var sb = new StringBuilder();
    EnumWindows(delegate(IntPtr h, IntPtr l) {
      if (!IsWindowVisible(h)) return true;
      var cls = new StringBuilder(256); GetClassName(h, cls, 256);
      var ttl = new StringBuilder(256); GetWindowText(h, ttl, 256);
      RECT r; GetWindowRect(h, out r);
      uint pid; GetWindowThreadProcessId(h, out pid);
      int w = r.R - r.L, hh = r.B - r.T;
      if (w >= 100 && hh >= 60)
        sb.AppendLine(string.Format("pid={0} cls={1} rect={2},{3}+{4}x{5} ttl={6}", pid, cls, r.L, r.T, w, hh, ttl));
      return true;
    }, IntPtr.Zero);
    return sb.ToString();
  }
}
"@
$procMap = @{}
Get-Process | ForEach-Object { $procMap[[string]$_.Id] = $_.ProcessName }
$lines = [WEnum]::Listele() -split "`r?`n" | Where-Object { $_ -match 'pid=' }
foreach ($l in $lines) {
  if ($l -match 'pid=(\d+)') {
    $p = $Matches[1]
    if ($procMap.ContainsKey($p)) { $l = $l + ' proc=' + $procMap[$p] }
  }
  Write-Output $l
}
Write-Output '=== surecler (yoluyla) ==='
Get-Process | Where-Object { $_.Path -and ($_.ProcessName -match 'metin|mob|loader|host|keeper|imguim') } |
  ForEach-Object { Write-Output ("{0} pid={1} path={2}" -f $_.ProcessName, $_.Id, $_.Path) }
