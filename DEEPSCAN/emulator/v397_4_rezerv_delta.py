#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V397-4: SING .UzA0 REZERVİNİN δ-ÜRETİMİYLE İLİŞKİSİ.

Hipotez: rezerv (41 bölge, 3.028 KB) = bekleyen şifreli akış — tüketilmemiş
ikiz (.UzA2 akışı bu koşuda tüketildi; .UzA0 çiftliği hiç yürütülmedi).

Testler:
  A) coğrafi ikizlik: .UzA0 (rezerv+çiftlik) ↔ .UzA2 (akış+çiftlik) blok yapısı
  B) içerik ikizliği: rezerv baytları ↔ .UzA2 akış baytları (histogram mesafesi,
     32-mer doğrudan eşleşme, kaydırmalı-XOR)
  C) kapasite aritmetiği: rezerv kaç δ-olayı/çevrim besleyebilir
  D) site-bekleyiş ikizliği: .UzA0 ↔ .UzA2 site kaynak-yazmaç dağılımları
     (akış-yürüyüş beklentisi: esi/edi)
  E) tüketim-yolu kanıtı: .UzA0 çiftlik siteleri hiç yürütülmedi (V394/395) +
     0x10aa kapısı BAŞARISIZ → başarı-yolu (rezerv tüketimi) hiç çalışmadı
