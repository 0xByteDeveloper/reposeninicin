#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-15: DLL'lerde gömülü yol/dosya-adı dizeleri ara (ASCII + UTF-16)."""
import re

for dll in ('metin2-mobware-v3.dll', 'metin2-mobware-v3.UNPACKED.dll',
            'Singularity_final.dll', 'Singularity_final.UNPACKED.dll'):
    data = open(f'/home/z/my-project/work/binaries/{dll}', 'rb').read()
    print(f'=== {dll} ({len(data):,} bayt) ===')
    buldu = set()
    # ASCII desenler
    for pat in (rb'[A-Za-z]:\\[ -~]{4,60}', rb'[ -~]{0,20}[Mm]etin2[ -~]{0,30}',
                rb'[ -~]{0,20}[Mm]obware[ -~]{0,30}', rb'[ -~]{0,16}\.dll[ -~]{0,8}'):
        for m in re.finditer(pat, data):
            s = m.group()
            if len(s) > 4:
                buldu.add(('ASCII', s[:80]))
    # UTF-16 desenler
    try:
        utf16 = data.decode('utf-16-le', errors='ignore')
        for pat in ('[A-Za-z]:\\\\[ -~]{4,60}', '[ -~]{0,20}[Mm]etin2[ -~]{0,25}',
                    '[ -~]{0,20}[Mm]obware[ -~]{0,25}'):
            for m in re.finditer(pat, utf16):
                s = m.group()
                if len(s) > 4:
                    buldu.add(('UTF16', s[:80]))
    except Exception:
        pass
    for tip, s in sorted(buldu)[:30]:
        print(f'  {tip}: {s!r}')
    if not buldu:
        print('  (yok)')
