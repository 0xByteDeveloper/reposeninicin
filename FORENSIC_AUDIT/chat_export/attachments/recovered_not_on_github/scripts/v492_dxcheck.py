#!/usr/bin/env python3
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh

def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        for d in ('d3d11.dll', 'd3dx11_43.dll', 'D3DCompiler_43.dll', 'd3d9.dll', 'd3dx9_43.dll', 'dxgi.dll'):
            out = sh(k, f'if exist "C:\\Windows\\SysWOW64\\{d}" (echo VAR) else (echo YOK)', bekle=30).strip()
            print(f'  SysWOW64\\{d}: {out}')
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
