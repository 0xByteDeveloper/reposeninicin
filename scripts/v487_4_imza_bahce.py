#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V487 · 4 — İMZA BAHÇESİ üreteci.

Singularity .rdata'sındaki 56 IDA imzasını d3dx_host .text'ine yerleştirilecek
bir C tabloya dönüştürür. Tarayıcı ('Main module: %s' logu — ana modülü tarar)
böylece imzaları BULUR → +0x75361 NULL-zinciri çökmesi yaşanmaz.

Örnek yerleşimi: [Z B idx_lo idx_hi] [imza baytları] [31 C0 C3] [CC ×4]
Joker kuralları:
  - 4'lü joker koşusu, önündeki bayt E8/E9 ise → rel32 → RET-kayığı (çalıştırılırsa ret)
  - diğer 4'lü koşular → SLOT işaretçisi (çalışma anında &g_slot[i] yamanır;
    g_slot[i] → sıfır dolu sahte nesne) — [X] → geçerli işaretçi, alanlar 0
  - tek/çift jokerler → 0x00
Çıktı: work/tools_src/imza_bahce.h (IMZA_BAHCE + ISLEM_TABLOSU + sayılar)
"""
import json

KAYNAK = '/home/z/my-project/scripts/v487_imza_tam_liste.json'
CIKTI = '/home/z/my-project/work/tools_src/imza_bahce.h'

ham = json.load(open(KAYNAK))
imzalar = []
for _va, s in ham:
    tok = s.split(' ')
    if tok and tok[0].startswith('?'):
        continue                      # '? 8B 75' — yanlış-positif
    if len(tok) < 3:
        continue
    imzalar.append((int(_va, 16), tok))
print(f'{len(imzalar)} imza bahçeye ekleniyor')

RET_KAYIK_BOY = 64

bahce = bytearray()
islem = []          # (bahce_içi_ofset, tur, argüman)  tur: 0=SLOT 1=RELRET
slot_sayaci = 0

def ekle(b):
    bahce.extend(b)

for idx, (va, tok) in enumerate(imzalar):
    isaret = bytes([0x5A, 0x42, idx & 0xFF, (idx >> 8) & 0xFF])   # 'ZB'
    ekle(isaret)
    bas_ofset = len(bahce)
    i = 0
    n = len(tok)
    while i < n:
        # joker koşusu topla
        if set(tok[i]) == {'?'}:
            j = i
            while j < n and set(tok[j]) == {'?'}:
                j += 1
            uzun = j - i
            if uzun == 4:
                onceki = bahce[-1] if len(bahce) > bas_ofset else None
                if onceki in (0xE8, 0xE9):
                    islem.append((len(bahce), 1, 0))      # RELRET
                else:
                    islem.append((len(bahce), 0, slot_sayaci))  # SLOT
                    slot_sayaci += 1
                ekle(b'\x00\x00\x00\x00')                 # yama yeri
            elif uzun == 8:
                # iki bitişik 4'lü: ilki operand, ikincisi düz dolgu
                onceki = bahce[-1] if len(bahce) > bas_ofset else None
                if onceki in (0xE8, 0xE9):
                    islem.append((len(bahce), 1, 0))
                else:
                    islem.append((len(bahce), 0, slot_sayaci))
                    slot_sayaci += 1
                ekle(b'\x00\x00\x00\x00')
                ekle(b'\x00\x00\x00\x00')
            else:
                ekle(bytes(uzun))                          # 0x00 dolgu
            i = j
        else:
            ekle(bytes([int(tok[i], 16)]))
            i += 1
    ekle(b'\x31\xc0\xc3')          # xor eax,eax; ret — örnek çağrılırsa temiz döner
    ekle(b'\xCC' * 4)

relret_kayigi_ofset = len(bahce)
ekle(b'\xC3' * RET_KAYIK_BOY)     # RET kayığı

# ---- C başlığı yaz ----
sat = []
sat.append('/* imza_bahce.h — V487 ÜRETİLDİ (scripts/v487_4_imza_bahce.py)')
sat.append(f' * {len(imzalar)} imza · {slot_sayaci} slot · ret-kayığı ofset {relret_kayigi_ofset}')
sat.append(' * Kaynak: Singularity .rdata 0x101700F4..0x10171900 IDA imzaları.')
sat.append(' * DEĞİŞTİRME — üretici betikten yeniden üretilir. */')
sat.append('#ifndef IMZA_BAHCE_H')
sat.append('#define IMZA_BAHCE_H')
sat.append('')
sat.append('#define IMZA_SAYI %d' % len(imzalar))
sat.append('#define IMZA_SLOT_SAYI %d' % slot_sayaci)
sat.append('#define IMZA_RET_KAYIK_OFSET %d' % relret_kayigi_ofset)
sat.append('#define IMZA_ARENA_ADIM 256')
sat.append('')
sat.append('__attribute__((section(".text"))) static const unsigned char IMZA_BAHCE[] = {')
for k in range(0, len(bahce), 16):
    parca = bahce[k:k+16]
    sat.append('  ' + ','.join('0x%02x' % b for b in parca) + ',')
sat.append('};')
sat.append('')
sat.append('/* (bahce-içi ofset, tur, arg) — tur: 0=SLOT(işaretçi yaması) 1=RELRET */')
sat.append('static const struct { unsigned short ofset; unsigned char tur; unsigned char arg; }')
sat.append('IMZA_ISLEM[] = {')
for ofset, tur, arg in islem:
    sat.append('  {%d, %d, %d},' % (ofset, tur, arg))
sat.append('};')
sat.append('#define IMZA_ISLEM_SAYI %d' % len(islem))
sat.append('')
sat.append('#endif /* IMZA_BAHCE_H */')
open(CIKTI, 'w').write('\n'.join(sat) + '\n')
print(f'bahçe: {len(bahce)} bayt · işlem: {len(islem)} ({slot_sayaci} SLOT) → {CIKTI}')

json.dump({'imza_sayi': len(imzalar), 'bahce_boy': len(bahce),
           'slot': slot_sayaci, 'islem': len(islem),
           'ret_kayigi_ofset': relret_kayigi_ofset},
          open('/home/z/my-project/scripts/v487_4_sonuc.json', 'w'), indent=1)
