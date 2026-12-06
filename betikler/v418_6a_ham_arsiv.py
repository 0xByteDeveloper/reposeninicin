#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-6a: Ham koşu çıktılarının GitHub arşivine alınması (v378 kaybının dersi).

Seçim stratejisi (aşamalı):
  A1 KRİTİK (kaybedilmesi telafisi pahalı/yavaş): tam izler, keyloglar, olay
     halkaları/yığınları, kontrol noktaları, snap+idx çiftleri, bağlam dökümleri,
     dispatch izleri, runtime dump, tüm tarama/analiz sonuç JSON'ları (<2MB).
  A2 PENCERE dökümleri (yeniden üretilebilir ama pahalı): son_yazma,
     yaz_pencere, crc/faz dökümleri (gzip sonrası <25MB olanlar).
  A3 ATLA (DLL'den yeniden türetilir): görüntü dökümleri (npz, img*okuma),
     25MB+ gzip artıkları.

Her dosya gzip'lenir; tek dosya limiti 90MB (GitHub 100MB sert limit).
Toplam bütçe: ~1.2GB (repo sağlığı).
Çıktı: work/v418_arsiv/ — push_v418 hazır dizin.
"""
import gzip
import json
import os
import sys

W = '/home/z/my-project/work/v393'
OUT = '/home/z/my-project/work/v418_arsiv/v393_ham'
TEK_LIMIT = 90 * 1024 * 1024
TOPLAM_LIMIT = 1200 * 1024 * 1024

KALIP_A1 = [
    'tam_iz', 'keylog', 'olay_', 'ckpt', 'snap', 'baglam', 'dispatch',
    'runtime_dump', '_sonuc', 'kontrol_sonuc', 'fizibilite', 'ongoru',
    'tamamlanma', 'kritik_bulgular', 'gorev_ciktilari', 'stack_okuma',
]
KALIP_A2 = ['son_yazma', 'yaz_pencere', 'son_okuma', 'crc_fetch', 'crc_write',
            'api_insn', 'blob_sira', 'canli', 'sayfa_okuma', 'sayfa_yazma']


def kategori(ad):
    if any(k in ad for k in KALIP_A1):
        return 'A1'
    if any(k in ad for k in KALIP_A2):
        return 'A2'
    return None


def gz_boyut(yol):
    n = 0
    with open(yol, 'rb') as f, gzip.open(yol + '.tmpgz', 'wb', compresslevel=6) as g:
        while True:
            blok = f.read(1 << 20)
            if not blok:
                break
            g.write(blok)
            n += len(blok)
    return os.path.getsize(yol + '.tmpgz')


def main():
    os.makedirs(OUT, exist_ok=True)
    dosyalar = []
    for ad in sorted(os.listdir(W)):
        yol = os.path.join(W, ad)
        if not os.path.isfile(yol) or ad.endswith('.tmpgz'):
            continue
        k = kategori(ad)
        if k is None:
            continue
        dosyalar.append((k, ad, yol, os.path.getsize(yol)))
    # log dizini (küçük, hepsi A1)
    logd = os.path.join(W, 'log')
    if os.path.isdir(logd):
        for ad in sorted(os.listdir(logd)):
            if ad.endswith('.tmpgz'):
                continue
            dosyalar.append(('A1', f'log/{ad}', os.path.join(logd, ad),
                             os.path.getsize(os.path.join(logd, ad))))

    a1 = [d for d in dosyalar if d[0] == 'A1']
    a2 = [d for d in dosyalar if d[0] == 'A2']
    print(f'A1 kritik: {len(a1)} dosya · ham {sum(d[3] for d in a1)/1e6:.0f} MB')
    print(f'A2 pencere: {len(a2)} dosya · ham {sum(d[3] for d in a2)/1e6:.0f} MB')

    toplam = 0
    plan = []
    for k, ad, yol, boyut in a1 + a2:   # A1 önce — bütçe A1'e öncelik
        hedef = os.path.join(OUT, ad + '.gz')
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        if os.path.exists(hedef):
            gb = os.path.getsize(hedef)
        else:
            for deneme in range(3):
                try:
                    gb = gz_boyut(yol)
                    break
                except FileNotFoundError:
                    import time
                    time.sleep(1)
                    if deneme == 2:
                        raise
            os.replace(yol + '.tmpgz', hedef)
        if os.path.exists(yol + '.tmpgz'):
            os.remove(yol + '.tmpgz')
        if gb > TEK_LIMIT:
            os.remove(hedef)
            print(f'  ATLA (tek dosya >90MB): {ad} {gb/1e6:.0f}MB')
            continue
        if toplam + gb > TOPLAM_LIMIT:
            print(f'  ATLA (bütçe): {ad}')
            continue
        toplam += gb
        plan.append({'dosya': ad, 'kategori': k, 'ham': boyut, 'gz': gb})

    print(f'\nArşive alınan: {len(plan)} dosya · gzip toplam {toplam/1e6:.0f} MB')
    json.dump(plan, open('/home/z/my-project/work/v418_arsiv/plan.json', 'w'),
              indent=1)
    # özet kategori bazlı
    from collections import Counter
    c = Counter(p['kategori'] for p in plan)
    print('kategori dağılımı:', dict(c))
    enb = sorted(plan, key=lambda p: -p['gz'])[:10]
    print('en büyük 10:')
    for p in enb:
        print(f"  {p['dosya']}: {p['ham']/1e6:.1f} -> {p['gz']/1e6:.1f} MB")


if __name__ == '__main__':
    main()
