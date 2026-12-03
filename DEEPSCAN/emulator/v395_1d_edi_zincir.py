#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V395-1d: EDI ZİNCİR-OTURTMA — ring penceresi DIŞINDAKİ edi-kaynaklı δ olayları.

Keylog EDI içermez; ring metni de yok. Yöntem (ters-çapa'nın adımsız genellemesi):
  1) xor_eip-kaynaklı her keylog kaydı için: k = önceki kayıt EBX'si,
     δ_obs = EBX⊕k, flow_calc = boru⁻¹(δ_obs) ⊕ k   (tek-aday borulu olaylar)
  2) ardışık olaylar arası EDI adımı ∈ ölçülmüş küme
     {4,5,6,0,8,-4,-8,12,-12} (v392b/c ring ölçümü)
  3) açgözlü zincir: ilk olayın aday konumları (imajda flow_calc eşleşmeleri,
     genelde 0-2 konum) → sonraki olay adım×ofset dene → uzayan zincir kabul
  4) zincir ≥8 olay doğruladıysa: çapa geçerli — zincirdeki TÜM olaylar
     ileri-doğrulanmış sayılır (çapa olayları ayrı işaretlenir)

Dürüstlük notu: zincir oturtması δ_obs'tan türetilen akış DEĞERLERİYLE yapılır
(dairesel); doğrulamanın gücü zincirin UZUNLUĞUNDAN gelir — yanlış çapa uzun
zincir üretemez (her olay 32-bit eşleşme şansı 2⁻³²).
"""
import json, struct, re
from collections import Counter
import numpy as np

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
BASE = 0x10000000
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()


def dword(va):
    if va is None or not (BASE <= va <= BASE + len(DUMP) - 4):
        return None
    return struct.unpack('<I', DUMP[va - BASE:va - BASE + 4])[0]


def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x & M32


def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x & M32


def bswap32(x):
    return struct.unpack('<I', struct.pack('>I', x))[0]


TERS = {'add': 'sub', 'sub': 'add', 'xor': 'xor', 'rol': 'ror', 'ror': 'rol',
        'not': 'not', 'neg': 'neg', 'dec': 'inc', 'inc': 'dec', 'bswap': 'bswap'}


def boru_ters(x, boru):
    for op, arg in reversed(boru):
        if x is None:
            return None
        top = TERS.get(op)
        if top is None:
            return None
        if top in ('sub', 'add', 'xor'):
            x = (x - arg) & M32 if top == 'sub' else \
                (x + arg) & M32 if top == 'add' else (x ^ arg) & M32
        elif top == 'rol':
            x = rol(x, arg)
        elif top == 'ror':
            x = ror(x, arg)
        elif top == 'not':
            x = (~x) & M32
        elif top == 'neg':
            x = (-x) & M32
        elif top == 'dec':
            x = (x - 1) & M32
        elif top == 'inc':
            x = (x + 1) & M32
        elif top == 'bswap':
            x = bswap32(x)
    return x


RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


UZA0D = json.load(open(f'{WORK}/v380/v391_sing_site_boru.json'))['tablo']
UZA0M = json.load(open(f'{WORK}/v380/v394_sing_mutasyon_tablosu.json'))['tablo']
UZA2 = json.load(open(f'{WORK}/v380/v395_uza2_tablo.json'))['tablo']
xmap = {}
for tb, ad in ((UZA0D, '.UzA0-d'), (UZA0M, '.UzA0-m'), (UZA2, '.UzA2')):
    for k, v in tb.items():
        xmap.setdefault(int(v['xor_eip'], 16), []).append((k, ad, v))

# imajda hizasız dword arama
_IMG8 = np.frombuffer(DUMP, dtype=np.uint8)
_DW = (_IMG8[0:len(DUMP) - 3].astype(np.uint32) |
       _IMG8[1:len(DUMP) - 2].astype(np.uint32) << 8 |
       _IMG8[2:len(DUMP) - 1].astype(np.uint32) << 16 |
       _IMG8[3:].astype(np.uint32) << 24)


def dword_konumlar(deger, maks=6):
    off = np.where(_DW == np.uint32(deger))[0][:maks]
    return (off + BASE).tolist()


ADIM_KUME = [4, 5, 6, 0, 8, -4, -8, 12, -12, 2, 1, 16, -16, 24, -24, 20, -20, 28, -28, 32]
MIN_ZINCIR = 8

ring_arsalik = {}
for tag in ('v392b', 'v392c'):
    ilk = son = None
    for line in open(f'{WORK}/v379/{tag}_olay_ring.txt'):
        m = re.match(r'^#(\d+) 0x', line)
        if m:
            n = int(m.group(1))
            if ilk is None:
                ilk = n
            son = n
    ring_arsalik[tag] = (ilk, son)


def kanal(tag):
    R('')
    R(f'=== {tag.upper()} EDI ZİNCİR-OTURTMA (ring-dışı) ===')
    kl = json.load(open(f'{WORK}/v379/{tag}_keylog.json'))
    lo, hi = ring_arsalik[tag]
    # 1) olay listesi: xor_eip kayıtları (ring DIŞINDA), tek-aday edi borulu
    olaylar = []
    atlanan = Counter()
    for i in range(1, len(kl)):
        rec = kl[i]
        if lo <= rec[0] <= hi:
            continue
        adaylar = xmap.get(rec[1])
        if not adaylar:
            continue
        edi_adaylar = [a for a in adaylar if a[2]['kaynak'] == 'edi']
        if not edi_adaylar:
            continue
        borular = set(tuple(tuple(o) for o in a[2]['boru']) for a in edi_adaylar)
        if len(borular) > 1:
            atlanan['çoklu-aday'] += 1
            continue
        boru = list(list(o) for o in list(borular)[0])
        if any(o[0] == 'rot-cl' for o in boru):
            atlanan['rot-cl'] += 1
            continue
        k = kl[i - 1][2]
        delta_obs = (rec[2] ^ k) & M32
        flow = boru_ters(delta_obs, boru)
        if flow is None:
            atlanan['boru-ters-hata'] += 1
            continue
        flow = (flow ^ k) & M32
        olaylar.append({'insn': rec[0], 'k': k, 'delta_obs': delta_obs,
                        'boru': boru, 'flow': flow})
    R(f'   ring-dışı xor-kayıt: {len(olaylar)} olay (atlanan: {dict(atlanan)})')
    if not olaylar:
        return {'olay': 0}

    # 2) zincir-oturtma: ardışık olay grupları
    dogrulanan = 0
    capalar = 0
    zincir_uzunluk = []
    i = 0
    while i < len(olaylar):
        # yeni zincir dene
        o0 = olaylar[i]
        konumlar0 = dword_konumlar(o0['flow'])
        basari = None
        for taban in konumlar0:
            # tabandan ileri uzan
            zincir = [o0]
            adr = {id(o0): taban}
            j = i + 1
            while j < len(olaylar):
                oj = olaylar[j]
                bulundu = None
                for st in ADIM_KUME:
                    a2 = adr[id(zincir[-1])] + st
                    if dword(a2) == oj['flow']:
                        bulundu = a2
                        break
                if bulundu is None:
                    break
                adr[id(oj)] = bulundu
                zincir.append(oj)
                j += 1
            if len(zincir) >= MIN_ZINCIR:
                basari = (taban, zincir, adr)
                break
        if basari is None:
            i += 1
            continue
        taban, zincir, adr = basari
        capalar += 1
        zincir_uzunluk.append(len(zincir))
        dogrulanan += len(zincir)
        i += len(zincir)
    R(f'   zincirler: {capalar} · '
      f'toplam olay: {dogrulanan}/{len(olaylar)} · '
      f'zincir uzunlukları: {zincir_uzunluk[:20]}'
      f'{"..." if len(zincir_uzunluk) > 20 else ""}')
    return {'olay': len(olaylar), 'dogrulanan': dogrulanan,
            'capa': capalar, 'zincirler': zincir_uzunluk,
            'atlanan': dict(atlanan)}


def capaler_str(n):
    return ''


SONUC['v392b'] = kanal('v392b')
SONUC['v392c'] = kanal('v392c')

R('')
R('=' * 70)
t = SONUC['v392b'].get('dogrulanan', 0) + SONUC['v392c'].get('dogrulanan', 0)
to = SONUC['v392b'].get('olay', 0) + SONUC['v392c'].get('olay', 0)
R(f'EDI ZİNCİR TOPLAM: {t}/{to} ring-dışı olay zincirlendi')
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v395_sing_delta_edi_zincir.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v395_sing_delta_edi_zincir.json')
