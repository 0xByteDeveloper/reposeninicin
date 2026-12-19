#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V455-2: KAMPANYA ANALİZİ (DÜZELTMİŞ) — kümülatif sure_sn yorumu.

V455-1'in hatası: sure_sn BİRİM süresi değil, SÜRECİN kümülatif süresi
(9 restart = 10 segment). Gerçek birim süreleri = segment-içi artışlar.

Bu betik:
  1) gerçek birim-süre dağılımı (artışlardan);
  2) segment profili (her restart dilimi: süre, birim);
  3) düzeltilmiş ETA (kalan birim × gerçek ortalama);
  4) Poisson + kapsam (V455-1'den taşıma);
  5) süreç topolojisi düzeltmesinin raporu.
Çıktı: v455_2_kampanya_analiz_duzeltilmis.json
"""
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
N_SHARD0 = 1303

satirlar = [json.loads(l) for l in open(f'{W}/v418_2c_ckpt_s0.jsonl')]
assert len({s['birim'] for s in satirlar}) == len(satirlar)

# segmentler ve gerçek birim süreleri
segmentler = []
su_anki = [satirlar[0]]
for i in range(1, len(satirlar)):
    if satirlar[i]['sure_sn'] < satirlar[i - 1]['sure_sn']:
        segmentler.append(su_anki)
        su_anki = []
    su_anki.append(satirlar[i])
segmentler.append(su_anki)

birim_sureler = []
for seg in segmentler:
    for j in range(1, len(seg)):
        d = seg[j]['sure_sn'] - seg[j - 1]['sure_sn']
        if d >= 0:
            birim_sureler.append(d)
s = sorted(birim_sureler)
ort = sum(s) / len(s)
medyan = s[len(s) // 2]
p90 = s[int(len(s) * 0.9)]
print(f'=== GERÇEK BİRİM SÜRELERİ (n={len(s)}) ===')
print(f'ort {ort:.0f} sn · medyan {medyan:.0f} sn · p90 {p90:.0f} sn · '
      f'maks {s[-1]:.0f} sn · toplam {sum(s)/3600:.1f} sa CPU')
print(f'\nsegmentler: {len(segmentler)} restart · en uzun segment '
      f'{max(len(x) for x in segmentler)} birim')

# birim-süre dağılım profili (ağır kuyruk)
kademeler = Counter()
for x in s:
    if x < 60:
        kademeler['<1dk'] += 1
    elif x < 300:
        kademeler['1-5dk'] += 1
    elif x < 1200:
        kademeler['5-20dk'] += 1
    elif x < 3600:
        kademeler['20-60dk'] += 1
    else:
        kademeler['>60dk'] += 1
print('dağılım:', dict(kademeler))

kalan = N_SHARD0 - len(satirlar)
eta_s0 = kalan * ort / 3600
eta_s1 = N_SHARD0 * ort / 3600
print(f'\n=== DÜZELTİLMİŞ ETA ===')
print(f'shard-0 kalan: {kalan} birim × {ort:.0f} sn = {eta_s0:.0f} sa')
print(f'shard-1 (sıfırdan, paralel): {N_SHARD0} birim = {eta_s1:.0f} sa')
print(f'TAM UZAY (2 çekirdek paralel): ~{max(eta_s0, eta_s1):.0f} sa '
      f'≈ {max(eta_s0, eta_s1)/24:.1f} gün')
# medyan-tabanlı iyimser
print(f'(medyan-tabanlı: s0 {kalan*medyan/3600:.0f} sa · s1 '
      f'{N_SHARD0*medyan/3600:.0f} sa)')

fork3 = sum(x['fork3'] for x in satirlar)
c3 = sum(x['c3_biten'] for x in satirlar)
kapsam = len(satirlar) / (N_SHARD0 * 2)
lam = 3.0 * kapsam
p0 = 2.718281828 ** (-lam)
print(f'\nkapsam: %{100*kapsam:.1f} · fork3 {fork3/1e12:.1f}e12 · '
      f'c3_biten {c3/1e9:.1f}e9')
print(f'Poisson: λ={lam:.2f} · P(0 hit)={p0:.1%} — alarmsız')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'duzeltme': 'V455-1 sure_sn değerlerini birim-süresi sanıyordu; '
                'gerçekte süreç-kümülatif (9 restart/10 segment). Gerçek '
                'birim süreleri segment-içi artışlardan hesaplandı.',
    'surec_topolojisi': {
        'bulgu': 'eski oturumdan kalan ikinci shard-0 süreci kapatıldı; '
                 'shard-1 paralel başlatıldı (kontrol k=0xd2de0f0d ✓)',
        'cekirdek': 2},
    'gercek_birim_sure': {
        'n': len(s), 'ort_sn': round(ort), 'medyan_sn': round(medyan),
        'p90_sn': round(p90), 'maks_sn': round(s[-1]),
        'toplam_cpu_saat': round(sum(s) / 3600, 1),
        'dagilim': dict(kademeler)},
    'segmentler': {'restart_sayisi': len(segmentler) - 1,
                   'en_uzun_segment_birim': max(len(x) for x in segmentler)},
    'eta_saat': {'shard0_kalan': round(eta_s0),
                 'shard1_sifirdan': round(eta_s1),
                 'tam_uzay_paralel': round(max(eta_s0, eta_s1)),
                 'tam_uzay_gun': round(max(eta_s0, eta_s1) / 24, 1),
                 'medyan_tabanli_s0': round(kalan * medyan / 3600),
                 'medyan_tabanli_s1': round(N_SHARD0 * medyan / 3600)},
    'kapsam': {'yuzde': round(100 * kapsam, 2), 'fork3_e12': round(fork3/1e12, 2),
               'c3_biten_e9': round(c3/1e9, 2)},
    'poisson': {'lambda': round(lam, 3), 'p0': round(p0, 3),
                'yorum': '0 hit beklenen aralıkta'},
}, open(f'{W}/v455_2_kampanya_analiz_duzeltilmis.json', 'w'), indent=1,
    ensure_ascii=False)
print('v455_2_kampanya_analiz_duzeltilmis.json yazıldı')
