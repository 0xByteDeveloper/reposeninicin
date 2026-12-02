#!/usr/bin/env python3
"""V380 Analiz I: YOL-DİZESİ şifreli kaynağı + (enc→char) örnek seti toplama.
  I1) geçiş fazında iki ardışık yol-çözme çevriminin okuma farkı → ilerleyen adres
  I2) tüm ilerleyen okumalar + tampona yazılan karakterler → (enc, char) örnek çiftleri
"""
import json
from collections import Counter

WORK = '/home/z/my-project/work'
kr = json.load(open(f'{WORK}/v378/v378a_kdf_reads.json'))
yw = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))

# yol-dizesi karakter çevrimleri ~#127.7M-#128.01M (F1 gözlemi)
# iki pencere al: 40k'lık, içinde birer tam çevrim
p1 = (127_800_000, 127_840_000)
p2 = (127_840_000, 127_880_000)
r1 = [(int(a), int(v)) for insn, a, v, e in kr if p1[0] <= int(insn) < p1[1]]
r2 = [(int(a), int(v)) for insn, a, v, e in kr if p2[0] <= int(insn) < p2[1]]
print(f"I1) pencere-1 okuma: {len(r1):,}, pencere-2: {len(r2):,}")
if len(r1) == len(r2):
    fark = [((hex(a1), hex(v1)), (hex(a2), hex(v2))) for (a1, v1), (a2, v2) in zip(r1, r2) if a1 != a2]
    print(f"    farklı adres: {len(fark)}")
    for f in fark[:12]:
        print(f"    {f}")

# I2: tüm ilerleyen (tekrarsız) okuma adreslerini bul: #127.45M-#128.05M arası
# karakter çevrimi başına 2 okuma (aynı adres 2×) — benzersizleştir
kayitlar = [(int(insn), int(a), int(v)) for insn, a, v, e in kr if 127_450_000 <= int(insn) <= 128_050_000]
print(f"\nI2) geçiş fazı toplam okuma: {len(kayitlar):,}")
# ardışık tekrarları ele (aynı insn yakınında aynı adres)
temiz = []
for insn, a, v in kayitlar:
    if temiz and temiz[-1][1] == a and insn - temiz[-1][0] < 5000:
        continue
    temiz.append((insn, a, v))
print(f"    tekrar-elemeden sonra: {len(temiz):,}")
# adresin ilk görüldüğü sıraya göre diz (tekrar eden sabitler hariç)
ad_sayac = Counter(a for _, a, _ in temiz)
tekili = [(i, a, v) for i, a, v in temiz if ad_sayac[a] == 1]
print(f"    yalnız-1-kez okunan (ilerleyen akış): {len(tekili):,}")
for i, a, v in tekili[:50]:
    print(f"    #{i:,} [{a:#x}] ← {v:#x}")
