#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V398-2 ek: iki-yarım coğrafya + GEÇİŞ alt-sınıfları + 42 RVA karakterizasyonu."""
import json
import struct

import capstone
import numpy as np

WORK = '/home/z/my-project/work'
qwo = open(f'{WORK}/binaries/cozulen/VMP394_ORJ_dst2549000.bin', 'rb').read()
text = open(f'{WORK}/binaries/cozulen/VMP394_ORJ_dst1000.bin', 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
BOLGE_LO, BOLGE_HI = 0x239fc2, 0x10f0e00


def ent(b):
    c = np.bincount(np.frombuffer(b, dtype=np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


PENC, ADIM = 512, 256
bant = {}
gecis_alt = {}
kodu_siniri = None
ofs = BOLGE_LO
onceki_kod = False
while ofs < BOLGE_HI - PENC:
    b = qwo[ofs:ofs + PENC]
    top = 0
    bayt = 0
    for i in md.disasm(b, ofs):
        top += 1
        bayt += i.size
        if bayt >= PENC:
            break
    e = ent(b)
    tur = 'KOD' if (top >= 80 and e <= 7.35) else ('SIFRELI' if (e >= 7.55 and top < 60) else 'GECIS')
    if tur == 'GECIS':
        k = 'kod-benzeri (yoğun-mutasyon)' if top >= 60 else ('veri-benzeri' if top < 25 else 'sınır')
        gecis_alt[k] = gecis_alt.get(k, 0) + 1
    mb = (ofs - BOLGE_LO) // 1048576
    bant.setdefault(mb, {'KOD': 0, 'SIFRELI': 0, 'GECIS': 0})[tur] += 1
    if onceki_kod is False and tur == 'KOD' and mb >= 6:
        kodu_siniri = ofs
    onceki_kod = tur == 'KOD'
    ofs += ADIM

d = json.load(open(f'{WORK}/v380/v398_vmp394_ada_harita.json'))
d['mb_bant_profili'] = {f'+{mb}MB': v for mb, v in sorted(bant.items())}
d['gecis_alt_sinif'] = gecis_alt
d['iki_yarim'] = {
    'yarim_1': f'0x{BOLGE_LO:x}-0x{6_500_000 + BOLGE_LO:x} (~6,5 MB): şifreli akış/veri — KOD %{1.3 + 1.3 + 4.1 + 5.5 + 4.7 + 4.6 + 4.6:.1f} ort · ŞİFRELİ %22-39',
    'yarim_2': '+7-14 MB: MUTASYON KOD ÇİFTLİĞİ — KOD %76-80 · ŞİFRELİ ~%0',
    'anlam': 'V397-3 \'sanallaştırılmış baytkod/şifreli akış\' tek-blok tanımı DÜZELTİLDİ: bölge = şifreli akış yarımı + mutasyon-kod çiftliği yarımı — SING .UzA2 çiftlik mimarisinin x64 büyük kardeşi (aile mimarisi üçüncü örnekte)',
    'kod_yarimi_baslangic': hex(kodu_siniri) if kodu_siniri else None,
}
# 42 'diğer' RVA
TABLO0, TABLO1 = 0x3f424, 0x239fc2
TEXT1 = 0x1000 + len(text)
diger = set()
for i in range(TABLO0, TABLO1 - 6, 6):
    r = struct.unpack('<I', qwo[i:i + 4])[0]
    if r and not (0x1000 <= r < TEXT1) and not (0x2549000 <= r < 0x2549000 + len(qwo)):
        diger.add(r)
d['rva_diger_42'] = {
    'ornekler': [hex(r) for r in sorted(diger)[:10]],
    'imaj_disi': sum(1 for r in diger if r >= 0x2600000 + len(qwo) or r < 0x1000),
    'anlam': 'grid-üretilmiş adreslerin bir kısmı imajın tamamen dışında — sentetik-RVA kanıtı güçlendi',
}
# 0x630984 zinciri notu
d['zincir_7178fc'] = {
    'adim_1': '0x7178fc: push rcx/rbp/rsi/rdi; call 0x630984; call 0x45f405; call 0x43d3ff; call 0x5f3c7b; call 0x4e1136 — çok-çağrılı alt-yordam bağlayıcı',
    'adim_2': '0x630984: pushfq; add [rsp+8],0x1adc9b; push r15; movabs rbp,...; call 0x6be635 — mutasyon handler gövdesi (VM bayrak-kaydı + sabit-karıştırma)',
    'not': 'BFS doğrusal-tarama hizalama sınırı nedeniyle yalnız 24 talimat; zincir elle doğrulandı — 0x7178fc gerçek çiftlik girişi',
}
json.dump(d, open(f'{WORK}/v380/v398_vmp394_ada_harita.json', 'w'), ensure_ascii=False, indent=1)
print('ek tamam:', json.dumps(d['iki_yarim'], ensure_ascii=False, indent=1)[:600])
print('GEÇİŞ alt:', gecis_alt)
print('42-RVA imaj dışı:', d['rva_diger_42']['imaj_disi'])
