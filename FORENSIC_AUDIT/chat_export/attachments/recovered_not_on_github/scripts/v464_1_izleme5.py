#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V464-1: İZLEME-5 — s0 ağır-birim durumu + s1 ilk temiz hız penceresi
+ Poisson/ETA güncelleme + hit kontrolü.

V463 önerisinin uygulaması: 'izleme-5 (s0 ağır-birim bitişi + sabitleme-sonrası
ilk tam temiz hız penceresi)'.
"""
import json
import math
import os
import subprocess
import time

V393 = '/home/z/my-project/work/v393'
CKPT_S0 = f'{V393}/v418_2c_ckpt_s0.jsonl'
CKPT_S1 = f'{V393}/v418_2c_ckpt_s1.jsonl'
TOPLAM_BIRIM = 2606   # atfüzyon uzayı (2 shard x 1303)
HEDEF_K = '0x0702c7c1'


def ckpt_oku(yol):
    """ckpt jsonl oku → satır listesi (birim, sure_sn, hit, lane, fork3...)."""
    out = []
    if not os.path.exists(yol):
        return out
    with open(yol) as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                out.append(json.loads(ln))
            except json.JSONDecodeError:
                continue
    return out


def surece_bak():
    """v418_2c süreçleri canlı mı? (pid, cpu, başlangıç)"""
    try:
        r = subprocess.run(['ps', '-o', 'pid,etime,time,%cpu,args', '-C',
                            'python3'], capture_output=True, text=True)
        satirlar = [l for l in r.stdout.splitlines()
                    if 'v418_2c_sing_ucbayt' in l and 'grep' not in l]
    except Exception:
        satirlar = []
    return satirlar


def main():
    t0 = time.time()
    rapor = {'tur': 'V464-1 izleme-5', 'zaman': time.strftime('%Y-%m-%d %H:%M:%S')}

    # --- süreçler ---------------------------------------------------------
    surecler = surece_bak()
    rapor['surecler'] = []
    for s in surecler:
        par = s.split()
        shard = par[-1] if par else '?'
        rapor['surecler'].append({'pid': par[0], 'uptime': par[1],
                                  'cputime': par[2], 'cpu': par[3],
                                  'shard': shard})

    # --- ckpt durumları ---------------------------------------------------
    s0 = ckpt_oku(CKPT_S0)
    s1 = ckpt_oku(CKPT_S1)
    rapor['s0'] = {'birim': len(s0), 'hit_toplam': sum(len(r.get('hit', [])) for r in s0)}
    rapor['s1'] = {'birim': len(s1), 'hit_toplam': sum(len(r.get('hit', [])) for r in s1)}

    # s0: mevcut (ağır) birim süresi = süreç uptime (ckpt mtime ölü-boşluk
    # içeriyor: 14:38 eski süreç çağı, restart 18:54:55 — Y449 segment dersi)
    s0_uptime_sn = 0.0
    for sp in rapor.get('surecler', []):
        if sp['shard'] == '0':
            # uptime biçimi [[dd-]hh:]mm:ss → saniye
            parcalar = [float(p) for p in sp['uptime'].replace('-', ':').split(':')]
            carpan = [86400, 3600, 60, 1][-len(parcalar):]
            s0_uptime_sn = sum(p * c for p, c in zip(parcalar, carpan))
    if s0:
        s0_son = s0[-1]
        rapor['s0'].update({
            'son_birim_no': len(s0),
            'son_birim_kum_sure': round(s0_son['sure_sn'], 1),
            'surec_uptime_sn': round(s0_uptime_sn, 0),
            'mevcut_birim_sure_sn': round(s0_uptime_sn, 0),
            'not': 'ckpt mtime eski çağdan; mevcut birim süresi = uptime',
        })

    # s0 tarihsel birim-süre dağılımı (segment içi artışlar — Y449 yöntemi)
    s0_artis = []
    onceki = None
    segment_baslangic = None
    for r in s0:
        if onceki is not None and r['sure_sn'] >= onceki:
            s0_artis.append(r['sure_sn'] - onceki)
        else:
            segment_baslangic = r['sure_sn']  # restart segmenti
        onceki = r['sure_sn']
    s0_artis.sort()
    if s0_artis:
        n = len(s0_artis)
        rapor['s0_sure_dagilim'] = {
            'n': n,
            'medyan_sn': round(s0_artis[n // 2], 1),
            'ort_sn': round(sum(s0_artis) / n, 1),
            'maks_sn': round(s0_artis[-1], 1),
            'over_20dk': sum(1 for x in s0_artis if x > 1200),
        }

    # s1: bu segment (restart 18:54:55) — İLK TEMİZ HIZ PENCERESİ
    s1_artis = []
    onceki = None
    for r in s1:
        if onceki is not None and r['sure_sn'] >= onceki:
            s1_artis.append(round(r['sure_sn'] - onceki, 1))
        onceki = r['sure_sn']
    if s1_artis:
        s1s = sorted(s1_artis)
        n = len(s1s)
        rapor['s1_temiz_pencere'] = {
            'birim_sayisi': n,
            'birim_sureleri_sn': s1_artis,
            'medyan_sn': s1s[n // 2],
            'ort_sn': round(sum(s1s) / n, 1),
            'min_sn': s1s[0],
            'maks_sn': s1s[-1],
        }
        # hız: lane alanı BİRİM-BAŞINA sayım (log doğrulaması: 806,6M/4,97M=162sn ✓)
        # → birim hızı = lane_i / Δsure_i; segment içi artışlarla hizala
        hizlar = []
        onceki_s = None
        for r in s1:
            if onceki_s is not None and r['sure_sn'] > onceki_s:
                dt = r['sure_sn'] - onceki_s
                if dt > 0:
                    hizlar.append(round(r.get('lane', 0) / dt / 1e6, 3))
            onceki_s = r['sure_sn']
        if hizlar:
            hz = sorted(hizlar)
            rapor['s1_temiz_pencere']['birim_hizlari_Mlane_sn'] = hizlar
            rapor['s1_temiz_pencere']['hiz_medyan_M_sn'] = hz[len(hz) // 2]
            rapor['s1_temiz_pencere']['hiz_ort_M_sn'] = round(sum(hz) / len(hz), 3)

    # --- kapsam + Poisson + ETA -------------------------------------------
    kapsam = (len(s0) + len(s1)) / TOPLAM_BIRIM
    lambda_simdi = 3.0 * kapsam          # tam uzay beklentisi λ=3,0 (V455 modeli)
    p0 = math.exp(-lambda_simdi)
    rapor['kapsam'] = {
        'birim': len(s0) + len(s1),
        'toplam': TOPLAM_BIRIM,
        'yuzde': round(kapsam * 100, 2),
        'lambda_simdi': round(lambda_simdi, 3),
        'p_sifir_hit': round(p0 * 100, 1),
        'hit': rapor['s0']['hit_toplam'] + rapor['s1']['hit_toplam'],
        'hedef_k': HEDEF_K,
    }

    # ETA: her shard kendi kalanını medyan/ort ile tarar
    eta = {}
    if s0_artis:
        med = rapor['s0_sure_dagilim']['medyan_sn']
        ort = rapor['s0_sure_dagilim']['ort_sn']
        kalan = 1303 - len(s0)
        eta['s0_kalan_birim'] = kalan
        eta['s0_medyan_saat'] = round(kalan * med / 3600, 1)
        eta['s0_ort_saat'] = round(kalan * ort / 3600, 1)
    if s1_artis:
        med = rapor['s1_temiz_pencere']['medyan_sn']
        ort = rapor['s1_temiz_pencere']['ort_sn']
        kalan = 1303 - len(s1)
        eta['s1_kalan_birim'] = kalan
        eta['s1_medyan_saat'] = round(kalan * med / 3600, 1)
        eta['s1_ort_saat'] = round(kalan * ort / 3600, 1)
    # tam uzay = max(s0 bitiş, s1 bitiş) — paralel
    if 's0_ort_saat' in eta and 's1_ort_saat' in eta:
        eta['tam_uzay_tahmin_saat'] = round(max(eta['s0_ort_saat'],
                                                 eta['s1_ort_saat']), 1)
    rapor['eta'] = eta

    # --- indirme cephesi ---------------------------------------------------
    ind_log = '/home/z/my-project/work/orijinal/indirme_denemeleri.log'
    if os.path.exists(ind_log):
        with open(ind_log, 'rb') as f:
            f.seek(max(0, os.path.getsize(ind_log) - 1200))
            kuyruk = f.read().decode('utf-8', errors='replace').strip().splitlines()
        rapor['indirme'] = {
            'son_5_satir': kuyruk[-5:],
            'son_yazim': time.strftime('%Y-%m-%d %H:%M:%S',
                                       time.localtime(os.path.getmtime(ind_log))),
        }

    cikti = f'{V393}/v464_1_izleme5.json'
    json.dump(rapor, open(cikti, 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(rapor, indent=1, ensure_ascii=False))
    print(f'\n→ {cikti} ({time.time()-t0:.1f} sn)')


if __name__ == '__main__':
    main()
