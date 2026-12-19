#!/usr/bin/env python3
"""V500 BEKÇİ — ajan online olunca v500_tur.py tetikler (sonsuz).
- Her 40 sn ajan yoklar; canlıysa VE çalışan tur yoksa turu başlatır.
- Tur bitince tekrar beklemeye döner (ajan yine ölürse yeniden tetiklenir).
Log: scripts/v500_bekci.log
"""
import importlib.util, subprocess, time, os, sys

KOK = '/home/z/my-project'
LOG = open(f'{KOK}/scripts/v500_bekci.log', 'a', buffering=1)

def P(*a):
    m = ' '.join(str(x) for x in a)
    print(time.strftime('%H:%M:%S'), m, flush=True)
    LOG.write(time.strftime('%H:%M:%S') + ' ' + m + '\n')

spec = importlib.util.spec_from_file_location('zbx', f'{KOK}/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)


def ajan_canli():
    try:
        k = zbx.Kopru(bekle=8); k.ac()
        try:
            r = k.cagri('sh', {'cmd': 'echo hazir'}, 8)
            ret = r.get('ret')
            return isinstance(ret, dict) and 'hazir' in str(ret.get('out', ''))
        finally:
            k.kapat()
    except Exception:
        return False


def tur_calisiyor():
    r = subprocess.run(['pgrep', '-f', 'v500_tur.py'], capture_output=True)
    return r.returncode == 0


P('BEKÇİ başladı — ajan yoklaması (her ~40 sn)')
while True:
    if ajan_canli() and not tur_calisiyor():
        P('AJAN CANLI — orkestratör tetikleniyor')
        try:
            with open(f'{KOK}/scripts/v500_tur.log', 'a') as f:
                subprocess.run(['python3', f'{KOK}/scripts/v500_tur.py'],
                               stdout=f, stderr=subprocess.STDOUT, timeout=1500)
        except subprocess.TimeoutExpired:
            P('orkestratör zaman aşımı (25 dk) — tekrar denenecek')
        except Exception as e:
            P('orkestratör hatası:', type(e).__name__, str(e)[:120])
        P('orkestratör turu bitti')
    time.sleep(40)
