#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V393-4: KORUMA SINIFI DENEYSEL EŞLEŞTİRMESİ (x3 kanıtı)
Soru: MOB'da virtualization / mutation / ultra (V+M) ile korunan fonksiyon var mı?
Yöntem: kullanıcının derlediği VMProtect 3.5.1→3.9.4e referans varyantları
(test641.exe MovePlayer fonksiyonu; SINIF ETİKETİ BİLİNEN kontrol grubu) +
MOB + SING ikilileri aynı statik imza profiliyle ölçülür:

  imzalar (VM bölgesi = en büyük VMP bölümü):
    S1 push ebp;ret (55 C3)          — dispatch trambolini (virtualization kuyruğu)
    S2 jmp ebp/esi/ecx/edx (FF E5/E6/D5/D6) — kuyruk varyantları
    S3 16-bit xor/add/sub ailesi (66 35 / 66 05 / 66 2D / 66 81 F0-F7)
                                      — mutasyon boru hattı (D1-D5 ailesi)
    S4 bswap (0F C8-CF)              — boru alfabesi elemanı
    S5 not/neg/inc/dec tek-bayt (F7 D0/D3, F6 D0... değil — 40-4F inc/dec r32,
       F7 D0 not r32, F7 D8 neg r32)  — boru alfabesi (yoğunluk)

Beklenti (VMP dokümantasyonu + aile bilgisi):
  Virtualization → S1/S2 yoğun (VM bytecode dispatch)
  Mutation       → S3/S5 yoğun, S1 az
  ULTRA (V+M)    → ikisi birden
  packtheoutputfile → bölge adı .retard* / farklı packer profili
Kontrol grubu etiketleri BİLİNDİĞİNDEN, MOB'un hangi sınıfa düştüğü
sınıflandırıcı EĞİTİLMİŞ sayılır (deney, tahmin değil).
"""
import os, struct
from collections import Counter
import pefile

KOK = '/home/z/my-project/work/binaries'
DERL = os.path.join(KOK, 'derlenen/VMProtect3.9.4')
MOB = os.path.join(KOK, 'metin2-mobware-v3.dll')
SING = os.path.join(KOK, 'Singularity_final.dll')

VARYANTLAR = [
    ('HAM (korumasız)', os.path.join(DERL, 'test641.exe'), None),
    ('VMP-bos (packer only)', os.path.join(DERL, 'test641.vmp_bos.exe'), 'packer'),
    ('Virtualization', os.path.join(DERL, 'test641.MovePlayer_Virtualization.vmp.exe'), 'V'),
    ('Mutation', os.path.join(DERL, 'test641.MovePlayer_Mutation.vmp.exe'), 'M'),
    ('ULTRA (V+M)', os.path.join(DERL, 'test641.MovePlayer_ULTRA.vmp.exe'), 'V+M'),
    ('ULTRA_COMPLEXITY1', os.path.join(DERL, 'test641.MovePlayer_ULTRA_COMPLEXITY1.vmp.exe'), 'V+M'),
    ('ULTRA_COMPLEXITY100', os.path.join(DERL, 'test641.MovePlayer_ULTRA_COMPLEXITY100.vmp.exe'), 'V+M'),
    ('packtheoutputfile', os.path.join(DERL, 'test641.packtheoutputfile.vmp.exe'), 'packer'),
    ('memoryprotection', os.path.join(DERL, 'test641.memoryprotection.vmp.exe'), 'anti'),
    ('resourceprotection', os.path.join(DERL, 'test641.resourceprotection.vmp.exe'), 'anti'),
    ('importprotection', os.path.join(DERL, 'test641.improtprotection.vmp.exe'), 'anti'),
    ('MOB (mobware v3)', MOB, '?'),
    ('SING (Singularity)', SING, '?'),
]


def imza_profili(yol):
    data = open(yol, 'rb').read()
    pe = pefile.PE(data=data)
    # VM adayı bölümler: standart olmayan adlar (.vmp0/.vmp1/.retard*/.UzA*)
    Standart = {'.text', '.data', '.rdata', '.rsrc', '.reloc', '.bss', '.idata',
                '.edata', '.tls', '.pdata', '.xdata', '.CRT', '.gfids'}
    vm_bol = []
    for s in pe.sections:
        nm = s.Name.decode(errors='replace').rstrip('\x00')
        if nm not in Standart and s.SizeOfRawData > 4096:
            vm_bol.append((nm, s.PointerToRawData, s.SizeOfRawData))
    if not vm_bol:
        return None
    # en büyük VM bölümü
    nm, off, sz = max(vm_bol, key=lambda x: x[2])
    b = data[off:off + sz]
    n = max(sz, 1)
    profil = {
        'bolumler': [f"{x[0]}:{x[2]:,}" for x in vm_bol],
        'vm_bolum': nm, 'vm_boyut': sz,
        'S1_push_ebp_ret': b.count(b'\x55\xc3'),
        'S2_jmp_reg': sum(b.count(bytes([0xFF, r])) for r in (0xE5, 0xE6, 0xD5, 0xD6)),
        'S3_16bit_boru': sum(b.count(bytes([0x66, op])) for op in (0x35, 0x05, 0x2D, 0x25, 0x0D)) +
                          sum(b.count(bytes([0x66, 0x81, 0xF0 | r])) for r in range(8)),
        'S4_bswap': sum(b.count(bytes([0x0F, 0xC8 + r])) for r in range(8)),
        'S5_notneg_boru': b.count(b'\xF7\xD0') + b.count(b'\xF7\xD8') +
                          b.count(b'\xF7\xD3') + b.count(b'\xF7\xDB'),
    }
    # yoğunluk / 100KB
    k = n / 100_000
    profil['yoğun'] = {kk: round(v / k, 1) for kk, v in profil.items()
                       if kk.startswith('S') and '_' in kk}
    return profil


print(f"{'Varyant':<26} {'VM bölümü':<12} {'boyut':>9} │ {'S1push':>7} {'S2jmp':>7} "
      f"{'S3-16bit':>8} {'S4bswap':>8} {'S5notneg':>9}")
print('─' * 110)
sonuclar = {}
for ad, yol, etiket in VARYANTLAR:
    if not os.path.exists(yol):
        print(f"{ad:<26} DOSYA YOK: {yol}")
        continue
    p = imza_profili(yol)
    if p is None:
        print(f"{ad:<26} VM bölümü bulunamadı")
        continue
    sonuclar[ad] = {'etiket': etiket, **p}
    print(f"{ad:<26} {p['vm_bolum']:<12} {p['vm_boyut']:>9,} │ "
          f"{p['S1_push_ebp_ret']:>7} {p['S2_jmp_reg']:>7} "
          f"{p['S3_16bit_boru']:>8} {p['S4_bswap']:>8} {p['S5_notneg_boru']:>9}")

print('\nYoğunluk (imza/100KB):')
print(f"{'Varyant':<26} {'S1':>7} {'S2':>7} {'S3':>8} {'S4':>8} {'S5':>8} │ etiket")
for ad, p in sonuclar.items():
    y = p['yoğun']
    print(f"{ad:<26} {y['S1_push_ebp_ret']:>7} {y['S2_jmp_reg']:>7} {y['S3_16bit_boru']:>8} "
          f"{y['S4_bswap']:>8} {y['S5_notneg_boru']:>8} │ {p['etiket']}")

import json
json.dump(sonuclar, open('/home/z/my-project/work/v380/v393_4_koruma_sinifi.json', 'w'),
          indent=1, ensure_ascii=False)
print('\n→ work/v380/v393_4_koruma_sinifi.json')
