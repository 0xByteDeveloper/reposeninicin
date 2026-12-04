#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-2: MOB ÖZET→KAPI DEĞER-AKIŞI (Görev 2 — v400b analizi).
A) EIPS kuyruğu: süpürme son ~7K baytında zincir durumu (ecx) — son değer
   (0x105813cb kaydındaki ecx ^ 0x23824eda = final; ~ecx = saklanan)
   + simülasyon karşılaştırması (v400_2_sim: 0x3c7c0707 / 0x8c5a9f9f)
B) yaz-pencere (#120.38-120.60M): süpürme çıkışındaki [EBP] saklaması —
   adres + değer + hangi EIP yazdı
C) keylog (#120.3-128.2M): EBX akışı — özet sonucunun anahtara giriş anı;
   zehir k=0xf3faa6e0 doğum öncesi EBX değerleri
D) heap-yaz (11 kayıt): imaj-dışı yazmaların kimliği
"""
import json
from collections import Counter

WORK = '/home/z/my-project/work'
K = 0x23824eda

eips = json.load(open(f'{WORK}/v378/v400b_eips_log.json'))
print(f'EIPS kayıt: {len(eips):,} · alanlar: insn,eip,eax,ebx,ecx,edx,esi,edi,ebp,esp')

# A) süpürme siteleri kuyruğu
SWEEP = {0x10721d6d, 0x105813c2, 0x105813c5, 0x105813c7, 0x105813cb}
sw = [r for r in eips if r[1] in SWEEP]
print(f'süpürme-site kaydı: {len(sw):,} · insn aralığı #{sw[0][0]:,} → #{sw[-1][0]:,}')
print('son 9 süpürme kaydı (insn · eip · eax=imleç · edx=sayaç · ecx=durum):')
for r in sw[-9:]:
    print(f'  #{r[0]:,} eip=0x{r[1]:08x} eax=0x{r[2]:08x} edx={r[5]:>10} ecx=0x{r[4]:08x}')

son_cb = [r for r in sw if r[1] == 0x105813cb][-1]
final_once = (son_cb[4] ^ K) & 0xFFFFFFFF
print(f'\nSON 0x105813cb kaydı: #{son_cb[0]:,} ecx(xor-öncesi)=0x{son_cb[4]:08x}')
print(f'FİNAL zincir değeri (ecx ^ K): 0x{final_once:08x}')
print(f'saklanan (~final): 0x{(~final_once) & 0xFFFFFFFF:08x}')
print(f'simülasyon adayları: init=FFFFFFFF → 0x3c7c0707 · init=0 → 0x8c5a9f9f')
eslesme = {0x3c7c0707: 'init=0xFFFFFFFF', 0x8c5a9f9f: 'init=0'}.get(final_once, 'YOK — sıra modeli düzeltilmeli')
print(f'EŞLEŞME: {eslesme}')

# kuyruk doğrulaması: son 40 baytın durum geçişleri — makine birebir mi?
# son 41 adım: 0x105813c2 kayıtlarındaki ecx = önceki adım çıkışı
c2s = [r for r in sw if r[1] == 0x105813c2]
print(f'\n0x105813c2 kayıt sayısı: {len(c2s):,} — son 5:')
for r in c2s[-5:]:
    print(f'  #{r[0]:,} eax=0x{r[2]:08x} ecx=0x{r[4]:08x}')

# B) yaz-pencere
yp = json.load(open(f'{WORK}/v378/v400b_yaz_pencere.json'))
print(f'\nyaz-pencere kayıt: {len(yp):,}')
if yp:
    print('alan yapısı örnek:', yp[0])
    # süpürme-bitiş sonrası ilk yazmalar (#120,393,361 sonrası)
    sonrasi = [r for r in yp if r[0] > 120393300]
    print(f'#120.3933M sonrası: {len(sonrasi)} yazma · ilk 12:')
    for r in sonrasi[:12]:
        print('  ', r)

# C) keylog — zehir ve özet bağlantısı
kl = json.load(open(f'{WORK}/v378/v400b_keylog.json'))
print(f'\nkeylog: {len(kl):,} EBX değişimi · pencere #120.3M-128.2M')
hedefler = {0xf3faa6e0: 'zehirli-k', 0x79d9bb98: 'tasarım-k'}
for hedef, ad in hedefler.items():
    hit = [r for r in kl if r[2] == hedef]
    print(f'  {ad} 0x{hedef:08x}: {len(hit)} kez' + (f' · İLK: {hit[0]}' if hit else ''))
# özet-saklanan değerin EBX'e girişi var mı
saklanan = (~final_once) & 0xFFFFFFFF
for ad, deger in (('final(zincir)', final_once), ('saklanan(~)', saklanan)):
    hit = [r for r in kl if r[2] == deger]
    print(f'  {ad} 0x{deger:08x} EBX-de: {len(hit)} kez' + (f' · İLK: {hit[0]}' if hit else ''))

# D) heap-yaz
import numpy as np
z = np.load(f'{WORK}/v378/v400b_heap_yaz.npz', allow_pickle=True)
print('\nheap-yaz (imaj+yığın dışı) kayıt:', len(z['n']))
for i in range(len(z['n'])):
    print(f'  #{int(z["n"][i]):,} adr=0x{int(z["a"][i]):08x} boy={int(z["s"][i])} '
          f'deger=0x{int(z["v"][i]) & 0xFFFFFFFF:08x} eip=0x{int(z["e"][i]):08x}')
