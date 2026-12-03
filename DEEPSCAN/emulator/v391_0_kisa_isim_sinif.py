#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-0 (geriye dönük kontrol): KISA İSİMLERİN SINIFLANMASI — şifreli mi,
yanlış-pozitif gürültü mü, gerçek isim mi?

Kullanıcı gözlemi: 521 kayıtlık çözülmüş isim tablosunda 4-5 karakterli
anlamsız görünen kayıtlar var (KkW65, Y1I., BYi9, iy8a, jWwh, ukSJ...).
Hipotezler:
  H1: bunlar DAHA FAZLA ŞİFRELENMİŞ isimler (kırılması gereken ikinci katman)
  H2: bunlar taramanın istatistiksel gürültüsü (yanlış-pozitif)
  H3: bunlar gerçek ama kısa isimler (Sleep gibi)

ÜÇ KESİN TEST:
  T1 YANLIŞ-SEED KONTROL TARAMASI — aynı KDF, SEED'i boz; gürültü tabanını ölç.
     Gerçek isimler yanlış SEED'le KAYBOLUR, gürültü AYNEN KALIR.
  T2 GÖSTERİCİ TARAMASI — gerçek isim blob'una imajın bir yerinden dword
     işaretçi (VA veya RVA) olmalı (VM isim listesini buradan gezer);
     yanlış-pozitif rastgele ofsete işaret edilmez.
  T3 KOMŞULUK — gerçek blob'lar isim-mahallesinde yığılır; gürültü tek-tük.
