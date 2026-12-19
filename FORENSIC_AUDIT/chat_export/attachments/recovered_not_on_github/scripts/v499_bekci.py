#!/usr/bin/env python3
"""V499 BEKÇİ — ajan canlanana kadar saatlerce yoklar (log her deneme).
Ajan görünür görünce v499_tur.py'yi YENİDEN başlatır (yükleme→koşu→izleme→SS).
Kullanım: nohup python3 scripts/v499_bekci.py > /tmp/v499_bekci.log 2>&1 &
"""
import json, os, subprocess, time

KOK = '/home/z/my-project'
LOG = open(f'{KOK}/scripts/v499_bekci.log', 'a', buffering=1)

def P(m):
    satir = time.strftime('%H:%M:%S') + ' ' + str(m)
    print(satir, flush=True); LOG.write(satir + '\n')

import importlib.util
spec = importlib.util.spec_from_file_location('zbx', f'{KOK}/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

def ajan_hazir_mi():
    try:
        k = zbx.Kopru(bekle=10); k.ac()
        try:
            r = k.cagri('sh', {'cmd': 'echo hazir'}, 8)
            ret = r.get('ret')
            return isinstance(ret, dict) and 'hazir' in str(ret.get('out', ''))
        finally:
            k.kapat()
    except Exception as e:
        return False

P('BEKÇİ başladı — ajan yoklaması (her ~40 sn, süresiz)')
for tur_say in range(1500):        # ~16 saat
    if ajan_hazir_mi():
        P('AJAN CANLI — orkestratör tetikleniyor')
        subprocess.run(['python3', f'{KOK}/scripts/v499_tur.py'])
        P('orkestratör turu bitti')
        break
    if tur_say % 15 == 0:
        P(f'({tur_say}) ajan hâlâ offline — bekleniyor')
    time.sleep(30)
else:
    P('bekçi süresi doldu')
LOG.close()
