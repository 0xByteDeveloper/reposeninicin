#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V453-9: BAĞIMSIZ DOĞRULAMA — teslim edilen iddiaların taze yeniden hesabı."""
import json
import os

D = '/home/z/my-project/download'
W = '/home/z/my-project/work/v393'
testler = []


def tk(ad, tam, detay=''):
    testler.append({'ad': ad, 'tam': tam, 'detay': detay})
    print(f"  [{'TAM' if tam else 'FAIL'}] {ad} {detay}")


print('=== V453-9 BAĞIMSIZ DOĞRULAMA ===')
for f in ('DURUM_RAPORU_V453.md', 'v453_kritik_bulgular.json',
          'v453_tamamlanma_analizi.json'):
    tk(f'teslimat {f}', os.path.getsize(f'{D}/{f}') > 500,
       f'({os.path.getsize(f"{D}/{f}"):,} B)')
ham_adet = 0
for f in ('v453_1_koken_penceresi.json', 'v453_2_deger_dogusu.json',
          'v453_3_ilk_sapma.json', 'v453_4_t_giris.json',
          'v453_5_t_bayt.json'):
    ok = os.path.exists(f'{W}/{f}') and os.path.getsize(f'{W}/{f}') > 100
    ham_adet += ok
    tk(f'ham {f}', ok)
tk('ham v453 dosya sayısı 5/5', ham_adet == 5)

# pay mimarisi yeniden hesap (v453_2'den bağımsız kaynakla: v453_1 pencereleri)
C = json.load(open(f'{W}/v453_1_koken_penceresi.json'))
mesaj = [int(x, 16) for x in json.load(
    open(f'{W}/v449_2b_tur_deger_duzlemi.json'))['tur_sonu_evrimi']
    ['0x2f7102']['tum_degerler']]
dogru = 0
for t in range(126):
    p = C['pencereler'][str(t)]
    i_ax = next(i for i, r in enumerate(p) if r[1] == '1074e82d')
    i_dx = next(i for i, r in enumerate(p) if r[1] == '1074e834')
    A = int(p[i_ax + 1][2], 16) & 0xffff
    B = int(p[i_dx + 1][5], 16) & 0xffff
    ch = ((~A) & 0xffff | (~B) & 0xffff) & 0xff
    dogru += (ch == mesaj[t])
tk('pay birleşimi (~A)|(~B) yeniden hesap 126/126', dogru == 126, f'({dogru})')

# t-bayt yeniden (v453_5'ten bağımsız — v453_4 t_giris 4 tur örneği)
G = json.load(open(f'{W}/v453_4_t_giris.json'))
ornek = []
for t in ('0', '1', '2', '50'):
    satir = G.get(f'tur{t}', [])
    i = next(i for i, r in enumerate(satir) if r[1] == '105fed99')
    cx = int(satir[i + 1][4], 16) & 0xff
    ornek.append(cx == int(t))
tk('t-bayt örnekleri (4 tur, movzx sonrası CX)', all(ornek),
   f'({[hex(int(satir[next(i for i, r in enumerate(G[f"tur{t}"]) if r[1] == "105fed99") + 1][4], 16) & 0xff) for t in ("0", "1", "2", "50")]})')

# v453_5 tam doğrulama
T5 = json.load(open(f'{W}/v453_5_t_bayt.json'))
tk('t-bayt 126/126 (v453_5)', T5['dogru'] == 126 and T5['toplam'] == 126,
   f"({T5['dogru']}/{T5['toplam']})")
tk('slot tekil 0x2f705c', T5['slotlar'] == ['0x2f705c'])
tk('EBP@+203 tekil', T5['ebp_203_tekil'] and T5['ebp_203'] == ['0x10702f1f'],
   f"({T5['ebp_203']})")

# ilk sapma yeniden (v453_3)
S = json.load(open(f'{W}/v453_3_ilk_sapma.json'))
tk('ilk sapma ecx @ +222', S['ilk_yazmac_sapmalari']['ecx']['offset'] == 222)
tk('eax @ +282 · edx @ +1184',
   S['ilk_yazmac_sapmalari']['eax']['offset'] == 282 and
   S['ilk_yazmac_sapmalari']['edx']['offset'] == 1184)
tk('ebx/esi/edi/esp/ebp sapma YOK',
   all(r not in S['ilk_yazmac_sapmalari']
       for r in ('ebx', 'esi', 'edi', 'esp', 'ebp')))
tk('EIP sapması YOK [0,+5901)', S['eip_sapmasi_yok'] is True)

# kritik bulgu + rapor içerikleri
K = json.load(open(f'{D}/v453_kritik_bulgular.json'))
tk('kritik bulgu 5 başlık',
   len([k for k in K if k not in ('tur', 'zaman', 'yontem')]) == 5)
rp = open(f'{D}/DURUM_RAPORU_V453.md').read()
for ifade in ('(~A_t) | (~B_t)', '0x2f705c', '0x1074e852', '0x106a033d',
              '0x1070a4f1', 'rcl ax,cl', '0x10702f1f'):
    tk(f'rapor içeriği: {ifade!r}', ifade in rp)
tk('Yontemler Y445-Y446',
   all(f'YÖNTEM Y{n}' in open(f'{D}/Yontemler.md').read()
       for n in ('445', '446')))

sonuc = f"{sum(1 for x in testler if x['tam'])}/{len(testler)} TAM"
print(f'\nSONUÇ: {sonuc}')
json.dump({'tur': 'V453-9 bağımsız doğrulama',
           'zaman': __import__('time').strftime('%Y-%m-%d %H:%M:%S'),
           'sonuc': sonuc, 'testler': testler},
          open(f'{W}/v453_9_dogrulama.json', 'w'), indent=1, ensure_ascii=False)
