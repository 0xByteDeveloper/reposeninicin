#!/usr/bin/env python3
r"""V501 LOADER YÜKLEME — yamalı loader'ı (VM499.exe) 16KB nazik parçalarla PC'ye aktar.
Yükleme → merge → SHA doğrula → orijinali .ORIGINAL.exe'ye yedek → takas.
Log: scripts/v501_yukle.log
Bitince 'YUKLEME_TAMAM' veya hata yazar.
"""
import base64, hashlib, importlib.util, json, time, re, sys

KOK = '/home/z/my-project'
LOG = open(f'{KOK}/scripts/v501_yukle.log', 'a', buffering=1)

def P(*a):
    m = ' '.join(str(x) for x in a)
    print(time.strftime('%H:%M:%S'), m, flush=True)
    LOG.write(time.strftime('%H:%M:%S') + ' ' + m + '\n')

spec = importlib.util.spec_from_file_location('zbx', f'{KOK}/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'
YEREL = f'{KOK}/download/metin2-mobware-v3-loader.VM499.exe'
HEDEF = rf'{PCD}\metin2-mobware-v3-loader.exe'
PCH = 16 * 1024
PARCA_ON = 'ldr501'


def tur(k, cmd, sn=30):
    r = k.cagri('sh', {'cmd': cmd}, sn)
    return (r.get('ret') or {}).get('out', ''), (r.get('ret') or {}).get('exit')


def ana():
    ham = open(YEREL, 'rb').read()
    sha = hashlib.sha256(ham).hexdigest()
    b64 = base64.b64encode(ham).decode()
    n = (len(b64) + PCH - 1) // PCH
    P(f'LOADER: {len(ham)} B → {n} parca (16KB) — SHA {sha[:16]}…')

    k = zbx.Kopru(bekle=15); k.ac()
    try:
        tur(k, rf'if not exist {PCD}\parts mkdir {PCD}\parts', 20)
        out, _ = tur(k, rf'dir {PCD}\parts\{PARCA_ON}.*.b64 2>nul', 40)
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
        P(f'resume: {sum(1 for i in range(n) if mevcut.get(i)==beklenen[i])}/{n} parca hazir')
        bas, hata = time.time(), 0
        for i in range(n):
            if mevcut.get(i) == beklenen[i]:
                continue
            ok = False
            for deneme in range(3):
                r = k.cagri('fs.write', {'path': rf'{PCD}\parts\{PARCA_ON}.{i:04d}.b64',
                                         'b64': b64[i*PCH:(i+1)*PCH]}, 20)
                if isinstance(r.get('ret'), dict) and r['ret'].get('path'):
                    ok = True; break
                time.sleep(2.0)
            if not ok:
                hata += 1
                P(f'  !! parca {i} yazilmadi — AJAN OLMUS OLABILIR, duruyorum')
                return 1
            time.sleep(0.25)
            if (i + 1) % 32 == 0:
                P(f'  {i+1}/{n} ({time.time()-bas:.0f}s)')
        P(f'parcalar bitti ({time.time()-bas:.0f}s, hata {hata})')
        if hata:
            return 1
        for deneme in range(3):
            tur(k, rf'del /f /q "{PCD}\metin2-mobware-v3-loader.NEW" & copy /b "{PCD}\parts\{PARCA_ON}.*.b64" "{PCD}\metin2-mobware-v3-loader.NEW"', 180)
            out2, _ = tur(k, rf'certutil -hashfile "{PCD}\metin2-mobware-v3-loader.NEW" SHA256', 60)
            m = re.search(r'[0-9a-f]{64}', out2 or '')
            if m and m.group(0).lower() == sha.lower():
                P(f'SHA DOGRULANDI: {sha[:16]}…')
                tur(k, rf'if not exist "{PCD}\metin2-mobware-v3-loader.ORIGINAL.exe" copy /y "{PCD}\metin2-mobware-v3-loader.exe" "{PCD}\metin2-mobware-v3-loader.ORIGINAL.exe"', 60)
                tur(k, rf'move /y "{PCD}\metin2-mobware-v3-loader.NEW" "{PCD}\metin2-mobware-v3-loader.exe"', 60)
                P('YUKLEME_TAMAM')
                return 0
            P(f'SHA uyusmadi — tekrar ({deneme+1})')
        return 1
    finally:
        k.kapat()


if __name__ == '__main__':
    sys.exit(ana())
