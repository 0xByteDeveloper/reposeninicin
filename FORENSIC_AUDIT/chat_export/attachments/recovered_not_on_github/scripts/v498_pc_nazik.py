#!/usr/bin/env python3
"""V498 — NAZİK yükleyici (kanıtlanmış desen): 128KB parça, tam tur-gidiş-dönüş,
yanıt gelmezse 2 deneme. Resume: PC'deki mevcut parçaları dir'den tespit edip atlar.
Kullanım: python3 v498_pc_nazik.py [loader|dll]
"""
import base64, importlib.util, time, hashlib, sys

spec = importlib.util.spec_from_file_location('zbx', '/home/z/my-project/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'
PCH = 128 * 1024
HANGI = sys.argv[1] if len(sys.argv) > 1 else 'loader'
DOSYA = {
    'loader': ('/home/z/my-project/work/unp/loader.OEP.exe', 'metin2-mobware-v3-loader.exe'),
    'dll':    ('/home/z/my-project/work/unp/dll.OEP.dll',   'metin2-mobware-v3.dll'),
}[HANGI]

k = zbx.Kopru(bekle=30); k.ac()

def dir_parcalar(hedef):
    r = k.cagri('sh', {'cmd': rf'dir {PCD}\parts\{hedef}.*.b64 2>nul'}, 30)
    out = (r.get('ret') or {}).get('out', '')
    bilgi = {}
    for satir in out.replace('\r', '').split('\n'):
        if hedef + '.' in satir and satir.strip().endswith('.b64'):
            parca = satir.split()[-1]
            try:
                boyut = int(satir.split()[-2].replace(',', ''))
                idx = int(parca.split('.')[-3])
                bilgi[idx] = boyut
            except Exception:
                pass
    return bilgi

try:
    k.cagri('sh', {'cmd': rf'if not exist {PCD}\parts mkdir {PCD}\parts'}, 20)
    yerel, hedef = DOSYA
    ham = open(yerel, 'rb').read()
    b64 = base64.b64encode(ham).decode()
    n = (len(b64) + PCH - 1) // PCH
    beklenen = {i: (len(b64[i*PCH:(i+1)*PCH]) // 4) * 3 for i in range(n)}
    print(f'{hedef}: {len(ham)} B → {n} parça (SHA256 {hashlib.sha256(ham).hexdigest()[:16]}…)', flush=True)

    mevcut = dir_parcalar(hedef)
    bas = time.time()
    hata = []
    for i in range(n):
        if mevcut.get(i) == beklenen[i]:
            continue
        ok = False
        for deneme in range(3):
            r = k.cagri('fs.write',
                        {'path': rf'{PCD}\parts\{hedef}.{i:03d}.b64',
                         'b64': b64[i*PCH:(i+1)*PCH]}, 25)
            if isinstance(r.get('ret'), dict) and r['ret'].get('path'):
                ok = True; break
            time.sleep(1.5)
        if not ok:
            hata.append(i)
        if (i+1) % 10 == 0:
            print(f'  {i+1}/{n} ({time.time()-bas:.0f}s, hata {len(hata)})', flush=True)
    print(f'BİTTİ: hatalı parçalar: {hata}', flush=True)
finally:
    k.kapat()
