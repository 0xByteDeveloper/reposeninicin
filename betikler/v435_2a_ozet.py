#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a ÖZET: B-PAYI KAPALI FORMU — konsolide sonuç JSON'u.
Keşif zinciri (b121 örneği + 78 olay doğrulaması):
  SEVİYE-1: B = ~(P & Q)            @0x1055ec77-98 (or eax,ecx 0x1055ec91)
            P=[EBP] Q=[EBP+4] — %100 (78/78 üretim olayı, iki izde)
  SEVİYE-2: P = u|v · Q = ~(u&v)    (P-sitesi 0x106e12b1/0x105c7733,
                                     Q-sitesi 0x106ba7fc/0x1073ed83)
            P-girdileri = Q-girdilerinin NOT'u → yığın rölesi:
            (u,v) → Q; (~u,~v)@adres−4 → P  (EBP: 2f7b54→2f7b50→2f7b54)
  ÇÖKME:   B = ~(P&Q) = ~((u|v) & ~(u&v)) = ~(u⊕v) = XNOR(u,v)
  KÖKLER:  u = ROL(w, 22) — shld edx,eax,cl @0x1061be48 (w=0xa7d58318 b121)
           v = ~(sahnelenmiş 0x13668c46) — CRC-imza sitesi (0x106db47f)
           yazımı + B-kaynak (0x105d6303) rölesi
  BİRLEŞİK ÜRETİCİ: TABAN_k = 0x10000000 | (A_k ⊕ XNOR(u_k, v_k))
Çıktı: v435_2a_bpay_kapali_ozet.json
"""
import json
import time

W = '/home/z/my-project/work/v393'

# doğrulama sayıları (2ad/2aj betiklerinden)
kayitlar = json.load(open(f'{W}/v435_2ad_b_kapali.json'))
olaylar = kayitlar['uretimler']
tam_ust = sum(1 for k in olaylar if k['uyum'])
# XNOR doğrulaması: B_iz == ~(P^Q) (P/Q zaten her olayda çekildi)
M32 = 0xFFFFFFFF
tam_xnor = 0
for k in olaylar:
    P, Q = int(k['P'], 16), int(k['Q'], 16)
    if k['B_iz'] and int(k['B_iz'], 16) == (P ^ Q) & M32:
        tam_xnor += 1

SONUC = {
    'tur': 'V435-2a',
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'baslik': 'B-PAYI KAPALI FORMU — üç-seviyeli OR-birleştirme ağacının XNOR çökmesi',
    'seviye_1': {
        'formul': 'B = ~(P & Q)',
        'komutlar': 'mov eax,[ebp] (0x1055ec77) · mov ecx,[ebp+4] (0x1055ec82) · '
                    'not eax · not ecx · or eax,ecx (0x1055ec91) · mov [ebp+4],eax (0x1055ec98)',
        'dogrulama': f'{tam_ust}/{len(olaylar)} üretim olayı (v433u1+v434u1, gerçek + gürültü)',
    },
    'seviye_2': {
        'formul': 'P = u|v (girdiler ~u,~v) · Q = ~(u&v) (girdiler u,v)',
        'siteler': 'P: 0x106e12b1/0x105c7733 · Q: 0x106ba7fc/0x1073ed83',
        'yigin_rolelesi': '(u,v)@0x2f7b54/58 → Q yazımı → (~u,~v)@0x2f7b50/54 → P yazımı → B',
        'ebp_yuruyusu': '0x2f7b54 → 0x2f7b50 → 0x2f7b54 (VM EBP-gezgini)',
    },
    'cokme': {
        'formul': 'P|Q = u|v|~u|~v = 0xFFFFFFFF → B = ~(P&Q) = P⊕Q = XNOR(u,v)',
        'ornek_b121': 'u=0xeac18c53 v=0xec9973b9 → u⊕v=0x0658ffea → B=~0x0658ffea=0xf9a70015 ✓',
        'dogrulama': f'{tam_xnor}/{len(olaylar)}',
    },
    'kokler': {
        'u': 'ROL(w,22) — shld edx,eax,cl @0x1061be48 (b121: w=0xa7d58318, cl=118)',
        'v': '~(sahnelenmiş ~v) — ~v=0x13668c46 @b121: CRC-imza sitesi (0x106db47f) '
             'yazımı @101,077,981 + B-kaynak (0x105d6303) rölesi @101,079,926',
        'w_kaynak': 'yığın [ESP+EAX] okuması @101,078,159 (0xa7d58318 — RVA-imza '
                    'sitesi 0x10556666 tarafından da yazılıyor @101,077,718)',
    },
    'birlesik_uretici': {
        'formul': 'TABAN_k = 0x10000000 | (A_k ⊕ XNOR(u_k, v_k))',
        'not': 'A_k çizelgeden (V434-2c); u_k/v_k VM veri akışından (derinlik-2 kökler); '
               'RVA = A⊕B yasasıyla birleşir',
    },
    'kalan': 'w ve ~v köklerinin çizelge X/Y ile bağı — leke-takip (taint) analizi V436',
}
json.dump(SONUC, open(f'{W}/v435_2a_bpay_kapali_ozet.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'B üst-seviye: {tam_ust}/{len(olaylar)} · XNOR: {tam_xnor}/{len(olaylar)}')
print('→ v435_2a_bpay_kapali_ozet.json')
