#!/usr/bin/env python3
"""Event 1000 crash kayitlarini dosya uzerinden cek."""
import sys, base64
sys.path.insert(0, '/home/z/my-project/scripts')
from zbx import Kopru

PS = r'''
Get-WinEvent -FilterHashtable @{LogName="Application"; Id=1000} -MaxEvents 4 | ForEach-Object {
  $p = $_.Properties
  Write-Output ($_.TimeCreated.ToString("HH:mm:ss") + " | " + $p[0].Value + " | kod=0x" + ("{0:X}" -f [int]$p[6].Value) + " | adres=0x" + ("{0:X}" -f [int64]$p[7].Value) + " | modul=" + $p[10].Value)
}
'''

k = Kopru(bekle=90)
k.ac()
try:
    ps_yol = r"C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\bat\crash_log.ps1"
    r1 = k.cagri('fs.write', {"path": ps_yol, "b64": base64.b64encode(PS.encode()).decode()}, timeout=30)
    r2 = k.cagri('sh', {"cmd": f'powershell -NoProfile -ExecutionPolicy Bypass -File "{ps_yol}"'}, timeout=70)
    print(r2.get('ret', {}).get('out', '')[:1200])
finally:
    k.kapat()
