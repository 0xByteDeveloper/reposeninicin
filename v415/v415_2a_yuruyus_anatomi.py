#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-2a: GEÇİŞ YÜRÜYÜŞLERİNİN TAM ANATOMİSİ (Görev 2 çekirdeği).
200 yürüyüşün her biri için: okuma dizisi (adres+boyut+değer), giriş yazmaçları,
kayıt alt kümesi, delta zinciri (OKPREG ECX/EBX evrimi), dispatch (ESI).
Soru: 198 geçiş yürüyüşü BİREBİR özdeş mi? Hangi kayıtlar okunuyor?
"""
import json
from collections import Counter

W = '/home/z/my-project/work/v393'
T_LO, T_HI = 0x10741180, 0x10741310

okp = json.load(open(f'{W}/v414k2_oku_pencere.json'))
okr = json.load(open(f'{W}/v414k2_oku_pencere_reg.json'))
H = lambda v: int(v, 16) if isinstance(v, str) else v

kayitlar = []
for r, reg in zip(okp, okr):
    insn, addr, boyut = r[0], int(r[1], 16), r[2]
    if not (T_LO <= addr < T_HI):
        continue
    kayitlar.append(dict(insn=insn, addr=addr, boyut=boyut, deger=H(r[3]),
                         eip=H(r[4]), eax=H(reg[2]), ebx=H(reg[3]),
                         ecx=H(reg[4]), edx=H(reg[5]), esi=H(reg[6]),
                         edi=H(reg[7]), ebp=H(reg[8]), esp=H(reg[9])))
kayitlar.sort(key=lambda k: k['insn'])
print(f'tablo okuma: {len(kayitlar):,}')

# yürüyüşler: adres geri-dönüşü
yuruyusler = []
su_anki, son_adr = [], None
for k in kayitlar:
    if son_adr is not None and k['addr'] < son_adr:
        yuruyusler.append(su_anki)
        su_anki = []
    su_anki.append(k)
    son_adr = k['addr']
if su_anki:
    yuruyusler.append(su_anki)
print(f'yürüyüş: {len(yuruyusler)} · uzunluk dağılımı: '
      f'{dict(Counter(len(y) for y in yuruyusler))}')

# init (400) vs geçiş (135) ayır
init = [y for y in yuruyusler if len(y) >= 200]
gecis = [y for y in yuruyusler if len(y) < 200]
print(f'init: {len(init)} · geçiş: {len(gecis)}')

# ---- geçiş yürüyüşlerinin özdeşliği ----
def imza(y):
    return tuple((k['addr'], k['boyut'], k['deger']) for k in y)

imzalar = Counter(imza(y) for y in gecis)
print(f'geçiş imza çeşitliliği: {len(imzalar)} '
      f'(toplam {len(gecis)})')
for imz, c in imzalar.most_common(3):
    print(f'  imza ×{c}: {len(imz)} okuma · ilk adres 0x{imz[0][0]:x}')

# giriş yazmaçları
giris_imza = Counter((y[0]['ebx'], y[0]['esi'], y[0]['edi'], y[0]['ebp'])
                     for y in gecis)
print(f'giriş yazmaç imzası: {len(giris_imza)} çeşit')
for g, c in giris_imza.most_common(3):
    print(f'  ×{c}: EBX=0x{g[0]:08x} ESI=0x{g[1]:08x} EDI=0x{g[2]:08x} EBP=0x{g[3]:08x}')

# okunan kayıt adresleri (geçiş)
okunan_dword = Counter(k['addr'] for y in gecis for k in y if k['boyut'] == 4)
okunan_byte = Counter(k['addr'] for y in gecis for k in y if k['boyut'] == 1)
print(f'\ngeçiş yürüyüşünde okunan dword adresi: {len(okunan_dword)} · byte: {len(okunan_byte)}')
hepsi = set(okunan_dword) | set(okunan_byte)
print(f'toplam dokunulan bayt aralığı: [{hex(min(hepsi))}, {hex(max(hepsi))}]')
# init'de okunanlar
init_dword = set(k['addr'] for y in init for k in y if k['boyut'] == 4)
print(f'init dword adresi: {len(init_dword)}')

# geçiş yürüyüşünün okuma dizisi (ilk geçiş) — kayıt yapısı
y1 = gecis[0]
print(f'\nilk geçiş yürüyüşü: {len(y1)} okuma · insn #{y1[0]["insn"]:,}→#{y1[-1]["insn"]:,}')
print('ilk 24 okuma:')
for k in y1[:24]:
    print(f"  #{k['insn']:,} @0x{k['addr']:x} ({k['boyut']}B) = 0x{k['deger']:x} "
          f"EBX=0x{k['ebx']:08x} ECX=0x{k['ecx']:08x} ESI=0x{k['esi']:08x} "
          f"EDI=0x{k['edi']:08x} EBP=0x{k['ebp']:08x}")

# EBX evrimi: yürüyüş içinde anahtar nasıl değişiyor?
bx = [k['ebx'] for k in y1]
degisim = [(i, bx[i - 1] ^ bx[i]) for i in range(1, len(bx)) if bx[i] != bx[i - 1]]
print(f'\nEBX değişim sayısı (okuma anlarından): {len(degisim)}')
print(f'EBX ilk=0x{bx[0]:08x} son=0x{bx[-1]:08x}')

# ESI (VIP) evrimi
si = [k['esi'] for k in y1]
print(f'ESI ilk=0x{si[0]:08x} son=0x{si[-1]:08x}')
esi_deg = [(i, si[i - 1] ^ si[i - 1] if False else si[i] - si[i - 1])
           for i in range(1, len(si)) if si[i] != si[i - 1]]
print(f'ESI değişim: {len(esi_deg)}')
for i, d in esi_deg[:12]:
    print(f'  okuma {i}: ESI 0x{si[i-1]:08x} → 0x{si[i]:08x} (Δ={d & 0xFFFFFFFF:#x})')

# ---- kaydet ----
cikti = {
    'yuruyus_sayisi': len(yuruyusler),
    'init_sayisi': len(init),
    'gecis_sayisi': len(gecis),
    'gecis_imza_cesit': len(imzalar),
    'gecis_giris_imza': [
        {'ebx': hex(g[0]), 'esi': hex(g[1]), 'edi': hex(g[2]), 'ebp': hex(g[3]),
         'adet': c} for g, c in giris_imza.most_common()],
    'okunan_dword_adres': [hex(a) for a in sorted(okunan_dword)],
    'okunan_byte_adres': [hex(a) for a in sorted(okunan_byte)],
    'ilk_gecis': {
        'insn_bas': y1[0]['insn'], 'insn_son': y1[-1]['insn'],
        'ebx_ilk': hex(bx[0]), 'ebx_son': hex(bx[-1]),
        'esi_ilk': hex(si[0]), 'esi_son': hex(si[-1]),
        'esi_degisimler': [(i, hex(d & 0xFFFFFFFF)) for i, d in esi_deg],
    },
}
json.dump(cikti, open(f'{W}/v415_2a_yuruyus_anatomi.json', 'w'), indent=1)
print('\n→ v415_2a_yuruyus_anatomi.json')
