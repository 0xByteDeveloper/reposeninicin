#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V473-2c: VM giriş stub'ının statik çözümlemesi — her-hiza + dispatch arama.

Yöntem (BL_07 Aşama H adım-1/2): x86mini her-hiza çözümleme (Y13 adım-2) —
VM girişindeki talimat akışından:
  · 'jmp reg' (tür 16 — yürüyüş durdurur = dispatch) konumları
  · ff e3 (jmp ebx — Y14 düzeltme-1: TEK dispatch) desenleri
  · push imm32 (koçan-özgü anahtar/index?) dizileri
  · ret (c3) — mini-handler sonları
çıkaran serim. AMAÇ: VM girişi → dispatch → handler zinciri yapısını
ilk kez STATİK görmek (İ6 iz-günlüğü beklemeden).
"""
import json
import struct
import sys
from collections import Counter

sys.path.insert(0, '/home/z/my-project')
from vmp394 import pe32, x86mini

KOK = '/home/z/my-project'
ENV = json.load(open(f'{KOK}/work/v473/v473_2_kocan_envanteri.json'))
PAK = f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe'
pak = pe32.PE32(open(PAK, 'rb').read())
D = pak.veri


def rva_ham(pe, rva):
    for b in pe.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None


vm_rvalar = sorted(int(k, 16) for k in ENV['vm_giris_kumesi'])

# --- her VM girişinde ilk 96 baytı her-hiza çözümle ---
toplam_jmpreg = Counter()   # jmp-reg kayıt dağılımı
ffe3 = 0                    # jmp ebx sayacı
push_imm = Counter()        # push imm32 değerleri (koçan-özgü anahtar?)
ret_c3 = 0
ornek_akis = []

for vm in vm_rvalar:
    h = rva_ham(pak, vm)
    buf = D[h:h + 96]
    # doğrusal çözümleme (ilk geçerli akış) + her-hiza istatistiği
    i = 0
    adimlar = []
    while i < len(buf) - 1 and len(adimlar) < 24:
        boy, tur, a, b = x86mini.coz_hizli(buf, i, vm + i)
        adimlar.append((i, boy, tur, a, b))
        if tur == 16:       # jmp reg — yürüyüş durur
            toplam_jmpreg[x86mini.REG32[a]] += 1
            if x86mini.REG32[a] == 'ebx':
                ffe3 += 1
            break
        if tur == 6:
            ret_c3 += 1
            break
        i += boy if boy else 1
    ornek_akis.append((vm, adimlar))

print(f'VM girişi sayısı: {len(vm_rvalar)}')
print(f'İlk-24-talimat penceresinde jmp-reg bulunan: '
      f'{sum(1 for _, a in ornek_akis if any(t == 16 for _, _, t, _, _ in a))}')
print(f'  jmp-reg kayıt dağılımı: {dict(toplam_jmpreg)}')
print(f'  jmp ebx (ffe3 — Y14 dispatch): {ffe3}')
print(f'  ret c3 gören: {ret_c3}')

# --- doğrusal akışta ilk-8 talimat (5 örnek) ---
print('\n== ilk 5 VM girişi doğrusal akış ==')
TUR = {0: 'diger', 1: 'yukleme', 2: 'xor', 3: 'add-ebp', 4: 'jmp-imm',
       5: 'jcc', 6: 'ret', 9: 'push', 10: 'jmp-ebp', 11: 'cmp',
       12: 'lea', 13: 'mov', 14: 'lods', 15: 'bilgi', 16: 'jmp-reg'}
for vm, adimlar in ornek_akis[:5]:
    satir = []
    for of, boy, tur, a, b in adimlar[:8]:
        parca = f'{TUR.get(tur, tur)}'
        if a is not None:
            parca += f' {a if isinstance(a, str) else x86mini.REG32[a] if tur in (1,2,3,9,10,13,16,11,12) else a}'
        satir.append(parca)
    print(f'{vm:#x}: ' + ' | '.join(satir))

# --- push imm32 değerleri: koçanla korelasyon (aynı API → aynı index?) ---
# VM girişinde push imm var mı? Doğrusal akışta tür-9 'imm'
print('\n== push-imm içeren girişler (ilk 6) ==')
say = 0
for vm, adimlar in ornek_akis:
    immler = [a for _, _, t, a, _ in adimlar if t == 9 and isinstance(a, str) and a.startswith('imm')]
    if immler and say < 6:
        print(f'{vm:#x}: {immler[:3]}')
        say += 1

json.dump({
    'vm_giris_sayisi': len(vm_rvalar),
    'jmp_reg_dagilimi': dict(toplam_jmpreg),
    'jmp_ebx_sayisi': ffe3,
    'ret_c3_goren': ret_c3,
}, open(f'{KOK}/work/v473/v473_2b_vm_anatomi.json', 'w'),
    ensure_ascii=False, indent=1)
