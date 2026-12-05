#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-1e: 77 ZİNCİRİN V377/V393 ÇÖZÜCÜ-AİLESİYLE EŞLEMESİ + aile envanteri.

V377 Y73 (VIP decoder ailesi, 1.346 mutasyon):
  sema: OKU → İLERLE → xor <hedef>,<anahtar> → [dönüşümler] →
        xor <anahtar>,<decoded>  (anahtar-güncelleme) →
        add <işaretçi>,<decoded> (advance-by-decoded) → dispatch
V408 SVM zincirleri (77 tekil EIP):
  birebir aynı sema; işaretçi=ESI, dispatch='jmp esi';
  + bayt-kanalı (xor bl,al + mov [esp+eax],edx / [ebp],edx tüketicisi)

ÇIKTI: v408_aile_envanteri.json — aile formülleri, sınıf, V377 eşleme notu.
"""
import json
from collections import Counter

semb = json.load(open('/home/z/my-project/work/v385/v408_zincir_sembolik.json'))

aileler = {}
for z in semb:
    is_ = z['islemler']
    # ilk-okuma parçası
    parca = []
    for op, arg in is_:
        if op == 'okuma' and parca:
            break
        parca.append((op, arg))
    imza = tuple((op, arg) for op, arg in parca if op not in ('okuma', 'ilerle'))
    anahtar = imza[0] == ('xor_ebx', None)
    son_tip = 'GECIS' if any(op == 'esi_ilerlet' for op, _ in parca) else \
              ('DEGER' if any(op == 'vm_yazin' for op, _ in parca) else
               ('BAYT' if z['tur'] == 'bayt' else 'GECIS'))
    form = ' → '.join(f"{op}{hex(arg) if isinstance(arg, int) else ''}"
                      for op, arg in imza if op not in ('anahtar_guncelle', 'esi_ilerlet', 'vm_yazin'))
    anahtar_g = next((arg for op, arg in parca if op == 'anahtar_guncelle'), None)
    aileler.setdefault(imza, {
        'formul': form, 'tur': z['tur'], 'sinif': son_tip,
        'anahtar_guncelleme': anahtar_g, 'uyeleri': []})['uyeleri'].append(z['eip'])

print(f"tekil aile formülü: {len(aileler)}")
print("\n=== AİLE ENVANTERİ ===")
envanter = []
for imza, a in sorted(aileler.items(), key=lambda x: (-len(x[1]['uyeleri']))):
    kayit = dict(formul=a['formul'], tur=a['tur'], sinif=a['sinif'],
                 anahtar_guncelleme=a['anahtar_guncelleme'],
                 zincir_sayisi=len(a['uyeleri']), uyeler=a['uyeleri'],
                 v377_eslesme='advance-by-decoded + anahtar-XOR (Y73 seması)' if a['sinif'] in ('GECIS', 'BAYT') else 'değer-üretim (VM-yazımı)')
    envanter.append(kayit)
    print(f"  [{a['sinif']:5s}] {a['tur']:5s} ×{len(a['uyeleri']):2d}  {a['formul'][:80]}")

print("\n=== SINIF ÖZETİ ===")
print(Counter(e['sinif'] for e in envanter))
print(Counter((e['sinif'], e['tur']) for e in envanter))

# V377 eşleme özeti
print("\n=== V377 VIP-DECODER ↔ V408 SVM ZİNCİRİ EŞLEMESİ ===")
print("""Ortak sema (Y73, V377'nin 1.346 mutasyon ailesi):
    oku → ilerle → xor hedef,anahtar → dönüşümler → anahtar ^= decoded → işaretçi += decoded → dispatch
Farklar:
    V377: işaretçi EDI, dispatch 'add edi,edx; push edi; ret', tek-kanal (dword)
    V408: işaretçi ESI, dispatch 'add esi,ecx; jmp esi', İKİ-kanal:
          dword (geçiş/değer) + bayt (slot-indeksi 0-60, 4'ün katı; %100)
          + vm_yazin tüketicisi ([ebp] veya [esp+decoded_bayt])
Hüküm: V408 SVM akışı, V377 VIP-decoder'ının İKİ-KANALLI genişletmesi:
       aynı advance-by-decoded bağlı-liste, aynı anahtar-evrimi (k' = k ^ dec),
       ek olarak çözülen baytla VM-yığını slot seçimi ve değer taşıma (EDX).""")

json.dump(envanter, open('/home/z/my-project/work/v385/v408_aile_envanteri.json', 'w'), indent=1)
print("\n→ work/v385/v408_aile_envanteri.json")
