#!/usr/bin/env python3
"""UNPACKED Mobware string cikarici — PS betigini VM'e yaz, kos, sonucu cek."""
import sys, base64
sys.path.insert(0, '/home/z/my-project/scripts')
from zbx import Kopru

PS = r'''
$b=[IO.File]::ReadAllBytes("C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\dlls\metin2-mobware-v3.UNPACKED.dll")
$sb=New-Object Text.StringBuilder
$cur=New-Object Text.StringBuilder
foreach($c in $b){
  if($c -ge 32 -and $c -le 126){[void]$cur.Append([char]$c)}
  else { if($cur.Length -ge 5){[void]$sb.AppendLine($cur.ToString())}; [void]$cur.Clear() }
}
[IO.File]::WriteAllText("C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\logs\mw_strings.txt", $sb.ToString())
Write-Output ("SATIR=" + ($sb.ToString() -split "`n").Count)
'''

k = Kopru(bekle=120)
k.ac()
try:
    ps_yol = r"C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\bat\str_cikar.ps1"
    r1 = k.cagri('fs.write', {"path": ps_yol, "b64": base64.b64encode(PS.encode()).decode()}, timeout=30)
    print("ps yaz:", r1.get('ret', r1))
    r2 = k.cagri('sh', {"cmd": f'powershell -NoProfile -ExecutionPolicy Bypass -File "{ps_yol}"'}, timeout=100)
    print("kos:", r2.get('ret', r2))
    r3 = k.cagri('fs.read', {"path": r"C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\logs\mw_strings.txt"}, timeout=60)
    ret = r3.get('ret', {})
    icerik = base64.b64decode(ret.get('b64', '')).decode('utf-8', 'replace')
    open('/tmp/mw_strings.txt', 'w').write(icerik)
    print(f"cekildi: {len(icerik)} kr, /tmp/mw_strings.txt")
finally:
    k.kapat()
