#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-2d: A/B DEĞER SOY AĞACI — üretici kapalı formunun kökü.
Üçlü yasa (2c) A ve B'yi iki 'pay' (share) olarak kurdu: RVA = A ^ B.
Kalan soru: A ve B'nin NOVELTY kaynağı — [EBP] bölgesine ilk nereden
girdiler? Yöntem: değer-soyacı yürüyüşü —
  bir değerin (A veya B) hedef insn'den önceki SON yazma olayını bul
  (herhangi bir adres), yazıcının eip'sini kaydet; değer daha önce
  OKUNDUysa okuma adresini kaydet ve o adrese yazan son olaya geç;
  6 seviye veya iz sınırına kadar recurs. Terminal tipleri:
    GÖVDE-FETCH (taban bölgesinden okuma) · İMGE-VERİ (statik) ·
    YIĞIN-DOLAŞIM (başka yığın slotu) · İZ-DIŞI.
Çıktı: v433_2d_ab_soyaci.json
"""
import json
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()

d2c = json.load(open(f'{W}/v433_2c_uclu_yasa.json'))
YAZ = {'v432u1': json.load(open(f'{W}/v432u1_olay_yazma.json')),
       'v431u1': json.load(open(f'{W}/v431u1_olay_yazma.json'))}
OKU = {'v432u1': json.load(open(f'{W}/v432u1_olay_okuma.json')),
       'v431u1': json.load(open(f'{W}/v431u1_olay_okuma.json'))}
# bant bağlamı: A/B değerleri + üretim insn'leri (2c EDX zincirinden)
bantlar = []
for kayit in d2c['edx_kaynaklari']:
    b = {'yuruyus': kayit['yuruyus']}
    for kk in kayit['kollar']:
        if kk.get('pickup'):
            b[kk['slot']] = {
                'deger': int(kk['deger'], 16),
                'uret_ins': kk['pickup']['uren_insn'],
                'fetch_adres': int(kk['adres'], 16)}
    if '[EBP]_eski' in b and '[EBP+4]_eski' in b:
        bantlar.append(b)
print(f'{len(bantlar)} bant — A/B soy ağacı:')


def soyaci(et, deger, baslangic_insn, maks_derinlik=6):
    """Değerin geriye doğru soy ağacı: [(insn, tip, adres/eip, detay)]."""
    yol = []
    insn_sinir = baslangic_insn
    deger_hex = f'0x{deger:08x}'
    for derinlik in range(maks_derinlik):
        # 1) bu değerin sinir'dan önceki SON yazılması (4 bayt)
        son_yaz = None
        for r in YAZ[et]:
            if r[0] >= insn_sinir:
                break
            if r[2] == 4 and r[3] == deger_hex:
                son_yaz = r
        if not son_yaz:
            yol.append((None, 'İZ-DIŞI-YAZMA', None,
                        f'değer {deger_hex} daha eski yazmada'))
            break
        yol.append((son_yaz[0], 'YAZMA', son_yaz[1], son_yaz[4]))
        # 2) bu yazmadan önce değer OKUNDU mu? (kaynak-fetch)
        son_oku = None
        for r in OKU[et]:
            if r[0] >= son_yaz[0]:
                break
            if r[2] == deger_hex:
                son_oku = r
        if not son_oku:
            # değer yazıcıda ÜRETİLDİ (aritmetik) — yazıcının eip'si terminal
            yol.append((son_yaz[0], 'ÜRETİM', son_yaz[4],
                        f'{deger_hex} okunmadı → yazıcıda hesaplandı'))
            break
        # 3) okunan adres: gövde mi, yığın mı, imge mi?
        ad = int(son_oku[1], 16)
        if 0x10000000 <= ad < 0x10bf8200:
            tip = 'İMGE/GÖVDE-FETCH'
        elif 0x2f0000 <= ad < 0x300000:
            tip = 'YIĞIN-OKUMA'
        else:
            tip = 'DİĞER-BELLEK'
        yol.append((son_oku[0], tip, son_oku[1], son_oku[3]))
        if tip == 'İMGE/GÖVDE-FETCH':
            break
        insn_sinir = son_oku[0]
    return yol


SONUC = []
for b in bantlar[:6]:      # ilk 6 bant (desen nettirse yeter; kalanı örnekle)
    for slot in ('[EBP]_eski', '[EBP+4]_eski'):
        bilgi = b[slot]
        et = 'v432u1' if b['yuruyus'] != 101805015 else 'v432u1'
        # v431u1 bandı (101.805.015) iki listede de var — kaynak etiketi:
        # 2c edx_kaynaklari etiket taşımıyor; v432u1 izi GAP-4'ü de kapsıyor
        yol = soyaci('v432u1', bilgi['deger'], bilgi['uret_ins'])
        SONUC.append({'yuruyus': b['yuruyus'], 'slot': slot,
                      'deger': hex(bilgi['deger']), 'soy': [
                          {'insn': i, 'tip': t,
                           'detay': d if isinstance(d, str) else hex(d) if isinstance(d, int) else d,
                           'hedef': h} for (i, t, h, d) in yol]})
        print(f"@{b['yuruyus']:,} {slot}={hex(bilgi['deger'])}:")
        for (i, t, h, d) in yol:
            hstr = hex(h) if isinstance(h, int) else (h or '')
            print(f"    {t:18s} @{i if i else '-'} {hstr} {d}")

json.dump(SONUC, open(f'{W}/v433_2d_ab_soyaci.json', 'w'), indent=1)
print(f'\n→ v433_2d_ab_soyaci.json ({time.time()-t0:.0f} sn)')
