#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-0b: İSİM ENVANTERİ × RUNTIME İMAJ-OKUMA çapraz referansı.
Zemin doğruluğu: v387 img-okuma kanalı (175.452 kayıt) — gerçek isim blob'u
çözülürken runtime'da OKUNUR; yanlış-pozitif statik isabet ASLA okunmaz.
"""
import json

img = json.load(open('/home/z/my-project/work/v380/v387_1_c_imgread.json'))
env = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))

# okunan adres aralıklarını işaretle (bayt-granürlü)
okunan = set()
for insn, adrs, boyut, deger, eip in img:
    a = int(adrs, 16)
    for k in range(boyut):
        okunan.add(a + k)
print(f"img-okuma: {len(img):,} kayıt · tekil bayt: {len(okunan):,}")

sonuc = []
for va_hex, sec, nm, uz in env:
    va = int(va_hex, 16)
    oku = sum(1 for i in range(uz - 1) if va + i in okunan)  # NUL hariç
    oran = oku / max(1, uz - 1)
    sonuc.append((va_hex, nm, uz, oku, uz - 1, round(oran, 2)))

kisa_ok = [s for s in sonuc if len(s[1]) <= 5]
uzun_ok = [s for s in sonuc if len(s[1]) > 5]
kisa_hit = [s for s in kisa_ok if s[5] >= 0.5]
uzun_hit = [s for s in uzun_ok if s[5] >= 0.5]
print(f"\nUZUN (gerçek sınıf): {len(uzun_hit)}/{len(uzun_ok)} runtime'da okunmuş (>=50% bayt)")
print(f"KISA (şüpheli sınıf): {len(kisa_hit)}/{len(kisa_ok)} runtime'da okunmuş (>=50% bayt)")
print("\nkısa sınıfta okunanlar:")
for s in sorted(kisa_hit, key=lambda x: -x[5])[:20]:
    print(f"  {s[0]} {s[1]:12s} oku={s[3]}/{s[4]} ({s[5]:.0%})")
print("\nuzun sınıfta okunmayanlar (ilk 15):")
for s in sorted((s for s in uzun_ok if s[5] < 0.5), key=lambda x: x[5])[:15]:
    print(f"  {s[0]} {s[1][:28]:28s} oku={s[3]}/{s[4]} ({s[5]:.0%})")

json.dump([[s[0], s[1], s[2], s[3], s[4], s[5]] for s in sonuc],
          open('/home/z/my-project/work/v380/v391_isim_imgread_capraz.json', 'w'), indent=1)
print("\n→ work/v380/v391_isim_imgread_capraz.json")
