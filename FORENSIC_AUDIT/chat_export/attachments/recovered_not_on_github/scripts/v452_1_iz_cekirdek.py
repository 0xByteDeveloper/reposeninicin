#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V452-1: İZ ÇEKİRDEK ÇIKARIMI — 126 turun üretim anatomisi tek geçişte.

Olay günlüklerinden (v445u1 okuma+yazma) tur başına:
  1) ÜRETİM OKUMASI: eip=0x1061a460 (mov edx,[esp+eax]) · değer == mesaj[t]
     → insn, offset, slot adresi;
  2) SLOT DOLDURUCU (filler): üretim okumasından ÖNCE slot adresine yazan
     SON yazma olayı → insn, eip, değer, boyut;
  3) KARAKTER BORU HATTI: tur içinde değeri tam mesaj[t] olan TÜM okuma+
     yazma olayları (offset sıralı) — veri-düzlemi akışı;
  4) SAHNELEME: 0x2f7102 hücresine tur içindeki TÜM yazımlar.
Sonra iz (tamiz.gz) TEK geçişle: üretim okuması öncesi 80 satır (ALU
zinciri) + okuma sonrası 2 satır + doldurucu ±3 satır + sbb/staging/yazıcı
satırları. Çıktı: v452_1_iz_cekirdek.json (cache — V452-2/3/4 bunu okur).
"""
import gzip
import json
import time

W = '/home/z/my-project/work/v393'
TUR, ADIM, N = 123231316, 33488, 126
t0 = time.time()

mesaj = [int(x, 16) for x in json.load(
    open(f'{W}/v449_2b_tur_deger_duzlemi.json'))['tur_sonu_evrimi']
    ['0x2f7102']['tum_degerler']]
assert len(mesaj) == N

ok = json.load(open(f'{W}/v445u1_olay_okuma.json'))
yz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
print(f'olay günlükleri: {len(ok):,} okuma · {len(yz):,} yazma '
      f'({time.time()-t0:.0f} sn)')


def tur_of(n):
    t = (n - TUR) // ADIM
    return t if 0 <= t < N else None


# ---- 1) üretim okumaları (0x1061a460 · değer==mesaj[t]) ----
uretim_okuma = {}
for e in ok:
    t = tur_of(e[0])
    if t is None or e[3] != '0x1061a460':
        continue
    if int(e[2], 16) == mesaj[t]:
        uretim_okuma.setdefault(t, []).append(
            {'insn': e[0], 'offset': e[0] - TUR - t * ADIM,
             'slot': e[1], 'deger': e[2]})
print(f'üretim okuması (değer birebir): {len(uretim_okuma)}/126 tur')
cok = {t: v for t, v in uretim_okuma.items() if len(v) > 1}
if cok:
    print(f'  çoklu: {list(cok)}')

# ---- 2) karakter boru hattı: değeri tam mesaj[t] olan tüm olaylar ----
boru = {t: [] for t in range(N)}
for e in ok:
    t = tur_of(e[0])
    if t is not None and int(e[2], 16) == mesaj[t]:
        boru[t].append({'tur': t, 'tip': 'OKU', 'insn': e[0],
                        'offset': e[0] - TUR - t * ADIM, 'addr': e[1],
                        'deger': e[2], 'eip': e[3]})
for e in yz:
    t = tur_of(e[0])
    if t is not None and int(e[3], 16) == mesaj[t]:
        boru[t].append({'tur': t, 'tip': 'YAZ', 'insn': e[0],
                        'offset': e[0] - TUR - t * ADIM, 'addr': e[1],
                        'boyut': e[2], 'deger': e[3], 'eip': e[4]})
for t in boru:
    boru[t].sort(key=lambda x: x['insn'])
print(f'boru hattı olayları: toplam {sum(len(v) for v in boru.values()):,} '
      f'· tur ort {sum(len(v) for v in boru.values())//N}')

# ---- 3) slot doldurucu + slot envanteri ----
slot_yaz = {t: [] for t in range(N)}       # tüm yuvarlak-slot yazımları
for e in yz:
    t = tur_of(e[0])
    if t is not None and t in uretim_okuma and e[1] == uretim_okuma[t][0]['slot']:
        slot_yaz[t].append(e)
doldurucu = {}
for t, evs in slot_yaz.items():
    u_insn = uretim_okuma[t][0]['insn']
    onceki = [e for e in evs if e[0] < u_insn]
    doldurucu[t] = {
        'slot_yazim_adedi': len(evs),
        'onceki_adet': len(onceki),
        'son_yazan': onceki[-1] if onceki else None,
        'okuma_sonrasi': [e for e in evs if e[0] > u_insn][:3]}
print(f'slot doldurucu: {sum(1 for t in doldurucu if doldurucu[t]["son_yazan"])}/126')

# ---- 4) sahneleme hücresi 0x2f7102 yazımları ----
sahne = {t: [] for t in range(N)}
for e in yz:
    t = tur_of(e[0])
    if t is not None and e[1] == '0x2f7102':
        sahne[t].append({'insn': e[0], 'offset': e[0] - TUR - t * ADIM,
                         'boyut': e[2], 'deger': e[3], 'eip': e[4]})

# ---- 5) iz geçişi: pencereler ----
# hedef insn aralıkları: üretim okuması öncesi 80 + sonrası 2;
# doldurucu ±3; eip anahtar satırlar zaten pencere içinde büyük olasılıkla
hedef_aralik = []   # (bas, son) listesi
tekil = set()
for t in range(N):
    if t in uretim_okuma:
        u = uretim_okuma[t][0]['insn']
        hedef_aralik.append((u - 80, u + 2))
        tekil.add(u)
    if t in doldurucu and doldurucu[t]['son_yazan']:
        f = doldurucu[t]['son_yazan'][0]
        if f not in tekil:
            hedef_aralik.append((f - 3, f + 3))
            tekil.add(f)
hedef_aralik.sort()
print(f'iz hedef aralıkları: {len(hedef_aralik)} pencere')

pencere_satir = {}    # insn → satır (10 alan)
aranan_min = hedef_aralik[0][0]
aranan_max = hedef_aralik[-1][1]
aktif = []
ai = 0
n_okunan = 0
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        bo = line.index(' ')
        n = int(line[:bo])
        if n < aranan_min:
            continue
        n_okunan += 1
        # aktif aralıkları güncelle
        while ai < len(hedef_aralik) and hedef_aralik[ai][1] < n:
            ai += 1
        if ai >= len(hedef_aralik):
            break
        for (b, s) in hedef_aralik[ai:ai + 4]:
            if b <= n <= s:
                pencere_satir[n] = line.split()
                break
        if n > aranan_max:
            break
print(f'iz geçişi: {n_okunan:,} satır tarandı · {len(pencere_satir):,} satır '
      f'çekildi ({time.time()-t0:.0f} sn)')

# tur bazlı pencere kaydı
pencereler = {}
for t in range(N):
    if t not in uretim_okuma:
        continue
    u = uretim_okuma[t][0]['insn']
    satirlar = []
    for n in range(u - 80, u + 3):
        if n in pencere_satir:
            satirlar.append(pencere_satir[n])
    dol = doldurucu[t]['son_yazan']
    dol_satir = [pencere_satir[n] for n in range(dol[0] - 3, dol[0] + 4)
                 if n in pencere_satir] if dol else []
    pencereler[t] = {'uretim_insn': u, 'satirlar': satirlar,
                     'doldurucu_satirlar': dol_satir}

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'tur_bas': TUR, 'adim': ADIM, 'tur_sayisi': N,
    'uretim_okuma': uretim_okuma,
    'doldurucu': {t: doldurucu[t] for t in sorted(doldurucu)},
    'boru_hatti': {str(t): boru[t] for t in range(N)},
    'sahneleme_0x2f7102': {str(t): sahne[t] for t in range(N)},
    'pencereler': {str(t): pencereler[t] for t in pencereler},
}, open(f'{W}/v452_1_iz_cekirdek.json', 'w'), indent=0)
boyut = len(json.dumps({}))  # yer tutucu değil — dosya boyutu aşağıda
import os
print(f'cache: v452_1_iz_cekirdek.json '
      f'{os.path.getsize(f"{W}/v452_1_iz_cekirdek.json")/1e6:.1f} MB '
      f'({time.time()-t0:.0f} sn)')

# hızlı özet
print('\n=== ÖZET ===')
eksik = [t for t in range(N) if t not in uretim_okuma]
print(f'üretim okuması eksik tur: {eksik if eksik else "YOK — 126/126"}')
for t in (0, 1, 50, 125):
    u = uretim_okuma.get(t, [{}])[0]
    d = doldurucu.get(t, {})
    sy = d.get('son_yazan')
    print(f'  tur {t}: okuma @{u.get("offset")} slot {u.get("slot")} · '
          f'slot yazım {d.get("slot_yazim_adedi")} · doldurucu '
          f'{sy[0] if sy else None} eip {sy[4] if sy else None} '
          f'val {sy[3] if sy else None} (okumaya {u.get("insn",0)-sy[0] if sy else "?"} insn önce)')
