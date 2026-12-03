#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-1a: NAME-FAZI SAPMA TEŞHİSİ — olay #780'deki ilk iniş-farklının KÖK NEDENİ.
Yöntem: v390_1b kurulumunu aynen kur (exec ile), yürüyüşü her adımda
keylog/img ile DOĞRULA (k, esi, ebp ayrı ayrı), ilk ayrışan bileşeni ve
o adımın ring talimat penceresini dök. Hedef: eksik idiomu tanımla.
"""
import sys, json, re

SRC = '/home/z/my-project/scripts/v390_1b_vip_zinciri.py'
kod = open(SRC).read()
kesit = '# ---------- 2) saf yürüyüş + doğrulama ----------'
assert kesit in kod, 'kesit bulunamadı'
bas = kod.split(kesit)[0]

ns = {'__name__': 'v390_kurulum'}
exec(compile(bas, SRC, 'exec'), ns)

olaylar = ns['olaylar']
SafVM = ns['SafVM']
kl = ns['kl']
kl_tam = ns['kl_tam']
kl_once = ns['kl_once']
esi_yuklemede = ns['esi_yuklemede']
R = ns['R']
k0, ebp0, esi0, o0, ci = ns['k0'], ns['ebp0'], ns['esi0'], ns['o0'], ns['ci']
edi0 = ns['edi0']
img_idx = ns['img_idx']
DUMP = ns['DUMP']
BASE = ns['BASE']
print(f"çapa: k={k0:#x} ebp={ebp0:#x} esi={esi0:#x} edi={edi0 and hex(edi0)} · "
      f"olay {ci}/{len(olaylar)}")

# ---- her adımda üçlü doğrulamalı yürüyüş ----
vm = SafVM(ebp0, k0, esi0, olaylar[ci]['load_eip'], edi=edi0)
n = len(olaylar)
ri = ci
ADIM = 3000
rapor = []
ilk_bozuk = None
adim = 0
while adim < ADIM and ri < n:
    adim += 1
    sonuc = vm.adim()
    if sonuc[0] != 'dispatch':
        print(f"adım {adim}: {sonuc} — kopru/istisna, yeniden hizalanıyor")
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
    iniş = sonuc[1]
    bekl = olaylar[ri]
    # gerçekler
    erec = kl_tam(bekl['xor_insn'])
    k_true = erec[2] if erec else None      # k xor SONRASI
    esi_true = erec[3] if erec else None    # ESI xor anında
    ebp_true = erec[4] if erec else None    # EBP@xor (add öncesi)
    esi_load = esi_yuklemede(bekl['load_insn'])
    eslesti = (bekl['iniş'] == iniş)
    # bileşen karşılaştırması
    k_esit = (k_true is not None and vm.k == k_true)
    esi_esit = (esi_true is not None and vm.esi == esi_true)
    if not eslesti or not k_esit:
        print(f"\n=== İLK BOZUK ADIM {adim} · ring olay #{ri} "
              f"(xor insn {bekl['xor_insn']:,}) ===")
        print(f"  site: 0x{bekl['load_eip']:08x} | R={bekl['R']} | kaynak={bekl['kaynak']}")
        print(f"  iniş:  saf=0x{iniş:08x}  ring=0x{(bekl['iniş'] or 0):08x}  "
              f"{'EŞLEŞTİ' if eslesti else 'FARKLI'}")
        print(f"  k:     saf={vm.k and hex(vm.k)}  gerçek={k_true and hex(k_true)}  "
              f"{'EŞİT' if k_esit else '*** FARKLI ***'}")
        print(f"  esi:   saf={vm.esi and hex(vm.esi)}  gerçek(xor)={esi_true and hex(esi_true)}  "
              f"{'EŞİT' if esi_esit else 'FARKLI'}")
        print(f"  esi@load(img): {esi_load and hex(esi_load)} · ebp: saf={vm.ebp and hex(vm.ebp)} "
              f"gerçek@xor={ebp_true and hex(ebp_true)}")
        # δ ayrıştırması
        if ebp_true is not None and bekl['iniş']:
            d_true = (bekl['iniş'] - ebp_true) & 0xFFFFFFFF
            print(f"  δ_ring = iniş - EBP@xor = {d_true:#x}")
            p = vm.esi if bekl['kaynak'] == 'esi' else vm.edi
            if p is not None:
                sv = vm._oku(p, 4)
                coz = ns['coz_ve_uygula']
                # k BEFORE xor: k_saf_before = vm.k ^ δ_saf... ayrıca gerçek k öncesi:
                k_sonra = vm.k  # adim() xor'u zaten işledi → bu k SONRASI
                if k_true is not None and sv is not None:
                    # k_önce'yi geri türet: gerçek k_önce = k_true ^ δ_true
                    k_once_true = (k_true ^ d_true) & 0xFFFFFFFF
                    d_saf_true_k = coz((sv ^ k_once_true) & 0xFFFFFFFF,
                                       tuple(tuple(x) for x in bekl['boru']))
                    print(f"  stream_val[saf-ptr]={sv:#x} · k_önce(gerçek)={k_once_true:#x} · "
                          f"δ(boru, gerçek-k ile)={d_saf_true_k and hex(d_saf_true_k)}")
                    if d_saf_true_k == d_true:
                        print("  → BORU DOĞRU: δ, gerçek-k ile yeniden üretiliyor. "
                              "Hata yalnız k evriminde (veya esi işaretçisinde).")
                    else:
                        print("  → BORU da farklı: stream_val ya da boru alfabe eksik.")
            ilk_bozuk = (adim, ri, bekl)
            break
        ri += 1
    else:
        ri += 1
if not ilk_bozuk:
    print("bozuk adım bulunamadı (tam birebir?)")

# ---- bozuk adımın ring penceresi: önceki xor'dan bu xor'a ----
if ilk_bozuk:
    adim, ri, bekl = ilk_bozuk
    satir = ns['satir']
    idx = ns['idx']
    onceki = olaylar[ri - 1]
    j0 = idx[onceki['xor_insn']]
    j1 = idx[bekl['xor_insn']]
    print(f"\n=== RING PENCERESİ: olay #{ri-1} xor insn#{onceki['xor_insn']:,} → "
          f"olay #{ri} xor insn#{bekl['xor_insn']:,} ({j1-j0} talimat) ===")
    for j in range(j0, min(j1 + 8, len(satir))):
        isaret = ''
        if satir[j][0] == bekl['xor_insn']:
            isaret = '   <<< XOR (bozuk olay)'
        elif satir[j][0] == onceki['xor_insn']:
            isaret = '   <<< önceki xor'
        elif satir[j][2].startswith('mov') and 'dword ptr [es' in satir[j][2]:
            isaret = '   < dword yükleme'
        print(f"  #{satir[j][0]:,} 0x{satir[j][1]:08x}: {satir[j][2]}{isaret}")
