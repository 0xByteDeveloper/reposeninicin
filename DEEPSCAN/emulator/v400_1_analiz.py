#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-1: SING ÖZET-PARALELİ (Görev 1 — v400a analizi).
A) sayfa-harita: SING süpürme zaman çizelgesi — tam-4096 sayfalar, ilk/son eip,
   süpürme başlangıç/bitiş; MOB ile karşılaştırma (aile paraleli)
B) ring2 (soğuk bant 0x10960000-0x109a0000): süpürücü EIP kimliği + aralık
   (MOB 16 talimat/bayt — SING 17 beklenen)
C) .UzA0 ring1 (3 kayıt): ikiz-uyku kanıtı + 0x10aa bölge okumaları
D) S-kutusu sayfası 0x10564000 + 0x10563000 kimlik (ilk/son eip)
E) 0x10aa1000 sayfası: geç-okuyucu (son_eip) — V397-2'nin 'geç faz 25.436
   okuma' bulgusunun kimliği
"""
import json
from collections import Counter

WORK = '/home/z/my-project/work'
UZA2_VA, UZA2_VS = 0x10506000, 0x6f01b0
UZA0_VA, UZA0_VS = 0x101b6000, 0x34e883

sh = json.load(open(f'{WORK}/v379/v400a_sayfa_harita.json'))
print(f'A) sayfa-harita: {len(sh):,} sayfa')

kayit = [(v[0], v[1], int(k, 16), v[2], v[3], v[4]) for k, v in sh.items()]
kayit.sort()

uza2 = [k for k in kayit if UZA2_VA <= k[2] < UZA2_VA + UZA2_VS]
tam = [k for k in uza2 if k[3] % 4096 == 0 and k[3] >= 4096]
print(f'.UzA2 sayfa: {len(uza2)} · tam-4096: {len(tam)} · hepsi 1× mi: '
      f'{all(k[3] == 4096 for k in tam)}')
print(f'süpürme zaman aralığı: #{tam[0][0]:,} (0x{tam[0][2]:08x}) → '
      f'#{max(k[1] for k in tam):,}')
# ilk-okuma sırasına göre ilk 8 + son 8
tams = sorted(tam, key=lambda k: k[0])
print('zaman-sıralı ilk 8:')
for k in tams[:8]:
    print(f'  0x{k[2]:08x} ilk=#{k[0]:,} ilk_eip=0x{k[4]:08x}')
print('zaman-sıralı son 8:')
for k in tams[-8:]:
    print(f'  0x{k[2]:08x} ilk=#{k[0]:,} son_eip=0x{k[5]:08x}')

# süpürücü kimliği: tam-4096 sayfaların ilk_eip dağılımı
eip_ilk = Counter(f'0x{k[4]:08x}' for k in tams)
print('tam-4096 sayfaların ilk-okuyucu EIP dağılımı:', eip_ilk.most_common(6))
eip_son = Counter(f'0x{k[5]:08x}' for k in tams)
print('tam-4096 sayfaların son-okuyucu EIP dağılımı:', eip_son.most_common(6))

# B) ring2 soğuk bant
r2 = json.load(open(f'{WORK}/v379/v400a_img2_okuma.json'))
print(f'\nB) ring2 (0x10960000-0x109a0000): {len(r2):,} kayıt')
print('ilk 6:', r2[:6])
eipler = Counter(x[4] for x in r2)
print('eip dağılımı:', eipler.most_common(5))
ana = eipler.most_common(1)[0][0]
ana_kayit = [x for x in r2 if x[4] == ana]
araliklar = [ana_kayit[i + 1][0] - ana_kayit[i][0] for i in range(min(len(ana_kayit) - 1, 50))]
print(f'baskın okuyucu {ana}: {len(ana_kayit):,} kayıt · aralıklar: {araliklar[:12]}')
adres_artis = [int(ana_kayit[i + 1][1], 16) - int(ana_kayit[i][1], 16)
               for i in range(min(len(ana_kayit) - 1, 20))]
print('adres artışı:', adres_artis[:12])

# C) .UzA0 ring1 (img_okuma.json — 3 kayıt)
r1 = json.load(open(f'{WORK}/v379/v400a_img_okuma.json'))
print(f'\nC) ring1 .UzA0 [0x101b6000,0x10504883): {len(r1)} kayıt')
for x in r1:
    print('  ', x)

# D) S-kutusu adayı sayfaları
print('\nD) sıcak sayfalar (v400a sayfa-harita):')
for pg in (0x10564000, 0x10563000, 0x10aa1000, 0x10506000, 0x10bf6000):
    k = sh.get(hex(pg))
    if k:
        print(f'  0x{pg:08x}: ilk=#{k[0]:,} son=#{k[1]:,} sayac={k[2]:,} '
              f'ilk_eip=0x{k[3]:08x} son_eip=0x{k[4]:08x}')
    else:
        print(f'  0x{pg:08x}: haritada yok')

# E) 0x10aa1000 geç okuyucu — sayfa-haritadan
print('\nE) 0x10aa1000 analizi (V397-2 geç-okuma kimliği):')
k = sh.get(hex(0x10aa1000))
print(f'  ilk=#{k[0]:,} son=#{k[1]:,} sayac={k[2]:,} ilk_eip=0x{k[3]:08x} son_eip=0x{k[4]:08x}')
# 0x10aa1 bölgesindeki diğer sayfalar
for pg in range(0x10aa2000, 0x10ab0000, 0x1000):
    k = sh.get(hex(pg))
    if k and k[2] > 4096:
        print(f'  0x{pg:08x}: sayac={k[2]:,} son=#{k[1]:,} son_eip=0x{k[4]:08x}')

# PE başlık + reloc/rsrc
print('\nçevre sayfaları:')
for pg in (0x10000000, 0x10bf7000, 0x10bf8000, 0x10bf9000, 0x10505000):
    k = sh.get(hex(pg))
    if k:
        print(f'  0x{pg:08x}: ilk=#{k[0]:,} son=#{k[1]:,} sayac={k[2]:,} ilk_eip=0x{k[3]:08x}')
