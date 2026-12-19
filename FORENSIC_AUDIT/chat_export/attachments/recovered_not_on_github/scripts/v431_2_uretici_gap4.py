#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-2: ÜRETİCİ GAP-4 ANALİZİ — kelebek 5. örnek + ECX_pre üretim zinciri
+ 0x106f141c baytkod çözümlemesi.
Bant: b120 commit @#101.765.521 → b121 yürüyüş-başı @#101.805.015 (GAP-4).
Katmanlar:
  A) Bant EIP envanteri — üretici işleyici kümesi (GAP-0..3 ile izomorfizm)
  B) KELEBEK 5. ÖRNEK: ECX_mid=NOT(ECX_pre) @0x106a0e6c ·
     EAX_final=NOT(EAX_mid) @0x106db7cc · RVA=ECX_mid^EAX_mid @0x105c5972
     → RVA == 0x5c69c5 (b121 taban 0x105c69c5 − 0x10000000) doğrulaması
  C) ECX_pre ÜRETİM ZİNCİRİ: NOT bölgesine geriye doğru dilim — ECX'nin
     ECX_pre değerine dönüştüğü son 8 adım (EIP + işlem sınıfı)
  D) TOHUM/İNDEKS: ECX_0=0xfffaec0a · EAX=0x34 bantta görünüyor mu
  E) 0x106f141c BAYTKODU: UNPACKED dll'den 512 bayt oku + decoy
     0x106f1367 ile fark + bantta bu adresten okuma yapan işleyiciler
  F) Bant-yazma desenleri: +8069/+8506/+8881/+9261/+9414/+9537/+10175
     ofsetlerinin GAP-4'te tekrarı (yazma dökümünden)