"""
import json
import math
import struct
from collections import Counter

import numpy as np

WORK = '/home/z/my-project/work'
BASE = 0x10000000
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()
DUMP_HI = BASE + len(DUMP)
UZA0_LO, UZA0_HI = 0x10097000, 0x10505000      # .UzA0 (V394-1 sınırları)
UZA2_LO, UZA2_HI = 0x10506000, 0x10bf7000      # .UzA2

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


def ent(b):
    if not b:
        return 0.0
    c = np.bincount(np.frombuffer(b, dtype=np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


def blok_sinif(lo, hi, tag):
    """4KB blok: entropi + sıfır-oranı + okuma sayacı (v397t sayfa_okuma)."""
    sayfa = json.load(open(f'{WORK}/v379/{tag}_sayfa_okuma.json'))
    sayfa = {int(k, 16) if isinstance(k, str) else int(k): v
             for k, v in (sayfa.items() if isinstance(sayfa, dict) else [])}
    out = []
    for b in range(lo, hi, 0x1000):
        if b + 0x1000 > DUMP_HI:
            break
        bayt = DUMP[b - BASE:b - BASE + 0x1000]
        bayt8 = np.frombuffer(bayt, dtype=np.uint8)
        out.append({'blok': b, 'ent': ent(bayt),
                    'sifir': float((bayt8 == 0).mean()),
                    'okuma': sayfa.get(b, 0)})
    return out


R('A) COĞRAFİK İKİZLİK (.UzA0 ↔ .UzA2, 4KB blok):')
uza0 = blok_sinif(UZA0_LO, UZA0_HI, 'v397t')
uza2 = blok_sinif(UZA2_LO, UZA2_HI, 'v397t')
R(f'   .UzA0: {len(uza0)} blok · okunmamış {sum(1 for x in uza0 if x["okuma"] == 0)} · '
  f'okunmuş {sum(1 for x in uza0 if x["okuma"] > 0)}')
R(f'   .UzA2: {len(uza2)} blok · okunmamış {sum(1 for x in uza2 if x["okuma"] == 0)} · '
  f'okunmuş {sum(1 for x in uza2 if x["okuma"] > 0)}')
# rezerv: okunmamış + ent>7.5 + sıfır<0.05
rez0 = [x for x in uza0 if x['okuma'] == 0 and x['ent'] > 7.5 and x['sifir'] < 0.05]
akis2 = [x for x in uza2 if x['okuma'] > 500 and x['ent'] > 7.5 and x['sifir'] < 0.05]
R(f'   .UzA0 rezerv-blok (okunmamış, ent>7.5): {len(rez0)} = {len(rez0) * 4} KB')
R(f'   .UzA2 akış-blok (okuma>500, ent>7.5): {len(akis2)} = {len(akis2) * 4} KB')

# ============================== B) İÇERİK İKİZLİĞİ ============================
R('B) İÇERİK İKİZLİĞİ TESTLERİ:')
rez_bayt = b''.join(DUMP[x['blok'] - BASE:x['blok'] - BASE + 0x1000] for x in rez0[:80])
akis_bayt = b''.join(DUMP[x['blok'] - BASE:x['blok'] - BASE + 0x1000] for x in akis2[:80])
h1 = np.bincount(np.frombuffer(rez_bayt, dtype=np.uint8), minlength=256) / len(rez_bayt)
h2 = np.bincount(np.frombuffer(akis_bayt, dtype=np.uint8), minlength=256) / len(akis_bayt)
l1 = float(np.abs(h1 - h2).sum())
R(f'   bayt-histogram L1 mesafesi: {l1:.4f} (0=aynı, 2=ters) · '
  f'rezerv ent {ent(rez_bayt):.3f} · akış ent {ent(akis_bayt):.3f}')
# 32-mer doğrudan eşleşme
rez32 = set(rez_bayt[i:i + 32] for i in range(0, len(rez_bayt) - 32, 7))
esles = sum(1 for i in range(0, len(akis_bayt) - 32, 7) if akis_bayt[i:i + 32] in rez32)
R(f'   32-mer çapraz eşleşme: {esles} (rezerv {len(rez32):,} tekil 32-merden '
  f'akışta {esles} tanesi) — ikiz-kopya kanıtı {"VAR" if esles > 3 else "YOK"}')
# dword tekrar-yapısı: akışta akış-imleci düzeni var mı (kendini-tekrar)
def tekrar_orani(b):
    d = np.frombuffer(b, dtype=np.uint32)
    return float(len(d) / max(1, len(set(d.tolist()))))


R(f'   dword tekrar-oranı: rezerv {tekrar_orani(rez_bayt):.3f} · '
  f'akış {tekrar_orani(akis_bayt):.3f} (1.0 = tümü tekil = şifreli)')

# ============================== C) KAPASİTE ===================================
R('C) KAPASİTE ARİTMETİĞİ:')
# .UzA2 tüketimi: kaç okuma hangi sayfalarda — akış-blok okuma toplamı
akis_okuma = sum(x['okuma'] for x in akis2)
R(f'   .UzA2 akış-blok toplam okuma: {akis_okuma:,} (v397t tam koşu)')
# δ-olayı başına akış okuma oranı: 3.559 olay + 126 mesaj + ~78 kapı çevrimi
olay = 3559
oran = akis_okuma / olay
R(f'   δ-olay başına: {oran:.0f} okuma · rezerv aynı yoğunlukta '
  f'tüketilseydi: {len(rez0) * 4 * 1024 * 0.7 / oran:.0f} olay '
  f'(blok başına ~{oran / len(akis2) * len(rez0):.0f})')
# daha doğrudan: akış baytı başına olay
akis_kb = len(akis2) * 4
R(f'   .UzA2 akış {akis_kb:,} KB ↔ {olay} olay = {akis_kb / olay:.2f} KB/olay')
R(f'   rezerv {len(rez0) * 4:,} KB → {len(rez0) * 4 / (akis_kb / olay):.0f} olay '
  f'potansiyeli · MOB karşılaştırma: 3.845 KB rezerv')
# T-çevrimi olarak: mesaj 126 çevrim = 4.27M talimat; çevrim başına akış okuma
R(f'   not: tüketim yalnız olay-çevrimlerinde değil — kapı denetimi '
  f'(57.440+25.436) ve şablon taraması da akış-blok sayfalarından')

# ============================== D) SİTE-BEKLEYİŞ İKİZLİĞİ =====================
R('D) SİTE YAPISI İKİZLİĞİ (.UzA0 ↔ .UzA2 çiftlikleri):')
t0 = json.load(open(f'{WORK}/v380/v391_sing_site_boru.json'))['tablo']
t2 = json.load(open(f'{WORK}/v380/v395_uza2_tablo.json'))['tablo']
for ad, tab in (('.UzA0', t0), ('.UzA2', t2)):
    kaynak = Counter()
    kuyruk = Counter()
    for v in tab.values():
        kaynak[v.get('kaynak', '?')] += 1
        kuyruk[v.get('kuyruk', '?')] += 1
    R(f'   {ad}: {len(tab)} site · kaynak {dict(kaynak)} · kuyruk {dict(kuyruk.most_common(4))}')

# ============================== E) TÜKETİM-YOLU KANITI ========================
R('E) TÜKETİM-YOLU (bu koşuda rezerv okuma = 0):')
sifir_okuma = sum(1 for x in rez0 if x['okuma'] == 0)
R(f'   rezerv-blok okuma sayacı: {sifir_okuma}/{len(rez0)} = TAMAMI 0 ✓')
R('   .UzA0 çiftliği 3.389 site — hiç yürütülmedi (V394-1/V395-1: 3.559 olayın')
R('   tamamı .UzA2''de). 0x10aa dosya-bütünlük kapısı BAŞARISIZ (NtRaiseHardError)')
R('   → başarı-yolu hiç çalışmadı → rezerv tüketimi başarı-yolunda hipotezi.')
# kanıt-tohumu: .UzA0 sitelerinin kaynak yazmaçları akış-yürüyüş mü (esi/edi)?
# (D bölümünde ölçüldü — hükümde kullan)

SONUC['uza0_blok'] = len(uza0)
SONUC['uza2_blok'] = len(uza2)
SONUC['rezerv_blok'] = len(rez0)
SONUC['akis_blok'] = len(akis2)
SONUC['l1_mesafe'] = l1
SONUC['eslesme32'] = esles
SONUC['kapasite_olay'] = len(rez0) * 4 / (akis_kb / olay)
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v397_rezerv_delta.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v397_rezerv_delta.json')
