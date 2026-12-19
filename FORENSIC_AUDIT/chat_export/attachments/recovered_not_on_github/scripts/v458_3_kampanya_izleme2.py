#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V458-3: KAMPANYA İZLEME-2 — restart sonrası gerçek hız ölçümü.

V456-3 ilk anlık görüntüydü (s1 1 birim). Bu tur:
  1) iki shard güncel durumu (birim, süre profili, ETA);
  2) CONTENTION düzeltmesi: analiz betikleriyle aynı pencerede
     koştuğu için %63 CPU görüldü — çekirdek sabitleme (taskset)
     uygulandı; hız bundan sonra temiz ölçülür;
  3) Poisson λ + P(0) tazeleme;
  4) s0'nın restart-sonrası ilk birimi 80+ dk sürüyor — ağır kuyruk
     üst ucu (V455 profili maks 91 dk) — izlemede.
Çıktı: work/v393/v458_3_kampanya_izleme2.json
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
    out = []
    onceki = None
    for i, s in enumerate(satirlar):
        if i == 0:
            out.append(max(1.0, s['sure_sn'] - import_sn))
        else:
            out.append(max(0.1, s['sure_sn'] - onceki))
        onceki = s['sure_sn']
    return out


R = {'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
     'not': 'çekirdek sabitleme uygulandı (taskset 0/1) — bundan sonra '
            'hız ölçümleri temiz', 'shardlar': {}}
toplam = 0
for shard in (0, 1):
    satirlar = oku(shard)
    sures = profil(satirlar)
    s_sure = sorted(sures)
    medyan = s_sure[len(s_sure) // 2] if sures else 0
    ort = sum(sures) / len(sures) if sures else 0
    hits = sum(len(s['hit']) for s in satirlar)
    kalan = N_SHARD - len(satirlar)
    # ETA: son 3 birimin hızı (temiz pencere) + profil ort
    son3 = sures[-3:] if len(sures) >= 3 else sures
    ort_son3 = sum(son3) / len(son3) if son3 else 164.0
    R['shardlar'][f's{shard}'] = {
        'birim': len(satirlar), 'kalan': kalan,
        'medyan_sn': round(medyan, 1), 'ort_sn': round(ort, 1),
        'ort_son3_sn': round(ort_son3, 1),
        'eta_saat_profil': round(kalan * ort / 3600, 1),
        'eta_saat_son3': round(kalan * ort_son3 / 3600, 1),
        'hit': hits,
        'son_birim': hex(satirlar[-1]['birim']) if satirlar else None,
        'son_kumulatif_sn': round(satirlar[-1]['sure_sn'], 0) if satirlar else 0}
    toplam += len(satirlar)
kapsam = toplam / (2 * N_SHARD)
lam = 3.0 * kapsam
R['kapsam'] = {'birim': toplam, 'yuzde': round(100 * kapsam, 2)}
R['poisson'] = {'lambda_simdi': round(lam, 3),
                'p0': round(2.718281828 ** (-lam), 3)}
R['sure_sn'] = round(time.time() - t0, 1)
json.dump(R, open(f'{W}/v458_3_kampanya_izleme2.json', 'w'), indent=1,
          ensure_ascii=False)
print(json.dumps(R, indent=1, ensure_ascii=False))
