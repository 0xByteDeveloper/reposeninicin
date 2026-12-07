#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-2a: BÖLGE PROGRAMININ KAYNAĞI — tanımlayıcı köken geriye-izlemesi.
Y365 kapanışı: yükleyici (taban,boyut)'u VM yığınından obfuscasyon zinciriyle
okuyor; statik bölge tablosu YOK (0/30 ham arama). SORU: tanımlayıcı değerler
yığına NASIL geldi? Kökeni ne: (a) anlık hesap, (b) statik imaj (maskeli?),
(c) önceki bölgeden türetme?

Yöntem (iz-üzeri geriye-leke — üç örnek: b115/b116/b117):
  1. Yürüyüş-başında EAX=taban, EDX=boyut (iz formatı: insn eip EAX EBX ECX
     EDX ESI EDI ESP EBP).
  2. Geriye tara: EAX'ın tabana DÖNÜŞTÜĞÜ son talimat (talimat = değer girişi).
  3. O talimat bellek okudu mu? (son_okuma.json: insn,addr,değer,eip) →
     okuduğu adresi bul → son_yazma.json'da o adrese son yazıyı bul →
     yazanın kaynak yazmacını izden izle → özyineleme.
  4. Dur koşulları: anlık/xor zinciri (yazmaç aritmetiği, bellek YOK) ·
     statik okuma (adrese hiç yazılmamış = orijinal imaj) · rdtsc.
  5. Statik arama: taban/boyut 4-bayt LE deseni — ham · ^önceki-commit-crc ·
     ^0x23824eda (Y361 K) · ^yürüyüş-crc — hem UNPACKED hem paketli imajda.

