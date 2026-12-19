#!/usr/bin/env python3
"""V482-3: VM saha keşfi (İş-A) — köprü üzerinden toplu recon.

Amaçlar:
 1) admin/düzey + agent yolu
 2) zbx4_yeni_kopru klasörü var mı? tools ağacı açılacak
 3) SysWOW64/System32: d3dx9_43, d3dx11_43, D3DCOMPILER_43, d3d9, d3d11 var mı?
 4) fs.* komutlarının arg şemaları (fs.ls/fs.write için args adları)
 5) ps.list çıktı biçimi (sonradan süreç izleme için)
Çıktı: scripts/v482_3_recon.json
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'

CAGRILAR = [
    ('admin_duzey', 'sh', {'cmd': 'whoami /groups | findstr /i "S-1-16" & echo --- & ver'}),
    ('agent_yolu', 'sh', {'cmd':
        'wmic process where "name=\'zbagent.exe\'\'" get ProcessId,ExecutablePath /format:list 2>&1 | findstr /i "="'}),
    ('masaustu', 'sh', {'cmd':
        f'dir /b "C:\\Users\\Admib\\Desktop" & echo ===KOPRU=== & dir /b "{KOK}" 2>&1 & echo ===TOOLS=== & dir /b "{KOK}\\tools" 2>&1'}),
    ('d3dx_kutuphane', 'sh', {'cmd':
        'dir /b C:\\Windows\\SysWOW64\\d3dx9_*.dll C:\\Windows\\SysWOW64\\d3dx11_*.dll '
        'C:\\Windows\\SysWOW64\\D3DCOMPILER_*.dll C:\\Windows\\SysWOW64\\d3d9.dll '
        'C:\\Windows\\SysWOW64\\d3d11.dll 2>&1 & echo ===64bit=== '
        '& dir /b C:\\Windows\\System32\\d3dx9_43.dll C:\\Windows\\System32\\d3dx11_43.dll 2>&1'}),
    ('metin2_iz', 'sh', {'cmd':
        'dir /b /s "C:\\Users\\Admib\\Desktop\\*.dll" 2>&1 & echo === & '
        'dir /b "C:\\Program Files (x86)" 2>&1 | findstr /i "metin" & '
        'dir /b "C:\\Program Files" 2>&1 | findstr /i "metin" & echo OK'}),
    ('fs_ls_deneme', 'fs.ls', {'path': 'C:\\Users\\Admib\\Desktop'}),
    ('fs_ls_deneme2', 'fs.ls', {'yol': 'C:\\Users\\Admib\\Desktop'}),
    ('ps_list', 'ps.list', {}),
    ('fs_write_deneme', 'fs.write', {'path': f'{KOK}\\__deneme.txt',
                                     'data_b64': 'WkJYIFY0ODIgZmlzX3dyaXRlIGRlbmVtZQ=='}),
]

k = Kopru(bekle=30)
k.ac()
sonuc = {}
for ad, cmd, args in CAGRILAR:
    t0 = time.time()
    r = k.cagri(cmd, args, 35)
    sure = round(time.time() - t0, 2)
    sonuc[ad] = {'cmd': cmd, 'args': args, 'sure_sn': sure, 'ret': r.get('ret', r)}
    print(f'== {ad} ({sure}s) ==')
    print(json.dumps(r.get('ret', r), ensure_ascii=False, default=str)[:1200])
    print()
k.kapat()

json.dump(sonuc, open('/home/z/my-project/scripts/v482_3_recon.json', 'w'),
          ensure_ascii=False, indent=1, default=str)
print('[kayit] scripts/v482_3_recon.json')
