#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-1a: v411k2 CRCFETCH analizi — DEV BÖLGE BAŞLANGICI (Görev 4).
Pencere [#29.31M, #29.45M]: bölge-83 kuyruğu + yazım#83 (#29,322,267) +
dev geçişin ilk baytları. İlk M1 veri-okuması (EIP 0x10721d6d) yazımdan
sonra = dev bölgenin BAŞLANGIÇ adresi. Tablo-okumaları (0x10721d7f) motora
aitliği doğrular.
"""
import json

cf = json.load(open('/home/z/my-project/work/v393/v411k2_crc_fetch.json'))
print(f'CRCFETCH: {len(cf)} kayıt  [#{cf[0][0]:,} .. #{cf[-1][0]:,}]')

veri = [r for r in cf if r[1] == '0x10721d6d']
tablo = [r for r in cf if r[1] == '0x10721d7f']
print(f'M1 veri-okuması: {len(veri)} · tablo-okuması: {len(tablo)}')

YAZIM83 = 29_322_267
once = [r for r in veri if r[0] <= YAZIM83]
sonra = [r for r in veri if r[0] > YAZIM83]
print(f'\nyazım#83 öncesi veri-okuma: {len(once)} · sonrası: {len(sonra)}')
if once:
    print('öncesi ilk 3:', [(r[0], r[2]) for r in once[:3]])
    print('öncesi son 3:', [(r[0], r[2]) for r in once[-3:]])
if sonra:
    print('\nSONRASI ilk 10 (insn, adres, değer, eax, edx):')
    for r in sonra[:10]:
        print(f'  #{r[0]:,} @{r[2]} değer={r[4]} eax={r[5]} edx={r[7]}')
    ilk = int(sonra[0][2], 16)
    print(f'\n>>> DEV BÖLGE BAŞLANGIÇ ADAYI = {hex(ilk)}')
    print(f'>>> eax@yazım#83 = 0x10563fd3 (bölge-83 sonu)')
    print(f'>>> ardışıklık: ilk okuma - bölge83 sonu = {ilk - 0x10563fd3}')

# veri-okuma adres dizisi — kesintisiz yürüme mı?
adr = [int(r[2], 16) for r in sonra]
if adr:
    artan = sum(1 for a, b in zip(adr, adr[1:]) if b == a + 1)
    print(f'ardışık (+1) adım: {artan}/{len(adr)-1}')
    print(f'adres aralığı: {hex(min(adr))} → {hex(max(adr))}')
    # hız: insn/bayt
    if len(adr) > 10:
        span = sonra[-1][0] - sonra[0][0]
        print(f'ortalama {span/max(1,len(adr)-1):.1f} insn/bayt')

# tablo okumalarının adres dağılımı — M1 tablo tabanı
if tablo:
    tadr = [int(r[2], 16) for r in tablo]
    print(f'\ntablo-okuma adres aralığı: {hex(min(tadr))} → {hex(max(tadr))}')
    # taban tahmini: min adres idx=0'a yakın mı? 0x1075d7e0 hipotezi
    taban_adaylar = [0x1075d7e0, 0x10721d7f + 0x10000000 - 0x10000000]
    for t in [0x1075d7e0]:
        idx_min = min(tadr) - t
        idx_max = max(tadr) - t
        print(f'taban {hex(t)}: idx aralığı [{idx_min//4}, {idx_max//4}] (1024 girdilik tablo mu: {0 <= idx_min and idx_max < 4096})')

# CRCWRITE ile hizalama — yazım#83 tam zamanı
cw = json.load(open('/home/z/my-project/work/v393/v411k2_crc_write.json'))
print(f'\nCRCWRITE: {len(cw)} kayıt · #82={cw[81][0]:,} #83={cw[82][0]:,}')
print(f'yazım#83: value={cw[82][4]} eax={cw[82][5]}')
# bölge-83 başlangıcı: yazım#82'nin eax'ından bölge-83 başlangıcına kadar
print(f'yazım#82: value={cw[81][4]} eax={cw[81][5]} (bölge-82 sonu=bölge-83 başlangıcı olabilir)')
