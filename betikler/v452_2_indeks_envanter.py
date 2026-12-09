#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V452-2/3: İNDEKS SABİTLİK DENETİMİ + TABLO-DOLDURMA ENVANTERİ.

V452-1 cache'inden:
  A) İNDEKS DENETİMİ — 0x1061a460 (mov edx,[esp+eax]) satırındaki EAX ve
     ESP değerleri 126 turda: slot = ESP + EAX == 0x2f7068 her turda mı?
     İndeks (EAX) gerçekten turlar arası SABİT mi?
  B) SLOT ENVANTERİ — 0x2f7068'e tur içindeki 11 yazımın tam profili
     (offset, eip, değer) — tablo doldurma tur envanteri;
  C) BORU HATTI — değeri char[t] olan olayların tur içi kronolojisi:
     karakterin VERİ DÜZLEMİNE İLK GİRDİĞİ an (en erken olay) — köken
     noktası (V453 girdisi);
  D) OKUMA SONRASI AKIŞ — staging + UTF-16 zinciri.
Çıktı: v452_2_indeks_envanter.json
"""
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()
C = json.load(open(f'{W}/v452_1_iz_cekirdek.json'))
mesaj = [int(x, 16) for x in json.load(
    open(f'{W}/v449_2b_tur_deger_duzlemi.json'))['tur_sonu_evrimi']
    ['0x2f7102']['tum_degerler']]
N = C['tur_sayisi']

# ---------- A) İNDEKS DENETİMİ ----------
# pencere satırı formatı: [insn, eip, eax, ebx, ecx, edx, esi, edi, ESP, EBP]
# (yazmaçlar = talimat ÖNCESİ durum)
indeks_tablo = {}
for t in range(N):
    p = C['pencereler'].get(str(t))
    if not p:
        continue
    u = p['uretim_insn']
    sat = {int(r[0]): r for r in p['satirlar']}
    r = sat.get(u)
    if not r:
        continue
    eax, esp = int(r[2], 16), int(r[8], 16)
    indeks_tablo[t] = {'eax': eax, 'esp': esp, 'slot': esp + eax,
                       'edx_once': int(r[5], 16), 'ebp': int(r[9], 16),
                       'ebx': int(r[3], 16), 'edi': int(r[7], 16)}
tam = sum(1 for t in indeks_tablo if indeks_tablo[t]['slot'] == 0x2f7068)
eax_dag = Counter(v['eax'] for v in indeks_tablo.values())
esp_dag = Counter(v['esp'] for v in indeks_tablo.values())
print('=== A) İNDEKS DENETİMİ ===')
print(f'okuma satırı yakalanan tur: {len(indeks_tablo)}/126')
print(f'slot == 0x2f7068: {tam}/{len(indeks_tablo)}')
print(f'EAX dağılımı (indeks): {dict(eax_dag)}')
print(f'ESP dağılımı: {dict(esp_dag)}')

# ---------- B) SLOT ENVANTERİ ----------
# 0x2f7068'e tüm yazımlar (olay günlüğünden, tur penceresinde)
yz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
TUR, ADIM = C['tur_bas'], C['adim']
slot_yazilar = {t: [] for t in range(N)}
for e in yz:
    if e[1] != '0x2f7068':
        continue
    t = (e[0] - TUR) // ADIM
    if 0 <= t < N:
        slot_yazilar[t].append({'insn': e[0], 'offset': e[0] - TUR - t * ADIM,
                                'boyut': e[2], 'deger': int(e[3], 16),
                                'eip': e[4]})
for t in slot_yazilar:
    slot_yazilar[t].sort(key=lambda x: x['insn'])
# profil: offset/eip/değer-şablonu turlar arası sabit mi?
profil = Counter()
deger_char = Counter()
for t in range(N):
    for w in slot_yazilar[t]:
        profil[(w['offset'], w['eip'], w['boyut'])] += 1
        deger_char[(w['offset'], w['eip'], w['deger'] == mesaj[t])] += 1
print('\n=== B) SLOT ENVANTERİ (0x2f7068) ===')
print(f'tur başına yazım: {Counter(len(v) for v in slot_yazilar.values())}')
print(f'yazım profili (offset, eip, boyut) → kaç turda:')
for (of, eip, bo), c in sorted(profil.items()):
    charmi = deger_char.get((of, eip, True), 0)
    print(f'  +{of} {eip} {bo}B → {c}/126 tur · değer==char: {charmi}')

# ---------- C) BORU HATTI — İLK GİRİŞ NOKTASI ----------
ilk_olay = {}
for t in range(N):
    b = C['boru_hatti'].get(str(t), [])
    if b:
        ilk_olay[t] = b[0]
ilk_profil = Counter((v['offset'], v['addr'], v['eip'], v['tip'])
                     for v in ilk_olay.values())
print('\n=== C) KARAKTERİN VERİ DÜZLEMİNE İLK GİRİŞİ ===')
for (of, ad, eip, tip), c in sorted(ilk_profil.items(), key=lambda x: -x[1]):
    print(f'  +{of} {tip} addr {ad} eip {eip} → {c}/126 tur')
# boru hattının genel profili (tüm olaylar)
tam_profil = Counter((v['offset'], v['addr'], v['eip'], v['tip'])
                     for t in range(N) for v in C['boru_hatti'][str(t)])
print(f'boru hattı tekil (offset,addr,eip,tip) profili: {len(tam_profil)}')

# ---------- D) OKUMA SONRASI AKIŞ ----------
# staging 0x2f7102: tur-sonu değeri yazan son yazım + eip dağılımı
sahne_son = {}
for t in range(N):
    s = C['sahneleme_0x2f7102'].get(str(t), [])
    if s:
        s.sort(key=lambda x: x['insn'])
        sahne_son[t] = s[-1]
print('\n=== D) SAHNELEME (0x2f7102 son yazım) ===')
print(Counter((v['offset'], v['eip']) for v in sahne_son.values()))
dogru = sum(1 for t in sahne_son if int(sahne_son[t]['deger'], 16) == mesaj[t])
print(f'tur-sonu değeri == char: {dogru}/126')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'indeks_denetimi': {
        'tur_adedi': len(indeks_tablo),
        'slot_dogru': tam,
        'eax_dagilimi': {hex(k): v for k, v in eax_dag.items()},
        'esp_dagilimi': {hex(k): v for k, v in esp_dag.items()},
        'tur_tablosu': {str(t): {'eax': hex(v['eax']), 'esp': hex(v['esp']),
                                 'slot': hex(v['slot'])}
                        for t, v in indeks_tablo.items()},
    },
    'slot_envanteri': {str(t): slot_yazilar[t] for t in range(N)},
    'ilk_giris': {str(t): ilk_olay[t] for t in ilk_olay},
    'boru_profili': {f'{k[0]}|{k[1]}|{k[2]}|{k[3]}': v
                     for k, v in tam_profil.items()},
    'sahne_son': {str(t): sahne_son.get(t) for t in range(N)},
}, open(f'{W}/v452_2_indeks_envanter.json', 'w'), indent=0)
print(f'\ncache: v452_2_indeks_envanter.json yazıldı ({time.time()-t0:.0f} sn)')
