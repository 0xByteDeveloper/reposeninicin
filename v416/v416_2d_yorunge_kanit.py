#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V416-2d: SING MEMPATCH YÖRÜNGE KANITI — teslimat iddialarının bağımsız
doğrulaması (her iddia kanıtla).

Gerçek yamalar (MEMPATCH XOR-semantiği, v373_diff sözdizimi):
  s1: 0x1070ec23: 0x78→0x5A (direktif 0x22 — 0x78^0x22=0x5A)
  s2: 0x1070ec00: 0x3c→0x5A (direktif 0x66 — 0x3c^0x66=0x5A)
Beklenen (v416_6 teslimat iddiası): s1 yörünge 19/19 · s2 7/7 birebir;
motor k-uzantıları: s1 0x031244e6 · s2 0xd2de0f0d.

Yöntem: motoru (v416_2b) yamayla uçtan-uca oynat; yazıcı-insn sırasına göre
emülatör keylog kayıtlarıyla satır-satır karşılaştır (sıralı tüketime dayalı
eşleşme — aynı yazıcı insn birden çok kez görünebilir).
Çıktı: v416_2d_yorunge_kanit.json
"""
import json
import sys
import importlib.util

spec = importlib.util.spec_from_file_location(
    'sing_motoru', '/home/z/my-project/scripts/v416_2b_sing_motoru.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

W = '/home/z/my-project/work/v393'
borular = m.borulari_kur()
adimlar = m.adimlar          # 820 kayıt (reset dahili)
assert len(borular) == len(adimlar) - 1

# orijinal (yamasız) yürüyüş kesişi — emülatör keylog ile ortak zemin
ebx0 = m.RESET_EBX
tr0 = []
for kayit, a in zip(adimlar[1:], borular):
    _, yeni, _, _, _ = a.replay(ebx0)
    ebx0 = yeni
    tr0.append((kayit['insn'], yeni))
assert ebx0 == m.K_BEKLENEN, hex(ebx0)
print(f'yamasız zemin: 819 adım · k=0x{ebx0:08x} birebir')


def yorunge(yama):
    ebx = m.RESET_EBX
    out = []
    for kayit, a in zip(adimlar[1:], borular):
        _, yeni, _, _, _ = a.replay(ebx, yama=yama)
        ebx = yeni
        out.append((kayit['insn'], yeni))
    return out


def karsilastir(tr, kl):
    """Sıralı tüketime dayalı eşleşme: her iki dizi insn artan sıralı."""
    esles = 0
    farklar = []
    ptr = 0
    for insn, ebx in tr:
        if ptr < len(kl) and insn == kl[ptr][0]:
            if ebx == kl[ptr][2]:
                esles += 1
            else:
                farklar.append({'insn': insn, 'yazan_eip': hex(kl[ptr][1]),
                                'motor': hex(ebx), 'emulator': hex(kl[ptr][2])})
            ptr += 1
    return esles, ptr, farklar


sonuc = {'zemin': {'adim': len(tr0), 'k': hex(m.K_BEKLENEN), 'birebir': True}}
for tag, hedef, orig, direktif, dosya in [
        ('s1', 0x1070ec23, 0x78, 0x22, 'v416s1_keylog.json'),
        ('s2', 0x1070ec00, 0x3c, 0x66, 'v416s2_keylog.json')]:
    gercek = orig ^ direktif
    assert gercek == 0x5A, hex(gercek)
    tr = yorunge({hedef: gercek})
    kl = json.load(open(f'{W}/{dosya}'))
    esles, tuketilen, farklar = karsilastir(tr, kl)
    ilk_fark = next((i for i, (a, b) in enumerate(zip(tr0, tr)) if a[1] != b[1]),
                    None)
    sonuc[tag] = {
        'yama': f'0x{hedef:x}: 0x{orig:02x}→0x{gercek:02x} '
                f'(direktif 0x{direktif:02x}, XOR semantiği)',
        'yurunru_birebir': f'{esles}/{len(kl)}',
        'tumetilen_keylog': tuketilen,
        'k_motor_uzantisi': hex(tr[-1][1]),
        'ilk_fark_adim': ilk_fark,
        'farklar': farklar,
        'anlami': 'motor, yamalı yürüyüşte çöküş/donma noktasına kadar '
                  'emülatörle satır-satır birebir; k-uzantısı = dondurulmuş '
                  'pencerenin ötesi motor öngörüsü',
    }
    print(f"{tag}: yörünge {esles}/{len(kl)} birebir · tüketilen {tuketilen} · "
          f"k-uzantısı 0x{tr[-1][1]:08x} · ilk fark adım {ilk_fark}")
    for f in farklar[:3]:
        print('  FARK:', f)

json.dump(sonuc, open(f'{W}/v416_2d_yorunge_kanit.json', 'w'),
          indent=1, ensure_ascii=False)
print('→ v416_2d_yorunge_kanit.json')
