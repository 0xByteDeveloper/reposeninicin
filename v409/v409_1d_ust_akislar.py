#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-1d: Akış gruplarının üst-düzey toplulaştırması + SVM fazı sonu.
Bölgeleri 512-bayt boşlukla üst-akışlara birleştir; zaman sırasına göre
listele; akış içi okuma yönünü (artan/azalan) belirle; faz bitişini bul."""
import json

def R(x):
    return int(x, 16) if isinstance(x, str) else x

def ust_akislar(diz, tag, lo, hi, esik=48, birles=512):
    op = json.load(open(f'{diz}/{tag}_oku_pencere.json'))
    faz = [x for x in op if lo <= x[0] <= hi]
    # ince bölgeler
    ince = []
    for x in faz:
        a = R(x[1])
        if ince and abs(a - ince[-1]['son']) <= esik:
            b = ince[-1]
            b['son'] = max(b['son'], a); b['ilk'] = min(b['ilk'], a)
            b['n'] += 1; b['insn_son'] = x[0]; b['size'].append(x[2])
            b['ad_sira'].append(a)
        else:
            ince.append(dict(ilk=a, son=a, n=1, insn_ilk=x[0], insn_son=x[0],
                             size=[x[2]], ad_sira=[a]))
    # üst-akış birleştirme (aynı adres bölgesi, farklı zaman → AYRI geçiş say)
    # önce ince bölgeleri adres-uzayında birleştir
    sirali = sorted(ince, key=lambda b: b['ilk'])
    ust = []
    for b in sirali:
        if ust and b['ilk'] - ust[-1]['son'] <= birles:
            u = ust[-1]
            u['son'] = max(u['son'], b['son'])
            u['bolge_n'] += 1
            u['toplam_okuma'] += b['n']
            u['gecisler'].append((b['insn_ilk'], b['insn_son'], b['n']))
            u['ad_sira'].extend(b['ad_sira'])
        else:
            ust.append(dict(ilk=b['ilk'], son=b['son'], bolge_n=1,
                            toplam_okuma=b['n'],
                            gecisler=[(b['insn_ilk'], b['insn_son'], b['n'])],
                            ad_sira=list(b['ad_sira'])))
    # zaman sırasına göre geçişler
    print(f"{'akış bölgesi':<28} {'geçiş':>5} {'okuma':>7} {'bayt':>7}  geçiş insn aralıkları (yön)")
    for u in sorted(ust, key=lambda u: min(g[0] for g in u['gecisler'])):
        gecisler = sorted(u['gecisler'])
        # yön: ilk geçişin ad_sira eğimi
        ilk_g = [a for a in u['ad_sira']][:60]
        artan = sum(1 for i in range(len(ilk_g)-1) if ilk_g[i+1] > ilk_g[i])
        azalan = sum(1 for i in range(len(ilk_g)-1) if ilk_g[i+1] < ilk_g[i])
        yon = 'ileri' if artan >= azalan else 'GERİ'
        aralik = ' · '.join(f'#{a:,}' for a, b, c in gecisler[:4])
        print(f"0x{u['ilk']:08x}-0x{u['son']:08x} {len(gecisler):>5} "
              f"{u['toplam_okuma']:>7} {u['son']-u['ilk']+1:>7}  {aralik} [{yon}]"
              + (f' +{len(gecisler)-4} geçiş' if len(gecisler) > 4 else ''))
    return ust

print('############ MOB SVM FAZI (400k-840k) — ÜST AKIŞLAR ############')
mob = ust_akislar('/home/z/my-project/work/v390', 'v409k1', 400000, 840000)
print(f'\nüst-akış sayısı: {len(mob)}')
print()
print('############ SING (150k-551k) — ÜST AKIŞLAR ############')
sing = ust_akislar('/home/z/my-project/work/v391', 'v409s1', 150000, 551238)
print(f'\nüst-akış sayısı: {len(sing)}')
