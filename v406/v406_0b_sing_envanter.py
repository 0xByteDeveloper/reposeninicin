#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V406-0b: SING İSİM ENVANTERİ TARAMASI (Görev 2 ön-koşulu).

Yöntem (V376 kriterleri, V405'in enc(isim)+enc(NUL) biçim-bulgusuyla):
  yuva(a) = dec(0..L-1) yazdırılabilir ASCII + dec(L)==NUL;
  dec(i) = ((rol32(SEED,i%32)&0xFF)+i) ^ enc[a+i]  (konum-hizalı keystream)

Adım 1: MOB .retard1 üzerinde tara → mob_isim_envanteri.json ile KARŞILAŞTIR
        (ölçüt doğrulaması: aynı 521 adres üretilmeli).
Adım 2: SING .UzA1+.UzA2 üzerinde tara (SEED=0x343c3dc2) →
        download/sing_isim_envanteri.json
"""
import json

BIN = '/home/z/my-project/work/binaries'


def rol32(x, n):
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


def ks(i, seed):
    return ((rol32(seed, i % 32) & 0xFF) + i) & 0xFF


def tara(data, seed, va_base, off_lo, off_hi, minlen=3, maxlen=64):
    """Örtüşmeyen yuva taraması: her aday a'da dec dizisi ilk NUL'a dek."""
    out = []
    a = off_lo
    while a < off_hi:
        # dec(0) yazdırılabilir mi?
        if not (31 < (ks(0, seed) ^ data[a]) < 127):
            a += 1
            continue
        L = None
        for i in range(1, maxlen + 1):
            if a + i >= off_hi:
                break
            d = ks(i, seed) ^ data[a + i]
            if d == 0:
                L = i
                break
            if not (31 < d < 127):
                break
        if L is not None and L >= minlen:
            isim = bytes(ks(j, seed) ^ data[a + j] for j in range(L))
            out.append((va_base + (a - off_lo), isim.decode('latin-1'), L + 1))
            a += L + 1          # yuvayı atla (örtüşmeyen tarama)
        else:
            a += 1
    return out


# ---- Adım 1: MOB doğrulaması ----
MOB = open(f'{BIN}/metin2-mobware-v3.dll', 'rb').read()
MOB_SEED = 0x37a93a62
mob_slotlar = tara(MOB, MOB_SEED, 0x10550000, 0x400, 0x6b0800)
env_eski = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))
eski_adr = {int(a, 16) for (a, _, _, _) in env_eski}
yeni_adr = {a for (a, _, _) in mob_slotlar}
ortak = eski_adr & yeni_adr
print(f"MOB tarama: {len(mob_slotlar)} yuva · eski envanter: {len(env_eski)}")
print(f"  adres kesişimi: {len(ortak)} · yalnız-yeni: {len(yeni_adr - eski_adr)} · "
      f"yalnız-eski: {len(eski_adr - yeni_adr)}")
if eski_adr - yeni_adr:
    print("  eski-farklı örnekler:", sorted(hex(a) for a in (eski_adr - yeni_adr))[:6])
# isim eşleşmesi (ortak adreslerde)
eski_isim = {int(a, 16): ad for (a, _, ad, _) in env_eski}
isim_uyus = sum(1 for (a, isim, uz) in mob_slotlar if a in eski_isim and eski_isim[a] == isim)
print(f"  ortak-adres isim eşleşmesi: {isim_uyus}/{len(ortak)}")

# ---- Adım 2: SING envanteri ----
SING = open(f'{BIN}/Singularity_final.dll', 'rb').read()
SING_SEED = 0x343c3dc2
sing_slotlar = (tara(SING, SING_SEED, 0x10505000, 0x400, 0xc00)
                + tara(SING, SING_SEED, 0x10506000, 0xc00, 0x6f0e00))
print(f"\nSING tarama: {len(sing_slotlar)} yuva (UzA1+UzA2)")
# uzunluk dağılımı + örnekler
from collections import Counter
uz_dag = Counter(uz for (_, _, uz) in sing_slotlar)
print(f"  uzunluk dağılımı (en sık 10): {uz_dag.most_common(10)}")
print("  ilk 12 yuva:")
for (a, isim, uz) in sing_slotlar[:12]:
    print(f"    0x{a:08x} {isim!r} (uz={uz})")
# dll uzantılılar (modül adları)
dll = [(a, i, u) for (a, i, u) in sing_slotlar if i.lower().endswith('.dll')]
print(f"  .dll uzantılı: {len(dll)} — ilk 8: {[d[1] for d in dll[:8]]}")

out = [[hex(a), '.UzA2' if a >= 0x10506000 else '.UzA1', isim, uz]
       for (a, isim, uz) in sing_slotlar]
json.dump(out, open('/home/z/my-project/download/sing_isim_envanteri.json', 'w'),
          ensure_ascii=False, indent=0)
print(f"\nyazildi: download/sing_isim_envanteri.json ({len(out)} yuva)")
