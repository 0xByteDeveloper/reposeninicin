#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-1a: SVM akışının TAM OFFLINE DEŞİFRESİ (koşusuz!).

Girdiler:
  - work/v385/v407k2_oku_pencere.json     (insn, addr, size, value, eip)
  - work/v385/v407k2_oku_pencere_reg.json (insn, eip, yazmaçlar)
  - work/v385/v408_zincir_sembolik.json   (77 zincir formülü — statik)

Yöntem: her okuma kaydının EIP'si → zincir-başı; zincirin İLK-okuma parçası
formülü → uygula(value, ebx_okuma_anı) = DECODED.
  dword' = formül_d(şifreli_dword, EBX)
  bayt'  = formül_b(şifreli_bayt, EBX&0xFF)
Anahtar-evrimi çapraz-kanıtı: OKPREG'deki ardışık EBX değerleri,
k' = k ^ decoded_bayt ^ decoded_dword zinciriyle TUTARLI MI?
"""
import json

M32 = 0xFFFFFFFF


def ror(x, n, bits=32):
    return ((x >> n) | (x << (bits - n))) & ((1 << bits) - 1)


def rol(x, n, bits=32):
    return ((x << n) | (x >> (bits - n))) & ((1 << bits) - 1)


def uygula(islemler_parca, value, ebx):
    """Bir okuma-alt-zincirinin formülünü uygula.
    Parça 'okuma' ile başlar, sonraki 'okuma'ya kadar. Döndürür:
    (decoded, bits, anahtar_guncellendi_mi, decoded_reg)"""
    bits = 8 if (islemler_parca[0][0] == 'okuma' and islemler_parca[0][1] == 1) else 32
    x = value & ((1 << bits) - 1)
    k = ebx if bits == 32 else (ebx & 0xFF)
    dec_reg = None
    for op, arg in islemler_parca[1:]:
        if op == 'okuma':
            break
        if op == 'xor_ebx':
            x ^= k
        elif op == 'ror':
            x = ror(x, arg, bits)
        elif op == 'rol':
            x = rol(x, arg, bits)
        elif op == 'add':
            x = (x + arg) & ((1 << bits) - 1)
        elif op == 'sub':
            x = (x - arg) & ((1 << bits) - 1)
        elif op == 'xor':
            x ^= arg & ((1 << bits) - 1)
        elif op == 'not':
            x = (~x) & ((1 << bits) - 1)
        elif op == 'neg':
            x = (-x) & ((1 << bits) - 1)
        elif op == 'inc':
            x = (x + 1) & ((1 << bits) - 1)
        elif op == 'dec':
            x = (x - 1) & ((1 << bits) - 1)
        elif op == 'bswap':
            if bits == 32:
                x = int.from_bytes(x.to_bytes(4, 'little'), 'big')
            else:
                x = int.from_bytes(x.to_bytes(1, 'little'), 'big')
        elif op == 'shr':
            x >>= arg
        elif op == 'shl':
            x = (x << arg) & ((1 << bits) - 1)
        elif op == 'anahtar_guncelle':
            dec_reg = arg           # 'ebx, ecx' / 'bl, al' — decoded hangi yazmaçta
            break                    # anahtar güncellemesi = parça sonu
        elif op in ('vm_yazin', 'esi_ilerlet', 'esi_yazim', 'jmp_esi'):
            continue
    return x, bits, dec_reg


# --- girdileri yükle ---
okp = json.load(open('/home/z/my-project/work/v385/v407k2_oku_pencere.json'))
okpreg = json.load(open('/home/z/my-project/work/v385/v407k2_oku_pencere_reg.json'))
semb = json.load(open('/home/z/my-project/work/v385/v408_zincir_sembolik.json'))

# zincir EIP → ilk-okuma parçası formülü
formuller = {}
for z in semb:
    is_ = z['islemler']
    if is_ and is_[0][0] == 'okuma':
        formuller[z['eip']] = is_

# insn → yazmaç kaydı
regmap = {int(r[0]): r for r in okpreg}

# okuma kayıtları (insn sırasına göre) — reg kaydı olanlar
kayitlar = []
for r in okp:
    insn_i = int(r[0])
    eip = r[4]
    if eip == '0x10721d6d':
        continue                     # CRC fetch — bu akışın dışı
    if insn_i in regmap and eip in formuller:
        kayitlar.append((insn_i, r[1], int(r[2]), int(r[3], 16), eip, int(regmap[insn_i][3], 16)))
kayitlar.sort()
print(f"deşifre edilecek okuma kaydı: {len(kayitlar)}")
print(f"formülü bilinen zincir-başı: {len(formuller)}")

# --- anahtar-evrimi modeli + deşifre ---
# Model: her zincir-başı okuması kendi EBX'ini taşır (ölçülmüş).
# Çapraz-kanıt: k_{i+1} = k_i ^ decoded_bayt ^ decoded_dword zinciri.
sonuclar = []
for insn_i, addr, size, value, eip, ebx in kayitlar:
    parca = formuller[eip]
    dec, bits, dec_reg = uygula(parca, value, ebx)
    sonuclar.append(dict(insn=insn_i, addr=addr, size=size, value=value, eip=eip,
                         ebx=ebx, decoded=dec, bits=bits, dec_reg=dec_reg))

print("\n=== İLK 44 KAYIT (sıralı) ===")
for s in sonuclar[:44]:
    dec = s['decoded']
    isaret = ''
    if s['bits'] == 32:
        if 0x10000000 <= dec < 0x10c03000:
            isaret = ' ← İMAJ ADRESİ'
        elif dec < 0x1000:
            isaret = f' ← küçük ({dec})'
    else:
        isaret = f' ← bayt={dec}'
    print(f"  #{s['insn']:,} {s['eip']:>12s} [{s['size']}] @{s['addr']} "
          f"enc=0x{s['value']:x} k=0x{s['ebx']:08x} → dec=0x{dec:x}{isaret}")

# --- anahtar-evrimi çapraz-kanıtı ---
# ardışık kayıtlar arası EBX farkı, önceki decoded'lerle XOR eşleşmeli
print("\n=== ANAHTAR-EVRİMİ KANITI (ardışık kayıtlar) ===")
uyum = 0
toplam = 0
for i in range(len(sonuclar) - 1):
    a, b = sonuclar[i], sonuclar[i + 1]
    beklenen_k = a['ebx']
    # a'nın anahtar güncellemesi varsa uygula
    if a['dec_reg'] and ('al' in a['dec_reg'].split(',')[1] or
                         a['dec_reg'].split(',')[1].strip() in ('ecx', 'edx', 'eax')):
        # decoded hangi yazmaçta güncellediyse EBX/BL'ye XOR'lanır
        beklenen_k = a['ebx'] ^ (a['decoded'] if 'b,' not in a['dec_reg'] else 0) \
            if False else a['ebx']
    # basit model: 8-bit güncelleme BL'yi, 32-bit güncelleme EBX'i XOR'lar
    if a['dec_reg']:
        if a['dec_reg'].replace(' ', '') == 'bl,al':
            beklenen_k = a['ebx'] ^ (a['decoded'] & 0xFF)
        else:
            beklenen_k = a['ebx'] ^ a['decoded']
    toplam += 1
    if beklenen_k == b['ebx']:
        uyum += 1
    elif i < 30:
        print(f"  #{a['insn']:,}: beklenen k'=0x{beklenen_k:08x}, gerçek 0x{b['ebx']:08x} "
              f"(Δ=0x{beklenen_k ^ b['ebx']:08x})")
print(f"anahtar-evrimi uyumu: {uyum}/{toplam}")

# --- İKİ GEÇİŞ DETERMİNİZM KANITI ---
# Aynı OKP adresi iki kez okundu (V407: 135 adres × 2 özdeş geçiş).
# Her adresin iki kaydının (ebx, decoded) çifti BİREBİR AYNI MI?
print("\n=== İKİ GEÇİŞ DETERMİNİZM KANITI ===")
from collections import defaultdict
adres_kayit = defaultdict(list)
for s in sonuclar:
    adres_kayit[(s['addr'], s['size'])].append(s)
cift = {k: v for k, v in adres_kayit.items() if len(v) == 2}
birebir = sum(1 for v in cift.values()
              if v[0]['ebx'] == v[1]['ebx'] and v[0]['decoded'] == v[1]['decoded'])
print(f"çift-okunan adres: {len(cift)}; (k,decoded) birebir aynı: {birebir}/{len(cift)}")

# --- decoded dağılım analizi ---
print("\n=== DECODED DAĞILIMI ===")
d32 = [s for s in sonuclar if s['bits'] == 32]
d8 = [s for s in sonuclar if s['bits'] == 8]
imaj = sum(1 for s in d32 if 0x10000000 <= s['decoded'] < 0x10c03000)
kucuk = sum(1 for s in d32 if s['decoded'] < 0x10000)
print(f"dword: {len(d32)} — imaj-adres aralığında: {imaj}, <64K: {kucuk}")
print(f"bayt: {len(d8)} — değer aralığı: {min(s['decoded'] for s in d8)}-{max(s['decoded'] for s in d8)}")
# imaj-adres olanlar listeleniyor
for s in d32:
    if 0x10000000 <= s['decoded'] < 0x10c03000:
        print(f"  #{s['insn']:,} @{s['addr']} dec=0x{s['decoded']:08x} ← İMAJ")

json.dump(sonuclar, open('/home/z/my-project/work/v385/v408_desifre_sonuclar.json', 'w'), indent=1)
print("\n→ work/v385/v408_desifre_sonuclar.json")
