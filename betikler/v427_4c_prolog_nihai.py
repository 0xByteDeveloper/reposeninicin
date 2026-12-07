#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-4c: SING PROLOG NİHAİ — handler-BLOK bazlı ampirik semantik.
v427_4b'nin düzeltmesi: EBP delta tek talimat penceresiyle değil,
handler GİRİŞİNDEN SONRAKİ handler/dispatch girişine kadar ölçülür
(handler bloğu 10-16 talimat — fetch/ilerletme bloğun içinde).
Ayrıca: handler yürütüm SIRASI (dispatch yazma değerlerinden 1555'lik
hedef dizisi) + her handler'ın blok-sonu yazmaç etkileri.
Çıktı: v427_4c_prolog_nihai.json
"""
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()
PROLOG = {0: 0x1077bdab, 1: 0x10758a52, 2: 0x10519296, 3: 0x105c7477,
          4: 0x10566b43, 5: 0x1063fc4a}
DISPATCH = 0x1053b70b
HEPSI = set(PROLOG.values()) | {DISPATCH}

rows = []
with open(f'{W}/v427u2_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if not p:
            continue
        rows.append((int(p[0]), int(p[1], 16),
                     *(int(x, 16) for x in p[2:10])))
print(f"iz: {len(rows):,} satır ({time.time()-t0:.0f} sn)")

# handler giriş satırlarının konumları
girisler = []   # (konum, eip)
for i, s in enumerate(rows):
    if s[1] in HEPSI:
        girisler.append((i, s[1]))

# blok bazlı analiz: giriş → sonraki giriş
SONUC = {}
for poz, eip in PROLOG.items():
    blok_ebp = Counter()
    blok_boy = Counter()
    esi_d = Counter()
    ornek = []
    for j, (kon, e) in enumerate(girisler):
        if e != eip or j + 1 >= len(girisler):
            continue
        sonraki_kon = girisler[j + 1][0]
        ebp_bas, ebp_son = rows[kon][9], rows[sonraki_kon - 1][9]
        esi_bas, esi_son = rows[kon][6], rows[sonraki_kon - 1][6]
        blok_ebp[ebp_son - ebp_bas] += 1
        blok_boy[sonraki_kon - kon] += 1
        esi_d[esi_son - esi_bas] += 1
        if len(ornek) < 3:
            ornek.append({'insn': rows[kon][0],
                          'ebp_bas': hex(ebp_bas), 'ebp_son': hex(ebp_son),
                          'fetch_bayt': hex(rows[kon + 1][5] & 0xFF),
                          'bl': hex(rows[kon][3] & 0xFF),
                          'desifre': hex((rows[kon + 1][5] ^ rows[kon][3]) & 0xFF)})
    SONUC[f'poz{poz}'] = {
        'eip': hex(eip), 'yurutum': sum(blok_ebp.values()),
        'blok_ebp_delta': {str(k): v for k, v in blok_ebp.most_common(6)},
        'blok_talimat_boyu': {str(k): v for k, v in blok_boy.most_common(6)},
        'esi_delta': {str(k): v for k, v in esi_d.most_common(4)},
        'ornekler': ornek}
    print(f"poz{poz}: {sum(blok_ebp.values()):} yürütüm · EBPΔ {blok_ebp.most_common(4)} "
          f"· blok {blok_boy.most_common(3)} · ESIΔ {esi_d.most_common(2)}")

# dispatch hedef dizisi (olay_yazma'dan) + prolog yerleri
yazma = json.load(open(f'{W}/v427u2_olay_yazma.json'))
disp = sorted((int(i), int(v, 16)) for i, a, s, v, e in yazma
              if int(e, 16) == DISPATCH)
hedef_dizisi = [v for _, v in disp]
prolog_sira = {hex(v): 0 for v in PROLOG.values()}
for v in hedef_dizisi:
    if v in prolog_sira:
        prolog_sira[hex(v)] += 1
print(f"\ndispatch hedef dizisi: {len(hedef_dizisi)} · prolog çağrıları: {prolog_sira}")
SONUC['dispatch'] = {'toplam': len(hedef_dizisi),
                     'benzersiz': len(set(hedef_dizisi)),
                     'prolog_cagrilari': prolog_sira}
# hedef dizisinde prolog 5'lisinin ARTIŞLIK geçişleri (dış gövde prolog deseni)
beşli = tuple(PROLOG[i] for i in range(5))
sayac = sum(1 for i in range(len(hedef_dizisi) - 4)
            if tuple(hedef_dizisi[i:i + 5]) == beşli)
print(f"tam 5'li prolog dizisi (poz0→poz4 artışlık): {sayac} kez")
SONUC['dispatch']['tam_5li_artislik'] = sayac
# 5'linin alt kümeleri: herhangi bir sırada hepsi var mı?
ilk_konumlar = []
for i in range(len(hedef_dizisi) - 4):
    kume = set(hedef_dizisi[i:i + 5])
    if kume == set(beşli):
        ilk_konumlar.append((i, [hex(x) for x in hedef_dizisi[i:i+5]]))
print(f"5'li herhangi-sırada: {len(ilk_konumlar)} · ilk 2: {ilk_konumlar[:2]}")
SONUC['dispatch']['besli_herhangi_sira'] = len(ilk_konumlar)

json.dump(SONUC, open(f'{W}/v427_4c_prolog_nihai.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"→ v427_4c_prolog_nihai.json ({time.time()-t0:.0f} sn)")
