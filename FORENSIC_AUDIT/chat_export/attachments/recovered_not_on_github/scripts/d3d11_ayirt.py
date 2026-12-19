#!/usr/bin/env python3
"""D3D11 ayrim testi: 64-bit ve 32-bit PowerShell'de WARP cihaz denemesi."""
import sys, base64
sys.path.insert(0, '/home/z/my-project/scripts')
from zbx import Kopru

PS = open('/home/z/my-project/work/bat/d3d11_test.ps1', 'r').read()
VM_PS = r"C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\bat\d3d11_test.ps1"

k = Kopru(bekle=120)
k.ac()
try:
    r1 = k.cagri('fs.write', {"path": VM_PS, "b64": base64.b64encode(PS.encode('utf-16-le')).decode()}, timeout=30)
    print("yaz (utf16):", r1.get('ret', r1))
    # utf16 BOM'suz sorun olabilir — utf-8 olarak da yazalim, PS -File okur
    r1b = k.cagri('fs.write', {"path": VM_PS, "b64": base64.b64encode(PS.encode()).decode()}, timeout=30)
    print("yaz (utf8):", r1b.get('ret', r1b))
    for bits in ('', 'C:\\Windows\\SysWOW64\\WindowsPowerShell\\v1.0\\'):
        exe = (bits + 'powershell.exe') if bits else 'powershell.exe'
        r = k.cagri('sh', {"cmd": f'{exe} -NoProfile -ExecutionPolicy Bypass -File "{VM_PS}"'}, timeout=90)
        ret = r.get('ret', {})
        print(f"[{exe}] exit={ret.get('exit')}")
        print(ret.get('out', '')[:500])
finally:
    k.kapat()
