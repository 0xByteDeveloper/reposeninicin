#!/usr/bin/env python3
"""V483-5: duzeltilmis d3dx_host.exe'yi (D3DCompile arity + D3D11 driver tipi)
VM'e yukle — 2 parca fs.write + copy /b + SHA256 dogrula."""
import sys, os, base64, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
TOOLS = f'{KOK}\\tools'
DZ = f'{TOOLS}\\__dz'
KAYNAK = '/home/z/my-project/work/tools_bin/d3dx_host.exe'
HEDEF = f'{TOOLS}\\bin\\d3dx_host.exe'

k = Kopru(bekle=45)
k.ac()

def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

def yaz(path, veri, deneme=4):
    for d in range(deneme):
        r = k.cagri('fs.write', {'path': path,
                                 'b64': base64.b64encode(veri).decode()}, 45)
        if r.get('ret', {}).get('bytes') == len(veri):
            return True
        time.sleep(2 + d)
    return False

veri = open(KAYNAK, 'rb').read()
sha = hashlib.sha256(veri).hexdigest().upper()
print(f'[host] {len(veri):,} bayt sha={sha[:24]}...')
sh(f'md "{DZ}" 2>nul')
P = (len(veri) + 1) // 2
ok1 = yaz(f'{DZ}\\h0.bin', veri[:P])
ok2 = yaz(f'{DZ}\\h1.bin', veri[P:])
print(f'  h0={ok1} h1={ok2}')
if not (ok1 and ok2):
    print('!! parca hatasi'); k.kapat(); sys.exit(1)
sh(f'del /q "{HEDEF}" 2>nul')
sh(f'copy /b "{DZ}\\h0.bin"+"{DZ}\\h1.bin" "{HEDEF}" >nul', 60)
cik, _ = sh(f'certutil -hashfile "{HEDEF}" SHA256 | findstr /v "hash"', 45)
vm_sha = cik.strip().splitlines()[0].strip().upper() if cik else '?'
es = vm_sha.startswith(sha[:24])
print(f'[host] vm sha={vm_sha[:24]}... eslesti={es}')
sh(f'del /q "{DZ}\\h0.bin" "{DZ}\\h1.bin"')
k.kapat()
sys.exit(0 if es else 1)