Çıktı: v431_2_uretici_gap4.json
"""
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
IZ = f'{W}/v431u1_tamiz.txt'
BAS, SON = 101_765_521, 101_805_015
t0 = time.time()
SONUC = {'tur': 'V431-2 üretici GAP-4 analizi', 'bant': [BAS, SON]}

# ---- A) bant envanteri ----
band = []
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            n = int(p[0])
            if n < BAS:
                continue
            if n > SON:
                break
            band.append((n, int(p[1], 16),
                         [int(p[k], 16) for k in range(2, 10)]))
print(f'A) bant: {len(band):,} satır [{BAS:,}..{SON:,}] '
      f'({time.time()-t0:.0f} sn)')
eip_say = Counter(e for _, e, _ in band)
SONUC['bant_envanter'] = {
    'satir': len(band),
    'ozgun_eip': len(eip_say),
    'en_sik_20_eip': [(hex(e), s) for e, s in eip_say.most_common(20)]}

# ---- B) kelebek 5. örnek ----
# İz satırları komut-öncesi durum gösterir:
#   NOT1 satırı (0x106a0e6c): ECX = ECX_pre (not yürütülmeden önce)
#   NOT2 satırı (0x106db7cc): EAX = EAX_mid (not yürütülmeden önce)
#   → ECX_mid = NOT(ECX_pre) · EAX_final = NOT(EAX_mid)
#   RVA = ECX_mid ^ EAX_mid = ECX_pre ^ EAX_final (çift-not absorbe)
NOT1, NOT2, XOR_S = 0x106a0e6c, 0x106db7cc, 0x105c5972
idx_not1 = [i for i, (_, e, _) in enumerate(band) if e == NOT1]
idx_not2 = [i for i, (_, e, _) in enumerate(band) if e == NOT2]
idx_xor = [i for i, (_, e, _) in enumerate(band) if e == XOR_S]
print(f'B) kelebek siteleri: NOT1 {len(idx_not1)} · NOT2 {len(idx_not2)} · '
      f'XOR {len(idx_xor)}')
kelebek = {}
for i in idx_xor:
    n_xor = band[i][0]
    onceki_not1 = [j for j in idx_not1 if j < i]
    onceki_not2 = [j for j in idx_not2 if j < i]
    if onceki_not1 and onceki_not2:
        ecx_pre = band[onceki_not1[-1]][2][2]      # NOT1 öncesi = ECX_pre
        eax_mid = band[onceki_not2[-1]][2][0]      # NOT2 öncesi = EAX_mid
        ecx_mid = (~ecx_pre) & M32
        eax_final = (~eax_mid) & M32
        rva = ecx_mid ^ eax_mid
        kelebek[n_xor] = {
            'ECX_pre': hex(ecx_pre), 'ECX_mid': hex(ecx_mid),
            'EAX_mid': hex(eax_mid), 'EAX_final': hex(eax_final),
            'RVA': hex(rva), 'RVA_beklenen': hex(0x105c69c5 - 0x10000000),
            'uyum': rva == 0x105c69c5 - 0x10000000,
            'M_ustbayt': hex((0xfffaec0a ^ ecx_pre) >> 24),
            'EAX_mid_ustbayt': hex(eax_mid >> 24),
            'not1_insn': band[onceki_not1[-1]][0],
            'not2_insn': band[onceki_not2[-1]][0]}
SONUC['kelebek'] = kelebek
uyum_say = sum(1 for v in kelebek.values() if v['uyum'])
print(f'B2) kelebek adayları: {len(kelebek)} · RVA uyum {uyum_say}')
for n, v in kelebek.items():
    print(f"   @#{n:,}: ECX_pre {v['ECX_pre']} · EAX_final "
          f"{v['EAX_final']} · RVA {v['RVA']} "
          f"{'✓ b121' if v['uyum'] else ''} · üst-bayt M/EAX_mid: "
          f"{v['M_ustbayt']}/{v['EAX_mid_ustbayt']}")

# ---- C) ECX_pre üretim zinciri (geri-dilim) ----
# en iyi kelebek örneği: RVA uyumlu olan
hedef = None
if kelebek:
    for n, v in kelebek.items():
        if v['uyum']:
            hedef = (n, v)
            break
if hedef:
    n_h, v_h = hedef
    i_not1 = next(i for i in idx_not1 if band[i][0] == v_h['not1_insn'])
    ecx_pre_deger = int(v_h['ECX_pre'], 16)   # NOT1 satırındaki ECX (öncesi)
    # geriye doğru: ECX'nin ecx_pre_deger'e DÖNÜŞTÜĞÜ satır
    zincir = []
    i = i_not1
    aranan = ecx_pre_deger
    while i > 0 and len(zincir) < 10:
        r_once, r_sonra = band[i - 1][2], band[i][2]
        if r_sonra[2] == aranan and r_once[2] != aranan:
            eip_yaz = band[i][1]
            girdi = r_once[2]
            # işlem sınıfı
            islem = None
            for ad, test in (
                    ('not', lambda: aranan == (~girdi) & M32),
                    ('neg', lambda: aranan == (-girdi) & M32),
                    ('inc', lambda: aranan == (girdi + 1) & M32),
                    ('dec', lambda: aranan == (girdi - 1) & M32)):
                if test():
                    islem = ad
                    break
            if islem is None:
                c = (aranan - girdi) & M32
                islem = f'add{c:#x}' if c not in (0, 1, M32) else \
                    (f'xor{(girdi ^ aranan):#x}' if girdi ^ aranan not in
                     (0, M32) else '?')
            zincir.append({'insn': band[i][0], 'eip': hex(eip_yaz),
                           'girdi': hex(girdi), 'cikti': hex(aranan),
                           'islem': islem})
            aranan = girdi
        i -= 1
    SONUC['ecx_pre_uretim_zinciri'] = zincir
    print(f"C) ECX_pre üretim zinciri ({len(zincir)} adım geriye):")
    for z in zincir:
        print(f"   @#{z['insn']:,} {z['eip']}: {z['girdi']} → {z['cikti']}"
              f" ({z['islem']})")

# ---- D) tohum/indeks ----
tohum, indeks = 0xfffaec0a, 0x34
tohum_gorun = [n for n, e, r in band if r[2] == tohum]
indeks_gorun = [n for n, e, r in band if r[0] == indeks]
SONUC['tohum_ve_indeks'] = {
    'tohum_ecx_0': {'deger': hex(tohum), 'gorundugu_insn': tohum_gorun[:8],
                    'say': len(tohum_gorun)},
    'vm_indeks_eax': {'deger': hex(indeks), 'gorundugu_insn': indeks_gorun[:8],
                      'say': len(indeks_gorun)}}
print(f"D) tohum {hex(tohum)}: {len(tohum_gorun)} kez · indeks "
      f"{hex(indeks)}: {len(indeks_gorun)} kez")

# ---- E) 0x106f141c baytkodu ----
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


gercek = oku(0x106f141c, 512)
decoy = oku(0x106f1367, 512)
fark_say = sum(1 for a, b in zip(gercek, decoy) if a != b)
SONUC['baytkod_106f141c'] = {
    'ilk_64': gercek[:64].hex(),
    'ilk_64_decoy': decoy[:64].hex(),
    'fark_512': fark_say,
    'uzunluk_ayni_bolge': 0x106f141c - 0x106f1367,
    'not': 'gerçek üretici baytkodu 0x106f141c · decoy 0x106f1367 '
           '(V430-2 geçerlilik seçicisi)'}
print(f"E) baytkod 0x106f141c ilk 32: {gercek[:32].hex()}")
print(f"   decoy  0x106f1367 ilk 32: {decoy[:32].hex()}")
print(f"   512 baytta {fark_say} farklı konum")

# ---- F) bant-yazma desenleri (GAP-4) ----
yazma = json.load(open(f'{W}/v431u1_son_yazma.json'))
ofsetler = [8069, 8506, 8881, 9261, 9414, 9537, 10175]
desen = {}
for ofs in ofsetler:
    hedef_adres = hex(0x106f141c)  # yazma DEĞERİ olarak konum görünür
    olaylar = [y for y in yazma if BAS <= y[0] <= SON
               and isinstance(y[1], int) and y[1] == 0x106f141c]
    desen[ofs] = len(olaylar)
# yazma dökümü formatını keşfet
ornek_yazma = [y for y in yazma if isinstance(y[0], int)
               and BAS <= y[0] <= SON][:5]
SONUC['bant_yazma'] = {'ornek_format': ornek_yazma,
                       'konum_106f141c_yazmalari': len(
                           [y for y in yazma if isinstance(y[1], int)
                            and y[1] == 0x106f141c])}
print(f"F) bant-içi yazma örneği: {ornek_yazma[:2]}")

json.dump(SONUC, open(f'{W}/v431_2_uretici_gap4.json', 'w'), indent=1)
print(f'\n→ v431_2_uretici_gap4.json ({time.time()-t0:.0f} sn)')
