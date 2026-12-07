#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-3c: İZDEN ÇALIŞMA-ZAMANI PAYLOAD GERİ ÇIKARIMI (dev yürüyüş).
Saplama (V423-3b): bölge-84 yürüyüşü [0x1078a33b, +3.910.883) aralığında
İLK BAYTTAN itibaren statikten sapıyor — kod .retard1'e açılmış yük yazdı.
Döngü-A ECX zinciri ters çevrilebilir:
    ecx_n = (ecx_{n-1} >> 8) ^ MASTER[(b_n ^ ecx_{n-1}) & 0xff]
  → index = (ecx_n ^ (ecx_{n-1}>>8)) & 0xffffffff; b_n =
    MASTER_TERS[index] ^ (ecx_{n-1} & 0xff)
İzdeki ardışık döngü-A girişlerinden (her ~16 talimat, EAX 1'er artar)
164.889 çalışma-zamanı baytı geri çıkarılır → statikle karşılaştır +
payload doğası analizi (MZ? sıfır-dolu? kod?).
"""
import json
import struct

W = '/home/z/my-project/work/v393'

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
         'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))


def oku(adres, n):
    img = adres - 0x10000000
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)
MASTER_TERS = {v: i for i, v in enumerate(MASTER)}

bekleyen = json.load(open(f'{W}/v423_3a_bolge_cikarim.json'))['bekleyen_bolge']
TABAN = int(bekleyen['taban'], 16)
BASLA = bekleyen['yuruyus_basi']
BOYUT = bekleyen['boyut']

# ---- 1) izden TÜM döngü-A (insn, eax, ecx) girişlerini topla ----
girisler = []
with open(f'{W}/v423u1_tamiz.txt') as f:
    for i, line in enumerate(f, 1):
        if i < BASLA:
            continue
        p = line.split()
        if p[1] == '10721d6d':
            girisler.append((i, int(p[2], 16), int(p[4], 16)))
print(f'döngü-A girişi (dev yürüyüş): {len(girisler):,}')

# ---- 2) ECX zincirinden baytları geri çıkar ----
# girişler EAX artışına göre; her giriş = 1 bayt işlenmiş (EAX=imleç).
# b_n: ecx_{n} = step(ecx_{n-1}, b_n) — b_n = MASTER_TERS[ecx_n ^
# (ecx_{n-1}>>8)] ^ (ecx_{n-1} & 0xff)
baytlar = bytearray()
onceki_ecx = 0
onceki_eax = TABAN
sapma_sayisi = 0
statik_ham = oku(TABAN, len(girisler) + 16)
for k, (insn, eax, ecx) in enumerate(girisler):
    if k == 0:
        # yürüyüş-başı girişi: EAX=taban, ECX=0 (init) — zincir başlangıcı
        onceki_ecx = ecx
        onceki_eax = eax
        continue
    if eax != onceki_eax + 1:
        print(f'UYARI: EAX sıçraması {hex(onceki_eax)}→{hex(eax)} @'
              f'{insn:,} — kesiliyor')
        break
    index = (ecx ^ (onceki_ecx >> 8)) & 0xFFFFFFFF
    b = MASTER_TERS.get(index)
    if b is None:
        print(f'UYARI: geri-çevirim başarısız @{insn:,} (index '
              f'{hex(index)} tabloda yok) — kesiliyor')
        break
    b = (b ^ (onceki_ecx & 0xFF)) & 0xFF
    baytlar.append(b)
    if 0 < k <= len(statik_ham) and b != statik_ham[k - 1]:
        sapma_sayisi += 1
    onceki_ecx = ecx
    onceki_eax = eax
print(f'geri çıkarılan bayt: {len(baytlar):,} · statikten farklı: '
      f'{sapma_sayisi:,} ({100*sapma_sayisi/max(1,len(baytlar)):.1f}%)')

# ---- 3) payload doğası ----
print(f'\nilk 64 bayt (hex): {bytes(baytlar[:64]).hex()}')
sifir = sum(1 for b in baytlar if b == 0)
print(f'sıfır oranı: {100*sifir/len(baytlar):.1f}% · '
      f'MZ başı: {baytlar[:2] == b"MZ"}')
# yazdırılabilir ASCII oranı
yaz = sum(1 for b in baytlar if 32 <= b < 127)
print(f'yazdırılabilir oran: {100*yaz/len(baytlar):.1f}%')
# öbekler: ilk 4KB'da sıfır-olmayan alt diziler
ilk4k = bytes(baytlar[:4096])
print(f'ilk 4K sıfır oranı: {100*ilk4k.count(0)/len(ilk4k):.1f}%')

with open(f'{W}/v423_3c_payload_ornek.bin', 'wb') as f:
    f.write(bytes(baytlar))
json.dump({'taban': hex(TABAN), 'boyut': BOYUT, 'yuruyus_basi': BASLA,
           'geri_cikarilan_bayt': len(baytlar),
           'statikten_farkli': sapma_sayisi,
           'ilk_64_hex': bytes(baytlar[:64]).hex(),
           'sifir_orani': round(sifir / len(baytlar), 4),
           'mz_basi': baytlar[:2] == b'MZ'},
          open(f'{W}/v423_3c_payload_cikarim.json', 'w'), indent=1)
print('→ v423_3c_payload_ornek.bin + v423_3c_payload_cikarim.json')
