#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-3b: DEV YÜRÜYÜŞ (bölge-84) STATİK-SAPMA NOKTASI.
Bulgu (V423-1d öncesi): izin son döngü-A ECX'i (0x86faf975 @164.889 bayt)
≠ statik önek-CRC (0x95332d05) — tablo MASTER^K kanıtlı, adım-başı xor
iptal → yürüyüş ÇALIŞMA-ZAMANI DEĞİŞTİRİLMİŞ baytlar okuyor.
Bu tarama: döngü-A girişlerinde (EAX, ECX) çiftlerini statik önek-CRC ile
artımlı karşılaştırır → sapmanın İLK baytı = .retard1 çalışma-zamanı
değişikliğinin başlangıç konumu (açılan yükün sınırı).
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

bekleyen = json.load(open(f'{W}/v423_3a_bolge_cikarim.json'))['bekleyen_bolge']
TABAN = int(bekleyen['taban'], 16)
BASLA = bekleyen['yuruyus_basi']
BOYUT = bekleyen['boyut']
print(f"dev yürüyüş: baş @{BASLA:,} · taban {hex(TABAN)} · boyut {BOYUT:,}")

# ham baytları önden yükle (yürüyüş aralığı)
ham = oku(TABAN, BOYUT)

# ---- iz tarama: döngü-A girişleri, artımlı statik önek karşılaştırma ----
son_eax = TABAN          # işlenen statik önek sonu (önek = [TABAN, son_eax))
statik = 0               # crc_raw önek değeri
ilk_sapma = None
ornekler = []
with open(f'{W}/v423u1_tamiz.txt') as f:
    for i, line in enumerate(f, 1):
        if i < BASLA:
            continue
        p = line.split()
        if p[1] == '10721d6d':
            eax = int(p[2], 16)
            ecx = int(p[4], 16)
            # statik öneği eax'a ilerlet (yürüyüş EAX'i 1'er artar)
            while son_eax < eax:
                b = ham[son_eax - TABAN]
                statik = ((statik >> 8) ^ MASTER[(b ^ statik) & 0xFF]) \
                    & 0xFFFFFFFF
                son_eax += 1
            eslesti = (ecx == statik)
            if not eslesti and ilk_sapma is None:
                ilk_sapma = {'insn': i, 'eax': hex(eax),
                             'bayt_sirasi': eax - TABAN,
                             'iz_ecx': hex(ecx), 'statik_oncek': hex(statik)}
                print(f"İLK SAPMA: @{i:,} · EAX {hex(eax)} (bayt "
                      f"#{eax - TABAN:,}) · iz ECX {hex(ecx)} ≠ statik "
                      f"{hex(statik)}")
            if len(ornekler) < 40 or (eax - TABAN) % 20000 < 16:
                ornekler.append({'insn': i, 'eax': hex(eax),
                                 'bayt': eax - TABAN, 'ecx': hex(ecx),
                                 'statik': hex(statik),
                                 'eslesti': eslesti})
        if i % 1_000_000 == 0:
            print(f'  tarama {i:,} · önek {son_eax - TABAN:,} bayt · '
                  f'sapma {"EVET" if ilk_sapma else "yok"}', flush=True)

print(f'\ntarama bitti · toplam örnek {len(ornekler)}')
if ilk_sapma is None:
    print('HİÇ SAPMA YOK — yürüyüş boyunca statik önek ile birebir!?')
else:
    # sapmadan önceki son eşleşme
    eslesen_son = [o for o in ornekler if o['eslesti']]
    print(f"son eşleşme: bayt #{eslesen_son[-1]['bayt']:,} "
          f"(@{eslesen_son[-1]['insn']:,})" if eslesen_son else 'ilk girişte sapma')
    # sapma sonrası örüntü: iz ECX - statik fark sabit mi?
    farklar = {}
    for o in ornekler:
        if not o['eslesti']:
            f = int(o['ecx'], 16) ^ int(o['statik'], 16)
            farklar[f] = farklar.get(f, 0) + 1
    print(f'sapma sonrası iz^statik fark değerleri (ilk 5): '
          f'{dict(sorted(farklar.items(), key=lambda x: -x[1])[:5])}')

json.dump({'taban': hex(TABAN), 'boyut': BOYUT, 'yuruyus_basi': BASLA,
           'ilk_sapma': ilk_sapma, 'ornekler': ornekler[:80]},
          open(f'{W}/v423_3b_dev_sapma_noktasi.json', 'w'), indent=1)
print('→ v423_3b_dev_sapma_noktasi.json')
