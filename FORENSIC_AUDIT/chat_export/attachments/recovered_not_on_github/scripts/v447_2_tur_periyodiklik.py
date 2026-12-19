#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V447-2/4: TUR PERİYODİKLİĞİ + DÖNEM HARİTASI.

V446-2: anahtar 1096 durumlu döngü × 127 tur (insn 123,2M-127,45M).
SORULAR:
  A) handler DİZİSİ de 127 turda tekrar mı? (hedef dizisi tura göre
     birebir mi — VM programı döngüsel mi?)
  B) tur uzunluğu handler cinsinden kaç? (1096 anahtar durumu ≈ kaç
     dispatch?)
  C) 127 sayısının kökeni: tur sayısı mı, yoksa başka birim mi?
  D) 257 L1/L2 dönem geçişi: her geçiş anında imleçler (esi/edi/ebp)
     nerede? Buluşma noktaları dönem sınırlarıyla çakışıyor mu?

YÖNTEM: izden dispatch olayları (insn, katman, hedef) + o satırdaki
yazmaçlar; anahtar-döngü bölgesi [123.230.564, 127.450.058] içinde:
  - dispatch hedef dizisi çıkarılır; tur sınırı = 0x10702ec6 anahtarının
    her görülüşü (1096'lık pencere başlangıcı);
  - tur içindeki hedef dizileri karşılaştırılır (birebir/alt-küme);
  - dönem geçişlerinin insn'leri + imleç değerleri kaydedilir.

Çıktı: v447_2_tur_periyodiklik.json
"""
import gzip
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt.gz'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0

dispatchler = []      # (insn, katman, hedef, esi, edi, ebp, ebx)
n = 0
with gzip.open(IZ, 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        eip = int(p[1], 16)
        if eip == L1_DISP:
            dispatchler.append((n, 'L1', int(p[7], 16), int(p[6], 16),
                                int(p[7], 16), int(p[9], 16), int(p[3], 16)))
        elif eip == L2_DISP:
            dispatchler.append((n, 'L2', int(p[6], 16), int(p[6], 16),
                                int(p[7], 16), int(p[9], 16), int(p[3], 16)))
print(f'dispatch: {len(dispatchler):,} ({time.time()-t0:.0f} sn)')

# ---- A) anahtar-döngü bölgesi ----
BAS, SON = 123_230_564, 127_450_058
bolge = [d for d in dispatchler if BAS <= d[0] <= SON]
print(f'döngü bölgesi dispatch: {len(bolge):,}')

# tur sınırları: EBX == 0x10702ec6 olan dispatchler (tur başı imzası)
tur_basi = [i for i, d in enumerate(bolge) if d[6] == 0x10702ec6]
print(f'tur başı (ebx=0x10702ec6): {len(tur_basi)} adet')
if len(tur_basi) > 2:
    farklar = [tur_basi[i] - tur_basi[i - 1] for i in range(1, len(tur_basi))]
    print(f'   tur uzunluğu (dispatch): {Counter(farklar).most_common(3)}')

    # hedef dizisi karşılaştırma: tur 1 vs tur 2 vs tur 3
    L = farklar[0]
    def tur_hedefleri(k):
        a = tur_basi[k]
        return [d[2] for d in bolge[a:a + L]]
    turler = [tur_hedefleri(k) for k in range(min(4, len(tur_basi) - 1))]
    birebir = all(t == turler[0] for t in turler[1:])
    print(f'   ilk 4 tur hedef dizisi BİREBİR mi: {birebir}')
    if not birebir:
        # fark oranı
        for k in range(1, len(turler)):
            ortak = sum(1 for a, b in zip(turler[0], turler[k]) if a == b)
            print(f'     tur0↔tur{k}: {ortak}/{L} ({100*ortak/L:.1f}%)')

    # katman dizisi de aynı mı
    def tur_katmanlari(k):
        a = tur_basi[k]
        return [d[1] for d in bolge[a:a + L]]
    k0 = tur_katmanlari(0)
    kler = [tur_katmanlari(k) for k in range(1, min(3, len(tur_basi) - 1))]
    print(f'   katman dizisi birebir: {all(k == k0 for k in kler)}')

# ---- B) bölge dışı dispatch (prolog/epilog) ----
dis_bolge = len(dispatchler) - len(bolge)
print(f'bölge dışı dispatch: {dis_bolge:,}')

# ---- D) dönem geçişleri + imleçler ----
gecisler = []
onceki = None
for d in dispatchler:
    if onceki is not None and d[1] != onceki[1]:
        gecisler.append({
            'insn': d[0], 'yeni': d[1],
            'esi': hex(d[3]), 'edi': hex(d[4]), 'ebp': hex(d[5]),
            'ebx': hex(d[6])})
    onceki = d
print(f'dönem geçişi: {len(gecisler)}')
# geçişlerin insn dağılımı (döngü bölgesi içinde/ dışında)
ic = sum(1 for g in gecisler if BAS <= g['insn'] <= SON)
print(f'   döngü bölgesi içinde: {ic} · dışında: {len(gecisler)-ic}')

# imleç buluşma testi: geçiş anındaki ebp (L2 çıkış imleci) ile
# esi (L1 imleci) aralığı
araliklar = [int(g['ebp'], 16) - int(g['esi'], 16) for g in gecisler]
yakin = sum(1 for a in araliklar if 0 <= a <= 0x400)
print(f'   ebp-esi farkı 0-1KB olan geçiş: {yakin}/{len(gecisler)}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'dispatch_toplam': len(dispatchler),
    'dongu_bolgesi': [BAS, SON],
    'bolge_dispatch': len(bolge),
    'tur_basi_sayisi': len(tur_basi),
    'tur_uzunlugu_dispatch': (Counter(
        [tur_basi[i] - tur_basi[i-1] for i in range(1, len(tur_basi))]
    ).most_common(3) if len(tur_basi) > 2 else None),
    'tur_hedef_birebir': (birebir if len(tur_basi) > 2 else None),
    'tur_katman_birebir': (all(tur_katmanlari(k) == tur_katmanlari(0)
                               for k in range(1, min(3, len(tur_basi)-1)))
                           if len(tur_basi) > 2 else None),
    'donem_gecisi': len(gecisler),
    'donem_gecis_bolge_ici': ic,
    'gecis_ornekleri': gecisler[:12] + gecisler[-6:],
    'ebp_esi_yakin_gecis': yakin,
}
json.dump(SONUC, open(f'{W}/v447_2_tur_periyodiklik.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn)')
