#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V390-2: REZERV BÖLGE SINIFLAMASI — ana rezervin dword-yapısı × 2.360 site
yoğunluk haritası → "payload mahallesi"nin ince haritası.

V390 önerisi madde 2:
  A) .retard1 4KB blok ızgarası: site yoğunluğu (toplam / hiç-yürütülmemiş /
     yürütülmüş) + load-adayı yoğunluğu + bayt entropisi + sıfır/dolgu oranı
  B) ana rezerv (0x10782736-0x10b43a18, 3.845 KB) dword-yapısı:
     - düzenli ±4 ilerlemeli diziler (d[i+1]-d[i] = ±4 koşusu — ofset/gösterici tabloları)
     - .retard1-aralığı gösterici koşuları (dword değeri geçerli VA)
     - bilinen akış bölgeleriyle (el-sıkışma 0x10615b63, fail-path 0x10b87f42)
       karşılaştırmalı istatistik — "akış-adayı" imzası
  C) blok sınıflaması: handler-havuzu / akış-adayı / tablo / dolgu
     → ana rezervin iç yapısı: payload kodu ile akışının ayrışımı

Çıktı: work/v380/v390_rezerv_sinif.json
"""
import json, math, re, struct
from collections import Counter, defaultdict
import pefile

WORK = '/home/z/my-project/work'
BASE = 0x10000000
DOSYA = f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll'
DUMP = open(f'{WORK}/v378/sing_runtime_dump.bin', 'rb').read()
_pe = pefile.PE(DOSYA)
R1_VA = next(s.VirtualAddress for s in _pe.sections
             if s.Name.decode().rstrip('\0') == '.retard1')
R1_LO, R1_HI = BASE + R1_VA, BASE + 0xC00000

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


site_tablo = json.load(open(f'{WORK}/v380/v389_site_boru.json'))['tablo']
rezerv_json = json.load(open(f'{WORK}/v380/v389_statik_devirt.json'))
bolgeler = [(int(b[0], 16), int(b[1], 16)) for b in
            rezerv_json['yapisal_rezerv']['hic_okunmayan_bolge_4kb']]
bolgeler.sort(key=lambda b: -(b[1] - b[0]))
ANA = bolgeler[0]
R(f'A) REZERV BÖLGELERİ: {len(bolgeler)} · ANA REZERV: 0x{ANA[0]:08x}-0x{ANA[1]:08x} '
  f'({(ANA[1]-ANA[0])/1024:,.0f} KB)')

# ---------- A) 4KB blok ızgarası ----------
BLOK = 4096
n_blok = (R1_HI - R1_LO) // BLOK


def blok_no(va):
    return (va - R1_LO) // BLOK


site_blok = Counter()
hic_blok = Counter()
for v in site_tablo.values():
    a = int(v['load_eip'], 16)
    b = blok_no(a)
    site_blok[b] += 1
    if not v['dinamik_goruldu']:
        hic_blok[b] += 1

# img-okuma kapsamı (veri-okunmuş bayt oranı per blok)
img_all = json.load(open(f'{WORK}/v378/v378m_img_okuma.json'))
okunan_blok = Counter()
for insn, adr, boy, deger in img_all:
    a = int(adr, 16)
    if R1_LO <= a < R1_HI:
        okunan_blok[blok_no(a)] += 1

# entropi + dolgu oranı per blok
def entropi(b):
    if not b:
        return 0.0
    c = Counter(b)
    n = len(b)
    return -sum((v / n) * math.log2(v / n) for v in c.values())


blok_istat = []
for i in range(n_blok):
    veri = DUMP[R1_VA + i * BLOK:R1_VA + (i + 1) * BLOK]
    if not veri:
        break
    ent = entropi(veri)
    sifir = veri.count(0) / len(veri)
    blok_istat.append({'blok': i, 'va': hex(R1_LO + i * BLOK),
                       'site': site_blok.get(i, 0), 'hic': hic_blok.get(i, 0),
                       'okuma': okunan_blok.get(i, 0),
                       'entropi': round(ent, 3), 'sifir_oran': round(sifir, 3)})

# ---------- B) ana rezervin dword-yapısı ----------
R('')
R('B) ANA REZERV DWORD-YAPISI')
ana = DUMP[ANA[0] - BASE:ANA[1] - BASE]
n_dw = len(ana) // 4
dws = struct.unpack(f'<{n_dw}I', ana[:n_dw * 4])

# ±4 ilerlemeli koşular
kosular, cur = [], None
for i in range(n_dw - 1):
    f = dws[i + 1] - dws[i]
    if f in (4, -4):
        if cur and cur['yön'] == f:
            cur['uzunluk'] += 1
        else:
            if cur and cur['uzunluk'] >= 4:
                kosular.append(cur)
            cur = {'baş': i, 'yön': f, 'uzunluk': 2}
    else:
        if cur and cur['uzunluk'] >= 4:
            kosular.append(cur)
        cur = None
if cur and cur['uzunluk'] >= 4:
    kosular.append(cur)
uzun_dort = [k for k in kosular if k['uzunluk'] >= 8]
R(f'   dword sayısı: {n_dw:,} · ±4 ilerlemeli koşu (≥4): {len(kosular)} · '
  f'(≥8): {len(uzun_dort)} · en uzun: {max((k["uzunluk"] for k in kosular), default=0)}')
for k in sorted(kosular, key=lambda x: -x['uzunluk'])[:6]:
    R(f'     koşu @0x{ANA[0]+k["baş"]*4:08x} yön {"+" if k["yön"]>0 else "-"}4 · '
      f'uzunluk {k["uzunluk"]} · değer 0x{dws[k["baş"]]:08x}')

# .retard1-aralığı gösterici koşuları (≥8 ardışık dword geçerli VA)
PTR_LO, PTR_HI = 0x10500000, 0x10C00000
ptr_kosu, cur2 = [], None
for i, d in enumerate(dws):
    if PTR_LO <= d < PTR_HI:
        if cur2 is None:
            cur2 = [i, 1]
        else:
            cur2[1] += 1
    else:
        if cur2 and cur2[1] >= 8:
            ptr_kosu.append(tuple(cur2))
        cur2 = None
if cur2 and cur2[1] >= 8:
    ptr_kosu.append(tuple(cur2))
R(f'   .retard1-VA gösterici koşusu (≥8): {len(ptr_kosu)} · en uzun '
  f'{max((k[1] for k in ptr_kosu), default=0)}')
for k in sorted(ptr_kosu, key=lambda x: -x[1])[:6]:
    R(f'     gösterici tablosu @0x{ANA[0]+k[0]*4:08x} · {k[1]} giriş · '
      f'ilk değer 0x{dws[k[0]]:08x}')

# bilinen akış bölgeleri (imza için): el-sıkışma + fail-path akışı
def imza(lo, hi, et):
    v = DUMP[lo - BASE:hi - BASE]
    nd = len(v) // 4
    dd = struct.unpack(f'<{nd}I', v[:nd * 4])
    kucuk = sum(1 for d in dd if d < 0x10000) / nd
    return {'ad': et, 'entropi': round(entropi(v), 3),
            'kucuk_dword_oran': round(kucuk, 3),
            'sifir_oran': round(v.count(0) / len(v), 3)}


R('   akış-imzaları (yerleşik doğruluk):')
akis_imzalari = [imza(0x10615b63, 0x10615b63 + 4096, 'el-sıkışma-akışı'),
                 imza(0x10b87f42, 0x10b87f42 + 4096, 'failpath-akışı')]
for im in akis_imzalari:
    R(f'     {im["ad"]}: entropi {im["entropi"]} · küçük-dword {im["kucuk_dword_oran"]} '
      f'· sıfır {im["sifir_oran"]}')

# ---------- C) blok sınıflaması (ana rezerv + tümü) ----------
R('')
R('C) BLOK SINIFLAMASI')


def siniflandir(b):
    """b: blok_istat kaydı → sınıf."""
    if b['site'] >= 4:
        return 'handler-havuzu' if b['hic'] > 0 else 'handler-etkin'
    if b['sifir_oran'] > 0.6:
        return 'dolgu'
    va0 = R1_LO + b['blok'] * BLOK
    if ANA[0] <= va0 < ANA[1]:
        i0 = (va0 - ANA[0]) // 4
        parca = dws[i0:i0 + 1024]
        dort = sum(1 for j in range(len(parca) - 1)
                   if parca[j + 1] - parca[j] in (4, -4))
        ptr = sum(1 for d in parca if PTR_LO <= d < PTR_HI)
        if ptr >= 64:
            return 'gösterici-tablosu'
        if dort >= 48:
            return '±4-dizi'
    if b['entropi'] >= 7.0:
        return 'akış-adayı' if b['site'] <= 1 else 'karışık'
    return 'belirsiz'


sinif_say = Counter()
ana_sinif = Counter()
for b in blok_istat:
    s = siniflandir(b)
    b['sinif'] = s
    sinif_say[s] += 1
    if ANA[0] <= int(b['va'], 16) < ANA[1]:
        ana_sinif[s] += 1
R(f'   tüm .retard1 ({len(blok_istat)} blok): {dict(sinif_say)}')
R(f'   ANA REZERV içi ({sum(ana_sinif.values())} blok): {dict(ana_sinif)}')

# ana rezervde sınıfların adres aralıkları (bölgesel harita)
ana_bloklar = [b for b in blok_istat if ANA[0] <= int(b['va'], 16) < ANA[1]]
bolgesel = []
for s in ('handler-havuzu', 'akış-adayı', 'gösterici-tablosu', '±4-dizi', 'dolgu'):
    grup = [b for b in ana_bloklar if b['sinif'] == s]
    if grup:
        bolgesel.append((s, len(grup), grup[0]['va'], grup[-1]['va']))
for s, n, lo, hi in bolgesel:
    R(f'     {s:18s}: {n:4d} blok · {lo} - {hi}')

# handler-havuzu kümeleri (bitişik blok grupları)
def kumeler(s):
    grup = sorted(b['blok'] for b in ana_bloklar if b['sinif'] == s)
    out, cur = [], None
    for g in grup:
        if cur and g == cur[1] + 1:
            cur[1] = g
        else:
            if cur:
                out.append(cur)
            cur = [g, g]
    if cur:
        out.append(cur)
    return out


for s in ('handler-havuzu', 'akış-adayı'):
    ks = kumeler(s)
    buyuk = sorted(ks, key=lambda k: -(k[1] - k[0]))[:8]
    R(f'   {s} kümeleri: {len(ks)} · en büyükler: ' +
      ', '.join(f'0x{R1_LO+k[0]*BLOK:08x}-0x{R1_LO+(k[1]+1)*BLOK:08x}'
                f'({(k[1]-k[0]+1)*4}KB)' for k in buyuk[:5]))

# akış-adayı imza benzerliği (bilinen akışlarla)
adaylar = [b for b in ana_bloklar if b['sinif'] == 'akış-adayı']
if adaylar:
    ort_ent = sum(b['entropi'] for b in adaylar) / len(adaylar)
    R(f'   akış-adayı blokların ortalama entropisi: {ort_ent:.3f} '
      f'(bilinen akışlar: {[i["entropi"] for i in akis_imzalari]})')

# rezerv başına hiç-yürütülmemiş site dağılımı
rezerv_site_dagilimi = []
for lo, hi in bolgeler:
    n = sum(1 for v in site_tablo.values()
            if not v['dinamik_goruldu'] and lo <= int(v['load_eip'], 16) < hi)
    if n:
        rezerv_site_dagilimi.append([hex(lo), hex(hi), (hi - lo) // 1024, n])
rezerv_site_dagilimi.sort(key=lambda x: -x[3])
R('')
R('   rezerv başına hiç-yürütülmemiş site (ilk 10):')
for d in rezerv_site_dagilimi[:10]:
    R(f'     {d[0]}-{d[1]} ({d[2]}KB): {d[3]} site')
R(f'   rezerv içi toplam: {sum(d[3] for d in rezerv_site_dagilimi)} · '
  f'rezerv dışı: {2360 - sum(d[3] for d in rezerv_site_dagilimi)}')

# ---------- kayıt ----------
SONUC = {
    'rezerv_bolgeleri': [[hex(a), hex(b), b - a] for a, b in bolgeler[:15]],
    'ana_rezerv': {'bas': hex(ANA[0]), 'son': hex(ANA[1])},
    'dword_yapi': {'dword': n_dw, 'pm4_kosu': len(kosular),
                   'pm4_uzun_kosu': len(uzun_dort),
                   'en_uzun_pm4': max((k['uzunluk'] for k in kosular), default=0),
                   'pm4_ornekler': [[hex(ANA[0] + k['baş'] * 4), k['yön'], k['uzunluk'],
                                     hex(dws[k['baş']])] for k in
                                    sorted(kosular, key=lambda x: -x['uzunluk'])[:12]],
                   'gosterici_kosu': [[hex(ANA[0] + k[0] * 4), k[1], hex(dws[k[0]])]
                                      for k in sorted(ptr_kosu, key=lambda x: -x[1])[:12]]},
    'akis_imzalari': akis_imzalari,
    'blok_sinif_tumu': dict(sinif_say),
    'blok_sinif_ana': dict(ana_sinif),
    'ana_bolgesel': [[s, n, lo, hi] for s, n, lo, hi in bolgesel],
    'handler_kumeleri': [[hex(R1_LO + k[0] * BLOK), hex(R1_LO + (k[1] + 1) * BLOK)]
                         for k in sorted(kumeler('handler-havuzu'),
                                         key=lambda k: -(k[1] - k[0]))[:20]],
    'akis_aday_kumeleri': [[hex(R1_LO + k[0] * BLOK), hex(R1_LO + (k[1] + 1) * BLOK)]
                           for k in sorted(kumeler('akış-adayı'),
                                           key=lambda k: -(k[1] - k[0]))[:20]],
    'rezerv_site_dagilimi': rezerv_site_dagilimi,
    'rapor': RAP}
json.dump(SONUC, open(f'{WORK}/v380/v390_rezerv_sinif.json', 'w'),
          indent=1, ensure_ascii=False)
# blok ızgarası da (makine-okunur ince harita)
json.dump(blok_istat, open(f'{WORK}/v380/v390_blok_izgara.json', 'w'))
R('')
R('→ work/v380/v390_rezerv_sinif.json · v390_blok_izgara.json')
