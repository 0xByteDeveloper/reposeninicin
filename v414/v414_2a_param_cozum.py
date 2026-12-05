#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V414-2a: PARAM TABLOSU KAYIT-ÇÖZÜMÜ (Görev 3 — 197 bölgenin statik üretimi).
Kaynak: v414k2 OKP (27.885 okuma: insn, addr, boyut, değer, EIP) + OKPREG
(27.885 yazmaç anlık görüntüsü) + IZP (15.060 tetik × 32 talimat).

Yapı hipotezi (V413 + ilk bakış): tablo [0x10741180, 0x10741310) 400B =
80 kayıt × 5 bayt (dword + bayt); blok okuma sayıları 125'in katları.
Çözüm: fetch → xor-EBX (rolling anahtar) → çözülmüş dword.
Test: çözülmüş değerler bilinen 197 bölge parametreleriyle (v411_2a envanter:
bas/son/boyut/crc + v413_3c SING listesi) eşleşiyor mu?
"""
import json
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
okp = json.load(open(f'{W}/v414k2_oku_pencere.json'))
okr = json.load(open(f'{W}/v414k2_oku_pencere_reg.json'))
print(f'OKP: {len(okp):,} · OKPREG: {len(okr):,} · hizali={len(okp) == len(okr)}')
T_LO, T_HI = 0x10741180, 0x10741310

# kayıtları birleştir: (insn, addr, boyut, değer, eip, regs)
kayitlar = []
for i, (r, reg) in enumerate(zip(okp, okr)):
    insn, addr, boyut, deger, eip = r[0], int(r[1], 16), r[2], int(r[3], 16), int(r[4], 16)
    if not (T_LO <= addr < T_HI):
        continue
    # OKPREG: (insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp) — hex string
    H = (lambda v: int(v, 16) if isinstance(v, str) else v)
    kayitlar.append(dict(insn=insn, addr=addr, boyut=boyut, deger=deger, eip=eip,
                         eax=H(reg[2]), ebx=H(reg[3]), ecx=H(reg[4]), edx=H(reg[5]),
                         esi=H(reg[6]), edi=H(reg[7]), ebp=H(reg[8]), esp=H(reg[9])))
print(f'tablo içi okuma: {len(kayitlar):,}')

# okuma boyut dagilimi + adres dagilimi
sz_say = Counter(k['boyut'] for k in kayitlar)
print('boyut dağılımı:', dict(sz_say))
adr_say = Counter(k['addr'] for k in kayitlar)
print(f'benzersiz adres: {len(adr_say)} · min=0x{min(adr_say):x} maks=0x{max(adr_say):x}')

# YÜRÜYÜŞ yapıları: ardışık okumalarda adres artışı
yuruyusler = []
su_anki = []
son_adr = None
for k in sorted(kayitlar, key=lambda x: x['insn']):
    if son_adr is not None and k['addr'] < son_adr:      # geri dönüş = yeni yürüyüş
        yuruyusler.append(su_anki)
        su_anki = []
    su_anki.append(k)
    son_adr = k['addr']
if su_anki:
    yuruyusler.append(su_anki)
print(f'yürüyüş sayısı (adres-geri-dönüş ile): {len(yuruyusler)}')
uzunluklar = [len(y) for y in yuruyusler]
print(f'yürüyüş uzunlukları: min={min(uzunluklar)} ort={sum(uzunluklar)//len(uzunluklar)} '
      f'maks={max(uzunluklar)}')
bas_adr = Counter(y[0]['addr'] for y in yuruyusler)
print('yürüyüş başlangıç adresleri (top 8):', [(hex(a), c) for a, c in bas_adr.most_common(8)])

# 5-bayt kayıt yapısı doğrulama: dword@X ardındamı byte@X+4 geliyor?
kayit_sayaci = 0
hata = 0
for y in yuruyusler[:50]:
    for i in range(len(y) - 1):
        if y[i]['boyut'] == 4 and y[i + 1]['boyut'] == 1:
            if y[i + 1]['addr'] - y[i]['addr'] != 4:
                hata += 1
            kayit_sayaci += 1
print(f'dword→byte ardışıklık (ilk 50 yürüyüş): {kayit_sayaci} kayıt · adres-hatası: {hata}')

# ÇÖZÜM: dword ^ EBX (okuma anındaki anahtar) — eşleşme testi bölge parametreleriyle
# bilinen MOB bölge listesi (v411_2a): bas/son/boyut/crc
env = json.load(open(f'{W}/v411_2a_bolge_envanter.json'))
bolge_bas = {int(r['bas'], 16) for r in env if r.get('bas')}
bolge_crc = {int(r['crc'], 16) for r in env if r.get('crc')}
bolge_son = {int(r['son'], 16) for r in env if r.get('son')}
print(f'bölge taban sayısı: {len(bolge_bas)} · CRC: {len(bolge_crc)}')

# tüm dword okumalarının çözülmüş değerleri — EBX rolü site-bazlı:
# önce EBX'in bu fetch'te anahtar mı imleç mi olduğuna bak (değer aralığı)
cozumler = []
anahtar_gibi = 0
for k in kayitlar:
    if k['boyut'] == 4:
        coz = (k['deger'] ^ k['ebx']) & 0xFFFFFFFF
        cozumler.append((k, coz))
        if not (0x10741000 <= k['ebx'] < 0x10742000):
            anahtar_gibi += 1
print(f'dword okuma: {len(cozumler):,} · EBX imleç-dışı (anahtar-aday): {anahtar_gibi:,}')

# eşleşme denemeleri: çözülmüş değer vs bölge taban/CRC/son/boyut
es_bas = sum(1 for _, c in cozumler if c in bolge_bas)
es_crc = sum(1 for _, c in cozumler if c in bolge_crc)
es_son = sum(1 for _, c in cozumler if c in bolge_son)
print(f'çözülmüş==bölge-TABAN: {es_bas:,} · ==CRC: {es_crc:,} · ==SON: {es_son:,}')

# eşleşmeyenler: belki dönüşüm boru hattı var (rol/add/lea) — IZP'den ilk
# birkaç fetch'in 32-talimat izini incele: fetch sonrası EBX/XOR zinciri
izp = json.load(open(f'{W}/v414k2_izp_iz.json'))
print(f'IZP iz kaydı: {len(izp):,}')
print('IZP format örneği (ilk 2):')
for r in izp[:2]:
    print('  ', r)
# IZP: tetik-yönelimli iz — fetch EIP'lerinin dağılımı (iz kayıtlarında eip varsa)


json.dump(dict(
    okuma=len(kayitlar), yuruyus=len(yuruyusler),
    yuruyus_uzunluk=uzunluklar[:80],
    bas_adresler={hex(a): c for a, c in bas_adr.most_common(40)},
    cozum_eslesme=dict(taban=es_bas, crc=es_crc, son=es_son),
    dword_toplam=len(cozumler),
), open(f'{W}/v414_2a_param_ozet.json', 'w'), indent=1)
print('→ v414_2a_param_ozet.json')
