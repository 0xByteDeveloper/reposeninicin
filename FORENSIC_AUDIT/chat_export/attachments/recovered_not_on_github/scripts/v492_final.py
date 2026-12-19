#!/usr/bin/env python3
"""Final: surec temizligi + son zbx shot + kanit klasorunu tamamla."""
import sys, os, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import Kopru, sh, ps, kaydet, KANIT, MWH

def ana():
    k = Kopru(bekle=45); k.ac()
    try:
        print('== son durum ==')
        print(sh(k, 'tasklist /fi "IMAGENAME eq mwh_v492c.exe" | findstr /i mwh').strip() or '(host kapanmis)')
        # host'u kapat — kanit zaten toplandi
        sh(k, 'taskkill /f /im mwh_v492c.exe >nul 2>&1 & echo KAPAT')
        # son tam ekran
        try:
            yanit = k.cagri('shot', {}, timeout=60)
            b64 = yanit.get('ret', {}).get('png_b64') or yanit.get('ret', {}).get('b64')
            if b64:
                ham = base64.b64decode(b64)
                open(f'{KANIT}/final_zbx_shot.png', 'wb').write(ham)
                print(f'[kanit] final shot: {len(ham)} bayt')
        except Exception as e:
            print('shot hatasi', e)
        # kalkan son log kaydet (H turu)
        klog = ps(k, f"$f=Get-ChildItem '{os.environ.get(chr(80)+chr(67), r'C:\\Users\\Admib')}\\Desktop\\logs\\kalkan_*.log' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName }}").strip()
        if klog:
            out = sh(k, f'type "{klog}"', bekle=45)
            kaydet('h_kalkan_tam.txt', out)
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
