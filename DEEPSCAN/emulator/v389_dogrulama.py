#!/usr/bin/env python3
"""V389 teslim doğrulaması."""
import json, os, re

D = '/home/z/my-project/download'
W = '/home/z/my-project/work/v380'

d = json.load(open(f'{D}/v389_kritik_bulgular.json'))
print('v389_kritik_bulgular.json OK —', len(d), 'ana alan')

n = len(re.findall(r'^## YÖNTEM', open(f'{D}/Yontemler.md').read(), re.M))
print('Yontemler YÖNTEM başlığı:', n)

a = json.load(open(f'{W}/v389_failpath_akis.json'))
print('akis haritası:', len(a), 'olay · ilk:', a[0]['site'], a[0]['delta'])

t = json.load(open(f'{D}/v389_site_boru_tablosu.json'))
print('site→boru tablosu:', len(t['tablo']), 'giriş')

rp = open(f'{D}/DURUM_RAPORU_V389.md').read()
print('rapor:', len(rp), 'karakter ·', rp.count('\n') + 1, 'satır')
kotü = [p for p in ('XXX', 'TODO', '【', 'undefined', 'NaN', '待补充') if p in rp]
print('placeholder taraması:', 'TEMİZ' if not kotü else kotü)
print('push_v389.py:', os.path.exists('/home/z/my-project/scripts/push_v389.py'))
print('v389_1a/1b betikleri:', os.path.exists('/home/z/my-project/scripts/v389_1a_site_boru.py'),
      os.path.exists('/home/z/my-project/scripts/v389_1b_statik_devirt.py'))
