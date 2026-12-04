#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-0b: MOB v399b sayfa-haritadan süpürme ZAMAN ÇİZELGESİ (yön/başlangıç/bitiş).
Amaç: MOB özet-süpürmesinin adres-yürüyüş yönü ve hız eğrisi — SING v400a
koşusunun yorum çerçevesi (aynı ölçümler SING'de alınacak).
"""
import json

MOB_RETARD1 = (0x10550000, 0x6b0320)
MOB_RETARD0 = (0x10154000, 0x3fbe0d)

d = json.load(open('/home/z/my-project/work/v378/v399b_sayfa_harita.json'))
print(f'sayfa-harita: {len(d):,} sayfa')

# exact-4096 sayfaları: ilk_okuma insn'e göre sırala → yürüyüş yönü
satirlar = []
for k, v in d.items():
    pg = int(k, 16)
    ilk_insn, son_insn, sayac, ilk_eip, son_eip = v
    satirlar.append((pg, ilk_insn, son_insn, sayac, ilk_eip, son_eip))

ret1 = [s for s in satirlar if MOB_RETARD1[0] <= s[0] < MOB_RETARD1[0] + MOB_RETARD1[1]]
tam = [s for s in ret1 if s[3] % 4096 == 0]
print(f'.retard1 sayfa: {len(ret1)} · tam-4096 katı: {len(tam)}')

# tam-4096 olanları İLK OKUMA zamanına göre sırala
tam.sort(key=lambda s: s[1])
print('\n=== süpürme zaman-sıralı İLK 12 sayfa (yürüyüş başlangıcı) ===')
for s in tam[:12]:
    print(f'  sayfa 0x{s[0]:08x} ilk=#{s[1]:,} son=#{s[2]:,} sayac={s[3]:,} ilk_eip=0x{s[4]:08x}')
print('=== süpürme zaman-sıralı SON 12 sayfa (yürüyüş bitişi) ===')
for s in tam[-12:]:
    print(f'  sayfa 0x{s[0]:08x} ilk=#{s[1]:,} son=#{s[2]:,} sayac={s[3]:,} son_eip=0x{s[5]:08x}')

# yön analizi: ilk-okuma insn ↑ iken adres ↑ mü ↓ mı?
ilk12 = tam[:200]
yukari = sum(1 for a, b in zip(ilk12, ilk12[1:]) if b[0] > a[0])
asagi = sum(1 for a, b in zip(ilk12, ilk12[1:]) if b[0] < a[0])
print(f'\nİLK 200 sayfa yönü: adres-artan {yukari} · adres-azalan {asagi}')

# hız eğrisi: her 100. sayfada ilk_okuma insn (zaman-ekseni hız)
print('\n=== zaman-ekseni hız (her 150. tam-4096 sayfa) ===')
for i in range(0, len(tam), 150):
    s = tam[i]
    print(f'  [{i:5d}] sayfa 0x{s[0]:08x} ilk=#{s[1]:,}')

# .retard1 dışındaki tam-4096 sayfalar (PE başlık? reloc? rsrc?)
dis = [s for s in satirlar if s[3] % 4096 == 0 and not (MOB_RETARD1[0] <= s[0] < MOB_RETARD1[0] + MOB_RETARD1[1])]
print(f'\n.retard1 DIŞI tam-4096 sayfa: {len(dis)}')
for s in sorted(dis, key=lambda x: x[1])[:12]:
    print(f'  sayfa 0x{s[0]:08x} ilk=#{s[1]:,} sayac={s[3]:,}')

# .retard0 sayfaları haritada var mı?
ret0 = [s for s in satirlar if MOB_RETARD0[0] <= s[0] < MOB_RETARD0[0] + MOB_RETARD0[1]]
print(f'\n.retard0 haritadaki sayfa: {len(ret0)}')
for s in sorted(ret0, key=lambda x: x[1]):
    print(f'  sayfa 0x{s[0]:08x} ilk=#{s[1]:,} son=#{s[2]:,} sayac={s[3]:,} ilk_eip=0x{s[4]:08x}')

# PE başlık sayfası
pe = [s for s in satirlar if s[0] == 0x10000000]
for s in pe:
    print(f'\nPE-başlık sayfası 0x10000000: ilk=#{s[1]:,} son=#{s[2]:,} sayac={s[3]:,} ilk_eip=0x{s[4]:08x}')
