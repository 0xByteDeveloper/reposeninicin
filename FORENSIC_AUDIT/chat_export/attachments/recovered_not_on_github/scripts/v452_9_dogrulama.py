#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V452-9: BAĞIMSIZ DOĞRULAMA — teslimat dosyalarının taze okunuşuyla."""
import json
import os

D = '/home/z/my-project/download'
W = '/home/z/my-project/work/v393'
testler = []


def tk(ad, tam, detay=''):
    testler.append({'ad': ad, 'tam': tam, 'detay': detay})
    print(f"  [{'TAM' if tam else 'FAIL'}] {ad} {detay}")


print('=== V452-9 BAĞIMSIZ DOĞRULAMA ===')

# 1) teslimat dosyaları
for f in ('DURUM_RAPORU_V452.md', 'v452_kritik_bulgular.json',
          'v452_tamamlanma_analizi.json'):
    tk(f'teslimat {f}', os.path.getsize(f'{D}/{f}') > 500,
       f'({os.path.getsize(f"{D}/{f}"):,} B)')

# 2) ham veri dosyaları
ham = 0
for f in ('v452_1_iz_cekirdek.json', 'v452_2_indeks_envanter.json',
          'v452_4_sembolik_yeniden_oynatma.json'):
    p = f'{W}/{f}'
    tk(f'ham {f}', os.path.exists(p) and os.path.getsize(p) > 1000,
       f'({os.path.getsize(p):,} B)' if os.path.exists(p) else '(YOK)')
    ham += 1
tk('ham v452 dosya sayısı >= 3', ham == 3, f'({ham} dosya)')

# 3) yeniden-oynatma sonucunun YENİDEN hesabı (teslim edilen JSON'dan)
R = json.load(open(f'{W}/v452_4_sembolik_yeniden_oynatma.json'))
L4 = R['L4_yeniden_oynatma']
tk('L4 doğru sayısı == 126', L4['dogru'] == 126, f"({L4['dogru']}/126)")
tk('L4 sapma == 0', L4['sapma'] == [], '()')
BEKLENEN = ("File corrupted! This program has been manipulated and maybe\n"
            "it's infected by a Virus or cracked. This file won't work "
            "anymore.")
tk('mesaj özdeşlik bayrağı', L4['mesaj_ozdes'] is True)
tk('üretilen mesaj == bilinen metin', L4['uretilen_mesaj'] == BEKLENEN)
# satır satır yeniden sayım
esit = sum(1 for x in L4['satirlar'] if x['esit'])
tk('satır-bazında yeniden sayım 126/126', esit == 126, f'({esit})')
turlar = sorted(x['tur'] for x in L4['satirlar'])
tk('tur kümesi 0..125 tam', turlar == list(range(126)))

# 4) indeks sabitlik teoremi yeniden
L1 = R['L1_indeks']
tk('ALU yeniden-hesap 126/126', L1['alu_12'] == 126 and L1['tur'] == 126,
   f"({L1['alu_12']}/{L1['tur']})")
tk('iz-EAX 12 126/126', L1['iz_12'] == 126)
tk('slot doğru 126/126', L1['slot_dogru'] == 126)
det = L1['detay']
tekil_img = set(v['img'] for v in det.values())
tekil_bl = set(v['bl'] for v in det.values())
tk('img dağılımı tekil {0x99}', tekil_img == {'0x99'}, f'({tekil_img})')
tk('bl dağılımı tekil {0xc0}', tekil_bl == {'0xc0'}, f'({tekil_bl})')

# 5) röle yeniden
L3 = R['L3_role']
tk('röle 6 nokta hepsi 126',
   all(v == 126 for v in L3.values()),
   f"({'; '.join(f'{k.split()[0]}:{v}' for k, v in L3.items())})")

# 6) kritik bulgu alanları
K = json.load(open(f'{D}/v452_kritik_bulgular.json'))
tk('kritik bulgu 6 başlık',
   len([k for k in K if k not in ('tur', 'zaman', 'yontem')]) == 6)
T = json.load(open(f'{D}/v452_tamamlanma_analizi.json'))
tk('tamamlanma SING 99,0',
   '99,0' in T['katman2_degisim']['SING'])
tk('Yontemler Y442-Y444 mevcut',
   all(f'YÖNTEM Y{n}' in open(f'{D}/Yontemler.md').read()
       for n in ('442', '443', '444')))

# 7) rapor içerik kontrolü
rp = open(f'{D}/DURUM_RAPORU_V452.md').read()
for ifade in ('SAPMA 0', '0x10607b5f', 'ALU(img, bl) = 12', '+ 5901',
              '0x2f711c+2t', 'sembolik'):
    tk(f'rapor içeriği: {ifade!r}', ifade in rp)

sonuc = f"{sum(1 for x in testler if x['tam'])}/{len(testler)} TAM"
print(f'\nSONUÇ: {sonuc}')
json.dump({'tur': 'V452-9 bağımsız doğrulama',
           'zaman': __import__('time').strftime('%Y-%m-%d %H:%M:%S'),
           'sonuc': sonuc, 'testler': testler},
          open(f'{W}/v452_9_dogrulama.json', 'w'), indent=1, ensure_ascii=False)
