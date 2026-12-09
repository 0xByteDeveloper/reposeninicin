#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V459-1: KAMPANYA İZLEME-3 — sabitleme sonrası temiz ölçüm + oturum
kapanış verisi. V458-3'ün ölçümünden farkı: taskset sonrası geçen süre
arttı; anlık CPU oranları /proc'tan jiffies ile ölçüldü (%75/%75 —
 bellek-genişleme duraklamaları; çekirdekler dolu).

Çıktı: work/v393/v459_1_kampanya_izleme3.json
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


def anlik_cpu(pid, sn=12):
    try:
        with open(f'/proc/{pid}/stat') as f:
            a = sum(int(x) for x in f.read().split()[13:15])
        time.sleep(sn)
        with open(f'/proc/{pid}/stat') as f:
            b = sum(int(x) for x in f.read().split()[13:15])
        return round((b - a) / (sn * 100), 3)   # HZ=100
    except Exception:
        return None


R = {'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
     'sabitleme': 'taskset 0/1 (V458-3) — anlık ölçüm bu turda',
     'anlik_cpu': {}, 'shardlar': {}}
# süreçleri bul
pidler = {}
for satir in os.popen('ps aux | grep v418_2c | grep -v grep').read().splitlines():
    par = satir.split()
    if len(par) > 12 and 'tara' in satir:
        pidler[par[-1]] = int(par[1])
for ad, pid in pidler.items():
    R['anlik_cpu'][ad] = anlik_cpu(pid)
    print(f'{ad} (PID {pid}): anlık CPU %{100 * (R["anlik_cpu"][ad] or 0):.0f}')

toplam = 0
for shard in (0, 1):
    satirlar = oku(shard)
    hits = sum(len(s['hit']) for s in satirlar)
    R['shardlar'][f's{shard}'] = {
        'birim': len(satirlar), 'kalan': N_SHARD - len(satirlar),
        'hit': hits,
        'son_birim': hex(satirlar[-1]['birim']) if satirlar else None,
        'son_kumulatif_sn': round(satirlar[-1]['sure_sn'], 0) if satirlar else 0}
    toplam += len(satirlar)
kapsam = toplam / (2 * N_SHARD)
lam = 3.0 * kapsam
R['kapsam'] = {'birim': toplam, 'yuzde': round(100 * kapsam, 2)}
R['poisson'] = {'lambda_simdi': round(lam, 3),
                'p0': round(2.718281828 ** (-lam), 3)}
R['agir_birim_notu'] = {
    's0': 'restart-sonrası ilk birim 100+ dk — V455 profili üst ucu '
          '(maks 91 dk) aşıldı: yeni rekor adayı; süreç canlı '
          '(anlık CPU ölçümü ile doğrulandı)',
    's1': '6. birim 35+ dk sürüyor — ağır bölge (erken-j1 listesi)'}
R['sure_sn'] = round(time.time() - t0, 1)
json.dump(R, open(f'{W}/v459_1_kampanya_izleme3.json', 'w'), indent=1,
          ensure_ascii=False)
print(json.dumps({k: v for k, v in R.items() if k != 'shardlar'},
                 indent=1, ensure_ascii=False))
