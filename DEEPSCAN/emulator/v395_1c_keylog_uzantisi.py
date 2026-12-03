#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V395-1c: KEYLOG UZANTISI — ring penceresi DIŞINDAKİ δ olaylarının üretimi.

Ring yalnızca son 120K talimatı tutar; keylog tüm pencereyi (EBX/ESI/EBP).
Bu betit keylog kayıtlarından δ üretir (ring metnine hiç ihtiyaç duymadan):

  kayıt = (insn, EIP, yeni_EBX, ESI, EBP)  — EIP bilinen bir xor_eip ise:
    aday siteler = xor_eip → statik tablo girişleri (.UzA0-d/.UzA0-m/.UzA2)
    k        = önceki keylog kaydının EBX'si (yürürlükteki anahtar)
    δ_obs    = kayıt.EBX ⊕ k
    akış_adr = kayıt.ESI − ilerleme   (ilerleme: yüklemeden commit'e ölçülen
                                       +4 baskın; {4,0,8,2,1} aday kümesi)
    δ_stat   = boru_tablo(imaj[akış_adr] ⊕ k)
    BİREBİR ⟺ δ_stat == δ_obs (aday ilerleme setinden tek eşleşme)

Bu, MOB V389-1b'nin "img-okuma kanalı + keylog" eşleniğinin SING'de
statik-tablo-tabanlı hâlidir: ring metni YOK — yalnız statik site→boru
tabloları + imaj + keylog.

Çıktı: work/v380/v395_sing_delta_keylog_uzanti.json
"""
import json, struct
from collections import Counter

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


def coz_ve_uygula(x, boru):
    for op, arg in boru:
        if x is None:
            return None
        if op == 'sub':
            x = (x - arg) & M32
        elif op == 'add':
            x = (x + arg) & M32
        elif op == 'xor':
            x = (x ^ arg) & M32
        elif op == 'rol':
            x = rol(x, arg)
        elif op == 'ror':
            x = ror(x, arg)
        elif op == 'not':
            x = (~x) & M32
        elif op == 'neg':
            x = (-x) & M32
        elif op == 'dec':
            x = (x - 1) & M32
        elif op == 'inc':
            x = (x + 1) & M32
        elif op == 'bswap':
            x = bswap32(x)
        else:
            return None
    return x


RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


# ---------- tablolar ----------
UZA0D = json.load(open(f'{WORK}/v380/v391_sing_site_boru.json'))['tablo']
UZA0M = json.load(open(f'{WORK}/v380/v394_sing_mutasyon_tablosu.json'))['tablo']
UZA2 = json.load(open(f'{WORK}/v380/v395_uza2_tablo.json'))['tablo']
xmap = {}
for tb, ad in ((UZA0D, '.UzA0-dispatch'), (UZA0M, '.UzA0-mutasyon'),
               (UZA2, '.UzA2')):
    for k, v in tb.items():
        xmap.setdefault(int(v['xor_eip'], 16), []).append((k, ad, v))

ILERLEME_ADAY = (4, 0, 8, 2, 1, 12, 16)

# ring kapsama (ayrıştırma için)
import re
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
    R(f'=== {tag.upper()} KEYLOG UZANTISI ===')
    kl = json.load(open(f'{WORK}/v379/{tag}_keylog.json'))
    lo, hi = ring_arsalik[tag]
    sonuc = Counter()
    ilerleme_kullanim = Counter()
    detay_say = 0
    birebir_ringic = birebir_ringdis = 0
    for i in range(1, len(kl)):
        rec = kl[i]
        onceki = kl[i - 1]
        eip = rec[1]
        adaylar = xmap.get(eip)
        if not adaylar:
            continue
        # yalnız esi-kaynaklı adaylar (EDI keylogda yok)
        esi_adaylar = [a for a in adaylar if a[2]['kaynak'] == 'esi']
        if not esi_adaylar:
            sonuc['edi-kaynaklı (keylogda EDI yok)'] += 1
            continue
        if len(esi_adaylar) > 1 and \
           len(set(tuple(tuple(o) for o in a[2]['boru']) for a in esi_adaylar)) > 1:
            sonuc['çoklu-aday-boru-farklı'] += 1
            continue
        boru = esi_adaylar[0][2]['boru']
        if any(o[0] == 'rot-cl' for o in boru):
            sonuc['rot-cl-joker'] += 1
            continue
        k = onceki[2]
        delta_obs = (rec[2] ^ k) & M32
        # ilerleme adayları
        eslesen = None
        for il in ILERLEME_ADAY:
            akim = dword(rec[3] - il)
            if akim is None:
                continue
            d_stat = coz_ve_uygula((akim ^ k) & M32, boru)
            if d_stat is not None and d_stat == delta_obs:
                eslesen = il
                break
        if eslesen is None:
            # akış imaj dışı olabilir
            if dword(rec[3] - 4) is None:
                sonuc['adres-imaj-dışı'] += 1
            else:
                sonuc['FARK'] += 1
            continue
        ilerleme_kullanim[eslesen] += 1
        sonuc['BİREBİR'] += 1
        if lo <= rec[0] <= hi:
            birebir_ringic += 1
        else:
            birebir_ringdis += 1
        detay_say += 1
    R(f'   {dict(sonuc)}')
    R(f'   ilerleme dağılımı: {dict(ilerleme_kullanim)}')
    R(f'   BİREBİR: ring-içi {birebir_ringic} (çapraz-doğrulama) · '
      f'ring-DIŞI {birebir_ringdis} (YENİ kapsam)')
    return {'sonuc': dict(sonuc), 'ilerleme': dict(ilerleme_kullanim),
            'ring_ic': birebir_ringic, 'ring_dis': birebir_ringdis}


SONUC['v392b'] = kanal('v392b')
SONUC['v392c'] = kanal('v392c')

top = SONUC['v392b']['sonuc'].get('BİREBİR', 0) + SONUC['v392c']['sonuc'].get('BİREBİR', 0)
dis = SONUC['v392b']['ring_dis'] + SONUC['v392c']['ring_dis']
ic = SONUC['v392b']['ring_ic'] + SONUC['v392c']['ring_ic']
R('')
R('=' * 70)
R(f'KEYLOG UZANTISI TOPLAM: {top} BİREBİR (ring-içi {ic} çapraz · ring-dışı {dis} yeni)')
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v395_sing_delta_keylog_uzanti.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v395_sing_delta_keylog_uzanti.json')
