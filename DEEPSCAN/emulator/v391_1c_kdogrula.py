#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-1c: SafVM2 k-ZİNCİRİ TAM DOĞRULAMASI — 381 eşleşen adımın HER birinde
saf k == keylog k (gözlem yalnız HAKEM; yürüyüş saf).
+ Üç köprü noktasında esi'nin NEREDE kaybolduğunun teşhisi.
"""
import json, re
from collections import Counter

# --- v390 kurulumu ---
SRC = '/home/z/my-project/scripts/v390_1b_vip_zinciri.py'
kod = open(SRC).read()
kesit = '# ---------- 2) saf yürüyüş + doğrulama ----------'
ns = {'__name__': 'v390_kurulum'}
exec(compile(kod.split(kesit)[0], SRC, 'exec'), ns)

# --- SafVM2 sınıfı v391_1b'den ---
SRC2 = '/home/z/my-project/scripts/v391_1b_safvm2.py'
kod2 = open(SRC2).read()
kesit2 = '# ---- yürüyüş'
ns2 = {'__name__': 'safvm2_tanim', **ns}
exec(compile(kod2.split(kesit2)[0], SRC2, 'exec'), ns2)
SafVM2 = ns2['SafVM2']

olaylar = ns['olaylar']
kl_tam, kl_once, esi_yuklemede = ns['kl_tam'], ns['kl_once'], ns['esi_yuklemede']
k0, ebp0, esi0, ci, edi0 = ns['k0'], ns['ebp0'], ns['esi0'], ns['ci'], ns['edi0']
satir, idx = ns['satir'], ns['idx']

# --- k-doğrulamalı yürüyüş ---
vm = SafVM2(ebp0, k0, esi0, olaylar[ci]['load_eip'], edi=edi0)
n_ring = len(olaylar)
ri = ci
k_esit, k_farkli, k_kapsam_disi = 0, 0, 0
adim = 0
kopru_adimlari = []
while adim < 3000 and ri < n_ring:
    adim += 1
    sonuc = vm.adim()
    if sonuc[0] in ('istisna-akis', 'istisna-ebp', 'istisna-rotcl'):
        kopru_adimlari.append((adim, ri, sonuc, olaylar[ri]))
        bekl = olaylar[ri]
        esi_r = esi_yuklemede(bekl['load_insn'])
        krec = kl_once(bekl['keymix_insn'])
        erec = kl_tam(bekl['xor_insn'])
        if esi_r is not None:
            vm.esi = esi_r
        if krec is not None:
            vm.k = krec[2]
        if erec is not None:
            vm.ebp = erec[4]
        vm.pc = bekl['load_eip']
        vm.bekleyen.clear()
        continue
    if sonuc[0] != 'dispatch':
        print(f"bitiş: adım {adim} {sonuc}")
        break
    bekl = olaylar[ri]
    if bekl['iniş'] == sonuc[1]:
        krec = kl_tam(bekl['xor_insn'])
        if krec is None:
            k_kapsam_disi += 1
        elif vm.k == krec[2]:
            k_esit += 1
        else:
            k_farkli += 1
            print(f"  k-FARKLI adım {adim} olay #{ri}: saf={vm.k and hex(vm.k)} "
                  f"gerçek={hex(krec[2])} site=0x{bekl['load_eip']:08x}")
        ri += 1
    else:
        vm.pc = bekl['iniş']
        erec = kl_tam(bekl['xor_insn'])
        if erec is not None:
            vm.ebp = erec[4]
            vm.k = erec[2]
        esi_r = esi_yuklemede(bekl['load_insn'])
        if esi_r is not None:
            vm.esi = esi_r
        ri += 1

print(f"\nk-zinciri: {k_esit} eşit · {k_farkli} farklı · {k_kapsam_disi} kapsam-dışı "
      f"(keylog penceresi dışı)")

# --- köprü teşhisi: esi nerede kayboldu? ---
print("\n=== KÖPRÜ NOKTALARI — esi kaybının kökeni ===")
for adim, ri, sonuc, bekl in kopru_adimlari:
    print(f"\nköprü adım {adim} olay #{ri}: {sonuc[1][:60]} · site 0x{bekl['load_eip']:08x}")
    # önceki olayın xor'undan bu olayın load'una kadar talimatları tara:
    # esi'yi geçersiz kılan talimatı bul
    onceki = olaylar[ri - 1]
    j0 = idx[onceki['xor_insn']]
    j1 = idx[bekl['load_insn']]
    esi_yazan = re.compile(r'^(mov|lea|xchg|pop|add|sub|inc|dec|xor|and|or|not|neg|shl|shr|sar|rol|ror|rcl|rcr|shld|shrd|imul|mul|div|cmov\w*|set\w*|sahf|lodsd?)\s+esi')
    for j in range(j0 + 1, j1 + 1):
        t = satir[j][2]
        m = esi_yazan.match(t)
        if m or t in ('pop esi', 'lodsd', 'popfd'):
            print(f"    esi YAZAN: #{satir[j][0]:,} 0x{satir[j][1]:08x}: {t}")

json.dump({'k_esit': k_esit, 'k_farkli': k_farkli, 'k_kapsam_disi': k_kapsam_disi,
           'kopru_adim': [k[0] for k in kopru_adimlari]},
          open('/home/z/my-project/work/v380/v391_k_zinciri_dogrulama.json', 'w'), indent=1)
print('\n→ work/v380/v391_k_zinciri_dogrulama.json')
