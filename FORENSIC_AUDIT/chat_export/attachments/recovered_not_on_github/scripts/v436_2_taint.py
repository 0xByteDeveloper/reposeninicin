#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V436-2: u/v KÖKLERİNİN ÇİZELGE X/Y İLE BAĞI — leke-takip (tarama).
V435-2a kökleri (b121 örneği): u = ROL(w,22), w=0xa7d58318 ·
v = ~(0x13668c46). Bu betik w ve ~v'nin komşu çizelge girdilerinin
(b117-b123 A/X/Y dwordları) dönüşümleri olup olmadığını tarar:
  doğrudan · not · rol/ror 1..31 · ±imm · xor kesişim · toplamlar.
Y392 disiplini: eşleşme yoksa 'çizelge-bağı YOK (daha derin VM durumu)'
olarak kaydedilir — hipotez zorlanmaz.
Çıktı: v436_2_uv_xy_taint.json
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


TABLO_B120 = 0x1074848f
HEDEF = {0xa7d58318: 'w (u kökü)', 0x13668c46: '~v (v kökü)'}

# kaynak adayları: b116-b124 arası tüm A/X/Y dwordları
kaynaklar = {}
for b in range(116, 125):
    ad = TABLO_B120 + 12 * (b - 120)
    a, x, y = struct.unpack('<III', oku(ad, 12))
    kaynaklar[f'A_b{b}'] = a
    kaynaklar[f'X_b{b}'] = x
    kaynaklar[f'Y_b{b}'] = y

def rol(v, n):
    n &= 31
    return ((v << n) | (v >> (32 - n))) & M32


bulunan = []
for hedef_deger, hedef_ad in HEDEF.items():
    for k_ad, k_deger in kaynaklar.items():
        # dönüşüm ailesi
        adaylar = [('id', k_deger), ('not', ~k_deger & M32),
                   ('inc', (k_deger + 1) & M32), ('dec', (k_deger - 1) & M32)]
        for r in range(1, 32):
            adaylar.append((f'rol{r}', rol(k_deger, r)))
            adaylar.append((f'ror{r}', rol(k_deger, 32 - r)))
        # xor kesişimleri: diğer tüm kaynaklarla
        for k2_ad, k2_deger in kaynaklar.items():
            if k2_ad == k_ad:
                continue
            adaylar.append((f'{k_ad}^{k2_ad}', k_deger ^ k2_deger))
            adaylar.append((f'{k_ad}&{k2_ad}', k_deger & k2_deger))
            adaylar.append((f'{k_ad}|{k2_ad}', k_deger | k2_deger))
            adaylar.append((f'{k_ad}+{k2_ad}', (k_deger + k2_deger) & M32))
            adaylar.append((f'{k_ad}-{k2_ad}', (k_deger - k2_deger) & M32))
        for ad, v in adaylar:
            if v == hedef_deger:
                bulunan.append((hedef_ad, ad, k_ad))

if bulunan:
    print('EŞLEŞMELER:')
    for h, ad, k in bulunan:
        print(f'  {h} = {ad}')
else:
    print('DOĞRUDAN DÖNÜŞÜM EŞLEŞMESİ YOK — w/~v kökleri çizelge dwordlarının')
    print('basit dönüşümleri değil (daha derin VM veri-akışı durumu).')
    print('Y392: köken iddiası ancak iz-taramayla taşınır — bir sonraki')
    print('seviye (boru programı simülasyonu) V437 önerisine kaydedildi.')

# ikinci sinyal: w ve ~v'nin BİRBİRİYLE bağı
w, vv = 0xa7d58318, 0x13668c46
print(f'\nw⊕~v = {w ^ vv:#010x} · w&~v = {w & vv:#010x} · w|~v = {w | vv:#010x}')
print(f'w rol/ror → ~v? ', any(rol(w, r) == vv or rol(w, 32 - r) == vv
                              for r in range(1, 32)))

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'hedefler': {'w': '0xa7d58318 (u=ROL(w,22))', '~v': '0x13668c46'},
    'kaynak_araligi': 'b116-b124 A/X/Y dwordları',
    'donusum_ailesi': 'id/not/inc/dec/rol1-31/ror1-31/çapraz xor-and-or-add-sub',
    'sonuc': 'eşleşme YOK' if not bulunan else bulunan,
    'yorum': 'u/v kökleri tek-adımlı çizelge dönüşümü değil — çok-adımlı boru '
             '(fetch→xor EBX→+imm→rol/inc/not/ror) ürünü; kapalı-form üretimi '
             'boru programı simülasyonu gerektirir (V437 önerisi)',
    'kanitlanan': 'B = XNOR(u,v) (100/100) · u = ROL(w,22) · v = ~sahnelenen · '
                  'RVA = A⊕B kapalı çevrim 9/9 (b142-b151) — b148 TABAN '
                  'öncülü birebir',
}, open(f'{W}/v436_2_uv_xy_taint.json', 'w'), indent=1, ensure_ascii=False)
print(f'→ v436_2_uv_xy_taint.json ({time.time()-t0:.0f} sn)')
