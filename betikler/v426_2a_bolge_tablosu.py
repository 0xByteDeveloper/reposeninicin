#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-2a: BÖLGE TABLOSU AVI — statik.
v425_1c yürüyüş listesi 31 bölgenin (taban, boyut) çiftini veriyor
(b84-b114). Bu tur: bu çiftler UNPACKED imajda TABLO halinde duruyor mu?
  1. Ardışık çift aranışı: (taban_i, boyut_i) 8-bayt kayıtlar.
  2. Tekil çift aranışı: her (taban, boyut) imajda nerede geçiyor?
  3. Bulunursa: tablodaki TÜM girdiler → tam checksum programı (b115+…)
     statik çıkarım + kalan bütçe hesabı.
Çıktı: v426_2a_bolge_tablosu.json
"""
import json
import struct

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
W = '/home/z/my-project/work/v393'
v425 = json.load(open(f'{W}/v425_1c_sonuc.json'))
yuruyusler = v425['iz']['yuruyus_listesi']          # [insn, taban, boyut]
print(f'yürüyüş listesi: {len(yuruyusler)} giriş')

# b84 sonrası bilinen kesintisiz bölge dizisi: b85(2.) … b114(31.)
ciftler = [(y[1], y[2]) for y in yuruyusler[1:]]
print('örnek çiftler:', [(hex(t), b) for t, b in ciftler[:3]], '…',
      [(hex(t), b) for t, b in ciftler[-3:]])

SONUC = {'cift_sayisi': len(ciftler)}

# ---- 1) ardışık tablo aranışı: ilk 4 çifti ardışık bul ----
def ara(buf, val):
    out, i = [], 0
    b = struct.pack('<I', val)
    while True:
        j = buf.find(b, i)
        if j < 0:
            return out
        out.append(j)
        i = j + 1


ilk4 = b''.join(struct.pack('<II', t, s) for t, s in ciftler[:4])
konumlar = [i for i in range(len(D) - len(ilk4)) if D[i:i + len(ilk4)] == ilk4]
print(f"\n1) ilk-4-çift ardışık desen: {len(konumlar)} konum {konumlar[:5]}")
SONUC['ardisik_ilk4'] = konumlar[:10]

# ---- 2) tekil çift konumları ----
tekil = {}
for t, s in ciftler:
    desen = struct.pack('<II', t, s)
    yerler = []
    i = 0
    while True:
        j = D.find(desen, i)
        if j < 0:
            break
        yerler.append(j)
        i = j + 1
    tekil[f'{t:#x}x{s}'] = yerler[:6]
bulunan = {k: v for k, v in tekil.items() if v}
print(f"2) tekil çift bulunan: {len(bulunan)}/{len(ciftler)}")
for k, v in list(bulunan.items())[:10]:
    print(f'   {k}: {[hex(x) for x in v]}')
SONUC['tekil_cift'] = {k: [hex(x) for x in v] for k, v in bulunan.items()}

# ---- 3) tablo adayı: en çok çifti içeren 64-bayt hizalı pencere ----
if bulunan:
    tum = [y for v in bulunan.values() for y in v]
    from collections import Counter
    yigin = Counter()
    for y in tum:
        yigin[y & ~0x3F] += 1          # 64-bayt pencere
    en_iyi, adet = (yigin.most_common(1)[0] if yigin else (None, 0))
    print(f"3) en yoğun 64-bayt pencere: {hex(en_iyi) if en_iyi else None} "
          f"· {adet} çift")
    SONUC['pencere_64'] = {'adres': hex(en_iyi) if en_iyi is not None else None,
                           'cift': adet}
    # aday pencere çevresini çözümle: (taban, boyut) kayıtları dizisi olarak
    if en_iyi is not None:
        bas = max(0, en_iyi - 0x400)
        kayitlar = []
        for off in range(bas, min(len(D) - 8, en_iyi + 0x800), 8):
            t, s = struct.unpack_from('<II', D, off)
            if 0x10000000 <= t < 0x11000000 and 1 <= s < 0x1000000:
                kayitlar.append((off, t, s))
        print(f'   aday bölge {len(kayitlar)} kayıt:')
        for off, t, s in kayitlar[:20]:
            print(f'    {off:#x}: {t:#x} × {s}')

# ---- 4) tablo yoksa: boyutlar ≠ kayıt — belki (boyut, taban) sırası? ----
if not bulunan:
    ters = b''.join(struct.pack('<II', s, t) for t, s in ciftler[:4])
    konumlar_t = [i for i in range(len(D) - len(ters)) if D[i:i + len(ters)] == ters]
    print(f"4) ters-sıra (boyut,taban) ilk-4: {len(konumlar_t)} konum")
    SONUC['ters_sira'] = konumlar_t[:10]

json.dump(SONUC, open(f'{W}/v426_2a_bolge_tablosu.json', 'w'), indent=1)
print(f'\n→ v426_2a_bolge_tablosu.json')
