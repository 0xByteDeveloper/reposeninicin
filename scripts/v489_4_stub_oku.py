#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V489 · 4 — hedef PC'den ntdll(SysWOW64) syscall stub desenleri + wow64cpu geçit baytları."""
import sys, os, base64, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

PS = r'''
$b=[IO.File]::ReadAllBytes('C:\Windows\SysWOW64\ntdll.dll');
$pe=[BitConverter]::ToInt32($b,0x3C);
$optS=[BitConverter]::ToUInt16($b,$pe+0x14);
$nsec=[BitConverter]::ToUInt16($b,$pe+6);
$secOff=$pe+0x18+$optS;
function R2O($r){ $r=[int64]$r; for($i=0;$i -lt $nsec;$i++){ $so=$secOff+40*$i; $va=[BitConverter]::ToUInt32($b,$so+12); $vs=[BitConverter]::ToUInt32($b,$so+8); $rs=[BitConverter]::ToUInt32($b,$so+16); $ro=[BitConverter]::ToUInt32($b,$so+20); if($r -ge $va -and $r -lt ($va+$vs)){ return $ro+($r-$va) } } return -1 }
$rvaExp=[BitConverter]::ToUInt32($b,$pe+0x18+0x60);
$eo=R2O $rvaExp;
$nn=[BitConverter]::ToUInt32($b,$eo+0x18);
$na=R2O([BitConverter]::ToUInt32($b,$eo+0x20));
$ad=R2O([BitConverter]::ToUInt32($b,$eo+0x24));
for($i=0;$i -lt $nn;$i++){
  $no=R2O([int64][BitConverter]::ToUInt32($b,$ad+4*$i)); $name='';
  while($b[$no] -ne 0){ $name+=[char]$b[$no]; $no++ }
  $ok = @('NtTerminateProcess','NtQueryInformationProcess','NtClose','NtQuerySystemInformation','NtTerminateThread','NtSetInformationThread') -contains $name
  if($ok){ $fRva=[BitConverter]::ToUInt32($b,$na+4*$i); $fO=R2O([int64]$fRva);
    $hex=($b[$fO..($fO+19)] | ForEach-Object { $_.ToString('X2') }) -join ' ';
    Write-Host ("NTDLL {0} rva=0x{1:X} bytes={2}" -f $name,$fRva,$hex) }
}
$w=[IO.File]::ReadAllBytes('C:\Windows\SysWOW64\wow64cpu.dll');
$pe2=[BitConverter]::ToInt32($w,0x3C); $opt2=[BitConverter]::ToUInt16($w,$pe2+0x14); $nsec2=[BitConverter]::ToUInt16($w,$pe2+6); $secOff2=$pe2+0x18+$opt2;
function R2OW($r){ $r=[int64]$r; for($i=0;$i -lt $nsec2;$i++){ $so=$secOff2+40*$i; $va=[BitConverter]::ToUInt32($w,$so+12); $vs=[BitConverter]::ToUInt32($w,$so+8); $rs=[BitConverter]::ToUInt32($w,$so+16); $ro=[BitConverter]::ToUInt32($w,$so+20); if($r -ge $va -and $r -lt ($va+$vs)){ return $ro+($r-$va) } } return -1 }
$eo2=R2OW([int64][BitConverter]::ToUInt32($w,$pe2+0x18+0x60));
$nn2=[BitConverter]::ToUInt32($w,$eo2+0x18);
$na2=R2OW([BitConverter]::ToUInt32($w,$eo2+0x20));
$ad2=R2OW([BitConverter]::ToUInt32($w,$eo2+0x24));
for($i=0;$i -lt $nn2;$i++){
  $no2=R2OW([int64][BitConverter]::ToUInt32($w,$ad2+4*$i)); $name2='';
  while($w[$no2] -ne 0){ $name2+=[char]$w[$no2]; $no2++ }
  $fRva2=[BitConverter]::ToUInt32($w,$na2+4*$i); $fO2=R2OW([int64]$fRva2);
  $hex2=($w[$fO2..($fO2+23)] | ForEach-Object { $_.ToString('X2') }) -join ' ';
  Write-Host ("WOW64CPU {0} rva=0x{1:X} bytes={2}" -f $name2,$fRva2,$hex2)
}
Write-Host DONE
'''
k = Kopru(bekle=120); k.ac()
yol = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools\\v489_stub_oku.ps1'
r = k.cagri('fs.write', {'path': yol, 'b64': base64.b64encode(PS.encode()).decode()}, 20)
print('ps1 yazıldı:', (r.get('ret') or {}).get('bytes') == len(PS))
o = (k.cagri('sh', {'cmd': f'powershell -NoProfile -ExecutionPolicy Bypass -File "{yol}"'}, 60).get('ret') or {}).get('out', '')
print(o)
open('/home/z/my-project/scripts/v489_kanit/stub_desenleri.txt', 'w').write(o)
k.kapat()
