#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432-2d: KOL-AND YASASI — ECX kolunun üretim zinciri (b123 bandı keşfi):
  0x1059459c mov ecx,[ebp]   → ECX = [EBP]_eski   (sonraki satırda görünür)
  0x105945a7 mov eax,[ebp+4] → EAX = [EBP+4]_eski
  0x105a1088 not ecx
  0x105a108a not eax
  0x105a1090 and ecx,eax     → ECX = NOT(eski_lo) & NOT(eski_hi) = YENİ KOL
  0x10b6bd91 mov [ebp+4],ecx → kol yazılır
Bu betik: her bandın izinde 0x1059459c satırını bulur, izleyen satırlardan
[EBP]/[EBP+4] eski değerlerini okur, AND sonucunun o bandın ECX koluna
(bağımsız olarak yazma dökümünden gelen değer) eşit olduğunu doğrular.
Çıktı: v432_2d_kol_zinciri.json
"""
import json

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
SONUC = {}

# bantlar + kol değerleri (2c JSON'dan)
d = json.load(open(f'{W}/v432_2c_uretici_yasalar.json'))
kayitlar = [s for s in d['v432u1_bantlari'] if 'ecx_kolu' in s] + \
           [s for s in d['v431u1_gap4'] if 'ecx_kolu' in s]
print(f"{len(kayitlar)} bant — kol-AND yasası doğrulaması:")

# iz tarama: her bant için 0x1059459c satırı → izleyen 5 satır
def bant_baglam(iz_yolu, bas, son, gzip_li=False):
    import gzip
    ac = (lambda p: gzip.open(p, 'rt')) if gzip_li else (lambda p: open(p))
    satir = []
    with ac(iz_yolu) as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > son:
                break
            if n >= bas:
                satir.append((n, int(p[1], 16), int(p[2], 16), int(p[4], 16)))
                if len(satir) > 200_000:
                    break
    return satir


def kol_and_dogrula(satir, kol_insn, beklenen_kol, taban_ad):
    """Kol yazmasından (kol_insn) 5-40 satır önceki SON 0x1059459c örneğini
    bul; izleyen satırlardan [EBP]/[EBP+4] eski değerlerini oku, AND doğrula."""
    aday = None
    for i, (n, eip, eax, ecx) in enumerate(satir):
        if eip == 0x1059459c and kol_insn - 40 <= n <= kol_insn - 5:
            aday = i
    if aday is None or aday + 6 >= len(satir):
        return None
    eski_ecx = None
    eski_eax = None
    for j in range(aday + 1, min(aday + 5, len(satir))):
        nn, ee, eax_j, ecx_j = satir[j]
        if ee in (0x105945a0, 0x105945a5) and eski_ecx is None:
            eski_ecx = ecx_j      # mov ecx,[ebp] sonrası: ECX=[EBP]_eski
        if ee == 0x105945aa and eski_eax is None:
            eski_eax = eax_j      # mov eax,[ebp+4] sonrası: EAX=[EBP+4]_eski
    if eski_ecx is None or eski_eax is None:
        return None
    and_sonuc = ((~eski_ecx) & M32) & ((~eski_eax) & M32)
    uyum = and_sonuc == beklenen_kol
    return {'mov_satiri': satir[aday][0], 'kol_yazma': kol_insn,
            'ebp_eski': hex(eski_ecx), 'ebp4_eski': hex(eski_eax),
            'and_sonuc': hex(and_sonuc), 'beklenen_kol': hex(beklenen_kol),
            'uyum': uyum,
            'not': f"{taban_ad}: NOT([EBP])&NOT([EBP+4]) = kol"}


sonuclar = []
for k in kayitlar:
    kol = int(k['ecx_kolu'], 16)
    if k['etiket'] == 'v432u1':
        satir = bant_baglam(f'{W}/v432u1_tamiz.txt', k['yuruyus'] - 39500,
                            k['yuruyus'] - 1)
    else:
        satir = bant_baglam(f'{W}/v431u1_tamiz.txt.gz', k['yuruyus'] - 39500,
                            k['yuruyus'] - 1, gzip_li=True)
    r = kol_and_dogrula(satir, k['imza_sira'][1], kol, f"@{k['yuruyus']:,}")
    if r:
        r['yuruyus'] = k['yuruyus']
        r['etiket'] = k['etiket']
        sonuclar.append(r)
        print(f"   @{k['yuruyus']:,}: [EBP]={r['ebp_eski']} · [EBP+4]={r['ebp4_eski']}"
              f" → AND {r['and_sonuc']} ↔ kol {r['beklenen_kol']} "
              f"{'✓' if r['uyum'] else '✗'}")

tam = sum(1 for r in sonuclar if r['uyum'])
SONUC['kol_and'] = sonuclar
SONUC['ozet'] = {
    'toplam': len(sonuclar), 'uyum': tam,
    'yasa': 'ECX_kolu_{k+1} = NOT([EBP]_eski) & NOT([EBP+4]_eski) — '
            'üretici çift-slot özyinelemesi (0x1059459c→0x10b6bd91 zinciri)',
    'kalan_v433': 'EAX_kolu üretim zinciri (0x10bbb5fa yazmasının kaynağı) + '
                  'kol değerlerinin fetch akışından kapalı formu'}
print(f"ÖZET: kol-AND {tam}/{len(sonuclar)}")
json.dump(SONUC, open(f'{W}/v432_2d_kol_zinciri.json', 'w'), indent=1)
print('→ v432_2d_kol_zinciri.json')
