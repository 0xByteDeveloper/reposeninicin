#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V444-2: YENİ FAZ İKİ-İMLEÇ ANALİZİ — stack-tarama döngüleri + sabit.
V443-3 bulgusu: yeni fazda İKİ yürüyen döngü:
  L1 (8.183×): lea eax,[esp+0x60] → cmp esi,eax → ja → push edi/ret
  L2 (3.846×): lea eax,[esp+0x60] → cmp ebp,0x44c220fe → cmp ebp,eax →
               ja → push esi/ret
Hipotez: İKİ İMLEÇ (esi ve ebp) yığını tarıyor — üretici/işçi mimarisinin
yeni fazdaki yansıması. Bu betik:
  1) L1/L2 imleç dinamiğini çıkarır (aralık, adım, okunan/değerlenen slotlar);
  2) push/ret dispatch hedeflerini (edi/esi değerlerini) sınıflandırır;
  3) 0x44c220fe sabitini dosyada tarar + karşılaştırma sonucunu izler;
  4) iki imlecin kesişimini/ilişkisini kaydeder.
Çıktı: v444_2_iki_imlec.json
"""
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v444u1_tamiz.txt'
M32 = 0xFFFFFFFF
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()

# ---- 0) sabit taraması (statik) ----
SABIT = 0x44c220fe
sabit_bytelar = struct.pack('<I', SABIT)
konumlar = []
i = 0
while True:
    j = D.find(sabit_bytelar, i)
    if j < 0:
        break
    konumlar.append(j)
    i = j + 1
print(f'0) sabit {SABIT:#010x} dosyada {len(konumlar)} kez: '
      f'{[hex(k) for k in konumlar[:8]]}')

# ---- 1) L1/L2 dinamiği (tek geçiş, 120,5M+) ----
BAS = 120_500_000
l1_imlec = []    # (insn, esi, esp) @0x10581137
l2_imlec = []    # (insn, ebp, esp) @0x106cc43d
l1_ret = []      # push edi/ret öncesi edi
l2_ret = []      # push esi/ret öncesi esi
l2_sabit_kars = []  # cmp ebp,0x44c220fe sonucu izleme (ebp değeri)
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if n < BAS:
            continue
        eip = int(p[1], 16)
        if eip == 0x10581137:      # L1: lea eax,[esp+0x60] — imleç esi
            l1_imlec.append((n, int(p[6], 16), int(p[8], 16)))
        elif eip == 0x106cc43d:    # L2: lea eax,[esp+0x60] — imleç ebp
            l2_imlec.append((n, int(p[9], 16), int(p[8], 16)))
        elif eip == 0x1056e150:    # L1 push edi — dispatch hedefi
            l1_ret.append((n, int(p[7], 16)))
        elif eip == 0x1074c9a0:    # L2 push esi — dispatch hedefi
            l2_ret.append((n, int(p[6], 16)))
print(f'1) L1: {len(l1_imlec)} iterasyon · L2: {len(l2_imlec)} iterasyon '
      f'({time.time()-t0:.0f} sn)')

# ---- 2) imleç aralıkları/adımları ----
def profil(imlecler, idx):
    if not imlecler:
        return {}
    degerler = [x[idx] for x in imlecler]
    adimlar = [b - a for a, b in zip(degerler, degerler[1:])]
    adim_sayac = Counter(adimlar).most_common(5)
    return {'ilk': degerler[0], 'son': degerler[-1],
            'min': min(degerler), 'maks': max(degerler),
            'adim_istematistik': adim_sayac}


l1p = profil(l1_imlec, 1)
l2p = profil(l2_imlec, 1)
print(f"2) L1 esi: {l1p.get('ilk'):#x} → {l1p.get('son'):#x} · adımlar "
      f"{l1p.get('adim_istematistik')}")
print(f"   L2 ebp: {l2p.get('ilk'):#x} → {l2p.get('son'):#x} · adımlar "
      f"{l2p.get('adim_istematistik')}")

# esp sabit mi?
esp_l1 = {x[2] for x in l1_imlec}
esp_l2 = {x[2] for x in l2_imlec}
print(f'   L1 esp tekil: {len(esp_l1)} · L2 esp tekil: {len(esp_l2)}')

# ---- 3) dispatch hedefleri ----
l1_hedefler = Counter(h for _, h in l1_ret)
l2_hedefler = Counter(h for _, h in l2_ret)
print(f'3) L1 dispatch (edi): {len(l1_hedefler)} tekil · ilk 5: '
      f'{[(hex(h), c) for h, c in l1_hedefler.most_common(5)]}')
print(f'   L2 dispatch (esi): {len(l2_hedefler)} tekil · ilk 5: '
      f'{[(hex(h), c) for h, c in l2_hedefler.most_common(5)]}')

# ---- 4) iki imleç ilişkisi ----
# L1 esi ve L2 ebp zaman içinde: kesişim var mı? dönüşümlü mü?
l1_zaman = [x[0] for x in l1_imlec]
l2_zaman = [x[0] for x in l2_imlec]
donemler = []
i1 = i2 = 0
aktif = None
for n in sorted(l1_zaman + l2_zaman):
    yeni = 'L1' if n in set(l1_zaman) else 'L2'
    if yeni != aktif:
        donemler.append((n, yeni))
        aktif = yeni
donem_sayac = Counter(d for _, d in donemler)
print(f'4) dönem dönüşümleri: {len(donemler)} · {dict(donem_sayac)}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'sabit_44c220fe': {'dosya_konumlari': [hex(k) for k in konumlar]},
    'l1_dinamik': {'iterasyon': len(l1_imlec), 'imlec': 'esi', 'profil': l1p,
                   'dispatch_hedefleri': [{'eip': hex(h), 'adet': c}
                                          for h, c in l1_hedefler.most_common(30)]},
    'l2_dinamik': {'iterasyon': len(l2_imlec), 'imlec': 'ebp', 'profil': l2p,
                   'dispatch_hedefleri': [{'eip': hex(h), 'adet': c}
                                          for h, c in l2_hedefler.most_common(30)]},
    'donem_donusumleri': {'sayi': len(donemler),
                          'dagilim': dict(donem_sayac),
                          'ilk_12': [(n, d) for n, d in donemler[:12]]},
    'hipotez': 'İKİ İMLEÇ yığını tarıyor (esi/ebp) — üretici/işçi '
               'mimarisinin yeni fazdaki yansıması; L2''nin sabit '
               'karşılaştırması (0x44c220fe) imleç-kimlik kontrolü olabilir',
}
json.dump(SONUC, open(f'{W}/v444_2_iki_imlec.json', 'w'), indent=1)
print(f'→ v444_2_iki_imlec.json ({time.time()-t0:.0f} sn)')
