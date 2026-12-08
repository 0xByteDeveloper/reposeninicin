#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-3 AŞAMA-2: İŞÇİ GÖVDE BORU GRAMERİ — sistematik çözümleyici.
Her ailede: EBP+1 (bayt fetch) ve EBP+4 (dword fetch) olayları çıkarılır;
her ardışık yazmaç-değer çifti işlem sınıfına ayrılır:
  not / neg / inc / dec / add-c / xor-c / ror-n / rol-n / bswap / yükle
Böylece dword borusunun çok-adımlı cebiri (basit gövdenin A1'inden
farklıysa) GRAMER olarak okunur. Bayt borusu + BL-rulo cebiri tüm
ailelerde doğrulanır. Kapanış: EBX-rulo + dispatch (son ECX).
Çıktı: v431_3b_isci_boru.json
"""
import gzip
import json
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}


def ror(v, n):
    n &= 31
    return ((v >> n) | (v << (32 - n))) & M32 if n else v


def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & M32 if n else v


def islem_sinifi(a, b):
    """a→b dönüşümünü sınıflandır."""
    if b == (~a) & M32:
        return 'not'
    if b == (-a) & M32:
        return 'neg'
    if b == (a + 1) & M32:
        return 'inc'
    if b == (a - 1) & M32:
        return 'dec'
    if a != 0 and b == (a + a) & M32:
        return 'shl1'
    c = (b - a) & M32
    if 0x100 < c < 0xF0000000 and c not in (1, M32):
        return f'add+{c:#x}'
    x = a ^ b
    if x and x != M32 and (x & (x - 1)) == 0:
        return f'xor bit{x.bit_length()-1}'
    if x and x != M32 and 0xF0000000 > x > 0xFF:
        return f'xor{x:#x}'
    for n in range(1, 32):
        if b == ror(a, n):
            return f'ror{n}'
        if b == rol(a, n):
            return f'rol{n}'
    if b == int(f'{a:08x}'[::-2].join(['', ])[0:0] or '0', 16):
        pass
    # bswap
    if b == ((a & 0xFF) << 24) | (a & 0xFF00) << 8 | (a >> 8) & 0xFF00 | (a >> 24):
        return 'bswap'
    return None


print('iz yükleniyor (v427u2)...')
satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))
print(f'{len(satirlar):,} satır')
atesler = [i for i in range(len(satirlar)) if satirlar[i][1] in ADD_SITELERI]

govdeler = []
for k in range(1, len(atesler)):
    a, b = atesler[k - 1] + 1, atesler[k] + 1
    g = satirlar[a:b]
    if g:
        govdeler.append((tuple(e for _, e, _ in g), g))
frekans = Counter(imza for imza, _ in govdeler)

# aile → örnekler
aile_ornekleri = defaultdict(list)
for imza, g in govdeler:
    aile_ornekleri[imza].append(g)

# ---- her ailede boru grameri çıkar (ilk 3 örnek üzerinden) ----
SONUC = {}
gramer_say = Counter()
basit_bayt_uyum = basit_bayt_toplam = 0
ebx_rulo_uyum = ebx_rulo_toplam = 0

for imza, ornekler in sorted(aile_ornekleri.items(),
                             key=lambda kv: -len(kv[1])):
    uz = len(imza)
    analiz = {'uzunluk': uz, 'ornek': len(ornekler),
              'giris': hex(imza[0]), 'cikis': hex(imza[-1])}
    # ilk örnek üzerinden: EBP olayları + ECX/EAX evrim dilimleri
    g = ornekler[0]
    ebp_olay = []          # (idx, artış)
    for j in range(len(g) - 1):
        d = g[j + 1][2][7] - g[j][2][7]
        if d:
            ebp_olay.append((j + 1, d))
    analiz['ebp_artislar'] = [f'+{d}' for _, d in ebp_olay]
    analiz['ebp_toplam'] = sum(d for _, d in ebp_olay)
    # dword borusu: EBP+4 anından sonraki ECX değişim zinciri (bir sonraki
    # EBP olayına kadar)
    borular = []
    for k_e, (j0, d) in enumerate(ebp_olay):
        if d != 4:
            continue
        j1 = ebp_olay[k_e + 1][0] if k_e + 1 < len(ebp_olay) else len(g)
        z = [g[j][2][2] for j in range(j0, min(j1, len(g)))]
        # değişim anları
        zincir = [z[0]]
        for v in z[1:]:
            if v != zincir[-1]:
                zincir.append(v)
        adimlar = []
        for a, b in zip(zincir, zincir[1:]):
            sinif = islem_sinifi(a, b)
            adimlar.append(sinif if sinif else f'?{a:08x}->{b:08x}')
        borular.append({'f_baslangic': hex(zincir[0]) if zincir else None,
                        'adimlar': adimlar,
                        'son': hex(zincir[-1]) if zincir else None})
    analiz['dword_borulari'] = borular
    # bayt borusu doğrulaması: EBP+1 sonrası BL-rulo AL cebiri
    for ornek in ornekler:
        bl_onceki = None
        for j in range(len(ornek) - 1):
            n1, e1, r1 = ornek[j]
            n2, e2, r2 = ornek[j + 1]
            bl1, bl2 = r1[1] & 0xFF, r2[1] & 0xFF
            if bl1 != bl2:
                # AL = ((raw^BL −1)^0x48)−1 · BL_yeni = BL ^ AL
                al = r2[0] & 0xFF
                beklenen_al = (((bl1 ^ bl2)) & 0xFF)
                basit_bayt_toplam += 1
                if al == beklenen_al:
                    basit_bayt_uyum += 1
                bl_onceki = bl2
    # EBX-rulo kapanışı: son satır öncesi EBX ^ son ECX = dispatch EBX
    for ornek in ornekler:
        if len(ornek) >= 2:
            ebx_son = ornek[-1][2][1]
            ebx_once = ornek[-2][2][1]
            ecx_son = ornek[-2][2][2]
            ebx_rulo_toplam += 1
            if ebx_son == (ebx_once ^ ecx_son) & M32:
                ebx_rulo_uyum += 1
    # gramer anahtarı: boru adım dizilerinin imzası
    gram = tuple(tuple(b['adimlar']) for b in borular)
    gramer_say[gram] += len(ornekler)
    SONUC[f'aile_{uz}_{len(ornekler)}x_{hex(imza[0])}'] = analiz

# ---- özet ----
ozet = {
    'aile_sayisi': len(SONUC),
    'govde_toplam': len(govdeler),
    'bayt_borusu_bl_rulo': {
        'uyum': basit_bayt_uyum, 'toplam': basit_bayt_toplam,
        'oransal': round(100 * basit_bayt_uyum / max(1, basit_bayt_toplam), 2)},
    'ebx_rulo_kapanis': {
        'uyum': ebx_rulo_uyum, 'toplam': ebx_rulo_toplam,
        'oransal': round(100 * ebx_rulo_uyum / max(1, ebx_rulo_toplam), 2)},
    'gramer_siniflari': [
        {'adimlar': [list(t) for t in gram], 'govde_sayisi': say}
        for gram, say in gramer_say.most_common()],
}
json.dump({'ozet': ozet, 'aileler': SONUC},
          open(f'{W}/v431_3b_isci_boru.json', 'w'), indent=1)

print(f'\nAİLE: {len(SONUC)} · GÖVDE: {len(govdeler)}')
print(f"bayt borusu BL-rulo cebiri: {basit_bayt_uyum}/{basit_bayt_toplam}")
print(f"EBX-rulo kapanışı: {ebx_rulo_uyum}/{ebx_rulo_toplam}")
print(f'\nGRAMER SINIFLARI (ilk 8):')
for gram, say in gramer_say.most_common(8):
    print(f'  {say:3} gövde · boru sayısı {len(gram)}')
    for i, t in enumerate(gram[:4]):
        print(f'    boru{i}: {" → ".join(t[:9])}')
print('\n→ v431_3b_isci_boru.json')
