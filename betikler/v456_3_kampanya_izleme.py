#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V456-3: KAMPANYA İZLEME — çift-shard anlık görüntü (restart sonrası ilk).

Y449 disiplini: ckpt 'sure_sn' SÜREÇ-KÜMÜLATİFtir (restart'lar sıfırlar) —
birim süreleri SEGMENT-İÇİ ARTIŞLARDAN oku. Bu betik:
  1) iki shard'ın ckpt satır sayısı → kapsam (x/1303, x/2606);
  2) segment-artış süre profili (medyan/ort/p90/ağır kuyruk);
  3) ETA: kalan birim × profil (paralel 2 çekirdek);
  4) Poisson: λ(şimdiye kadar) → P(0 hit); λ basamakları;
  5) fork3/c-biten kümülatifleri (uzay tarama hacmi).
Çıktı: work/v393/v456_3_kampanya_izleme.json
"""
import json
import os
import time

W = '/home/z/my-project/work/v393'
N_SHARD = 1303
t0 = time.time()


def oku(shard):
    p = f'{W}/v418_2c_ckpt_s{shard}.jsonl'
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in open(p)]


def profil(satirlar, import_sn=24.0):
    """Segment-artış birim süreleri (Y449). İlk satırın kümülatifinden
    import+kurulum payı (~24 sn — v456 kontrol ölçümü) düşülür."""
    if not satirlar:
        return []
    out = []
    onceki = max(0.0, satirlar[0]['sure_sn'] - import_sn)
    for i, s in enumerate(satirlar):
        artis = s['sure_sn'] - onceki
        if i == 0:
            artis = max(1.0, s['sure_sn'] - import_sn)
        out.append(max(0.1, artis))
        onceki = s['sure_sn']
    return out


R = {'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
     'kaynak': 'v456 restart (s0: ckpt-ten 427+; s1: sıfırdan)', 'shardlar': {}}
toplam_birim = 0
toplam_sure = 0.0
agir = []
for shard in (0, 1):
    satirlar = oku(shard)
    sures = profil(satirlar)
    s_sure = sorted(sures)
    medyan = s_sure[len(s_sure) // 2] if sures else 0
    ort = sum(sures) / len(sures) if sures else 0
    p90 = s_sure[int(len(sures) * 0.9)] if sures else 0
    agir_n = sum(1 for x in sures if x > 1200)
    agir += [x for x in sures if x > 1200]
    hits = sum(len(s['hit']) for s in satirlar)
    fork3 = sum(s['fork3'] for s in satirlar)
    c3 = sum(s['c3_biten'] for s in satirlar)
    kalan = N_SHARD - len(satirlar)
    eta_h = kalan * (ort if ort > 0 else 164.0) / 3600
    R['shardlar'][f's{shard}'] = {
        'birim': len(satirlar), 'kalan': kalan,
        'eta_saat': round(eta_h, 1),
        'sure_profil': {'medyan_sn': round(medyan, 1),
                        'ort_sn': round(ort, 1), 'p90_sn': round(p90, 1),
                        'agir_20dk': agir_n},
        'hit': hits, 'fork3': fork3, 'c3_biten': c3,
        'son_birim': hex(satirlar[-1]['birim']) if satirlar else None}
    toplam_birim += len(satirlar)
    toplam_sure += sum(sures)

kapsam = toplam_birim / (2 * N_SHARD)
lam = 3.0 * kapsam
p0 = 2.718281828 ** (-lam)
R['kapsam'] = {'birim': toplam_birim, 'toplam_uzay': 2 * N_SHARD,
               'yuzde': round(100 * kapsam, 2)}
R['poisson'] = {'model_lambda_tam': 3.0, 'lambda_simdi': round(lam, 3),
                'p0': round(p0, 3),
                'yorum': '0 hit beklenen aralıkta' if p0 > 0.15
                         else 'pencere daralıyor — dikkat'}
R['agir_kuyruk'] = {'adet': len(agir), 'toplam_dk': round(sum(agir) / 60, 1)}
R['sure_sn'] = round(time.time() - t0, 1)
json.dump(R, open(f'{W}/v456_3_kampanya_izleme.json', 'w'), indent=1,
          ensure_ascii=False)
print(json.dumps(R, indent=1, ensure_ascii=False))
