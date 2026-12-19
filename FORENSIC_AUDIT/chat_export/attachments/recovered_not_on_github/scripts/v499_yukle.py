#!/usr/bin/env python3
"""V499 — PC'ye yamalı çiftin + koşu motorunun NAZİK yüklemesi.
Yüklenenler:
  1. metin2-mobware-v3-loader.VM499.exe  (66 cpuid→xor yamalı loader)
  2. metin2-mobware-v3.dll.VM499.dll    (71 yamalı DLL → orijinal adı üstüne, orijinal yedeklenir)
  3. v499_kosu.ps1                       (Add-Type C# çalışma-zamanı yamalayıcı + koşu motoru)
Hedef: C:\\Users\\Admib\\Desktop\\mobware_mt2\\ — 128KB parça, tam tur-gidiş-dönüş.
"""
import base64, hashlib, importlib.util, time, sys, re

spec = importlib.util.spec_from_file_location('zbx', '/home/z/my-project/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'
PCH = 128 * 1024

GOREVLER = [
    ('/home/z/my-project/download/metin2-mobware-v3-loader.VM499.exe',
     'metin2-mobware-v3-loader.VM499.exe', 'loader499'),
    ('/home/z/my-project/download/metin2-mobware-v3.dll.VM499.dll',
     'metin2-mobware-v3.dll', 'dll499'),
]

def tur(k, cmd, sn=30):
    r = k.cagri('sh', {'cmd': cmd}, sn)
    return (r.get('ret') or {}).get('out', ''), (r.get('ret') or {}).get('exit')

def parcalari_yukle(k, yerel, parca_on):
    ham = open(yerel, 'rb').read()
    b64 = base64.b64encode(ham).decode()
    n = (len(b64) + PCH - 1) // PCH
    print(f'  {parca_on}: {len(ham)} B → {n} parça', flush=True)
    # mevcut parçaları boyutla eşleştir (resume)
    out, _ = tur(k, rf'dir {PCD}\parts\{parca_on}.*.b64 2>nul', 30)
    mevcut = {}
    for satir in (out or '').replace('\r', '').split('\n'):
        if parca_on + '.' in satir and satir.strip().endswith('.b64'):
            try:
                parca = satir.split()[-1]
                boyut = int(satir.split()[-2].replace(',', ''))
                idx = int(parca.split('.')[-3])
                mevcut[idx] = boyut
            except Exception:
                pass
    beklenen = {i: len(b64[i*PCH:(i+1)*PCH]) for i in range(n)}
    bas = time.time(); hata = 0
    for i in range(n):
        if mevcut.get(i) == beklenen[i]:
            continue
        ok = False
        for deneme in range(3):
            r = k.cagri('fs.write',
                        {'path': rf'{PCD}\parts\{parca_on}.{i:03d}.b64',
                         'b64': b64[i*PCH:(i+1)*PCH]}, 25)
            if isinstance(r.get('ret'), dict) and r['ret'].get('path'):
                ok = True; break
            time.sleep(1.2)
        if not ok: hata += 1
        if (i+1) % 12 == 0:
            print(f'    {i+1}/{n} ({time.time()-bas:.0f}s, hata {hata})', flush=True)
    print(f'  parçalar bitti ({time.time()-bas:.0f}s, hata {hata}, resume-atlandı {sum(1 for i in range(n) if mevcut.get(i)==beklenen[i])})', flush=True)
    return n

def birlestir(k, parca_on, hedef_ad, beklenen_sha):
    birles = rf'copy /b "{PCD}\parts\{parca_on}.*.b64" "{PCD}\{hedef_ad}"'
    out, exit = tur(k, birles, 60)
    print(f'  birleştirme: {out.strip()[:80]}')
    out, _ = tur(k, rf'certutil -hashfile "{PCD}\{hedef_ad}" SHA256', 40)
    m = re.search(r'[0-9a-f]{64}', out or '')
    sha = m.group(0) if m else 'YOK'
    if sha.lower() == beklenen_sha.lower():
        print(f'  ✓ SHA birebir: {sha[:16]}…')
        return True
    print(f'  ✗ SHA uyuşmazlığı: {sha[:16]}… beklenen {beklenen_sha[:16]}…')
    return False

k = zbx.Kopru(bekle=30); k.ac()
try:
    tur(k, rf'if not exist {PCD}\parts mkdir {PCD}\parts', 20)
    for yerel, hedef_ad, parca_on in GOREVLER:
        sha = hashlib.sha256(open(yerel, 'rb').read()).hexdigest()
        print(f'\n== {hedef_ad} (SHA256 {sha[:16]}…)', flush=True)
        parcalari_yukle(k, yerel, parca_on)
        for deneme in range(3):
            if birlestir(k, parca_on, hedef_ad, sha):
                break
        else:
            print('  BİRLEŞTİRME BAŞARISIZ — dur.'); k.kapat(); sys.exit(1)

    # DLL yedeği: orijinal dll → .ORIGINAL.dll (yalnız ilk kez)
    out, _ = tur(k, rf'if not exist "{PCD}\metin2-mobware-v3.dll.ORIGINAL.dll" copy /y "{PCD}\metin2-mobware-v3.dll" "{PCD}\metin2-mobware-v3.dll.ORIGINAL.dll"', 30)
    print(f'  dll yedeği: {out.strip()[:60]}')

    # koşu motoru (ps1) — tek parça
    ps1 = base64.b64encode(open('/home/z/my-project/download/v499_kosu.ps1', 'rb').read()).decode()
    r = k.cagri('fs.write', {'path': rf'{PCD}\v499_kosu.ps1', 'b64': ps1}, 25)
    print(f'  v499_kosu.ps1: {(r.get("ret") or {}).get("path", "HATA")}')

    # sahne özeti
    out, _ = tur(k, rf'dir /b "{PCD}"', 25)
    print('\n=== PC sahne dosyaları ===')
    print(out)
finally:
    k.kapat()
