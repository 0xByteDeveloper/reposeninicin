#!/usr/bin/env python3
"""V483 teslimat: VM'den kanit dosyalarini indir -> download/v483_kanit/"""
import sys, os, base64
sys.path.insert(0, '/home/z/my-project/scripts')
from zbx import Kopru

LOGS = r"C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\logs"
DOSYALAR = [
    (r"C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\logs\host_756.log", "v483_host756_mobware36dk.log"),
    (r"C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\logs\host_4932.log", "v483_host4932_v483i_crash.log"),
    (r"C:\Users\Admib\Desktop\zbx4_yeni_kopru\tools\logs\dxdiag.txt", "v483_dxdiag.txt"),
]
HEDEF = '/home/z/my-project/download/v483_kanit'
os.makedirs(HEDEF, exist_ok=True)

k = Kopru(bekle=90)
k.ac()
try:
    for kaynak, ad in DOSYALAR:
        r = k.cagri('fs.read', {"path": kaynak}, timeout=60)
        ret = r.get('ret', {})
        b64 = ret.get('b64')
        if not b64:
            print(f"[YOK] {kaynak}: {json.dumps(ret, default=str)[:120] if False else 'bos'}")
            continue
        veri = base64.b64decode(b64)
        yol = os.path.join(HEDEF, ad)
        open(yol, 'wb').write(veri)
        print(f"[OK] {ad}: {len(veri):,} bayt")
    # mw_strings zaten /tmp'de
    import shutil
    shutil.copy('/tmp/mw_strings.txt', os.path.join(HEDEF, 'mw_strings_48094.txt'))
    print("[OK] mw_strings_48094.txt kopyalandi")
finally:
    k.kapat()
