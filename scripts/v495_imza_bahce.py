#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V495 — MOBWARE gerçek-imza bahçesi üreteci (2 aşama).
Aşama 1: metin2-mobware-v3.UNPACKED.dll .rdata 0x11ece0..0x120b00 içindeki
         imza kayıtlarını çöz: [ad][maske][desen(len=maske)].
Aşama 2: V487_4 kurallarıyla bahçe başlığı üret (ZB işareti, joker kuralları,
         SLOT/RELRET yamaları, ret-kayığı) → work/tools_src/imza_bahce_mob.h
Çıktılar: scripts/v495_imza_kayit.json, work/tools_src/imza_bahce_mob.h
"""
import struct, json, re

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
JSON_OUT = '/home/z/my-project/scripts/v495_imza_kayit.json'
HDR_OUT = '/home/z/my-project/work/tools_src/imza_bahce_mob.h'

data = open(DLL, 'rb').read()
RD_OFF, RD_RVA = 0x7bac00, 0x10b000           # .rdata dosya-ofset/RVA

def rva2off(rva): return RD_OFF + (rva - RD_RVA)

BAS, SON = 0x11ece4, 0x120b00                 # imza tablosu bölgesi
MASKE_RE = re.compile(rb'^[x?]{6,90}$')
AD_RE = re.compile(rb'^[A-Za-z0-9_.]{4,70}$')

def oku_str(rva):
    off = rva2off(rva)
    e = data.find(b'\0', off)
    return data[off:e], e - off + 1            # (baytlar, uzunluk+NUL)

def hiza4(rva): return (rva + 3) & ~3

# ---- Aşama 1: kayıtları çöz ----
kayitlar = []
pos = BAS
bekle = 'ad'                                    # önce ad beklenir (bölge 'Skill 6' ile başlar)
ad = b''
while pos < SON:
    s, n = oku_str(pos)
    if len(s) == 0: pos += 1; continue
    if MASKE_RE.match(s):
        maske = s.decode()
        desen_bas = hiza4(pos + n)
        desen = data[rva2off(desen_bas): rva2off(desen_bas) + len(maske)]
        # doğrula: maske 'x' konumları desendeki sabit bayt; '?' konumları 0x00
        kotu = sum(1 for i, c in enumerate(maske) if c == '?' and desen[i] != 0)
        kayitlar.append({'ad': ad.decode('latin1') if ad else '(anonim)',
                         'maske': maske, 'desen': list(desen),
                         'maskeRVA': pos, 'desenRVA': desen_bas, 'joker_sifir_hata': kotu})
        sonraki = hiza4(desen_bas + len(maske))
        s2, n2 = oku_str(sonraki)
        ad = s2 if AD_RE.match(s2) and not MASKE_RE.match(s2) else b''
        pos = sonraki + (n2 if ad else 1)
        bekle = 'ad-devam'
    else:
        if AD_RE.match(s): ad = s
        pos = hiza4(pos + n)

print(f'{len(kayitlar)} imza kaydı çözüldü')
toplam_joker_hata = 0
for k, r in enumerate(kayitlar):
    toplam_joker_hata += r['joker_sifir_hata']
    print(f"  {r['ad']:55s} maske={r['maske'][:40]:40s} desen={len(r['desen'])} bayt  joker0-hata={r['joker_sifir_hata']}")
print(f'joker=0 doğrulaması: toplam hata = {toplam_joker_hata} (0 olmalı)')
json.dump(kayitlar, open(JSON_OUT, 'w'), indent=1)

# ---- Aşama 2: bahçe üret (V487_4 kuralları) ----
RET_KAYIK_BOY = 64
bahce = bytearray()
islem = []            # (ofset, tur, arg)  0=SLOT 1=RELRET
slot_sayaci = 0

def ekle(b): bahce.extend(b)

for idx, r in enumerate(kayitlar):
    maske, desen = r['maske'], r['desen']
    ekle(bytes([0x5A, 0x42, idx & 0xFF, (idx >> 8) & 0xFF]))    # 'ZB' + idx
    bas_ofset = len(bahce)
    i, n = 0, len(maske)
    while i < n:
        if maske[i] == '?':
            j = i
            while j < n and maske[j] == '?': j += 1
            uzun = j - i
            onceki = bahce[-1] if len(bahce) > bas_ofset else None
            if uzun == 4 or uzun == 8:
                if onceki in (0xE8, 0xE9):
                    islem.append((len(bahce), 1, 0))              # RELRET
                else:
                    islem.append((len(bahce), 0, slot_sayaci))   # SLOT
                    slot_sayaci += 1
                ekle(b'\x00' * ((uzun // 4) * 4))
            else:
                ekle(bytes(uzun))
            i = j
        else:
            ekle(bytes([desen[i]]))                               # gerçek sabit bayt
            i += 1
    ekle(b'\x31\xc0\xc3')          # xor eax,eax; ret
    ekle(b'\xCC' * 4)

ret_kayigi = len(bahce)
ekle(b'\xC3' * RET_KAYIK_BOY)

sat = ['/* imza_bahce_mob.h — V495 ÜRETİLDİ (scripts/v495_imza_bahce.py)',
       f' * {len(kayitlar)} MOBWARE imzası · {slot_sayaci} slot · ret-kayığı ofset {ret_kayigi}',
       ' * Kaynak: metin2-mobware-v3.UNPACKED.dll .rdata 0x11ECE4..0x120A00 GERÇEK desenler.',
       ' * DEĞİŞTİRME — üretici betikten yeniden üretilir. */',
       '#ifndef IMZA_BAHCE_MOB_H', '#define IMZA_BAHCE_MOB_H', '',
       f'#define IMZA_MOB_SAYI {len(kayitlar)}',
       f'#define IMZA_MOB_SLOT_SAYI {slot_sayaci}',
       f'#define IMZA_MOB_RET_KAYIK_OFSET {ret_kayigi}',
       '#define IMZA_MOB_ARENA_ADIM 256', '',
       '__attribute__((section(".text"))) static const unsigned char IMZA_MOB_BAHCE[] = {']
for k in range(0, len(bahce), 16):
    sat.append('  ' + ','.join('0x%02x' % b for b in bahce[k:k+16]) + ',')
sat += ['};', '',
        '/* (bahçe-içi ofset, tur, arg) — tur: 0=SLOT 1=RELRET */',
        'static const struct { unsigned short ofset; unsigned char tur; unsigned char arg; }',
        'IMZA_MOB_ISLEM[] = {']
for ofset, tur, arg in islem:
    sat.append('  {%d, %d, %d},' % (ofset, tur, arg))
sat += ['};', f'#define IMZA_MOB_ISLEM_SAYI {len(islem)}', '',
        '/* sembol adları (günlük için) */',
        'static const char* IMZA_MOB_AD[] = {']
for r in kayitlar:
    sat.append('  "%s",' % r['ad'].replace('"', '').replace('\\', ''))
sat += ['};', '#define IMZA_MOB_AD_SAYI %d' % len(kayitlar), '',
        '#endif /* IMZA_BAHCE_MOB_H */']
open(HDR_OUT, 'w').write('\n'.join(sat) + '\n')
print(f'\nbahçe: {len(bahce)} bayt · işlem: {len(islem)} ({slot_sayaci} SLOT, '
      f'{sum(1 for _, t, _ in islem if t == 1)} RELRET) → {HDR_OUT}')
json.dump({'kayit': len(kayitlar), 'bahce_boy': len(bahce), 'slot': slot_sayaci,
           'islem': len(islem), 'ret_kayigi': ret_kayigi},
          open('/home/z/my-project/scripts/v495_imza_sonuc.json', 'w'), indent=1)
