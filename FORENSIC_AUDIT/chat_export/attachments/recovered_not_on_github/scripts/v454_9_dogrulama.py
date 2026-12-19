#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V454-9: BAĞIMSIZ DOĞRULAMA — teslim edilen iddiaların taze yeniden hesabı."""
import json
import os
import gzip

D = '/home/z/my-project/download'
W = '/home/z/my-project/work/v393'
testler = []


def tk(ad, tam, detay=''):
    testler.append({'ad': ad, 'tam': tam, 'detay': detay})
    print(f"  [{'TAM' if tam else 'FAIL'}] {ad} {detay}")


print('=== V454-9 BAĞIMSIZ DOĞRULAMA ===')
for f in ('DURUM_RAPORU_V454.md', 'v454_kritik_bulgular.json',
          'v454_tamamlanma_analizi.json'):
    tk(f'teslimat {f}', os.path.getsize(f'{D}/{f}') > 500,
       f'({os.path.getsize(f"{D}/{f}"):,} B)')
for f in ('v454_1_bolge_girdileri.json', 'v454_2_emulator_sonuc.json'):
    tk(f'ham {f}',
       os.path.exists(f'{W}/{f}') and os.path.getsize(f'{W}/{f}') > 1000)
tk('oracle gzip mevcut',
   os.path.exists(f'{W}/v454_1_oracle_tur0.json.gz'))

# emulator sonucunun yeniden sayımı
R = json.load(open(f'{W}/v454_2_emulator_sonuc.json'))
BEKLENEN = ("File corrupted! This program has been manipulated and maybe\n"
            "it's infected by a Virus or cracked. This file won't work "
            "anymore.")
tk('bağımsız üretim 126/126', R['dogru'] == 126 and R['toplam'] == 126,
   f"({R['dogru']}/{R['toplam']})")
tk('üretilen mesaj == bilinen metin', R['uretilen'] == BEKLENEN)
tk('mesaj özdeşlik bayrağı', R['mesaj_ozdes'] is True)
esit = sum(1 for x in R['sonuclar'] if x['esit'])
tk('satır bazında yeniden sayım 126', esit == 126, f'({esit})')
turs = sorted(x['tur'] for x in R['sonuclar'])
tk('tur kümesi 0..125', turs == list(range(126)))

# emulator betiğinin yeniden ÇALIŞTIRILMASI (dogrula modu — 5901 adım)
import subprocess, sys
r = subprocess.run([sys.executable, 'scripts/v454_2_emulator.py', 'dogrula'],
                   capture_output=True, text=True, timeout=300,
                   cwd='/home/z/my-project')
tk('emülatör oracle doğrulaması (yeniden koşu)',
   '5901 adımın TAMAMI uyumlu' in r.stdout,
   f'(rc={r.returncode})')

# bölge girdileri
G = json.load(open(f'{W}/v454_1_bolge_girdileri.json'))
tk('mnemonic envanter 79', len(G['mnemonic_envanter']) == 79,
   f"({len(G['mnemonic_envanter'])})")
tk('talimat sayısı 5901', len(G['talimatlar']) == 5901)
tk('t-hücresi başlangıç 0x00', G['t_hucresi_baslangic'] == 0)

# kritik bulgu + rapor
K = json.load(open(f'{D}/v454_kritik_bulgular.json'))
tk('kritik bulgu 5 başlık',
   len([k for k in K if k not in ('tur', 'zaman', 'yontem')]) == 5)
rp = open(f'{D}/DURUM_RAPORU_V454.md').read()
for ifade in ('126/126', '5.901/5.901', '79 mnemonic', 'UNİCORN 2.1.4',
              'oracle 5.901/5.901', 'Y447-Y448', 'SING 100,0'):
    tk(f'rapor içeriği: {ifade!r}', ifade in rp)
tk('Yontemler Y447-Y448',
   all(f'YÖNTEM Y{n}' in open(f'{D}/Yontemler.md').read()
       for n in ('447', '448')))

sonuc = f"{sum(1 for x in testler if x['tam'])}/{len(testler)} TAM"
print(f'\nSONUÇ: {sonuc}')
json.dump({'tur': 'V454-9 bağımsız doğrulama',
           'zaman': __import__('time').strftime('%Y-%m-%d %H:%M:%S'),
           'sonuc': sonuc, 'testler': testler},
          open(f'{W}/v454_9_dogrulama.json', 'w'), indent=1, ensure_ascii=False)
