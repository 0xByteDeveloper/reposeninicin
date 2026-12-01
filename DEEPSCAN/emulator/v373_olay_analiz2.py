#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V373-2 — olay dökümü analizi (v2):
1. 'File' UTF-16 string'ini OLAY YIĞINI dökümünde ara (bayt hizası bağımsız)
2. String adresinin yığın YAZMA geçmişinde inşa anını bul
3. İnşa anından önceki yığın OKUMALARINI ve CMP adaylarını çıkar
"""
import json, sys, struct
from collections import defaultdict

D = '/home/z/my-project/work/v373'

def analize(tag):
    print(f'{"=" * 72}\n### {tag}')
    oku = json.load(open(f'{D}/{tag}_olay_okuma.json'))    # [insn, addr, value, eip]
    yaz = json.load(open(f'{D}/{tag}_olay_yazma.json'))    # [insn, addr, size, value]
    yigin = open(f'{D}/{tag}_olay_yigin.bin', 'rb').read()  # 0x2f6000 + 0x4000

    # 1) UTF-16LE 'File corrupted' ara
    hedef = 'File corrupted'.encode('utf-16-le')
    konumlar = []
    bas = 0
    while True:
        i = yigin.find(hedef, bas)
        if i < 0:
            break
        konumlar.append(0x2f6000 + i)
        bas = i + 1
    print(f'"File corrupted" UTF-16 konumları olay yığında: {[hex(k) for k in konumlar]}')

    if not konumlar:
        # ASCII dene
        hedef2 = b'File corrupted'
        for i in range(len(yigin)):
            if yigin[i:i + 14] == hedef2:
                konumlar.append(0x2f6000 + i)
        print(f'ASCII konumlar: {[hex(k) for k in konumlar]}')

    if not konumlar:
        print('string yığın dökümünde yok — olay anında başka bölgeye taşınmış olabilir')
        return

    # 2) string bölgesinin yazma geçmişi (string başlangıcı − 0x40 .. + 0x100)
    str_adr = konumlar[0]
    lo, hi = str_adr - 0x40, str_adr + 0x120
    str_yaz = [w for w in yaz if lo <= int(w[1], 16) < hi]
    print(f'string bölgesi yazmaları: {len(str_yaz)} — ilk 12:')
    for n, a, s, v in str_yaz[:12]:
        print(f'  #{int(n):,} [0x{a}] sz={s} v=0x{v}')
    insa_bas = int(str_yaz[0][0]) if str_yaz else None
    print(f'İ N Ş A   B A Ş L A N G I C I: @insn#{insa_bas:,}' if insa_bas else 'yazma yok')

    # 3) inşadan önceki 300k pencerede yığın okumaları + çift okuma (CMP adayı)
    if insa_bas:
        pencere_lo = insa_bas - 300000
        oncesi = [r for r in oku if pencere_lo <= int(r[0]) < insa_bas]
        print(f'\ninşa öncesi pencerede yığın okuma: {len(oncesi):,}')
        eip_adr = defaultdict(set)
        eip_son = {}
        for n, a, v, e in oncesi:
            eip_adr[e].add(int(a, 16))
            eip_son[e] = int(n)
        cift = [(e, adrs, eip_son[e]) for e, adrs in eip_adr.items() if len(adrs) >= 2]
        cift.sort(key=lambda x: -len(x[1]))
        print(f'ÇİFT+ okuma yapan EIP sayısı: {len(cift)} — ilk 10:')
        for e, adrs, n in cift[:10]:
            print(f'  EIP=0x{int(e, 16):08x} @{n:,}: {len(adrs)} farklı slot: '
                  f'{[hex(a) for a in sorted(adrs)[:8]]}')
        # son 30 okuma (inşaya en yakın)
        print(f'\ninşa öncesi SON 30 yığın okuması:')
        for n, a, v, e in oncesi[-30:]:
            print(f'  #{int(n):,} [0x{a}] = 0x{v} (EIP=0x{e})')

if __name__ == '__main__':
    for tag in sys.argv[1:]:
        analize(tag)
