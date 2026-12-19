#!/usr/bin/env python3
"""V482-0: Import tablolarindan D3DX/D3D surumu tespiti (pefile ile).

Hedef: Singularity + Mobware DLL'leri hangi d3dx9_XX.dll'i istiyor?
O boş panel host + stub ona gore kodlanacak.
Cikti: scripts/v482_0_d3dx.json
"""
import json
import pefile

BIN = '/home/z/my-project/work/binaries'
DOSYALAR = [
    'Singularity_final.UNPACKED.dll',
    'metin2-mobware-v3.UNPACKED.dll',
    'Singularity.vmp.dll',
    'metin2-mobware-v3.dll',
    'Singularity_final.dll',
]

sonuc = {}
for ad in DOSYALAR:
    yol = f'{BIN}/{ad}'
    try:
        pe = pefile.PE(yol, fast_load=True)
        pe.parse_data_directories(
            directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
        girdiler = []
        for entry in (pe.DIRECTORY_ENTRY_IMPORT or []):
            isimler = [imp.name.decode('utf-8', 'replace') if imp.name
                       else f'ordinal_{imp.ordinal}'
                       for imp in entry.imports]
            girdiler.append({'dll': entry.dll.decode('utf-8', 'replace'),
                             'adet': len(isimler), 'isimler': isimler})
        d3d = [g for g in girdiler if 'd3d' in g['dll'].lower()]
        sonuc[ad] = {'makine': hex(pe.FILE_HEADER.Machine),
                     'dll_sayisi': len(girdiler),
                     'd3d_girdileri': d3d,
                     'tum_dll_isimleri': [g['dll'] for g in girdiler]}
        print(f'== {ad}: {len(girdiler)} DLL importu, '
              f'd3d: {[g["dll"] for g in d3d]}')
        for g in d3d:
            print(f'   {g["dll"]}: {g["adet"]} fonksiyon')
            print('     ' + ', '.join(g['isimler'][:24]) +
                  (' ...' if g['adet'] > 24 else ''))
        pe.close()
    except Exception as e:
        sonuc[ad] = {'hata': str(e)}
        print(f'== {ad}: HATA {e}')

with open('/home/z/my-project/scripts/v482_0_d3dx.json', 'w', encoding='utf-8') as f:
    json.dump(sonuc, f, ensure_ascii=False, indent=1)
print('\n[kayit] scripts/v482_0_d3dx.json')