"""
import json, struct, re
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
BASE = 0x10000000
M32 = 0xFFFFFFFF


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x


def key_stream(seed):
    return bytes(((rol32(seed, i) & 0xFF) + i) & 0xFF for i in range(264))


KELIME = re.compile(rb'^[A-Za-z][A-Za-z0-9_@.$#-]{3,63}$')


def tara_section(data, lo, hi, KEY):
    """lo..hi aralığını her ofsetten tara → [(off, isim, uzunluk)]"""
    out = []
    for off in range(lo, hi - 8):
        d_list = []
        ok = True
        for i in range(260):
            d = KEY[i] ^ data[off + i]
            if d == 0:
                if len(d_list) >= 4:  # regex: min 4 karakter
                    s = bytes(d_list)
                    if KELIME.match(s):
                        out.append((off, s.decode('latin-1'), i + 1))
                break
            if not (0x20 < d < 0x7f):
                break
            d_list.append(d)
            if i > 64:
                break
    return out


pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
ret = None
for s in pe.sections:
    nm = s.Name.decode(errors='replace').rstrip('\x00')
    if nm == '.retard1':
        ret = (s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData)
rva_r1, off_r1, sz_r1 = ret
lo_r1, hi_r1 = off_r1, off_r1 + sz_r1
print(f".retard1: RVA=0x{rva_r1:08x} ROFF=0x{off_r1:x} boyut=0x{sz_r1:x} ({sz_r1/1e6:.1f} MB)")

# ---------- T1: doğru-SEED vs yanlış-SEED ----------
KEY_dogru = key_stream(SEED)
dogru = tara_section(data, lo_r1, hi_r1, KEY_dogru)
print(f"\n[T1] doğru-SEED tarama: {len(dogru)} aday")
kontrol_sonuc = {}
for etiket, seed_k in (('SEED+1', SEED + 1), ('SEED^0x55', SEED ^ 0x55)):
    k = tara_section(data, lo_r1, hi_r1, key_stream(seed_k))
    kisalt = Counter(len(nm) <= 5 for _, nm, _ in k)
    kontrol_sonuc[etiket] = (len(k), kisalt.get(True, 0), kisalt.get(False, 0))
    print(f"     kontrol {etiket:10s}: {len(k):4d} aday  (kısa: {kisalt.get(True,0)}, uzun: {kisalt.get(False,0)})")

uz_dogru = Counter(len(nm) <= 5 for _, nm, _ in dogru)
print(f"     doğrusu          : {len(dogru):4d} aday  (kısa: {uz_dogru.get(True,0)}, uzun: {uz_dogru.get(False,0)})")

# ---------- T2: gösterici taraması ----------
# tüm imajı (bütün bölümler) tara: dword == VA veya RVA (4-byte hizalı + 2-byte kaydırmalı)
bolumler = []
for s in pe.sections:
    if s.SizeOfRawData:
        nm2 = s.Name.decode(errors='replace').rstrip('\x00')
        bolumler.append((nm2, s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress))

env = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))
env.sort(key=lambda e: int(e[0], 16))
va_set = {}
for va_hex, sec, nm, uz in env:
    va_set[int(va_hex, 16)] = nm

ref_va = Counter()   # VA olarak geçen
ref_rva = Counter()  # RVA olarak geçen
for nm2, off, size, vrva in bolumler:
    blob = data[off:off + size]
    for i in range(0, len(blob) - 4, 2):  # 2-byte kaydırma (00-önekli yapılar)
        v = struct.unpack_from('<I', blob, i)[0]
        if v in va_set:
            ref_va[v] += 1
        elif BASE <= v < BASE + 0x1000000 and v - BASE in va_set:
            ref_rva[v] = None  # RVA rastgele çakışabilir; VA sayalım yeterli

kisa_ref = sum(1 for va, nm in va_set.items() if len(nm) <= 5 and ref_va.get(va))
uzun_ref = sum(1 for va, nm in va_set.items() if len(nm) > 5 and ref_va.get(va))
kisa_n = sum(1 for nm in va_set.values() if len(nm) <= 5)
uzun_n = sum(1 for nm in va_set.values() if len(nm) > 5)
print(f"\n[T2] gösterici (VA) ile işaretlenen kayıtlar:")
print(f"     kısa: {kisa_ref}/{kisa_n}   uzun: {uzun_ref}/{uzun_n}")

# ---------- T3: komşuluk (VA aralıkları) ----------
print(f"\n[T3] komşuluk — ardışık kayıtlar arası bayt mesafesi (kısa vs uzun):")
kisa_gap, uzun_gap = [], []
for i in range(1, len(env)):
    va0 = int(env[i-1][0], 16); va1 = int(env[i][0], 16)
    g = va1 - va0
    (kisa_gap if len(env[i][2]) <= 5 else uzun_gap).append(g)
import statistics as st
for ad, g in (('kısa', kisa_gap), ('uzun', uzun_gap)):
    if g:
        print(f"     {ad:5s}: medyan {st.median(g):7.0f} · ort {st.mean(g):9.0f} · min {min(g)} · max {max(g)}")

# ---------- karar ----------
# yanlış-pozitif: (a) kısa VE (b) hiç gösterici yok VE (c) isim-mahalle dışında
# isim-mahalle: bir UZUN isme 4KB'den yakın mesafe
uzun_vas = sorted(int(e[0], 16) for e in env if len(e[2]) > 5)


def mahallede(va):
    import bisect
    i = bisect.bisect_left(uzun_vas, va)
    en_yakin = min([abs(va - uzun_vas[j]) for j in (i-1, i) if 0 <= j < len(uzun_vas)], default=10**9)
    return en_yakin <= 4096


sinif = {}
fp, gercek_kisa = [], []
for va_hex, sec, nm, uz in env:
    va = int(va_hex, 16)
    if len(nm) > 5:
        sinif[va_hex] = 'uzun-gercek'
        continue
    r = ref_va.get(va, 0)
    if nm == 'Sleep' or r > 0:
        sinif[va_hex] = 'kısa-GERÇEK' + (f' (ref={r})' if r else '')
        gercek_kisa.append((va_hex, nm))
    elif mahallede(va):
        sinif[va_hex] = 'kısa-mahalle (şüpheli — H1 adayı)'
        fp.append((va_hex, nm, 'mahalle'))
    else:
        sinif[va_hex] = 'kısa-izole (gürültü — H2)'
        fp.append((va_hex, nm, 'izole'))

print(f"\n=== KARAR ===")
print(f"kısa-GERÇEK: {len(gercek_kisa)} → {gercek_kisa[:10]}")
kd = Counter(v for v in sinif.values())
for k, v in kd.most_common():
    print(f"  {k}: {v}")

# yanlış-SEED uzunluk dağılımı ile kısa sınıfın dağılımını karşılaştır
print(f"\n[T1-ek] uzunluk dağılımı (4-5 karakter):")
for etiket in ('SEED+1', 'SEED^0x55'):
    print(f"     kontrol {etiket}: toplam kısa aday yukarıda")
dogru_kisa = Counter(len(nm) for _, nm, _ in dogru if len(nm) <= 5)
print(f"     doğrusu     : {dict(sorted(dogru_kisa.items()))}")

json.dump({
    'arac': 'v391_0_kisa_isim_sinif',
    't1_kontrol': {k: {'toplam': v[0], 'kisa': v[1], 'uzun': v[2]} for k, v in kontrol_sonuc.items()},
    't1_dogru': {'toplam': len(dogru), 'kisa': uz_dogru.get(True, 0), 'uzun': uz_dogru.get(False, 0)},
    't2_referans': {'kisa': [kisa_ref, kisa_n], 'uzun': [uzun_ref, uzun_n]},
    't3_komşuluk': {'kisa_medyan': st.median(kisa_gap) if kisa_gap else None,
                    'uzun_medyan': st.median(uzun_gap) if uzun_gap else None},
    'sinif': sinif,
    'kisa_gercek': [[v, n] for v, n in gercek_kisa],
}, open('/home/z/my-project/work/v380/v391_kisa_isim_sinif.json', 'w'), ensure_ascii=False, indent=1)
print("\n→ work/v380/v391_kisa_isim_sinif.json yazıldı")
