#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V455-1: KAMPANYA HIZLANDIRMA ANALİZİ — shard-0 profili + projeksiyon.

Bulgular (V455-0): eski oturumdan kalan İKİNCİ shard-0 süreci tespit
edildi (çift koşu — 2 çekirdeğin yarısı israf) → eski kapatıldı, SHARD-1
paralel başlatıldı (pozitif kontrol k=0xd2de0f0d ✓). Bu betik:
  1) shard-0 checkpoint profili: birim süre dağılımı, toplam, ortalama;
  2) kapsam istatistikleri: fork2/fork3/c1/c2/c3 birikimleri;
  3) ETA: kalan 877 birim × süre profili (tek-çekirdek) + paralel düzeltme;
  4) Poisson vuruş analizi: model λ=3,0 · bugüne kadarki λ → P(0 hit);
  5) shard-1 başlangıç durumu kaydı.
Çıktı: v455_1_kampanya_analiz.json
"""
import json
import os
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()
N_SHARD0 = 1303

satirlar = [json.loads(l) for l in open(f'{W}/v418_2c_ckpt_s0.jsonl')]
print(f'shard-0 checkpoint: {len(satirlar)} birim kaydı')
sures = [s['sure_sn'] for s in satirlar]
toplam = sum(sures)
sures_s = sorted(sures)
medyan = sures_s[len(sures) // 2]
p90 = sures_s[int(len(sures) * 0.9)]
ortalama = toplam / len(sures)
print(f'birim süre: toplam {toplam/3600:.1f} sa · ort {ortalama:.1f} sn · '
      f'medyan {medyan:.1f} sn · p90 {p90:.1f} sn · min {sures_s[0]:.1f} · '
      f'maks {sures_s[-1]:.1f}')

kalan = N_SHARD0 - len(satirlar)
eta_tek = kalan * ortalama / 3600
print(f'\nkalan shard-0: {kalan} birim · ETA (tek süreç): {eta_tek:.1f} sa')
print(f'ETA (paralel s0+s1, 2 çekirdek): shard-0 {eta_tek:.1f} sa · '
      f'TAM UZAY (her iki shard): ~{eta_tek * 2 / 2:.1f}-{eta_tek:.1f} sa '
      f'(s1 sıfırdan başladı: s1 ≈ {N_SHARD0 * ortalama / 3600:.1f} sa)')

fork2 = sum(s['fork2'] for s in satirlar)
fork3 = sum(s['fork3'] for s in satirlar)
c1 = sum(s['c1_biten'] for s in satirlar)
c2 = sum(s['c2_biten'] for s in satirlar)
c3 = sum(s['c3_biten'] for s in satirlar)
print(f'\nbirimik kümülatif: fork2 {fork2:,} · fork3 {fork3:,} · '
      f'c1_biten {c1:,} · c2_biten {c2:,} · c3_biten {c3:,}')
MODEL_FORK3 = 2.7e12
kapsam_oran = len(satirlar) / (N_SHARD0 * 2)   # uzayın tamamında s0 payı
print(f'uzay kapsamı: s0 tamamlanan {len(satirlar)}/{N_SHARD0*2} tam uzay '
      f'= %{100*kapsam_oran:.1f} (shard-1 henüz 0)')

# Poisson: model beklenen hit ~3,0 tam uzayda
lam_simdi = 3.0 * kapsam_oran
p0 = 2.718281828 ** (-lam_simdi)
print(f'\nPoisson: λ(şimdiye kadar) = {lam_simdi:.2f} · P(0 hit) = {p0:.1%}'
      f' → 0 hit ALARMSIZ (≥%{100*p0:.0f} olasılıkla beklenir)')
lam_s0 = 3.0 * 0.5
print(f'shard-0 tamamlanınca λ = {lam_s0:.2f} · P(0) = '
      f'{2.718281828**(-lam_s0):.1%}')

s1_ckpt = f'{W}/v418_2c_ckpt_s1.jsonl'
s1_durum = {'basladi': True, 'ckpt_birim': 0,
            'zaman': time.strftime('%Y-%m-%d %H:%M:%S')}
if os.path.exists(s1_ckpt):
    s1_durum['ckpt_birim'] = sum(1 for _ in open(s1_ckpt))
print(f'\nshard-1: başlatıldı · ckpt {s1_durum["ckpt_birim"]} birim')

# süre trendi: ilk 100 vs son 100 birim
if len(sures) >= 200:
    ilk100 = sum(sures[:100]) / 100
    son100 = sum(sures[-100:]) / 100
    print(f'süre trendi: ilk-100 ort {ilk100:.1f} sn · son-100 ort '
          f'{son100:.1f} sn · oran {son100/ilk100:.2f}x')
else:
    ilk100 = son100 = None

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'surec_topolojisi': {
        'bulgu': 'eski oturumdan kalan ikinci shard-0 süreci (çift koşu) '
                 'tespit edildi ve kapatıldı; shard-1 paralel başlatıldı '
                 '(pozitif kontrol k=0xd2de0f0d ✓)',
        'cekirdek': 2, 'surecler': ['shard-0 (devam)', 'shard-1 (yeni)']},
    'shard0_profil': {
        'birim': len(satirlar), 'toplam_shard0': N_SHARD0,
        'toplam_sure_saat': round(toplam / 3600, 2),
        'ortalama_sn': round(ortalama, 1), 'medyan_sn': round(medyan, 1),
        'p90_sn': round(p90, 1), 'min_sn': round(sures_s[0], 1),
        'maks_sn': round(sures_s[-1], 1),
        'trend_ilk100': round(ilk100, 1) if ilk100 else None,
        'trend_son100': round(son100, 1) if son100 else None},
    'kapsam': {'fork2': fork2, 'fork3': fork3, 'c1_biten': c1,
               'c2_biten': c2, 'c3_biten': c3,
               'uzay_yuzde': round(100 * kapsam_oran, 2)},
    'eta': {'shard0_kalan_birim': kalan,
            'shard0_eta_saat_tek': round(eta_tek, 2),
            'shard1_eta_saat_sifirdan': round(N_SHARD0 * ortalama / 3600, 2),
            'tum_uzay_paralel_saat': round(max(eta_tek, N_SHARD0 * ortalama / 3600), 2)},
    'poisson': {'model_lambda_tam': 3.0,
                'lambda_simdi': round(lam_simdi, 3),
                'p0_simdi': round(p0, 3),
                'lambda_s0_tam': lam_s0,
                'p0_s0_tam': round(2.718281828 ** (-lam_s0), 3),
                'yorum': '0 hit beklenen aralıkta — alarm yok'},
    'shard1_durum': s1_durum,
}, open(f'{W}/v455_1_kampanya_analiz.json', 'w'), indent=1, ensure_ascii=False)
print(f'\nv455_1_kampanya_analiz.json yazıldı ({time.time()-t0:.0f} sn)')
