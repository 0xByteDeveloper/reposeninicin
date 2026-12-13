#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V487 · 6 — Anlık görüntü analizi: havuz çözüldü mü? F tablosu çıkarılabilir mi?

Yöntem:
  1. Statik .data (UNPACKED dökümü) = şifreli havuz (mono-F ciphertext).
  2. sdump_v487_N.bin = çalışma-zamanı .data aile penceresi (0xD000).
  3. Sayfa havuzları (sayfa_ayristir) içinde bayt-bayt karşılaştır:
     - fark oranı + yazdırılabilir ASCII oranı → ÇÖZÜLME ölçüsü
     - çözülen konumlarda F(plain) = cipher oylaması → tam F tablosu
  4. F tamamsa: 112 sayfa + kullanıcı 15 TAM çözüm → MD çıktısı.
"""
import os, sys, json
from collections import Counter
sys.path.insert(0, '/home/z/my-project/download/TEK_PROJE')
from vmp394.pe32 import PE32
from vmp394.string_sifre import (
    AILE_PENCERESI, F_KANITLI, KULLANICI_STRINGLERI, coz_havuz,
    sayfa_ayristir)

DOSYA = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
KANIT = '/home/z/my-project/scripts/v487_sdumps'
CIKTI_F = '/home/z/my-project/scripts/v487_F_runtime.json'
CIKTI_SONUC = '/home/z/my-project/scripts/v487_sonuc.json'

veri = open(DOSYA, 'rb').read()
pe = PE32(veri)
ds = pe.bolum('.data')
dd_statik = veri[ds.ham:ds.ham + AILE_PENCERESI]
sayfalar = sayfa_ayristir(dd_statik, (0, AILE_PENCERESI))
print(f'statik: {len(sayfalar)} sayfa · .data VA {ds.va:#x}')

anliklar = {}
for ad in sorted(os.listdir(KANIT)):
    if ad.startswith('sdump_v487_') and ad.endswith('.bin'):
        n = int(ad.split('_')[-1].split('.')[0])
        anliklar[n] = open(f'{KANIT}/{ad}', 'rb').read()
print(f'anlık görüntü: {sorted(anliklar)}')

def ascii_orani(b):
    if not b:
        return 0.0
    iyi = sum(1 for x in b if x == 0x20 or 0x2e <= x <= 0x7e or x == 0)
    return iyi / len(b)

rapor_anlik = []
en_iyi = None   # (anlık_no, fark, ascii, oylar)
for n in sorted(anliklar):
    rt = anliklar[n]
    if len(rt) < AILE_PENCERESI:
        rapor_anlik.append(dict(anlik=n, toplam_fark=0, boy=len(rt), durum='KISA',
                                cozulen_havuz_bayt=0, ascii_genel=0.0, oylama=0))
        continue
    toplam_fark = 0
    cozulen_bayt = 0
    oylar = Counter()          # (cipher, plain) → sayı
    sayfa_rapor = []
    for s in sayfalar:
        po, uz = s['pool_off'], len(s['pool'])
        stat = dd_statik[po:po + uz]
        run = rt[po:po + uz]
        fark = sum(1 for a, b in zip(stat, run) if a != b)
        toplam_fark += fark
        # çözülme testi: çalışma-zamanı ascii-yoğun VE statikten farklı
        ar = ascii_orani(run)
        sayfa_rapor.append(dict(pool_off=hex(po), fark=fark, ascii=round(ar, 2)))
        if fark > uz * 0.3 and ar > 0.6:
            cozulen_bayt += uz
            for c, p in zip(stat, run):
                if 0x20 <= p <= 0x7e and c != p:
                    oylar[(c, p)] += 1
    rapor = dict(anlik=n, toplam_fark=toplam_fark,
                 cozulen_havuz_bayt=cozulen_bayt,
                 ascii_genel=round(ascii_orani(rt), 3),
                 oylama=len(oylar))
    rapor_anlik.append(rapor)
    print(f"anlık {n}: fark={toplam_fark} çözülen_havuz={cozulen_bayt}B "
          f"ascii={rapor['ascii_genel']} oylama={len(oylar)}")
    if cozulen_bayt > 0 and (en_iyi is None or cozulen_bayt > en_iyi[1]):
        en_iyi = (n, cozulen_bayt, oylar)

# F türetimi
F_yeni = dict(F_KANITLI)
kanit_satirlari = []
if en_iyi:
    n, coz, oylar = en_iyi
    print(f'\n=== F türetimi (anlık {n}, {coz}B çözülmüş havuz) ===')
    # her cipher baytı için en çok oylanan plain (≥3 oy, çelişkisiz)
    aday = {}
    for (c, p), adet in oylar.items():
        aday.setdefault(c, Counter())[p] += adet
    eklenen = 0
    for c, sayac in sorted(aday.items()):
        if c in F_yeni:
            continue
        p, adet = sayac.most_common(1)[0]
        if adet >= 3 and len(sayac) == 1 or adet >= 8:
            F_yeni[c] = chr(p)
            eklenen += 1
            kanit_satirlari.append(f"F('{chr(p)}')={c:02x} ({adet} oy)")
    print(f'F: {len(F_KANITLI)} kanıtlı + {eklenen} çalışma-zamanı = {len(F_yeni)}')
    for k in kanit_satirlari[:40]:
        print('  ', k)

json.dump({'anliklar': rapor_anlik,
           'F': {hex(k): v for k, v in sorted(F_yeni.items())},
           'kanitlar': kanit_satirlari,
           'en_iyi_anlik': en_iyi[0] if en_iyi else None},
          open(CIKTI_F, 'w'), indent=1, ensure_ascii=False)

# tam çözüm (F yeterince büyüdüyse)
F_TERs = {v: k for k, v in F_yeni.items()}
def coz_tam(seg):
    out = []
    for b in seg:
        if b == 0:
            out.append('·')
        elif b in F_yeni:
            out.append(F_yeni[b])
        else:
            out.append('?')
    return ''.join(out)

kull = []
for ofset, hx in KULLANICI_STRINGLERI:
    seg = dd_statik[ofset:ofset + len(hx) // 2]
    kull.append(dict(va=hex(ds.va + ofset), statik=coz_havuz(seg),
                     tam=coz_tam(seg)))
json.dump({'kullanici_15': kull,
           'f_sayi': len(F_yeni),
           'cozulen_havuz': en_iyi[1] if en_iyi else 0},
          open(CIKTI_SONUC, 'w'), indent=1, ensure_ascii=False)

print('\n=== KULLANICI 15 — F-tam çözüm denemesi ===')
for i, k in enumerate(kull):
    print(f"  #{i+1} {k['va']}: {k['tam']!r}   (statik-kanıtlı: {k['statik']!r})")
print('\nsonuç:', CIKTI_SONUC)
