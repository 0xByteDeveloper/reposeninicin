#!/usr/bin/env python3
"""V500 — Sadece yamalı DLL'i PC'ye NAZİK yükle.
- parçalar: parts/dll499.NNN.b64 (128KB, resume boyut-eşleşmeli)
- merge: copy /b parts/dll499.*.b64 -> metin2-mobware-v3.dll.NEW
- SHA256 doğrula -> orijinali .ORIGINAL.dll olarak yedekle, NEW'u metin2-mobware-v3.dll yap
Gentle: parçalar arası 0.6s bekleme, hata başına 3 deneme + 2.5s, her 12 parçada ajan yoklaması.
Log: scripts/v500_yukle.log
"""
import base64, hashlib, importlib.util, time, sys, re

KOK = '/home/z/my-project'
LOG = open(f'{KOK}/scripts/v500_yukle.log', 'a', buffering=1)

def P(*a):
    m = ' '.join(str(x) for x in a)
    print(m, flush=True)
    LOG.write(m + '\n')

spec = importlib.util.spec_from_file_location('zbx', f'{KOK}/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'
PCH = 128 * 1024
YEREL = f'{KOK}/download/metin2-mobware-v3.dll.VM499.dll'
HEDEF_AD = 'metin2-mobware-v3.dll'
PARCA_ON = 'dll499'
BEKLENEN_SHA = hashlib.sha256(open(YEREL, 'rb').read()).hexdigest()
P(f'=== V500 DLL yukleme {time.strftime("%H:%M:%S")} — SHA {BEKLENEN_SHA[:16]}…')


def tur(k, cmd, sn=30):
    r = k.cagri('sh', {'cmd': cmd}, sn)
    return (r.get('ret') or {}).get('out', ''), (r.get('ret') or {}).get('exit')


k = zbx.Kopru(bekle=25); k.ac()
try:
    tur(k, rf'if not exist {PCD}\parts mkdir {PCD}\parts', 20)
    ham = open(YEREL, 'rb').read()
    b64 = base64.b64encode(ham).decode()
    n = (len(b64) + PCH - 1) // PCH
    P(f'{len(ham)} B -> {n} parca')

    # mevcut parcalar (resume)
    out, _ = tur(k, rf'dir {PCD}\parts\{PARCA_ON}.*.b64 2>nul', 30)
    mevcut = {}
    for satir in (out or '').replace('\r', '').split('\n'):
        if PARCA_ON + '.' in satir and satir.strip().endswith('.b64'):
            try:
                parca = satir.split()[-1]
                boyut = int(satir.split()[-2].replace(',', ''))
                idx = int(parca.split('.')[-3])
                mevcut[idx] = boyut
            except Exception:
                pass
    beklenen = {i: len(b64[i*PCH:(i+1)*PCH]) for i in range(n)}
    P(f'resume: {len(mevcut)} parca zaten var')

    bas = time.time(); hata = 0
    for i in range(n):
        if mevcut.get(i) == beklenen[i]:
            continue
        ok = False
        for deneme in range(3):
            r = k.cagri('fs.write', {'path': rf'{PCD}\parts\{PARCA_ON}.{i:03d}.b64',
                                     'b64': b64[i*PCH:(i+1)*PCH]}, 25)
            if isinstance(r.get('ret'), dict) and r['ret'].get('path'):
                ok = True; break
            time.sleep(2.5)
        if not ok:
            hata += 1
            P(f'  parca {i} YAZILAMADI (3 deneme)')
        time.sleep(0.6)
        if (i + 1) % 12 == 0:
            out, _ = tur(k, 'echo .', 10)
            P(f'  {i+1}/{n} ({time.time()-bas:.0f}s) ajan canli')
    P(f'parcalar bitti ({time.time()-bas:.0f}s, hata {hata})')
    if hata > 2:
        P('fazla hata — dur'); k.kapat(); sys.exit(1)

    # birleştir + SHA
    for deneme in range(3):
        birles = rf'del /f /q "{PCD}\{HEDEF_AD}.NEW" & copy /b "{PCD}\parts\{PARCA_ON}.*.b64" "{PCD}\{HEDEF_AD}.NEW"'
        out, _ = tur(k, birles, 90)
        out2, _ = tur(k, rf'certutil -hashfile "{PCD}\{HEDEF_AD}.NEW" SHA256', 40)
        m = re.search(r'[0-9a-f]{64}', out2 or '')
        sha = m.group(0) if m else 'YOK'
        if sha.lower() == BEKLENEN_SHA.lower():
            P(f'SHA ESLESMEYI DOGRULADI: {sha[:16]}…')
            # yedekle + takas et
            tur(k, rf'if not exist "{PCD}\{HEDEF_AD}.ORIGINAL.dll" copy /y "{PCD}\{HEDEF_AD}" "{PCD}\{HEDEF_AD}.ORIGINAL.dll"', 40)
            tur(k, rf'move /y "{PCD}\{HEDEF_AD}.NEW" "{PCD}\{HEDEF_AD}"', 40)
            out3, _ = tur(k, rf'certutil -hashfile "{PCD}\{HEDEF_AD}" SHA256', 40)
            m3 = re.search(r'[0-9a-f]{64}', out3 or '')
            P(f'nihai hedef SHA: {m3.group(0) if m3 else "?"}')
            break
        P(f'SHA uyusmadi ({sha[:16] if sha != "YOK" else "YOK"}) — tekrar deneme {deneme+1}')
    else:
        P('BIRLESTIRME BASARISIZ'); k.kapat(); sys.exit(1)
    P('=== DLL YUKLEME TAMAM ===')
finally:
    k.kapat()
