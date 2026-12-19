#!/usr/bin/env python3
"""v528_pc_d3dx_cek — PC'den (ZBX) 32-bit d3dx11_43.dll'i base64 parçalarla çek.
MobWare koşumu PC'de yapıldı → SysWOW64'teki d3dx11_43.dll = birebir referans native.
Parça disiplini: 12000 karakter (16KB MQTT sınırının altı).
"""
import importlib.util, json, base64, os, sys, time

KOK = '/home/z/my-project'
spec = importlib.util.spec_from_file_location('zbx', f'{KOK}/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

OUT = f'{KOK}/work/kur/d3dx11_43.dll'
os.makedirs(f'{KOK}/work/kur', exist_ok=True)

PS_YOL = "'C:\\Windows\\SysWOW64\\d3dx11_43.dll'"

def tur(k, cmd, sn=30):
    r = k.cagri('sh', {'cmd': cmd}, sn)
    return (r.get('ret') or {}).get('out', ''), r

def ana():
    k = zbx.Kopru(bekle=30); k.ac()
    try:
        out, _ = tur(k, 'echo ZBX-CANLI', 15)
        print(f'[0] ajan: {out.strip()[:40]!r}', flush=True)
        if 'ZBX-CANLI' not in out:
            print('[!] ajan yanıt vermiyor — duruyorum', flush=True)
            return 1

        out, _ = tur(k, 'dir C:\\Windows\\SysWOW64\\d3dx11_43.dll | findstr d3dx11_43')
        print(f'[1] SysWOW64: {out.strip()[:120]!r}', flush=True)

        ps_len = 'powershell -NoProfile -Command "[Convert]::ToBase64String([IO.File]::ReadAllBytes(' + PS_YOL + ')).Length"'
        out, _ = tur(k, ps_len)
        toplam = int(out.strip())
        print(f'[2] base64 uzunluk: {toplam:,}', flush=True)

        PARCA = 12000
        ham = []
        off = 0
        while off < toplam:
            n = min(PARCA, toplam - off)
            ps = ('powershell -NoProfile -Command "[Convert]::ToBase64String('
                  '[IO.File]::ReadAllBytes(' + PS_YOL + ')).Substring('
                  f'{off},{n})"')
            out, r = tur(k, ps, 30)
            out = out.strip()
            if len(out) != n:
                print(f'  !! parça hatası @ {off}: {len(out)} != {n} — tekrar', flush=True)
                time.sleep(1)
                out, r = tur(k, ps, 30)
                out = out.strip()
                if len(out) != n:
                    print('  !! parça tekrar hatalı — dur', flush=True)
                    return 1
            ham.append(out)
            off += n
            if (off // PARCA) % 8 == 0:
                print(f'  {off:,}/{toplam:,} ({100*off/toplam:.0f}%)', flush=True)

        b64 = ''.join(ham)
        veri = base64.b64decode(b64)
        print(f'[3] dosya: {len(veri):,} bayt', flush=True)
        open(OUT, 'wb').write(veri)

        off_pe = int.from_bytes(veri[0x3c:0x40], 'little')
        machine = int.from_bytes(veri[off_pe+4:off_pe+6], 'little')
        print(f'[4] PE machine: 0x{machine:x} (0x14c = 32-bit x86)', flush=True)
        print('TAMAM', flush=True)
        return 0
    finally:
        k.kapat()

if __name__ == '__main__':
    sys.exit(ana())
