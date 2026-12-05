#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-3e: SING G3 kapanış JSON'u — bölge haritası + tanımlayıcı semantiği kanıtları."""
import json
import collections

cf = json.load(open('/home/z/my-project/work/v393/v411s1_crc_fetch.json'))
kay = sorted([r for r in cf if r[1] == '0x106ff6a6'], key=lambda r: r[0])

# kesintisiz segmentler
seg = []
bas = int(kay[0][2], 16)
onceki = bas
bas_insn = kay[0][0]
for r in kay[1:]:
    a = int(r[2], 16)
    if a != onceki + 1:
        seg.append({'insn_bas': bas_insn, 'insn_son': None, 'bas': hex(bas),
                    'son': hex(onceki + 1), 'boyut': onceki + 1 - bas})
        bas = a
        bas_insn = r[0]
    onceki = a
seg.append({'insn_bas': bas_insn, 'insn_son': None, 'bas': hex(bas),
            'son': hex(onceki + 1), 'boyut': onceki + 1 - bas})
for i, s in enumerate(seg):
    s['insn_son'] = (seg[i+1]['insn_bas'] if i+1 < len(seg) else 5_000_000)

# geçiş slot-yazımlarındaki bölge-başlangıç eşleşmeleri
sp = json.load(open('/home/z/my-project/work/v392/v410_3a_sing_program.json'))
adim = sp['adimlar']


def insnof(a):
    return a.get('insn_bayt') or 0


gecis_adr = {}
for lo, hi in ((440_000, 560_000), (890_000, 900_000), (1_370_000, 1_460_000)):
    for a in adim:
        if lo <= insnof(a) <= hi:
            for s, v in a.get('slot_yaz', []):
                if 0x10000000 <= v < 0x10c03000:
                    gecis_adr.setdefault(hex(v), []).append(insnof(a))

bolge_baslari = {s['bas'] for s in seg}
eslesen = [a for a in gecis_adr if a in bolge_baslari]
print(f'SING bölge segmenti: {len(seg)} · toplam {sum(s["boyut"] for s in seg):,} B')
print(f'geçiş slot-yazımı imaj adresi: {len(gecis_adr)} benzersiz')
print(f'bunlardan bölge başlangıcı ile EŞLEŞEN: {len(eslesen)} → {eslesen}')

cikti = {
    'bulgu': 'SING tanımlayıcı adayı [0x10ae344f+) = BÖLGE TANIMLAYICI AKIŞI '
             '(region identifier stream) — anahtar çizelgesi DEĞİL. MOB tanımlayıcı-'
             'akışı yasasının SING aynası: şifreli (dword,byte) çiftleri VM dilinde '
             'işlenir, bölge başlangıçları slota yazılır, kapı-okuyucu (0x106ff6a6) '
             'o bölgeleri süpürür.',
    'kanitlar': [
        'Aday blok statikte şifreli (76-77 çift, dword imaj-içi 0/77)',
        'Aday akış adresi (0x10ae344f, 0x10603f6a) geçişlerde slota yazılır (akış işaretçisi)',
        'Geçiş slot-yazımlarındaki imaj adresleri (0x10509888, 0x10bc2638/2660/26b0...) '
        'kapı-okuyucunun süpürdüğü bölge BAŞLANGIÇLARI ile birebir eşleşir',
        'Geçişlerde (başl,son) çiftleri görülür: 0x1054da6b→0x1054dd55 (746 B), '
        '0x10a9de17→0x10a9e225 (1038 B), 0x1077d027→0x1077d461 (1082 B)',
        'SING motoru = aynı 3-blok aile: okuyucu 0x1076e177 (ECX=işaretçi, EAX=durum, '
        'EDX=geri-sayıç), tablo 0x10bc4210, maske 0x384a30e7',
    ],
    'bolge_segmentleri_5M_pencere': seg,
    'gecis_slot_adresleri': {k: v[:6] for k, v in sorted(gecis_adr.items())},
    'eslesen_bolge_baslangiclari': eslesen,
    'ikinci_aday': '0x10603f6a+ (328 çift) — süpürmenin devamındaki bölge listesi adayı',
    'not': 'Süpürme 5M bütçe penceresinde bitmedi — tam liste V412 için uzun SING koşusu',
}
json.dump(cikti, open('/home/z/my-project/work/v393/v411_3e_sing_bolge_semantigi.json', 'w'),
          indent=1, ensure_ascii=False)
print('→ v411_3e_sing_bolge_semantigi.json')
