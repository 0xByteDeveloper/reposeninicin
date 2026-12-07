#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-4a: SING 0x2f6de8 İŞARETÇİ-LİSTESSEMANTİĞİ — statik çapraz doğrulama.

V422-4b bulgusu: üretim penceresi (#139.66M-141.31M) 0x2f6de8 yuvasına
10.135 yazma · 683 benzersiz değer (662 imaj-içi işaretçi, 21 imaj-dışı)
· medyan 53 talimat aralık. V423 sorusu: 662 işaretçinin LİSTESİ nedir?
(korunan fonksiyon tablosu mu? veri yapısı mı? sıralı tarama mı?)

Statik çapraz doğrulama (Singularity_final.UNPACKED.dll):
  1) 662 işaretçinin bölüm-eşlemesi + hedef İÇERİK sınıflandırması
     (sıfır / ASCII / yüksek-entropi / işaretçi-olan-işaretçi)
  2) LİSTE KENDİSİ statik tablo mu? — imajda ardışık ≥8 DWORD'u hep
     662'lik kümede olan bloklar aranır (taban + uzunluk + bölüm)
  3) gezinme DÜZENİ: ilk-ziyaret sırası adres sırasımla korele mi
     (ardışık tarama) değil mi (kovalama/zincir)? çevrim sayısı?
  4) yazma-konak EIP envanteri (motor) + küçük-değer alt-akışı ayrımı
  5) imaj-dışı 21 değer sınıflandırması
