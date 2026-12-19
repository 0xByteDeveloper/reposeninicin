#!/usr/bin/env python3
r"""V500 PC konsolu — ZBX köprüsü üzerinden ajan komutları.
Kullanım:
  pc.py sh "dir C:\Users\Admib\Desktop"          (çıktı direkt yazdırılır)
  pc.py shf <dosya.cmd>                           (komut dosyasından)
  pc.py shot <ad> [--bekle=60]                    (png → download/v500_kanit/<ad>.png)
  pc.py fs.write <pc_yolu> <yerel_dosya>          (yerel dosyayı PC'ye yazar)
Yardımcı özellik: out alanı \r temizlenip yazdırılır; shot png kaydı otomatik.
"""
import sys, os, json, base64, time
import importlib.util

KOK = '/home/z/my-project'
spec = importlib.util.spec_from_file_location('zbx', f'{KOK}/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

KANIT = f'{KOK}/download/v500_kanit'


def yaniti_yazdir(r, kayit=None):
    ret = r.get('ret') if isinstance(r, dict) else None
    if isinstance(ret, dict):
        out = ret.get('out', '')
        if out:
            print(out.replace('\r', ''))
        b64 = ret.get('png_b64') or ret.get('b64') or ret.get('data_b64')
        if b64 and kayit:
            os.makedirs(os.path.dirname(kayit), exist_ok=True)
            open(kayit, 'wb').write(base64.b64decode(b64))
            print(f'[png] {kayit} ({ret.get("w")}x{ret.get("h")}, {ret.get("bytes")} B)')
        if not out and not b64:
            print(json.dumps(ret, ensure_ascii=False, default=str)[:800])
    else:
        print(json.dumps(r, ensure_ascii=False, default=str)[:800])


def ana():
    argv = [a for a in sys.argv[1:] if not a.startswith('--bekle=')]
    ekstra = [a for a in sys.argv[1:] if a.startswith('--bekle=')]
    if not argv:
        print(__doc__); return 1
    cmd = argv[0]
    bekle = float(ekstra[0].split('=')[1]) if ekstra else 30.0
    k = zbx.Kopru(bekle=bekle); k.ac()
    try:
        if cmd == 'sh':
            if len(argv) < 2:
                print('sh <komut-dizisi>'); return 1
            komut = argv[1] if len(argv) == 2 else ' '.join(argv[1:])
            r = k.cagri('sh', {'cmd': komut}, bekle)
            yaniti_yazdir(r)
        elif cmd == 'shf':
            komut = open(argv[1], 'rb').read().decode('utf-8', 'replace').strip()
            r = k.cagri('sh', {'cmd': komut}, bekle)
            yaniti_yazdir(r)
        elif cmd == 'shot':
            ad = argv[1] if len(argv) > 1 else 'ss'
            r = k.cagri('shot', {'name': ad}, max(bekle, 60))
            yaniti_yazdir(r, kayit=f'{KANIT}/{ad}.png')
        elif cmd == 'fs.write':
            pc_yolu, yerel = argv[1], argv[2]
            b64 = base64.b64encode(open(yerel, 'rb').read()).decode()
            r = k.cagri('fs.write', {'path': pc_yolu, 'b64': b64}, max(bekle, 60))
            yaniti_yazdir(r)
        elif cmd == 'raw':
            r = k.cagri(argv[1], json.loads(argv[2]) if len(argv) > 2 else {}, bekle)
            yaniti_yazdir(r)
        else:
            print(f'bilinmeyen alt komut: {cmd}'); return 1
    finally:
        k.kapat()
    return 0


if __name__ == '__main__':
    sys.exit(ana())
