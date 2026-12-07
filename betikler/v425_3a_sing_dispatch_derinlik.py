#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V425-3a: SING 662-AİLE DİSPATCH DERİNLİĞİ — yazıcı-hedef grafiği.
V423-4a/4b (Y348): 0x2f6de8 = VM dispatch değişkeni; 589 yazıcı EIP,
662 .UzA2 kod-girişi hedef. Bu tur DERİNLİK:
  1. Baş sitelerin hedef çeşitliliği (0x1053b70b: 945 koşu, 70 hedef türü?)
  2. Uzmanlaşma: tek-hedef yazıcılar (saf röle) vs çok-hedef (gerçek dispatch)
  3. Dispatch zinciri: ardışık olaylarda yazıcı_{i+1}, hedef_i'nin BLOĞUNDA
     mı? (VM blok-yürütme grafiği — blok → blok geçiş matrisi)
  4. Sıcak hedefler (en çok yazılan .UzA2 giriş adresleri)
  5. rdtsc-hedeflere kim dispatch ediyor (2 anti-debug bloğu)
Girdi: v421s5_olay_yazma.json (60k yığın-yazma, pencere #139.66M-#140.34M)
       + SING UNPACKED imajı (bölüm eşlemesi)
Çıktı: v425_3a_sing_dispatch_derinlik.json
"""
import json
import struct
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()

# ---- SING imajı (bölüm eşlemesi — 4a ile aynı) ----
D = open('/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    ad = D[o:o + 8].rstrip(b'\x00').decode('ascii', 'replace')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((ad, va, vsz, rsz, rp))


def bolum_bul(va_):
    for ad, va, vsz, rsz, rp in BOL:
        if va <= va_ < va + max(vsz, rsz):
            return ad
    return '?'


# ---- dispatch akışı ----
yy = json.load(open(f'{W}/v421s5_olay_yazma.json'))
akis = [(int(e[0]), int(e[3], 16), int(e[4], 16)) for e in yy
        if int(e[1], 16) == 0x2f6de8]
akis.sort(key=lambda x: x[0])
print(f'dispatch yazması: {len(akis):,} · pencere #{akis[0][0]:,}-#{akis[-1][0]:,}')

img = [(n, v, y) for n, v, y in akis if 0x10000000 <= v < 0x11000000]
kucuk = [(n, v, y) for n, v, y in akis if v < 0x10000000]
diger = [(n, v, y) for n, v, y in akis if v >= 0x11000000]
print(f'imaj-içi: {len(img):,} · küçük: {len(kucuk):,} · diğer: {len(diger):,}')

SONUC = {'pencere': [akis[0][0], akis[-1][0]], 'olay': len(akis),
         'hedef_sinif': {'imaj': len(img), 'kucuk': len(kucuk),
                         'diger': len(diger)}}

# ---- 1) baş site hedef çeşitliliği ----
yazici_hedef = defaultdict(Counter)      # yazıcı → hedef sayacı
for n, v, y in akis:
    yazici_hedef[y][v] += 1
site_ozet = []
for y, hedefler in sorted(yazici_hedef.items(), key=lambda kv: -sum(kv[1].values()))[:12]:
    toplam = sum(hedefler.values())
    img_h = [v for v in hedefler if 0x10000000 <= v < 0x11000000]
    site_ozet.append({
        'yazici': hex(y), 'bolum': bolum_bul(y - 0x10000000), 'toplam': toplam,
        'benzersiz_hedef': len(hedefler),
        'imaj_hedef_orani': round(len(img_h) / len(hedefler), 3),
        'en_cok': [(hex(v), c) for v, c in hedefler.most_common(5)]})
print('\n1) BAŞ SİTELER (hedef çeşitliliği):')
for s in site_ozet[:8]:
    print(f"  {s['yazici']} [{s['bolum']}]: {s['toplam']} yazma · "
          f"{s['benzersiz_hedef']} benzersiz hedef · img-oranı {s['imaj_hedef_orani']}")
    print(f"     en çok: {s['en_cok'][:3]}")
SONUC['bas_siteler'] = site_ozet

# ---- 2) uzmanlaşma: tek-hedef vs çok-hedef ----
tek = sum(1 for h in yazici_hedef.values() if len(h) == 1)
cok = len(yazici_hedef) - tek
tek_toplam = sum(sum(h.values()) for h in yazici_hedef.values() if len(h) == 1)
dag = Counter(len(h) for h in yazici_hedef.values())
SONUC['uzmanlasma'] = {
    'tek_hedef_yazici': tek, 'cok_hedef_yazici': cok,
    'tek_hedef_olay': tek_toplam,
    'benzersiz_sayisi_dagilimi': dict(sorted(dag.items()))}
print(f"\n2) UZMANLAŞMA: tek-hedef yazıcı {tek} ({tek_toplam:,} olay) · "
      f"çok-hedef {cok} · çeşitlilik dağılımı {dict(sorted(dag.items())[:8])}…")

# tek-hedef yazıcıların hedefleri KİME? (röle ağı)
role_hedef = Counter()
for y, h in yazici_hedef.items():
    if len(h) == 1:
        role_hedef[next(iter(h))] += 1
SONUC['role_hedef_merkezi'] = [(hex(v), c) for v, c in role_hedef.most_common(8)]
print(f"   röle merkezleri (tek-hedef yazıcıların ortak hedefleri): "
      f"{SONUC['role_hedef_merkezi'][:4]}")

# ---- 3) dispatch zinciri: yazıcı_{i+1} hedef_i bloğunda mı? ----
zincir_icinde = 0
zincir_disinda = 0
gecis = Counter()                        # (hedef_i bölümü) → sonraki yazıcı bölümü
blok_uzaklik = []
for i in range(len(img) - 1):
    n_i, hedef_i, _ = img[i]
    n_sonraki, _, y_sonraki = img[i + 1]
    # sonraki yazıcı, hedef_i'den sonra AYNI blokta mı? (yakınlık: ≤512 bayt)
    if hedef_i <= y_sonraki < hedef_i + 512:
        zincir_icinde += 1
        blok_uzaklik.append(y_sonraki - hedef_i)
        gecis[(bolum_bul(hedef_i - 0x10000000),
               bolum_bul(y_sonraki - 0x10000000))] += 1
    else:
        zincir_disinda += 1
oran = zincir_icinde / max(1, zincir_icinde + zincir_disinda)
medyan_uzaklik = sorted(blok_uzaklik)[len(blok_uzaklik) // 2] if blok_uzaklik else None
SONUC['dispatch_zinciri'] = {
    'imaj_cifti': len(img) - 1, 'blok_icinde': zincir_icinde,
    'blok_disinda': zincir_disinda, 'oran': round(oran, 4),
    'medyan_uzaklik': medyan_uzaklik,
    'bolum_gecisleri': {f'{a}→{b}': c for (a, b), c in gecis.most_common(10)}}
print(f"\n3) DİSPATCH ZİNCİRİ: ardışık imaj-hedef çifti {len(img)-1:,} · "
      f"yazıcı_{{i+1}} hedef_i bloğunda: {zincir_icinde:,} ({oran:.1%}) · "
      f"medyan uzaklık {medyan_uzaklik}")

# ---- 4) sıcak hedefler ----
sicak = Counter(v for _, v, _ in img)
sicak_ozet = []
for v, c in sicak.most_common(15):
    sicak_ozet.append({'hedef': hex(v), 'bolum': bolum_bul(v - 0x10000000),
                       'yazma': c, 'yazici_cesidi': len({y for _, vv, y in img if vv == v})})
SONUC['sicak_hedefler'] = sicak_ozet
print('\n4) SICAK HEDEFLER (en çok dispatch edilen .UzA2 girişleri):')
for s in sicak_ozet[:8]:
    print(f"  {s['hedef']} [{s['bolum']}]: {s['yazma']} kez · "
          f"{s['yazici_cesidi']} farklı yazıcıdan")

# ---- 5) rdtsc hedefleri (2 blok — 4b ilk-talimat dağılımı) ----
# 4b: ilk talimat dağılımında 2 hedef rdtsc ile başlıyor — statik taraftan bul
md = None
try:
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
except Exception:
    pass
rdtsc_hedefler = []
if md:
    for v in sicak:
        off = v - 0x10000000
        ad = bolum_bul(off)
        for b in BOL:
            if b[0] == ad:
                _, va, vsz, rsz, rp = b
                if off - va < rsz:
                    kod = D[rp + (off - va):rp + (off - va) + 8]
                    try:
                        i1 = next(md.disasm(kod, v))
                        if i1.mnemonic == 'rdtsc':
                            yazanlar = Counter(y for _, vv, y in img if vv == v)
                            rdtsc_hedefler.append({
                                'hedef': hex(v), 'yazma': sicak[v],
                                'yazanlar': [(hex(y), c) for y, c in yazanlar.most_common(4)]})
                    except StopIteration:
                        pass
                break
SONUC['rdtsc_hedefler'] = rdtsc_hedefler
print(f"\n5) RDTSC HEDEFLERİ: {len(rdtsc_hedefler)}")
for r in rdtsc_hedefler:
    print(f"  {r['hedef']}: {r['yazma']} kez · yazanlar {r['yazanlar'][:3]}")

# ---- 6) blok-yürütme grafi istatistiği (hedef dizisi tekrar yapısı) ----
hedef_dizisi = [v for _, v, _ in img]
# en sık tekrarlayan hedef ardışıklıları (2-gram, 3-gram)
for n_gram in (2, 3):
    ng = Counter(tuple(hedef_dizisi[i:i + n_gram]) for i in range(len(hedef_dizisi) - n_gram + 1))
    SONUC[f'ngram{n_gram}'] = [[list(hex(x) for x in t), c] for t, c in ng.most_common(6)]
print(f"\n6) 2-gram en çok: {SONUC['gram2'][:3] if 'gram2' in SONUC else SONUC['ngram2'][:3]}")

json.dump(SONUC, open(f'{W}/v425_3a_sing_dispatch_derinlik.json', 'w'), indent=1)
print(f'\n→ v425_3a_sing_dispatch_derinlik.json ({time.time()-t0:.0f} sn)')