"""
import json
import struct
from collections import Counter

W = '/home/z/my-project/work/v393'

# ---- SING imajı (statik) ----
D = open(f'{W}/../binaries/Singularity_final.UNPACKED.dll'.replace('/v393/../', '/'), 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    ad = D[o:o + 8].rstrip(b'\x00').decode('ascii', 'replace')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((ad, va, vsz, rsz, rp))
print('bölümler:', [(b[0], hex(b[1]), b[2]) for b in BOL])


def bolum_bul(va_):
    for ad, va, vsz, rsz, rp in BOL:
        if va <= va_ < va + max(vsz, rsz):
            return ad, (va_ - va), (va_ - va < rsz)
    return None, None, None


def oku(va_, n):
    ad, off, _ = bolum_bul(va_)
    if ad is None:
        return None
    _, va, vsz, rsz, rp = next(b for b in BOL if b[0] == ad)
    if off + n <= rsz:
        return D[rp + off:rp + off + n]
    return None


# ---- 0x2f6de8 akışı ----
yy = json.load(open(f'{W}/v421s5_olay_yazma.json'))
akis = [(e[0], int(e[3], 16), int(e[4], 16)) for e in yy
        if int(e[1], 16) == 0x2f6de8]
print(f'0x2f6de8 yazma: {len(akis):,} · pencere '
      f'#{akis[0][0]:,}-#{akis[-1][0]:,}')

img_isaretci = [v for _, v, _ in akis if 0x10000000 <= v < 0x11000000]
kucuk = [v for _, v, _ in akis if v < 0x10000000]
diger = [v for _, v, _ in akis if v >= 0x11000000]
benzersiz_img = sorted(set(img_isaretci))
print(f'imaj-içi işaretçi yazması: {len(img_isaretci):,} · benzersiz '
      f'{len(benzersiz_img)} · küçük değer: {len(kucuk):,} · diğer: '
      f'{len(diger):,}')

# ---- 1) bölüm eşlemesi + içerik sınıflandırma ----
bolum_dagilim = Counter()
iceric_sinif = Counter()
ornek_icerik = {}
for v in benzersiz_img:
    ad, off, ham_var = bolum_bul(v - 0x10000000)
    bolum_dagilim[(ad, ham_var)] += 1
    veri = oku(v - 0x10000000, 16)
    if veri is None:
        iceric_sinif['okunamıyor'] += 1
        continue
    if all(b == 0 for b in veri):
        sinif = 'sıfır'
    elif all(32 <= b < 127 or b in (0, 10, 13) for b in veri):
        sinif = 'ascii'
    elif veri[:4] and 0x10000000 <= struct.unpack('<I', veri[:4])[0] < 0x11000000:
        sinif = 'işaretçi'
    else:
        sinif = 'ikili'
    iceric_sinif[sinif] += 1
    if sinif not in ornek_icerik:
        ornek_icerik[sinif] = (hex(v), veri[:16].hex())
print(f'\n1) bölüm dağılımı: {dict(bolum_dagilim)}')
print(f'   içerik sınıfı: {dict(iceric_sinif)}')
print(f'   örnekler: {ornek_icerik}')

# ---- 2) LİSTE statik tablo mu? (ardışık ≥8 DWORD küme-üyesi bloğu) ----
kume = set(benzersiz_img)
DWords = struct.unpack('<%dI' % (len(D) // 4), D[:len(D) // 4 * 4])
bloklar = []
i = 0
while i < len(DWords):
    if DWords[i] in kume:
        j = i
        while j < len(DWords) and DWords[j] in kume:
            j += 1
        if j - i >= 8:
            # dosya-ofset → VA
            va_blok = None
            for ad, va, vsz, rsz, rp in BOL:
                if rp <= i * 4 < rp + rsz:
                    va_blok = 0x10000000 + va + (i * 4 - rp)
                    break
            bloklar.append({'uzunluk': j - i, 'dosya_ofset': i * 4,
                            'va': hex(va_blok) if va_blok else None,
                            'bolum': ad})
        i = j
    else:
        i += 1
bloklar.sort(key=lambda b: -b['uzunluk'])
print(f'\n2) statik tablo adayları (≥8 ardışık üye): {len(bloklar)}')
for b in bloklar[:10]:
    print('   ', b)

# ---- 3) gezinme düzeni: ilk-ziyaret sırası vs adres sırası ----
ilk_ziyaret = []
gorulen = set()
for _, v, _ in akis:
    if v in kume and v not in gorulen:
        gorulen.add(v)
        ilk_ziyaret.append(v)
# sıralı-lık ölçüsü: kaç komşu-çift artan sırada (tam sıralı = 1.0)
artan = sum(1 for a, b in zip(ilk_ziyaret, ilk_ziyaret[1:]) if b > a)
mono_oran = artan / max(1, len(ilk_ziyaret) - 1)
# çevrim sayısı: her işaretçinin yazılma sayısı dağılımı
yaz_sayac = Counter(v for _, v, _ in akis if v in kume)
cevrim = Counter(yaz_sayac.values())
print(f'\n3) ilk-ziyaret sırası: monotone-oran {mono_oran:.3f} (ardışık tarama '
      f'≈1.0) · uzunluk {len(ilk_ziyaret)}')
print(f'   işaretçi başına yazma sayısı dağılımı (ilk 8): '
      f'{dict(sorted(cevrim.items())[:8])}')
print(f'   ilk 12 ilk-ziyaret: {[hex(v) for v in ilk_ziyaret[:12]]}')

# ---- 4) yazma-konak EIP envanteri ----
eip_sayac = Counter(e for _, _, e in akis)
print(f'\n4) yazma-konak EIP (ilk 10): '
      f'{[(hex(e), c) for e, c in eip_sayac.most_common(10)]}')

# ---- 5) imaj-dışı değerler ----
diger_benz = sorted(set(diger))
print(f'\n5) imaj-dışı benzersiz: {len(diger_benz)} · '
      f'{[hex(v) for v in diger_benz[:12]]}')
kucuk_benz = Counter(kucuk).most_common(8)
print(f'   küçük-değer benzersiz (ilk 8): {[(hex(v), c) for v, c in kucuk_benz]}')
# yığın-adresi olanlar (0x2f6000-0x2f8000 pencere)
yigin = [v for v in diger_benz if 0x2f6000 <= v < 0x2f8000]
print(f'   yığın-pencere değerleri: {len(yigin)}')

json.dump({'bolum_dagilim': {f'{k[0]}/{k[1]}': v for k, v in
                             bolum_dagilim.items()},
           'icerik_sinif': dict(iceric_sinif),
           'ornek_icerik': ornek_icerik,
           'statik_tablo_adaylari': bloklar[:20],
           'monotone_oran': round(mono_oran, 4),
           'cevrim_dagilimi': {str(k): v for k, v in
                               sorted(cevrim.items())[:12]},
           'ilk_ziyaret_ilk20': [hex(v) for v in ilk_ziyaret[:20]],
           'eip_envanter': [(hex(e), c) for e, c in
                            eip_sayac.most_common(12)],
           'imaj_disi': [hex(v) for v in diger_benz],
           'kucuk_degerler': [(hex(v), c) for v, c in kucuk_benz]},
          open(f'{W}/v423_4a_sing_isaretci_semantik.json', 'w'), indent=1)
print(f'→ v423_4a_sing_isaretci_semantik.json')
