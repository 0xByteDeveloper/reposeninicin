#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V453-2: DEĞER DOĞUŞ ZİNCİRİ — ilk-sapma analizi + pay mimarisi doğrulaması.

+5901 penceresi (82 satır) 126 turda EIP-özdeş. Bu betik:
  1) hizalama denetimi (EIP dizileri);
  2) İLK SAPMA: satır satır, hangi yazmaç kaç tekil değer alıyor —
     t-kanalının hesaplama düzlemine GİRİŞ talimatı (ilk çoklu değer);
  3) PAY MİMARİSİ doğrulaması: char[t] = (~A_t) | (~B_t)
     A = EAX&0xffff (mov ax,[esi] sonrası) · B = EDX&0xffff
     (mov dx,[esi+2] sonrası) — 126/126;
  4) pay yazıcı envanteri (0x106a033d @+5789 · 0x1070a4f1 @+4709) ve
     pay DEĞERLERİNİN tam listesi (yeniden-oynatma girdisi);
  5) sapma talimatının girdi kaynağı.
Çıktı: v453_2_deger_dogusu.json
"""
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()
C = json.load(open(f'{W}/v453_1_koken_penceresi.json'))
yz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
TUR, ADIM, N = 123231316, 33488, 126
mesaj = [int(x, 16) for x in json.load(
    open(f'{W}/v449_2b_tur_deger_duzlemi.json'))['tur_sonu_evrimi']
    ['0x2f7102']['tum_degerler']]
REG = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']

# ---------- 1) hizalama ----------
penc = {t: C['pencereler'][str(t)] for t in range(N)}
uzunluk = Counter(len(v) for v in penc.values())
dizi = Counter(tuple(r[1] for r in v) for v in penc.values())
print(f'pencere uzunluğu dağılımı: {dict(uzunluk)}')
print(f'EIP dizisi tekil mi: {len(dizi) == 1} ({len(dizi)} farklı)')
ref_dizi = list(dizi.keys())[0] if len(dizi) == 1 else None

# ---------- 2) ilk sapma ----------
# her satır indeksinde her yazmaç için tekil değer sayısı
ilk_sapma = None
satir_sapma = []
for i in range(min(len(v) for v in penc.values())):
    durum = {}
    for j, reg in enumerate(REG):
        tekil = set(penc[t][i][2 + j] for t in range(N))
        durum[reg] = len(tekil)
    coklu = {r: c for r, c in durum.items() if c > 1}
    if coklu and ilk_sapma is None:
        ilk_sapma = i
    satir_sapma.append({'indeks': i, 'eip': penc[0][i][1],
                        'tekil_sayilari': durum,
                        'coklu': coklu})
print(f'\n=== İLK SAPMA (satır {ilk_sapma}) ===')
for s in satir_sapma[max(0, ilk_sapma - 3):ilk_sapma + 6]:
    isaret = ' ← İLK' if s['indeks'] == ilk_sapma else ''
    print(f"  #{s['eip']}: {s['coklu'] or 'tümü tekil'}{isaret}")
# sapma öncesi son satır = t-bağımsız bağlam; sapma satırındaki talimat
sap_eip = penc[0][ilk_sapma][1]
sap_reg = [r for r, c in satir_sapma[ilk_sapma]['coklu'].items()]
print(f'sapma talimatı: eip 0x{sap_eip} · yazmaçlar: {sap_reg}')

# ---------- 3) pay mimarisi doğrulaması ----------
dogru = 0
pay_tablo = {}
for t in range(N):
    p = penc[t]
    i_ax = next(i for i, r in enumerate(p) if r[1] == '1074e82d')
    i_dx = next(i for i, r in enumerate(p) if r[1] == '1074e834')
    A = int(p[i_ax + 1][2], 16) & 0xffff      # mov ax sonrası EAX
    B = int(p[i_dx + 1][5], 16) & 0xffff      # mov dx sonrası EDX
    ch = ((~A) & 0xffff | (~B) & 0xffff) & 0xff
    pay_tablo[t] = {'A': hex(A), 'B': hex(B), 'birlesim': hex(ch),
                    'char': hex(mesaj[t]), 'esit': ch == mesaj[t]}
    dogru += (ch == mesaj[t])
print(f'\n=== PAY MİMARİSİ: char = (~A) | (~B) ===')
print(f'doğru: {dogru}/126')
yanlis = [t for t, v in pay_tablo.items() if not v['esit']]
if yanlis:
    print('sapma:', [(t, pay_tablo[t]) for t in yanlis[:3]])
# pay ayrışıklığı: A&B == 0 mı (tüm turlarda)
ayrik = sum(1 for t in range(N)
            if ((~int(pay_tablo[t]['A'], 16)) & (~int(pay_tablo[t]['B'], 16))
                & 0xff) == 0)
print(f'paylar bitwise ayrık (~A & ~B == 0): {ayrik}/126')

# ---------- 4) pay yazıcı envanteri + değer listesi ----------
C2 = json.load(open(f'{W}/v452_1_iz_cekirdek.json'))
g5901 = {}
for t in range(N):
    for e in C2['boru_hatti'][str(t)]:
        if e.get('offset') == 5901 and e['tip'] == 'YAZ':
            g5901[t] = e['insn']
            break
sonA, sonB = {}, {}
for e in yz:
    a, boy = int(e[1], 16), e[2]
    kA, kB = a <= 0x2f7106 < a + boy, a <= 0x2f7108 < a + boy
    if not (kA or kB):
        continue
    for t, g in g5901.items():
        if TUR + t * ADIM <= e[0] < g:
            if kA and (t not in sonA or e[0] > sonA[t][0]):
                sonA[t] = e
            if kB and (t not in sonB or e[0] > sonB[t][0]):
                sonB[t] = e
profA = Counter((e[0] - TUR - ((e[0] - TUR) // ADIM) * ADIM, e[4], e[2])
                for e in sonA.values())
profB = Counter((e[0] - TUR - ((e[0] - TUR) // ADIM) * ADIM, e[4], e[2])
                for e in sonB.values())
print(f'\n=== PAY YAZICILARI ===')
print(f'A (0x2f7106): {dict(profA)}')
print(f'B (0x2f7108): {dict(profB)}')
# yazılan değer ile okunan değer özdeş mi
uyumA = sum(1 for t in range(N)
            if int(sonA[t][3], 16) == int(pay_tablo[t]['A'], 16))
uyumB = sum(1 for t in range(N)
            if int(sonB[t][3], 16) == int(pay_tablo[t]['B'], 16))
print(f'yazılan==okunan: A {uyumA}/126 · B {uyumB}/126')

# ---------- 5) sapma girdi kaynağı ----------
# sapma satırı ÖNCESİ tüm yazmaçlar tekilse: girdi BELLEK/flag —
# sapma talimatı Bellek okuyorsa okuma olayından adres bulunur
oncesi_tekil = all(len(set(penc[t][ilk_sapma - 1][2 + j] for t in range(N))) == 1
                   for j in range(8))
print(f'\nsapma ÖNCESİ satırda tüm yazmaçlar tekil mi: {oncesi_tekil}')
if oncesi_tekil:
    baglam = penc[0][ilk_sapma - 1]
    print(f'  bağlam satırı: insn {baglam[0]} eip 0x{baglam[1]} '
          f'yazmaçlar {[baglam[2+j] for j in range(8)]}')
    print(f'  → sapma talimatının girdisi yazmaç DIŞINDAN (bellek/flag)')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'hizalama': {'eip_dizisi_tekil': len(dizi) == 1,
                 'uzunluk': dict(uzunluk)},
    'ilk_sapma': {'satir': ilk_sapma, 'eip': sap_eip, 'yazmaclar': sap_reg,
                  'oncesi_tekil': oncesi_tekil,
                  'satirlar': satir_sapma},
    'pay_mimarisi': {'dogru': dogru, 'toplam': N,
                     'ayrik_paylar': ayrik,
                     'tablo': {str(t): pay_tablo[t] for t in range(N)}},
    'pay_yazicilari': {'A_profil': {f'{k[0]}|{k[1]}|{k[2]}': v
                                    for k, v in profA.items()},
                       'B_profil': {f'{k[0]}|{k[1]}|{k[2]}': v
                                    for k, v in profB.items()},
                       'yazilan_okunan_uyum': {'A': uyumA, 'B': uyumB},
                       'A_degerleri': {str(t): sonA[t][3] for t in sonA},
                       'B_degerleri': {str(t): sonB[t][3] for t in sonB}},
}, open(f'{W}/v453_2_deger_dogusu.json', 'w'), indent=0, ensure_ascii=False)
print(f'\nv453_2_deger_dogusu.json yazıldı ({time.time()-t0:.0f} sn)')
