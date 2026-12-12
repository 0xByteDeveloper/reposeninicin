#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V485 · VM runtime .data dökümü — Singularity.vmp.dll yükle + aile bölgesi snapshot."""
import sys, os, base64, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

PS1 = r'''
$ErrorActionPreference='Continue'
$K='C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\dlls'
Add-Type -TypeDefinition 'using System;using System.Runtime.InteropServices;public static class YK{[DllImport("kernel32",CharSet=CharSet.Ansi)]public static extern IntPtr LoadLibraryA(string p);public static byte[] Oku(IntPtr a,int n){byte[] b=new byte[n];Marshal.Copy(a,b,0,n);return b;}}'
$dll="$K\Singularity.vmp.dll"
"host pid: $pid"
$h=[YK]::LoadLibraryA($dll)
"handle: $h"
if($h -eq [IntPtr]::Zero -or $null -eq $h){ "YUKLEME BASARISIZ (hata kodu: " + [Runtime.InteropServices.Marshal]::GetLastWin32Error() + ")" }
if($h -ne [IntPtr]::Zero -and $null -ne $h){
  $base=[long]$h
  "base: 0x{0:x}" -f $base
  $ref=[IO.File]::ReadAllBytes("$K\Singularity.vmp.UNPACKED.dll")
  "ref boyut: $($ref.Length)"
  $refbol = if($ref.Length -eq 20974592){ $ref[0xaade00..(0xaade00+0xd000-1)] } else { $null }
  $i=0
  foreach($t in 2,4,9){
    Start-Sleep -Seconds $t
    $i++
    try{
      $d=[YK]::Oku([IntPtr]($base+0x17a000),0xd000)
      [IO.File]::WriteAllBytes("$K\sdump_$i.bin",$d)
      $ilk=($d[0..11]|ForEach-Object{$_.ToString('x2')}) -join ' '
      $degisik=0; $ornek=@()
      if($refbol){
        for($j=0;$j -lt 0xd000;$j+=1){ if($d[$j] -ne $refbol[$j]){ $degisik++; if($ornek.Count -lt 8){ $ornek += ("+{0:x}: {1:x2}->{2:x2}" -f $j,$refbol[$j],$d[$j]) } } }
      }
      "dump$i yazi=$($d.Length) ilk12=$ilk fark=$degisik $($ornek -join ' ')"
    } catch { "dump$i HATA: $($_.Exception.Message)" }
  }
} else { "YUKLEME BASARISIZ" }
'BITTI'
'''

b64 = base64.b64encode(PS1.encode('utf-16-le')).decode()
k = Kopru(bekle=120)
k.ac()
r = k.cagri('sh', {'cmd': f'C:\\Windows\\SysWOW64\\WindowsPowerShell\\v1.0\\powershell.exe -NoProfile -EncodedCommand {b64}'}, timeout=110)
ret = r.get('ret', {})
print('exit:', ret.get('exit'))
print(ret.get('out', '')[:3000])
k.kapat()
