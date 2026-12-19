#!/usr/bin/env python3
"""V484-1: VM'de VMware Tools 13.1.10 SVGA surucusunu hazirla.
ISO hash dogrula -> mount -> setup.exe'den MSI dilimle (RWMV ofset 1408300)
-> msiexec /a yonetimsel coz -> vm3d.inf bul.
"""
import sys, os, json, base64, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
ISO = f'{KOK}\\vmtools1310.iso'
LOKAL_ISO = '/home/z/my-project/work/vmtools_13.1.10.iso'

lokal_sha = hashlib.sha256(open(LOKAL_ISO, 'rb').read()).hexdigest().upper()
print(f'[lokal sha] {lokal_sha}')

k = Kopru(bekle=45)
k.ac()

def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    ret = r.get('ret', {})
    return ret.get('out', ''), ret.get('exit', -1)

# 1) hash
cik, _ = sh(f'certutil -hashfile "{ISO}" SHA256 | findstr /v "hash"', 60)
vm_sha = cik.strip().splitlines()[0].strip().upper() if cik.strip() else '?'
print(f'[vm sha]    {vm_sha}')
eslesti = vm_sha == lokal_sha
print(f'[hash] eslesti={eslesti}')
if not eslesti:
    print('!! ISO hash uyusmadi — devam EDILMIYOR')
    k.kapat(); sys.exit(1)

# 2) PS1 yaz (saf ASCII)
PS1 = r"""
$ErrorActionPreference = 'Continue'
$kok = 'C:\Users\Admib\Desktop\zbx4_yeni_kopru'
$iso = "$kok\vmtools1310.iso"
Write-Output '=== MOUNT ==='
try {
  $m = Mount-DiskImage -ImagePath $iso -PassThru
  $dl = ($m | Get-Volume).DriveLetter
  Write-Output "SURUCU=$dl"
} catch { Write-Output ("MOUNT_HATA=" + $_.Exception.Message); exit 1 }
$setup = "${dl}:\setup.exe"
if (-not (Test-Path $setup)) { $setup = "${dl}:\SETUP.EXE" }
Write-Output "SETUP=$setup"
Write-Output '=== MSI DILIMLE ==='
$fs = [IO.File]::OpenRead($setup)
$fs.Position = 1408300
$out = [IO.File]::Create("$kok\VT.msi")
$fs.CopyTo($out)
$out.Close(); $fs.Close()
Write-Output ("MSI_BOYUT=" + (Get-Item "$kok\VT.msi").Length)
Dismount-DiskImage -ImagePath $iso | Out-Null
Write-Output '=== ADMIN EXTRACT (msiexec /a) ==='
$p = Start-Process msiexec -ArgumentList '/a', "`"$kok\VT.msi`"", '/qn', "TARGETDIR=`"$kok\VTx`"" -Wait -PassThru
Write-Output ("MSIEXEC_EXIT=" + $p.ExitCode)
Write-Output '=== VM3D ARA ==='
Get-ChildItem -Path "$kok\VTx" -Recurse -Filter vm3d.inf -ErrorAction SilentlyContinue | ForEach-Object { Write-Output ("VM3D=" + $_.FullName) }
Get-ChildItem -Path "$kok\VTx" -Recurse -Filter vm3dum*.dll -ErrorAction SilentlyContinue | ForEach-Object { Write-Output ("VM3DUM=" + $_.FullName) }
Get-ChildItem -Path "$kok\VTx" -Recurse -Filter vmgfx*.inf -ErrorAction SilentlyContinue | ForEach-Object { Write-Output ("VMGFX=" + $_.FullName) }
Write-Output '=== BITTI ==='
"""
b64 = base64.b64encode(PS1.encode('ascii')).decode()
r = k.cagri('fs.write', {'path': f'{KOK}\\v484_surucu.ps1', 'b64': b64}, 30)
print('[ps1]', r.get('ret', {}).get('bytes'), 'bayt')

# 3) calistir (msiexec /a uzun surebilir)
cik, kod = sh(f'powershell -NoProfile -ExecutionPolicy Bypass -File "{KOK}\\v484_surucu.ps1"', 420)
print(cik)
print(f'[exit={kod}]')
k.kapat()
json.dump({'vm_sha': vm_sha, 'lokal_sha': lokal_sha, 'eslesti': eslesti,
           'cikti': cik}, open('/home/z/my-project/scripts/v484_1_surucu.json', 'w'), indent=1)
