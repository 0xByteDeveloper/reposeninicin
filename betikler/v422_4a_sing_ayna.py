#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V422-4a: SING BÖLGE-FAZ AYNASI — MOB bölge döngüsünün SING diyalektindeki
karşılığı (V422 önerisi madde 6).

Veri: v421s5 SING ayna koşusunun olay günlükleri — halkalar KAPIYA kadar
tam kapsama (kapı #141.307.785; Y333: olay-kancası izi olay anında kapandı
ama YAZMA/OKUMA halkaları kapıya kadar dolu).

Soru: SING'de MOB'un bölge-commit mimarisi (0x2f7b58←crc EIP 0x106141e9 ·
0x2f7b5a←0xffbc EIP 0x105df782 · 39.499+16×boyut zamanlama yasası ·
16-çevrim/bayt CRC yürüyüşü) var mı?

Analiz:
  1) 0x2f7b58/0x2f7b5a commit adreslerine yazma (aynı yığın yuvası?)
  2) MOB commit EIP'lerinin SING yazma günlüğünde görünüp görünmediği
  3) Tekrarlayan-EIP yazma desenleri (SING'in kendi commit mimarisi?)
  4) 0xffbc desenli yazmalar
"""
import json
from collections import Counter

W = '/home/z/my-project/work/v393'

yy = json.load(open(f'{W}/v421s5_olay_yazma.json'))
print(f'SING yazma olayı (v421s5, kapıya kadar): {len(yy):,}')

# 1) MOB commit adresleri
COMMIT_AD_CRC, COMMIT_AD_FFBC = 0x2f7b58, 0x2f7b5a
ad_crc = [e for e in yy if int(e[1], 16) == COMMIT_AD_CRC]
ad_ffbc = [e for e in yy if int(e[1], 16) == COMMIT_AD_FFBC]
print(f'\n1) 0x2f7b58 yazması: {len(ad_crc)} · 0x2f7b5a: {len(ad_ffbc)}')
for e in ad_crc[:5]:
    print('   ', e)

# 2) MOB commit EIP'leri
MOB_EIP_CRC, MOB_EIP_FFBC = 0x106141e9, 0x105df782
eip_crc = [e for e in yy if int(e[4], 16) == MOB_EIP_CRC]
eip_ffbc = [e for e in yy if int(e[4], 16) == MOB_EIP_FFBC]
print(f'\n2) MOB crc-EIP {MOB_EIP_CRC:#x} ile yazma: {len(eip_crc)} · '
      f'ffbc-EIP {MOB_EIP_FFBC:#x}: {len(eip_ffbc)}')

# 3) tekrarlayan-EIP yazma desenleri (SING'in kendi mimarisi)
eip_sayac = Counter(int(e[4], 16) for e in yy)
tekrarli = eip_sayac.most_common(15)
print(f'\n3) en çok yazma üreten EIP\'ler (aday commit/hata işleyicileri):')
for eip, c in tekrarli:
    ornek = next(e for e in yy if int(e[4], 16) == eip)
    print(f'   {eip:#x}: {c} yazma · örnek insn {ornek[0]:,} '
          f'ad {ornek[1]} deger {ornek[3]}')

# 4) 0xffbc değerli yazmalar (MOB ffbc deseni)
ffbc_deger = [e for e in yy if int(e[3], 16) == 0xffbc]
print(f'\n4) değeri 0xffbc olan yazmalar: {len(ffbc_deger)}')
for e in ffbc_deger[:5]:
    print('   ', e)

# 5) SING yazma adres-uzayı haritası (0x2f penceresi)
ad_sayac = Counter(int(e[1], 16) >> 12 for e in yy)
print(f'\n5) yazma adresi sayfa dağılımı (12-bit sayfa, ilk 12):')
for pg, c in ad_sayac.most_common(12):
    print(f'   {pg<<12:#x}-{(pg<<12)+0xfff:#x}: {c} yazma')

json.dump({'mob_ad_crc': len(ad_crc), 'mob_ad_ffbc': len(ad_ffbc),
           'mob_eip_crc': len(eip_crc), 'mob_eip_ffbc': len(eip_ffbc),
           'en_cok_eip': [(hex(e), c) for e, c in tekrarli],
           'ffbc_deger': len(ffbc_deger)},
          open(f'{W}/v422_4a_sing_bolge_ayna.json', 'w'), indent=1)
print(f'\n→ v422_4a_sing_bolge_ayna.json')
