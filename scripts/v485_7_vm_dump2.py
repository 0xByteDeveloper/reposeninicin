#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V485-7: dump_host.exe'i VM'ye kur, iki hedefte (vmp orijinal + UNPACKED) çalıştır,
snapshot'ları geri getir. Parça: 100KB raw -> b64."""
import sys, os, time, base64, hashlib, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru\\tools'
DZ = f'{KOK}\\__dz'
YEREL = '/home/z/my-project/work/tools_bin/dump_host.exe'
CIKTI = '/home/z/my-project/scripts/v485_sdumps'
os.makedirs(CIKTI, exist_ok=True)

ham = open(YEREL, 'rb').read()
sha = hashlib.sha256(ham).hexdigest()
print(f'dump_host.exe: {len(ham):,}B sha256={sha[:16]}')

k = Kopru(bekle=60)
k.ac()
def sh(cmd, bekle=30):
    r = k.cagri('sh', {'cmd': cmd}, bekle)
    return r.get('ret', {}).get('out', ''), r.get('ret', {}).get('exit', -1)

# --- 1) parçalar ---
N = 100000
parcalar = [ham[i:i+N] for i in range(0, len(ham), N)]
yazildi = 0
for i, p in enumerate(parcalar):
    yol = f'{DZ}\\dh_{i:03d}.bin'
    r = k.cagri('fs.write', {'path': yol, 'b64': base64.b64encode(p).decode()}, 45)
    if r.get('ret', {}).get('bytes') == len(p):
        yazildi += 1
    else:
        print(f'parça {i} YAZILAMADI: {json.dumps(r)[:200]}')
print(f'parça: {yazildi}/{len(parcalar)}')

# --- 2) birleştir + doğrula ---
out, ex = sh(f'copy /b "{DZ}\\dh_*.bin" "{KOK}\\bin\\dump_host.exe" /y & certutil -hashfile "{KOK}\\bin\\dump_host.exe" SHA256 | findstr /v ":"', 30)
print('birleştir+hash:', out.strip()[:120])
if sha[:32].lower() not in out.lower():
    print('UYUŞMAZLIK — dur'); k.kapat(); sys.exit(1)

# --- 3) çalıştır: iki hedef ayrı süreçlerde ---
for etiket, dll in (('vmp', f'{KOK}\\dlls\\Singularity.vmp.dll'),
                    ('unp', f'{KOK}\\dlls\\Singularity.vmp.UNPACKED.dll')):
    print(f'--- {etiket}: {dll}')
    out, ex = sh(f'"{KOK}\\bin\\dump_host.exe" "{dll}" {etiket}', 60)
    print(out[:1500])

# --- 4) snapshot'ları getir ---
r = k.cagri('fs.ls', {'path': KOK}, 20)
for e in (r.get('ret', {}).get('entries') or []):
    if e.get('name', '').startswith('sdump_'):
        ad = e['name']
        rr = k.cagri('fs.read', {'path': f'{KOK}\\{ad}'}, 60)
        b64 = rr.get('ret', {}).get('b64')
        if b64:
            veri = base64.b64decode(b64)
            open(os.path.join(CIKTI, ad), 'wb').write(veri)
            print(f'[OK] {ad}: {len(veri):,}B')
        else:
            print(f'[YOK] {ad}')
k.kapat()
print('bitti')
