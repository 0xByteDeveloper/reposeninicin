#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V393-3: TERMİNAL ÇİFTLİK 21 RUNTIME OKUMASININ SEMANTİĞİ
(V393-öneri-1 — kullanıcı x4: 'farm okumaları anahtar malzemesi mi?')

Kanıt zinciri:
  A) 21 doğrudan dword okumasının tam dökümü: insn · addr · value · okuyan-eip
  B) value ↔ statik dosya eşleşmesi → kod-fetch (handler yürüyüşü) mi, runtime
     üretilmiş veri mi (self-check/anahtar)?
  C) okuyan EIP'nin bölgesi → farm kendi içinde mi yürünüyor?
  D) insn zamanlaması ↔ isim-çözümleme penceresi (kdf_reads aralığı) korelasyonu
  E) ANAHTAR-MALZEMESİ TESTİ: farm değerleri isim-KDF akışına karışıyor mu?
     - E1: farm değerleri == SEED/SEED-türevleri (rol32 ailesi) mi?
     - E2: farm değerleri herhangi bir isim blob'unun çözüm anahtarı mı?
           (isimler zaten rol32(SEED,i)+i ile statik çözülüyor — E5/V392-1a;
            farm'a hiç bakmadan 356 isim çözülür → farm anahtar DEĞİLse tutarlı)
     - E3: farm okuma adresleri 12-bayt handler perioduna hizalı mı?
"""
import json, struct, glob
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
BASE = 0x10000000
B0, B1 = 0x10bf9700, 0x10c00320
SEED = 0x37A93A62
M32 = 0xFFFFFFFF

data = open(MOB, 'rb').read()
pe = pefile.PE(MOB)
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        r1_off, r1_sz, r1_rva = s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress


def va2off(va):
    return r1_off + (va - BASE - r1_rva)


# ---------- A) 21 okumanın tam dökümü ----------
dosyalar = sorted(glob.glob('/home/z/my-project/work/v37*/v37*_olay_okuma*.json') +
                  glob.glob('/home/z/my-project/work/v37*/v37*_kdf_reads*.json') +
                  glob.glob('/home/z/my-project/work/v37*/v37*_mod_reads*.json') +
                  glob.glob('/home/z/my-project/work/v37*/v38*_olay_okuma*.json'))
okumalar = []
kdf_pencere = []          # tüm KDF-bağlamlı okuma insn'leri (pencere ölçümü)
def p(x):
    return int(x, 16) if isinstance(x, str) else int(x)


for dosya in dosyalar:
    try:
        d = json.load(open(dosya))
    except Exception:
        continue
    if not isinstance(d, list):
        continue
    for r in d:
        try:
            insn = p(r[0]); a = p(r[1]); v = p(r[2]); e = p(r[3])
        except (ValueError, IndexError, TypeError):
            continue
        if 'kdf_reads' in dosya:
            kdf_pencere.append(insn)
        if B0 <= a < B1:
            okumalar.append((dosya.split('/')[-1], insn, a, v, e))

print(f"A) Bölgeye doğrudan okuma: {len(okumalar)} (kaynak dosya sayısı: "
      f"{len(set(x[0] for x in okumalar))})")
for f, insn, a, v, e in okumalar:
    print(f"   [{f}] insn={insn:,} addr={a:#x} value={v:#010x} eip={e:#x}")

# ---------- B) statik eşleşme ----------
print("\nB) value ↔ statik dosya:")
esit = 0
for f, insn, a, v, e in okumalar:
    statik = struct.unpack_from('<I', data, va2off(a))[0]
    esit += (statik == v)
print(f"   birebir eşit: {esit}/{len(okumalar)} → "
      f"{'KOD-FETCH (statik handler baytları — değişmemiş)' if esit == len(okumalar) else 'KISMEN FARKLI — runtime yazması olabilir!'}")

# ---------- C) okuyan EIP bölgesi ----------
print("\nC) Okuyan EIP bölgesi:")
bolge_ad = lambda x: ('FARM' if B0 <= x < B1 else
                      'İSİM-BLOB' if 0x10550000 <= x < 0x10bf9700 else
                      'dispatch/VM' if 0x10400000 <= x < 0x10550000 else 'diğer')
c = Counter(bolge_ad(e) for _, _, _, _, e in okumalar)
print(f"   {dict(c)}")
print(f"   örnek eip'ler: {[hex(e) for _, _, _, _, e in okumalar[:8]]}")

# ---------- D) zaman korelasyonu ----------
print("\nD) Zaman korelasyonu (isim-çözümleme penceresi):")
if kdf_pencere:
    lo, hi = min(kdf_pencere), max(kdf_pencere)
    farm_insn = [insn for _, insn, _, _, _ in okumalar]
    icinde = sum(1 for i in farm_insn if lo <= i <= hi)
    print(f"   kdf_reads insn aralığı: {lo:,}–{hi:,} ({len(kdf_pencere):,} okuma)")
    print(f"   farm okumaları pencere İÇİNDE: {icinde}/{len(farm_insn)}")
    print(f"   farm insn'leri: {sorted(farm_insn)[:10]}")
    # farm okumaları ile isim-blob KDF okumaları iç içe mi (sıra bazlı)?
    # ham sıra: kdf_reads dosyalarında farm okuması kaçıncı sırada
    print(f"   → {'FARM OKUMALARI İSİM-ÇÖZÜMLEME SIRASINDA (iç içe)' if icinde == len(farm_insn) else 'pencere DIŞI — bağımsız faz'}")

# ---------- E) anahtar-malzemesi testleri ----------
print("\nE) ANAHTAR-MALZEMESİ TESTLERİ:")
# E1: SEED türevleri
def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x

seed_ailesi = {rol32(SEED, r) for r in range(32)} | {SEED ^ 0xFFFFFFFF, SEED + 1, SEED - 1}
degerler = [v for _, _, _, v, _ in okumalar]
e1 = sum(1 for v in degerler if v in seed_ailesi)
print(f"   E1 farm değerlerinden SEED/rol32 ailesine eşit olan: {e1}/{len(degerler)}")

# E2: farm değerleri herhangi bir isim blob çözüm anahtarı mı?
# isimler rol32(SEED,i)+i akışıyla çözülür (kanıt V392-1a: 356/356 statik çözüldü)
# → farm'a bakmadan çözülüyorsa farm anahtar DEĞİL. Ek mekanik kontrol:
# farm değerlerinin düşük baytı, isim blob 0. baytlarının çözüm anahtarına eşit mi
isim_satirlar = []
for satir in open('/home/z/my-project/download/mob_sifreli_isim_tablosu_cozuldu.txt'):
    if satir.startswith('0x') and 'GÜRÜLTÜ' not in satir:
        isim_satirlar.append(int(satir.split()[0], 16))
e2 = 0
for v in degerler:
    for va in isim_satirlar[:80]:
        off = va2off(va)
        enc0 = data[off]
        cozum_anahtari0 = (rol32(SEED, 0) & 0xFF)  # i=0 → SEED&0xFF
        if (v & 0xFF) == cozum_anahtari0 or (v & 0xFF) == (enc0 ^ ord('A')):
            e2 += 1
            break
print(f"   E2 farm değerleri isim-blob anahtar-baytıyla eşleşen: {e2}/{len(degerler)} "
      f"(beklenti rastgele ≈ {len(degerler)*80/256:.1f})")

# E3: 12-bayt period hizası
print(f"\n   E3 farm okuma adresleri mod 12: {dict(Counter((a - 0x10bf9700) % 12 for _, _, a, _, _ in okumalar))}")
print(f"      (tek hiza baskınsa = handler-başı hizalı düzenli yürüyüş)")

# ---------- özet ----------
hukum = {
    'okuma_sayisi': len(okumalar),
    'statik_esit': esit,
    'kod_fetch': esit == len(okumalar),
    'eip_bolge': dict(c),
    'isim_fazi_icide': icinde if kdf_pencere else None,
    'seed_turevi': e1,
    'isim_anahtar_eslesme': e2,
    'mod12': dict(Counter((a - 0x10bf9700) % 12 for _, _, a, _, _ in okumalar)),
    'kaynak_dosyalar': sorted(set(f for f, *_ in okumalar)),
}
json.dump(hukum, open('/home/z/my-project/work/v380/v393_3_farm_semantik.json', 'w'),
          indent=1, ensure_ascii=False)
print("\n→ work/v380/v393_3_farm_semantik.json")
