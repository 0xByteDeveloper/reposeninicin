#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-3a: SING TAM BÖLGE LİSTESİ (Görev 3) — v412s1 (35M) CRCFETCH analizi.
Motor okuyucu 0x1076e177 (EAX=durum, ECX=işaretçi, EDX=geri-sayıç): veri-okuma
adresleri = süpürülen baytlar. Kesintisiz +1 yürüyüşler = bölgeler.
Çıktı: tam bölge listesi [başl,son) + boyut + insn aralığı + toplam.
"""
import json

W = '/home/z/my-project/work/v393'
cf = json.load(open(f'{W}/v412s1_crc_fetch.json'))
print(f'crc_fetch: {len(cf):,} kayıt — biçim: [insn, eip, addr, size, val, eax,ebx,ecx,edx,esi,edi,ebp]')
motor = [r for r in cf if r[1] == '0x1076e177']
print(f'motor okuyucu (0x1076e177): {len(motor):,}')
kapı1 = [r for r in cf if r[1] == '0x106ff6a6']
kapı2 = [r for r in cf if r[1] == '0x10b44055']
print(f'kapı-okuyucu 0x106ff6a6: {len(kapı1):,} · 0x10b44055: {len(kapı2):,}')

# motor veri-okumalarından kesintisiz bölgeler (adres +1 yürüyüş)
# motor: ECX=işaretçi → okunan adres r[2]; sıralı yürüyüşleri grupla
bolgeler = []
cur = None
for r in motor:
    a = int(r[2], 16)
    if cur and a == cur['son']:
        cur['son'] = a + r[3]
        cur['n'] += 1
        cur['insn_son'] = r[0]
    elif cur and a == cur['son'] - 1 and r[3] == 1 and cur.get('bekleyen') is None:
        # aynı bayt tekrar (durum makinesi) — yoksay
        continue
    else:
        if cur and cur['n'] > 0:
            bolgeler.append(cur)
        cur = {'bas': a, 'son': a + r[3], 'n': 1, 'insn_bas': r[0], 'insn_son': r[0]}
if cur:
    bolgeler.append(cur)

# küçük parçaları birleştir: 4 bayttan küçük ve insn-aralığı < 2000 olan komşular
birlesik = []
for b in bolgeler:
    if birlesik and b['insn_bas'] - birlesik[-1]['insn_son'] < 3000 and b['bas'] - birlesik[-1]['son'] < 0x10000:
        birlesik[-1]['son'] = max(birlesik[-1]['son'], b['son'])
        birlesik[-1]['n'] += b['n']
        birlesik[-1]['insn_son'] = b['insn_son']
    else:
        birlesik.append(dict(b))

print(f'\n== SING BÖLGE LİSTESİ (ham: {len(bolgeler)}, birleşik: {len(birlesik)}) ==')
top = 0
for i, b in enumerate(birlesik, 1):
    boyut = b['son'] - b['bas']
    top += boyut
    print(f"  {i:3d}. [0x{b['bas']:08x}, 0x{b['son']:08x}) = {boyut:,} B  #{b['insn_bas']:,}-#{b['insn_son']:,} ({b['n']} okuma)")
print(f'\nTOPLAM SÜPÜRÜLEN: {top:,} bayt / {len(birlesik)} bölge')

json.dump([{'sira': i, 'bas': hex(b['bas']), 'son': hex(b['son']),
            'boyut': b['son'] - b['bas'], 'insn_bas': b['insn_bas'], 'insn_son': b['insn_son']}
           for i, b in enumerate(birlesik, 1)],
          open(f'{W}/v412_3a_sing_bolge_listesi.json', 'w'), indent=1)
print('yazıldı: v412_3a_sing_bolge_listesi.json')
