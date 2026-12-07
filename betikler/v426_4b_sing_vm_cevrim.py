#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-4b: SING VM-PROGRAM HARİTASI — RAFİNE ÇEVRİM ÇIKARIMI.
4a bulgusu: 5-gram gövde (0x1077bdab…) 25 kez · tur aralığı {21: 12,
400: 5, 490: 4, 525: 2} → GERÇEK döngü gövdesi ~21 dispatch uzunlukta.
Bu tur:
  1. 21-aralıklı tur pencerelerini hizala → çoğunluk-oyu gövde şablonu
     (pozisyon-bazlı istikrar = koşullu dispatch noktaları).
  2. Uzun aralıklardaki sapma segmentleri → dış-çevrim (outer loop) yapısı:
     aynı sapma mı tekrar ediyor?
  3. Diğer 2-gram aileleri (0x10ad7031→0x10536807, 0x1058af2a→…) 21-gövdesinin
     neresine düşüyor? (alt-motif mi, ayrı döngü mü?)
  4. VM-program yorumu: iç çevrim ×12 → dış gövde ~400-525 → tekrar.
Çıktı: v426_4b_sing_vm_cevrim_refine.json
"""
import json
import struct
import time
from collections import Counter, defaultdict

import capstone

W = '/home/z/my-project/work/v393'
t0 = time.time()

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


def bolum_bul(off):
    for ad, va, vsz, rsz, rp in BOL:
        if va <= off < va + max(vsz, rsz):
            return ad
    return '?'


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)


def ilk_talimat(va):
    off = va - 0x10000000
    ad = bolum_bul(off)
    for b in BOL:
        if b[0] == ad:
            _, va0, vsz, rsz, rp = b
            d = off - va0
            if 0 <= d < rsz:
                try:
                    i1 = next(md.disasm(D[rp + d:rp + d + 16], va))
                    return f'{i1.mnemonic} {i1.op_str}'.strip()
                except StopIteration:
                    return None
    return None


yy = json.load(open(f'{W}/v421s5_olay_yazma.json'))
akis = sorted((int(e[0]), int(e[3], 16), int(e[4], 16)) for e in yy
              if int(e[1], 16) == 0x2f6de8)
img = [(n, v, y) for n, v, y in akis if 0x10000000 <= v < 0x11000000]
dizi = [v for _, v, _ in img]
N = len(dizi)
print(f'imaj-içi dispatch: {N:,}')

GOVDE = [0x1077bdab, 0x10758a52, 0x10519296, 0x105c7477, 0x10566b43]
m = tuple(GOVDE)
konumlar = [i for i in range(N - len(m) + 1) if tuple(dizi[i:i + len(m)]) == m]
araliklar = [konumlar[i + 1] - konumlar[i] for i in range(len(konumlar) - 1)]
print(f'gövde konumları: {len(konumlar)} · aralıklar: {Counter(araliklar).most_common(6)}')

SONUC = {'girdi': f'v421s5 · imaj-içi {N:,} dispatch'}

# ---- 1) 21-aralıklı turlar → pencere hizalama (başlangıç = tur başı) ----
# tur başlangıcı: her gövde konumundan 21-olay geriye değil — önce 21'lik
# pencereyi gövde etrafından kes: [konum-8, konum+13) gibi sabit hizalama.
# En temiz: ardışık konum çiftleri arası 21 olan segmentler arasındaki
# diziyi AL (gövde konumu k_i'den k_{i+1}'e kadar olan 21 olay).
turlar = []
for i in range(len(konumlar) - 1):
    if konumlar[i + 1] - konumlar[i] == 21:
        turlar.append(dizi[konumlar[i]:konumlar[i + 1]])
print(f"\n1) 21-olaylık tam turlar: {len(turlar)}")
if turlar:
    L = 21
    sablon, istikrar = [], []
    for p in range(L):
        c = Counter(t[p] for t in turlar)
        (en, adet), = c.most_common(1)
        sablon.append(en)
        istikrar.append(round(adet / len(turlar), 3))
    print('   çoğunluk şablonu (pozisyon: hedef ×oy-oranı):')
    for p, (h, s) in enumerate(zip(sablon, istikrar)):
        print(f'    {p:2d}. {h:#x} ({s})')
    tam_uyum = sum(1 for t in turlar if t == sablon)
    print(f'   şablona TAM uyan tur: {tam_uyum}/{len(turlar)}')
    SONUC['ic_cevrim'] = {
        'uzunluk': L, 'tur_sayisi': len(turlar),
        'sablon': [hex(x) for x in sablon],
        'pozisyon_istikrari': istikrar,
        'sablona_tam_uyan': tam_uyum,
        'harita': [{'sira': p, 'hedef': hex(h), 'bolum': bolum_bul(h - 0x10000000),
                    'ilk_talimat': ilk_talimat(h), 'istikrar': istikrar[p]}
                   for p, h in enumerate(sablon)]}

# ---- 2) uzun aralıklardaki sapma segmentleri ----
sapma_segmentleri = []
for i in range(len(konumlar) - 1):
    ar = konumlar[i + 1] - konumlar[i]
    if ar > 21:
        seg = tuple(dizi[konumlar[i] + 5:konumlar[i + 1]])  # gövde sonrası
        sapma_segmentleri.append((ar, seg))
print(f"\n2) SAPMA SEGMENTLERİ: {len(sapma_segmentleri)} · uzunluklar: "
      f'{[a for a, _ in sapma_segmentleri]}')
seg_sayac = Counter(seg for _, seg in sapma_segmentleri)
print(f'   birebir aynı segment: {seg_sayac.most_common(2)[0][1] if seg_sayac else 0}'
      f'/{len(sapma_segmentleri)}')
# segment içindeki hedef dağılımı (dış gövde menüsü)
dis_menu = Counter()
for _, seg in sapma_segmentleri:
    dis_menu.update(seg)
print(f'   dış-gövde menüsü: {len(dis_menu)} benzersiz · en çok: '
      f'{[(hex(v), c) for v, c in dis_menu.most_common(6)]}')
# dış segmentlerde 2-gram tekrarı (dış gövdenin kendi iç yapısı)
dis_2gram = Counter()
for _, seg in sapma_segmentleri:
    dis_2gram.update(tuple(seg[i:i + 2]) for i in range(len(seg) - 1))
SONUC['dis_cevrim'] = {
    'segment': len(sapma_segmentleri),
    'uzunluklar': [a for a, _ in sapma_segmentleri],
    'birebir_ayni': seg_sayac.most_common(1)[0][1] if seg_sayac else 0,
    'menu': [(hex(v), c) for v, c in dis_menu.most_common(15)],
    'en_cok_2gram': [[list(hex(x) for x in g), c]
                     for g, c in dis_2gram.most_common(8)]}

# ---- 3) diğer 2-gram ailelerinin konumu ----
diger = {
    'aile_ad7031': [0x10ad7031, 0x10536807],
    'aile_58af2a': [0x1058af2a, 0x1057cb56, 0x10b36c5f],
    'aile_603d65': [0x10603d65, 0x1077bdab],
}
bilgi = {}
for ad, g in diger.items():
    mg = tuple(g)
    ks = [i for i in range(N - len(mg) + 1) if tuple(dizi[i:i + len(mg)]) == mg]
    # iç-çevrim şablonunda mı?
    ic = []
    if turlar and ks:
        ic_sablon = tuple(sablon) if turlar else ()
        for k in ks:
            # k, sablon penceresinin içinde mi? (yakınlık: aynı 21'lik turda)
            ic.append(any(t_start <= k < t_start + 21
                          for t_start in
                          [konumlar[i] for i in range(len(konumlar) - 1)
                           if konumlar[i + 1] - konumlar[i] == 21]))
    bilgi[ad] = {'tekrar': len(ks),
                 'ilk_konum': ks[0] if ks else None,
                 'ic_cevrimde_orani': round(sum(ic) / len(ic), 2) if ic else None}
    print(f"3) {ad}: {len(ks)} tekrar · iç-çevrimde {bilgi[ad]['ic_cevrimde_orani']}")
SONUC['diger_aileler'] = bilgi

# ---- 4) yorum ----
if turlar:
    degisken_poz = [p for p, s in enumerate(istikrar) if s < 1.0]
    SONUC['yorum'] = {
        'ic_cevrim_uzunlugu': 21,
        'tur_sayisi': len(turlar),
        'sabit_pozisyon': 21 - len(degisken_poz),
        'degisken_pozisyonlar': degisken_poz,
        'dis_yapi': 'iç çevrim ×~12 tur → ~400-525 olaylık dış gövde → tekrar',
        'fetch_talimati': 'movzx edx, byte ptr [ebp] — tüm .UzA2 girişleri '
                          'bytecode fetch ile başlıyor (VM talimat çekme)',
    }
    print(f"4) YORUM: iç çevrim 21 handler · {len(turlar)} tur · değişken "
          f"pozisyonlar {degisken_poz} · fetch=movzx edx,[ebp]")

json.dump(SONUC, open(f'{W}/v426_4b_sing_vm_cevrim_refine.json', 'w'), indent=1)
print(f'\n→ v426_4b_sing_vm_cevrim_refine.json ({time.time()-t0:.0f} sn)')
