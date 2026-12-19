#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V451-1: KARAKTERİ ÜRETEN ASIL ROUND — EAX doğuş penceresi.

V450 bulgusu: char[t] iki aşamada — tur+18.932'de (tur-0) EAX üzerinden
0x105e8a73 mov [esi],eax ile 0x2f70f4'e park ediliyor. BU BETİK o yazımın
ÖNCEKİ ~130 talimatını (asıl üretim round'unu) runtime dökümünden çözümler:
  1) talimat dizisi + yazmaç deltaları (tur-0);
  2) t-imlecin (0x2f7f00+t) bu pencereye girdiği nokta (sbb/xor/sub);
  3) EAX=0x46'nın hangi talimatla doğduğu;
  4) 6-tur çapraz doğrulama: aynı pencere tur-1..5'te EAX=char[t] veriyor mu.
Çıktı: v451_1_uretim_roundu.json
"""
import gzip
import json
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
t0 = time.time()
BASE = 0x10000000
DUMP_LO = 0x154000
kod = open(f'{W}/v450s1_imgdump_123253345.bin', 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)
TUR_BAS = 123231316
ADIM = 33488
STAGE0 = 123250248          # tur-0 park yazımı (mov [esi],eax)
PENCERE = 130

mesaj = [int(x, 16) for x in json.load(
    open(f'{W}/v449_2b_tur_deger_duzlemi.json'))['tur_sonu_evrimi']
    ['0x2f7102']['tum_degerler']]


def pencere_al(bas, son):
    sat = []
    with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
        for line in f:
            n = int(line.split()[0])
            if bas <= n <= son:
                sat.append(line.split())
            if n > son:
                break
    return sat


def coz(va, uzunluk):
    off = va - BASE - DUMP_LO
    try:
        i = next(md.disasm(kod[off:off + uzunluk + 4], va, count=1))
        return f'{i.mnemonic} {i.op_str}'
    except StopIteration:
        return f'? ({uzunluk}B)'


REG = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ESP', 'EBP']
print('=== TUR-0 ÜRETİM ROUND\'U (park yazımına 130 talimat) ===')
sat = pencere_al(STAGE0 - PENCERE, STAGE0 + 2)
program = []
for i, p in enumerate(sat):
    n, eip = int(p[0]), int(p[1], 16)
    uzunluk = (int(sat[i + 1][1], 16) - eip) if i + 1 < len(sat) else 2
    tal = coz(eip, uzunluk)
    fark = []
    if i + 1 < len(sat):
        for j in range(8):
            if sat[i + 1][2 + j] != p[2 + j]:
                fark.append(f'{REG[j]}:{p[2+j][-4:]}→{sat[i+1][2+j][-4:]}')
    eax_gelis = ' ★EAX-DOĞUŞ' if i > 0 and sat[i][2] != sat[i-1][2] and \
        int(sat[i][2], 16) & 0xff == mesaj[0] else ''
    program.append({'insn': n, 'eip': hex(eip), 'talimat': tal,
                    'eax': p[2], 'ecx': p[4], 'edx': p[5],
                    'degisim': fark})
    print(f'  #{n} {hex(eip)}: {tal:34s} {"; ".join(fark)}{eax_gelis}')

# t-imleç görünümü: ECX = 0x2f7f00+t olan satırlar
print('\nECX=t-imleç (0x2f7f00) satırları:')
for i, p in enumerate(sat):
    if p[4] == '002f7f00':
        print(f'  #{p[0]} eip={p[1]} ecx={p[4]} (ilk görülüş konumu '
              f'{int(p[0])-STAGE0:+d})')
        break

# 6-tur çapraz: aynı pencerede EAX son değeri char[t] mi?
print('\n=== 6-TUR ÇAPRAZ DOĞRULAMA ===')
sonuc_ozet = {}
for t in range(6):
    stage = (STAGE0 if t == 0 else TUR_BAS + t * ADIM + 23516 - 8)
    # tur-0: park @+18932 (0x105e8a73); tur-1+: EDX parkı @+23516-8 civarı
    # pencere sonu: park talimatının hemen sonrası
    sat_t = pencere_al(stage - PENCERE, stage + 2)
    if not sat_t:
        print(f'  tur {t}: pencere boş')
        continue
    son_eax = int(sat_t[-1][2], 16)
    # pencere içinde EAX'ın char[t]'ye ulaştığı an
    ulasti = [int(p[0]) for p in sat_t if p[2] == f'{mesaj[t]:08x}']
    sonuc_ozet[t] = {'pencere_sonu_eax': hex(son_eax),
                     'char': hex(mesaj[t]),
                     'eax_char_anlari': ulasti[:3]}
    print(f'  tur {t}: pencere sonu EAX={hex(son_eax)} · char={hex(mesaj[t])} '
          f'· EAX=char anları: {ulasti[:3]}')

json.dump({'program': program, 'sonuc_ozet': sonuc_ozet,
           'zaman': time.strftime('%Y-%m-%d %H:%M:%S')},
          open(f'{W}/v451_1_uretim_roundu.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\ntamam ({time.time()-t0:.0f} sn)')
