#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-0c: KESİN ZEMİN DOĞRULUĞU — KDF okuma kaydı × isim envanteri.
mkdf1_kdf_reads.json (2.371 kayıt, [insn, VA, değer, eip]) = runtime'da KDF
döngüsünün OKUDUĞU şifreli blob baytları. Bir isim blob'unun baytları bu
kayıtta geçiyorsa runtime O ismi GERÇEKTEN çözdü.
Ayrıca kanal birleşimi: mpiv1/mpiv2 kanallarının KDF okumaları da varsa kat.
"""
import json, glob

env = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))

# tüm kanalların KDF okumalarını topla
kanal_dosya = {
    'mkdf1': '/home/z/my-project/work/v376/mkdf1_kdf_reads.json',
}
for k in glob.glob('/home/z/my-project/work/v376/*_kdf_reads.json'):
    ad = k.split('/')[-1].replace('_kdf_reads.json', '')
    kanal_dosya[ad] = k

okunan = set()
kanal_sayi = {}
for ad, yol in kanal_dosya.items():
    try:
        d = json.load(open(yol))
        kanal_sayi[ad] = len(d)
        for kayit in d:
            okunan.add(kayit[1])
    except Exception as e:
        kanal_sayi[ad] = f'HATA {e}'
print('kanallar:', kanal_sayi)
print(f'tekil okunan VA: {len(okunan):,}')

sonuc = []
for va_hex, sec, nm, uz in env:
    va = int(va_hex, 16)
    oku = sum(1 for i in range(uz) if va + i in okunan)
    oran = oku / uz
    sonuc.append([va_hex, nm, uz, oku, round(oran, 2)])

kisa = [s for s in sonuc if len(s[1]) <= 5]
uzun = [s for s in sonuc if len(s[1]) > 5]
uzun_hit = [s for s in uzun if s[4] >= 0.5]
kisa_hit = [s for s in kisa if s[4] >= 0.5]
print(f"\nUZUN sınıf: {len(uzun_hit)}/{len(uzun)} KDF-okuma ile doğrulandı")
print(f"KISA sınıf: {len(kisa_hit)}/{len(kisa)} KDF-okuma ile doğrulandı")
print("\nkısa sınıfta DOĞRULANANLAR:")
for s in sorted(kisa_hit, key=lambda x: -x[4]):
    print(f"  {s[0]} {s[1]:10s} oku={s[3]}/{s[2]} ({s[4]:.0%})")
print("\nuzun sınıfta doğrulanmayan sayısı:", len(uzun) - len(uzun_hit),
      "(pencere dışı — kanıt değeri yok)")
print("uzun sınıfta doğrulananlardan ilk 10:")
for s in sorted(uzun_hit, key=lambda x: -x[4])[:10]:
    print(f"  {s[0]} {s[1][:30]:30s} oku={s[3]}/{s[2]} ({s[4]:.0%})")

json.dump(sonuc, open('/home/z/my-project/work/v380/v391_isim_kdf_capraz.json', 'w'), indent=1)
print("\n→ work/v380/v391_isim_kdf_capraz.json")
