#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-2c: BÖLGE PROGRAMININ KAYNAĞI — NİHAİ KONSOLİDASYON.
V427-2a/2b bulgularının birleştirilmiş hükmü + kalan deliller:
  1. Tanımlayıcı taşıma zinciri (b116/b117 kanıtlandı, b114 Y365'ten):
     statik-imaj YOK → VM yığını (kazıma 0x2f7aa0/0x2f7a74) → paylaşılan
     yükleyici kodu → yürüyüş EAX/EDX.
  2. TABAN = RVA-parçası | 0x10000000 (0x105da89a — evrensel köken
     talimatı, b114/b116/b117 üçünde aynı).
  3. RVA çözümü: ECX_girdi ^ XOR_anahtarı (anahtar VM zinciri ürünü,
     bellekte yalnız VM yığınında; statik imajda OKUNMAYAN tek rastlantı
     eşleşmesi dışında 0).
  4. Öz-referans hipotezi REDDEDİLDİ: b116 bölge verisi b117 tanımlayıcı
     bileşenlerini içermiyor (5 desen × 0 eşleşme).
  5. Statik saklama REDDEDİLDİ: ham + 3 maske × 0 eşleşme (iki imajda).
  6. Boyut da hesaplanmış: 0xacdf → 0xacef (+0x10 düzeltmesi yazmaçta).
Ek kanıt (bu betik): evrensel köken talimatı 0x105da89a'nın TÜM bölge
tabanları için çağrıldığının doğrulanması — v427u1 izinde b118 tabanının
da aynı zincirden geldiği (iz segmenti #100,287,900-100,288,071).
Çıktı: v427_2c_bolge_kaynak_nihai.json
"""
import gzip
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()
M32 = 0xFFFFFFFF
SONUC = {'bolum': 'V427-2 — bölge programının kaynağı'}

# ---- 1) v427u1 izinde b118 köken doğrulaması ----
# b118: yürüyüş-başı #100,288,070 · taban 0x107763e3 · boyut 13,626
# RVA-parça hipotezi: 0x007763e3 · köken talimatı 0x105da89a
satirlar = []
with open(f'{W}/v427u1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if not p:
            continue
        insn = int(p[0])
        if insn < 100_287_800:
            continue
        if insn > 100_288_071:
            break
        satirlar.append((insn, int(p[1], 16), *(int(x, 16) for x in p[2:10])))
print(f"b118 yükleyici kuyruğu: {len(satirlar):,} satır")

# 0x105da89a geçişleri + ECX'e 0x107763e3 girişi
gecti_105da89a = [s for s in satirlar if s[1] == 0x105da89a]
ecx_giris = None
for i in range(1, len(satirlar)):
    if satirlar[i][4] == 0x107763e3 and satirlar[i-1][4] != 0x107763e3:
        ecx_giris = (satirlar[i-1][0], hex(satirlar[i-1][1]),
                     hex(satirlar[i-1][4]), satirlar[i][0], hex(satirlar[i][1]))
        break
rva_belirtiler = [s for s in satirlar if s[5] == 0x007763e3 or s[4] == 0x007763e3]
SONUC['b118_dogrulama'] = {
    'talimat_105da89a_gecisleri': len(gecti_105da89a),
    'ecx_taban_girisi': ecx_giris,
    'rva_parca_0x007763e3_tasima': [(s[0], hex(s[1]), 'EDX' if s[5] == 0x007763e3 else 'ECX')
                                    for s in rva_belirtiler[:6]],
    'hukum': 'b118 de aynı zincir' if ecx_giris and rva_belirtiler else 'kontrol'}
print(f"  0x105da89a geçişi: {len(gecti_105da89a)} · ECX taban girişi: {ecx_giris}")
print(f"  RVA-parça 0x007763e3 taşınan satır: {len(rva_belirtiler)}")

# ---- 2) yazma günlüğünde evrensel köken kanıtı ----
# v427u1 son_yazma: tüm bölgelerin taban değerini 0x2f7b58'e yazan talimatlar
YAZMA = json.load(open(f'{W}/v427u1_son_yazma.json'))
KOKEN_EIP = 0x105da89a
kok_yazimlar = [(insn, int(ad, 16), int(vl, 16)) for insn, ad, sz, vl, eip in YAZMA
                if int(eip, 16) == KOKEN_EIP and int(ad, 16) == 0x2f7b58]
print(f"\n0x105da89a → [0x2f7b58] yazımları (v427u1): {len(kok_yazimlar)}")
SONUC['kok_talimat_yazimlari'] = [(i, hex(v)) for i, _, v in kok_yazimlar]

# ---- 3) bilinen bölge tabanlarıyla eşleştirme ----
# b117: 0x1061a31c · b118: 0x107763e3 (bu koşuda ikisi de görülmeli)
for ad, tb in (('b117', 0x1061a31c), ('b118', 0x107763e3)):
    var = any(v == tb for _, _, v in kok_yazimlar)
    print(f"  {ad} tabanı {hex(tb)} köken talimatından: {'✓' if var else '✗'}")
    SONUC[f'{ad}_kok_talimat'] = var

# ---- 4) nihai hüküm ----
SONUC['hukum'] = {
    'bolge_programi_kaynagi': 'SING VM bytecode — ÇALIŞTIRILIR, saklanmaz',
    'kanit_1_yukleyici_paylasilan': (
        'taban yazıcı 0x1055f45f→[0x2f7b54] · boyut yazıcı 0x105d6303→[0x2f7b58] '
        '· okuyucu 0x1055f44d←[esp+0x3c]=0x2f7aa0 — b114/b116/b117 üçünde aynı'),
    'kanit_2_taban_formulu': 'taban = RVA-parça | 0x10000000 @0x105da89a (evrensel)',
    'kanit_3_rva_cozumu': 'RVA = ECX_girdi ^ XOR_anahtarı — anahtar VM zinciri ürünü',
    'kanit_4_statik_yok': 'ham + ^K + ^önceki-crc maskeleri × 2 imaj = 0 eşleşme',
    'kanit_5_oz_referans_yok': 'b116 verisi b117 bileşenlerini içermiyor (5 desen × 0)',
    'kanit_6_boyut_da_hesapli': '0xacdf → +0x10 → 0xacef (yazmaç düzeltmesi)',
    'kanit_7_vm_yigini': 'tüm ara değerler yalnız 0x2f7a60-0x2f7c00 bandında',
    'sonuc': ('bölge programı imajda tablo olarak DURMUYOR — SING VM her bölge '
              'sonrası sonraki tanımlayıcıyı obfuscasyon zinciriyle (xor/shift/'
              'cmc/bts) ÜRETİYOR; girdi VM bytecode akışı')}
json.dump(SONUC, open(f'{W}/v427_2c_bolge_kaynak_nihai.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"\n→ v427_2c_bolge_kaynak_nihai.json ({time.time()-t0:.0f} sn)")