Girdiler: v426u1_tamiz.txt.gz (b115: #97,4M-98,5M) · v426u2_tamiz.txt.gz
(b116: #98,2M-98,5M b117: #99,5M-99,6M) · son_yazma/okuma.json (v426u2).
Çıktı: v427_2a_bolge_kaynak.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()
M32 = 0xFFFFFFFF

# ---- bölge örnekleri: (etiket, iz_dosyası, yürüyüş-başı, taban, boyut, önceki-commit-crc) ----
ORNEKLER = [
    ('b115', 'v426u1', 98_177_000 - 40_000, 98_216_704, None, None),   # taban/boyut izden
    ('b116', 'v426u2', 98_177_210, 98_216_704, 0x10b9262f, 80_268),
    ('b117', 'v426u2', 99_500_997, 99_540_491, 0x1061a31c, 44_255),
]
# b115 yürüyüş-başı tam konum izden bulunur (taban/boyut bilinmiyor — izden okunacak)
B115_WALK = 98_177_000 + 1  # b115 commit sonrası ilk yürüyüş — izden doğrulanacak

YAZMA = json.load(open(f'{W}/v426u2_son_yazma.json'))   # (insn, addr(hex str), size, value(hex str), eip)
OKUMA = json.load(open(f'{W}/v426u2_son_okuma.json'))   # (insn, addr, value, eip)
# hızlı erişim: insn→yazma/okuma
YAZMA_IDX = {}
for insn, ad, sz, vl, eip in YAZMA:
    YAZMA_IDX.setdefault(insn, []).append((int(ad, 16), sz, int(vl, 16), int(eip, 16)))
OKUMA_IDX = {}
for insn, ad, vl, eip in OKUMA:
    OKUMA_IDX.setdefault(insn, []).append((int(ad, 16), int(vl, 16), int(eip, 16)))
# adrese-son-yazım (ikili arama için sıralı)
YAZMA_SIRALI = sorted((insn, int(ad, 16), sz, int(vl, 16), int(eip, 16)) for insn, ad, sz, vl, eip in YAZMA)
import bisect
YAZMA_KEYS = [y[0] for y in YAZMA_SIRALI]
print(f"günlükler: {len(YAZMA):,} yazma · {len(OKUMA):,} okuma yüklendi ({time.time()-t0:.0f} sn)")


def son_yazim(adres, onde):
    """adrese önde-önceki SON yazımı bul (None = hiç yazılmamış → statik imaj)."""
    i = bisect.bisect_left(YAZMA_KEYS, onde)
    en_iyi = None
    for j in range(min(i, len(YAZMA_SIRALI)) - 1, max(-1, i - 4000), -1):
        insn, ad, sz, vl, eip = YAZMA_SIRALI[j]
        if ad == adres:
            return (insn, ad, sz, vl, eip)
        if insn < onde - 2_000_000:
            break
    return None


def iz_oku(dosya, lo, hi):
    """izden [lo,hi) satırlarını oku → [(insn, eip, regs...)]."""
    satirlar = []
    with gzip.open(f'{W}/{dosya}_tamiz.txt.gz', 'rt') as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            insn = int(p[0])
            if insn < lo:
                continue
            if insn >= hi:
                break
            satirlar.append((insn, int(p[1], 16), *(int(x, 16) for x in p[2:10])))
    return satirlar


def geri_leke(satirlar, hedef_insn, hedef_reg_idx, hedef_deger, derinlik=0, gorulen=None):
    """hedef_insn'de hedef_reg_idx yazmacı hedef_deger'e DÖNÜŞTÜ — kaynağı geriye izle.
    Yazmaç indeksleri: 2=EAX 3=EBX 4=ECX 5=EDX 6=ESI 7=EDI 8=ESP 9=EBP.
    Zincir: [(insn, eip, reg_adi, deger, kaynak_tipi, detay), ...] döner."""
    ADLAR = {2: 'EAX', 3: 'EBX', 4: 'ECX', 5: 'EDX', 6: 'ESI', 7: 'EDI', 8: 'ESP', 9: 'EBP'}
    if gorulen is None:
        gorulen = set()
    if derinlik > 12:
        return [('DERINLIK-SINIRI', None, ADLAR[hedef_reg_idx], hex(hedef_deger), '?', '')]
    # hedef_insn konumunu bul
    kon = None
    for i, s in enumerate(satirlar):
        if s[0] == hedef_insn:
            kon = i
            break
    if kon is None:
        return [('BULUNAMADI', hedef_insn, ADLAR[hedef_reg_idx], hex(hedef_deger), '?', '')]
    sat = satirlar[kon]
    onceki = satirlar[kon - 1] if kon > 0 else None
    # 1) bu talimatta yazmaç zaten değere mi dönüştü?
    if onceki is None or onceki[hedef_reg_idx] == hedef_deger:
        if onceki is not None:
            # değer daha eskiden geliyor — bir adım geriye özyineleme
            return geri_leke(satirlar, onceki[0], hedef_reg_idx, hedef_deger,
                             derinlik, gorulen)
        return [('IZ-BASI', sat[0], ADLAR[hedef_reg_idx], hex(hedef_deger), '?', '')]
    # değer BU talimatta girdi. Bellek okudu mu?
    okumalar = OKUMA_IDX.get(sat[0], [])
    zincir = [(sat[0], hex(sat[1]), ADLAR[hedef_reg_idx], hex(hedef_deger), 'giris', '')]
    for ad, vl, eip in okumalar:
        if vl == hedef_deger and ad < 0x400000:  # yığın/heap okuması (imaj üstü değil)
            # değer bellekten geldi — yazan kim?
            y = son_yazim(ad, sat[0])
            if y is None:
                zincir.append((sat[0], hex(ad), hex(hedef_deger), hex(vl),
                               'STATIK-OKUMA', f'adres {hex(ad)} hiç yazılmamış — orijinal imaj'))
            else:
                zincir.append((sat[0], hex(ad), hex(hedef_deger), hex(vl),
                               'YIGIN-YAZIMI', f'{hex(ad)} ← #{y[0]:,} eip {hex(y[4])} değer {hex(y[3])}'))
                # yazanın kaynak yazmacı: yazım anındaki yazmaçlardan değeri taşıyan
                # (izden yazım satırını bul — v426u2 izi kapsıyorsa)
                zincir.append(('↩', f'#{y[0]:,}', '', hex(y[3]), 'yazan-iz', hex(y[4])))
            return zincir
    # 2) bellek değil — yazmaç aritmetiği (anlık/xor zinciri)
    #    bu talimatta hangi diğer yazmaçlar da değişti?
    degisen = [ADLAR[i] for i in range(2, 10)
               if onceki is not None and onceki[i] != sat[i]]
    zincir.append((sat[0], hex(sat[1]), ADLAR[hedef_reg_idx], hex(hedef_deger),
                   'YAZMAC-ARITMETIK', f'değişenler: {",".join(degisen) or "yalnız"}'))
    return zincir


SONUC = {}
# ---- b116 ve b117: tam köken zinciri ----
for etiket, dosya, lo, walk, taban, boyut in ORNEKLER:
    if taban is None:
        continue
    print(f"\n=== {etiket} (taban {hex(taban)}, boyut {boyut:,}) ===")
    satirlar = iz_oku(dosya, lo, walk + 10)
    print(f"  iz segmenti: {len(satirlar):,} satır (#{satirlar[0][0]:,}-#{satirlar[-1][0]:,})")
    zincir_t = geri_leke(satirlar, walk, 2, taban)       # EAX=taban
    zincir_b = geri_leke(satirlar, walk, 5, boyut)       # EDX=boyut
    SONUC[etiket] = {
        'yuruyus_basi': walk, 'taban': hex(taban), 'boyut': boyut,
        'taban_kokeni': zincir_t, 'boyut_kokeni': zincir_b}
    print(f"  TABAN kökeni ({len(zincir_t)} adım):")
    for z in zincir_t[:8]:
        print('   ', z)
    print(f"  BOYUT kökeni ({len(zincir_b)} adım):")
    for z in zincir_b[:8]:
        print('   ', z)

# ---- b115: yürüyüş-başını izden bul (taban/boyut bilinmiyor) ----
print("\n=== b115 (izden keşif) ===")
satirlar = iz_oku('v426u1', B115_WALK - 30_000, B115_WALK + 900_000)
# yürüyüş-başı: DONGU_A=0x10721d6d'ye uzun boşluktan dönüş
SON_DONGU = None
b115 = None
for s in satirlar:
    if s[1] == 0x10721d6d:
        if SON_DONGU is None or s[0] - SON_DONGU > 100_000:
            if s[0] > B115_WALK:
                b115 = s
                break
        SON_DONGU = s[0]
if b115:
    print(f"  b115 yürüyüş-başı @#{b115[0]:,} taban {hex(b115[2])} boyut {b115[5]:,}")
    zincir_t = geri_leke(satirlar, b115[0], 2, b115[2])
    zincir_b = geri_leke(satirlar, b115[0], 5, b115[5])
    SONUC['b115'] = {
        'yuruyus_basi': b115[0], 'taban': hex(b115[2]), 'boyut': b115[5],
        'taban_kokeni': zincir_t, 'boyut_kokeni': zincir_b}
    print(f"  TABAN kökeni ({len(zincir_t)} adım):")
    for z in zincir_t[:8]:
        print('   ', z)
    print(f"  BOYUT kögeni ({len(zincir_b)} adım):")
    for z in zincir_b[:8]:
        print('   ', z)

# ---- statik imaj araması (ham + maskeli) ----
print("\n=== statik imaj araması ===")
D_U = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
D_P = open('/home/z/my-project/work/binaries/metin2-mobware-v3.dll', 'rb').read()
MASKELER = {'ham': 0, '^K(Y361)': 0x23824eda}
# her örnek için önceki commit crc'si maske olarak
ONCEKI_CRC = {'b116': 0x0f7d04dd, 'b117': 0x2b4aa0bb}  # b115/b116 commitleri
MASKELER[f'^b115crc'] = ONCEKI_CRC['b116']
MASKELER[f'^b116crc'] = ONCEKI_CRC['b117']

arama_sonuc = {}
for etiket in ('b115', 'b116', 'b117'):
    if etiket not in SONUC:
        continue
    taban = int(SONUC[etiket]['taban'], 16)
    boyut = SONUC[etiket]['boyut']
    for deger_adi, deger in (('taban', taban), ('boyut', boyut)):
        for m_adi, m in MASKELER.items():
            desen = struct.pack('<I', (deger ^ m) & M32)
            yerler_u = [i for i in range(len(D_U) - 3) if D_U[i:i+4] == desen]
            yerler_p = [i for i in range(len(D_P) - 3) if D_P[i:i+4] == desen]
            if yerler_u or yerler_p:
                anahtar = f'{etiket}.{deger_adi}.{m_adi}'
                arama_sonuc[anahtar] = {
                    'unpacked': [hex(y) for y in yerler_u[:5]],
                    'packed': [hex(y) for y in yerler_p[:5]],
                    'adet_u': len(yerler_u), 'adet_p': len(yerler_p)}
                print(f"  BULUNDU {anahtar}: U={len(yerler_u)} P={len(yerler_p)} "
                      f"ilk U {hex(yerler_u[0]) if yerler_u else '-'}")
if not arama_sonuc:
    print("  hiçbir maske altında statik eşleşme YOK — tanımlayıcılar tamamen runtime")
SONUC['statik_arama'] = arama_sonuc or {'hukum': 'ham+3-maske: 0 eşleşme — runtime türetme'}

json.dump(SONUC, open(f'{W}/v427_2a_bolge_kaynak.json', 'w'), indent=1)
print(f"\n→ v427_2a_bolge_kaynak.json ({time.time()-t0:.0f} sn)")
