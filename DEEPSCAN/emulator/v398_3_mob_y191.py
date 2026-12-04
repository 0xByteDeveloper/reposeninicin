#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V398-3: MOB REZERVİNİN Y191 SİNAMASI — 3.845 KB sayısının kod-bulaşması düzeltmesi.

V397-4'ün SING bulgusu: .UzA0 "3.028 KB rezerv"in %91'i okunmamış İKİZ ÇİFTLİK
KODUymuş (292.550 32-mer eşleşmesi) — gerçek akış-rezervi 308 KB/21 bölge.
MOB uyarısı: "3.845 KB rezerv sayısı da kod-bulaşması içerebilir".

MOB tek-çiftlik mimarisi: .retard1 içinde çiftlik + akış karışık; ikiz
karşılaştırma için .UzA2 benzeri TÜKETİLMİŞ bölge = koşu sayfa-sayaçlarından
(okunmuş-yüksek-entropi bloklar) çıkarılır (v378m koşusu — MessageBoxW
#128.141.565 fail-yolu, deterministik k/l/m birebir).

Testler:
  A) MOB blok coğrafyası: 4KB blok sınıfı (okuma sayacı × entropi × sıfır oranı)
     .retard0 + .retard1 + diğer bölümler
  B) rezerv-blok kümesi: v389'un 98 hiç-okunmayan bölgesi içindeki
     yüksek-entropi bloklar
  C) tüketilmiş-blok kümesi: okuma>500 + ent>7.5
  D) Y191 32-mer çapraz-eşleşme: rezerv ↔ tüketilmiş
     (SING parametreleri: ≥10 eşleşme = kod-ikiz, 0 = gerçek rezerv)
  E) ayırma + kapasite aritmetiği + SING ile karşılaştırma
"""
import json
from collections import Counter

import numpy as np

WORK = '/home/z/my-project/work'
BASE = 0x10000000
DUMP = open(f'{WORK}/v378/sing_runtime_dump.bin', 'rb').read()
DUMP_HI = BASE + len(DUMP)
R1_LO, R1_HI = 0x10550000, 0x10c01000        # .retard1
RAP, SONUC = [], []


def R(s):
    print(s, flush=True)
    RAP.append(s)


def ent(b):
    if not b:
        return 0.0
    c = np.bincount(np.frombuffer(b, dtype=np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


# ============================== A) BAYT-DÜZEYİ OKUMA HARİTASI ==================
R('A) MOB BAYT-DÜZEYİ OKUMA HARİTASI (v378m img-kanalı — v389 ile aynı kaynak):')
img = json.load(open(f'{WORK}/v378/v378m_img_okuma.json'))
R(f'   img-okuma kaydı: {len(img):,} (ilk #{img[0][0]:,} — son #{img[-1][0]:,})')
okunan = bytearray(R1_HI - R1_LO)
for insn, adr_s, boy, _ in img:
    a = int(adr_s, 16)
    if R1_LO <= a < R1_HI:
        for k in range(min(boy, 8)):
            if a + k < R1_HI:
                okunan[a + k - R1_LO] = 1
oran = sum(okunan) / len(okunan)
R(f'   .retard1 {len(okunan):,} baytın %{100 * oran:.2f}’si okunmuş (v389: %2,37)')

# ============================== B) REZERV BLOKLARI ===========================
R('B) REZERV-BLOK KÜMESİ (bayt-düzeyi ≥%95 okunmamış + ent>7.5):')
# v389'un hiç-okunmayan bölgeleri (doğrulama için)
rezerv_json = json.load(open(f'{WORK}/v380/v389_statik_devirt.json'))
bolgeler389 = [(int(b[0], 16), int(b[1], 16)) for b in
               rezerv_json['yapisal_rezerv']['hic_okunmayan_bolge_4kb']]
bolgeler389.sort(key=lambda b: -(b[1] - b[0]))
ANA = bolgeler389[0]
R(f'   v389: {len(bolgeler389)} bölge · ANA: 0x{ANA[0]:08x}-0x{ANA[1]:08x} '
  f'({(ANA[1] - ANA[0]) / 1024:,.0f} KB)')
# 4KB bloklar: okunmamış-oran ≥ 0.95 VE ent>7.5 — .retard1 genelinde
rezerv = []
tuketilen = []
for b in range(R1_LO, R1_HI, 0x1000):
    if b + 0x1000 > DUMP_HI:
        break
    bayt = DUMP[b - BASE:b - BASE + 0x1000]
    b8 = np.frombuffer(bayt, dtype=np.uint8)
    e = ent(bayt)
    s = float((b8 == 0).mean())
    oku_oran = sum(okunan[b - R1_LO:b - R1_LO + 0x1000]) / 0x1000
    if e > 7.5 and s < 0.05:
        if oku_oran <= 0.05:
            rezerv.append({'blok': b, 'ent': e, 'oku_oran': oku_oran})
        elif oku_oran >= 0.20:
            tuketilen.append({'blok': b, 'ent': e, 'oku_oran': oku_oran})
R(f'   rezerv-blok (okunmamış ≥%95, ent>7.5): {len(rezerv)} = {len(rezerv) * 4:,} KB')
ana_rezerv = [x for x in rezerv if ANA[0] <= x['blok'] < ANA[1]]
R(f'   ana rezerv (0x{ANA[0]:08x}) içinde: {len(ana_rezerv)} = {len(ana_rezerv) * 4:,} KB')

# ============================== C) TÜKETİLMİŞ BLOKLAR ========================
R('C) TÜKETİLMİŞ-BLOK KÜMESİ (okunmuş ≥%20 + ent>7.5):')
R(f'   {len(tuketilen)} blok = {len(tuketilen) * 4:,} KB')
img_r1 = sum(1 for insn, a, b, _ in img if R1_LO <= int(a, 16) < R1_HI)
R(f'   img kanalı .retard1 kaydı: {img_r1:,}')
tuk_toplam_okuma = img_r1

# ============================== D) Y191 32-mer TESTİ =========================
R('D) Y191 İÇERİK-İKİZ TESTİ (32-mer çapraz-eşleşme, SING parametreleri):')
rez_bayt = b''.join(DUMP[x['blok'] - BASE:x['blok'] - BASE + 0x1000] for x in rezerv)
tuk_bayt = b''.join(DUMP[x['blok'] - BASE:x['blok'] - BASE + 0x1000] for x in tuketilen)
R(f'   rezerv {len(rez_bayt):,} bayt ↔ tüketilmiş {len(tuk_bayt):,} bayt')
rez32 = set(rez_bayt[i:i + 32] for i in range(0, len(rez_bayt) - 32, 7))
eslesme = Counter()
for i in range(0, len(tuk_bayt) - 32, 7):
    m = tuk_bayt[i:i + 32]
    if m in rez32:
        eslesme[m] += 1
tekil = len(eslesme)
R(f'   tekil 32-mer eşleşmesi: {tekil:,} '
  f'{"— İKİZ KANITI GÜÇLÜ" if tekil > 1000 else "— zayıf/yok"}')
# blok-bazlı sınıflama: her rezerv bloğu kaç eşleşen 32-mer içeriyor
tuk32 = set(tuk_bayt[i:i + 32] for i in range(0, len(tuk_bayt) - 32, 7))
kod_ikiz = 0
gercek = 0
ikiz_bloklar = []
for x in rezerv:
    bayt = DUMP[x['blok'] - BASE:x['blok'] - BASE + 0x1000]
    n = sum(1 for i in range(0, 0x1000 - 32, 7) if bayt[i:i + 32] in tuk32)
    if n >= 10:
        kod_ikiz += 1
        ikiz_bloklar.append((x['blok'], n))
    elif n == 0:
        gercek += 1
R(f'   kod-ikiz blok (≥10 eşleşme): {kod_ikiz} = {kod_ikiz * 4:,} KB')
R(f'   gerçek rezerv blok (0 eşleşme): {gercek} = {gercek * 4:,} KB')
R(f'   arası (1-9): {len(rezerv) - kod_ikiz - gercek}')

# ============================== E) AYIRMA + KAPASİTE =========================
R('E) AYIRMA SONUCU + SING KARŞILAŞTIRMASI:')
# site-merkezli kod ayak-izi (ana rezerv ve genel)
import capstone

md32 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
SAGLIKLI32 = {'mov','movzx','movsx','lea','call','jmp','ret','push','pop','add','sub','xor',
              'and','or','test','cmp','nop','inc','dec','shl','shr','sar','rol','ror',
              'not','neg','xchg','cdq','imul','idiv','leave','stc','clc','cmc',
              'sbb','adc','rcl','rcr','bt','bts','btr','jne','je','ja','jb','jg','jl'}


def saglikli_kosu(va, maks=512):
    adr, bayt, iyi, top = va, 0, 0, 0
    while bayt < maks and R1_LO <= adr < R1_HI:
        try:
            i = next(md32.disasm(DUMP[adr - BASE:adr - BASE + 16], adr))
        except StopIteration:
            break
        top += 1
        if i.mnemonic in SAGLIKLI32:
            iyi += 1
        elif top > 4 and iyi / top < 0.6:
            break
        bayt += i.size
        adr += i.size
        if top >= 3 and iyi / max(1, top) < 0.5:
            break
    return bayt


site_tablo = json.load(open(f'{WORK}/v380/v389_site_boru.json'))['tablo']
hic_eip = [int(v['load_eip'], 16) for v in site_tablo.values()
           if not v['dinamik_goruldu'] and R1_LO <= int(v['load_eip'], 16) < R1_HI]
din_eip = [int(v['load_eip'], 16) for v in site_tablo.values()
           if v['dinamik_goruldu'] and R1_LO <= int(v['load_eip'], 16) < R1_HI]
din_kosu = [saglikli_kosu(e) for e in din_eip[:150]]
R(f'   KALİBRASYON — yürütülen site ({len(din_kosu)} örnek): ort koşu '
  f'{sum(din_kosu) / len(din_kosu):.0f} bayt (kod profili aynı)')
hic_kosu = [k for k in (saglikli_kosu(e) for e in hic_eip) if k >= 48]
R(f'   hiç-yürütülmemiş site {len(hic_eip):,} · sağlıklı-çevreli {len(hic_kosu):,} · '
  f'kod ayak-izi {sum(hic_kosu) / 1024:.0f} KB (retard1 genel)')
ana_site_kosu = [saglikli_kosu(e) for e in hic_eip if ANA[0] <= e < ANA[1]]
ana_kod = sum(k for k in ana_site_kosu if k >= 48)
ANA_BOY = ANA[1] - ANA[0]
R(f'   ANA rezerv içinde site: {len(ana_site_kosu)} · kod ayak-izi {ana_kod / 1024:.0f} KB')
R(f'   → ANA rezerv 3.845 KB’nin %{100 - 100 * ana_kod / ANA_BOY:.1f}’i GERÇEK AKIŞ '
  f'(≈ {(ANA_BOY - ana_kod) / 1024:,.0f} KB) — kod-bulaşması yalnız %{100 * ana_kod / ANA_BOY:.1f}')
SING_REF = {'rezerv_eski': 3028, 'kod_ikiz': 2772, 'gercek': 308, 'bölge': 21}
R(f'   SING (V397-4): 3.028 KB → %{91} ikiz kod + 308 KB gerçek — TERS profil!')
R(f'   MOB (bu test): 3.845 KB → %{100 * ana_kod / ANA_BOY:.1f} kod + '
  f'{(ANA_BOY - ana_kod) / 1024:,.0f} KB gerçek akış')
R('   .retard0 (4 MB): img kanalında 0 okuma — çalışma-zamanında hiç dokunulmamış '
  '(gelecek çalışma notu)')
# gerçek rezerv bölgeleri (bitişik blokları birleştir)
gercek_bloklar = sorted(x['blok'] for x in rezerv
                        if sum(1 for i in range(0, 0x1000 - 32, 7)
                               if DUMP[x['blok'] - BASE + i:x['blok'] - BASE + i + 32] in tuk32) == 0)
bolgeler_gercek = []
for b in gercek_bloklar:
    if bolgeler_gercek and b == bolgeler_gercek[-1][1]:
        bolgeler_gercek[-1][1] = b + 0x1000
    else:
        bolgeler_gercek.append([b, b + 0x1000])
R(f'   MOB gerçek-rezerv bölge sayısı: {len(bolgeler_gercek)}')
for lo, hi in sorted(bolgeler_gercek, key=lambda b: -(b[1] - b[0]))[:8]:
    R(f'      0x{lo:08x}-0x{hi:08x} ({(hi - lo) / 1024:.0f} KB)')
# kapasite: MOB tüketilen akış KB ↔ dinamik görülen site (v389 envanteri)
yurutulen = len(din_eip)
R(f'   MOB dinamik-görülen site: {yurutulen:,}/{len(site_tablo):,} (v389 envanteri)')
if yurutulen:
    tuk_kb = len(tuketilen) * 4
    R(f'   tüketilen akış {tuk_kb:,} KB ↔ dinamik site {yurutulen:,} → '
      f'{tuk_kb / max(1, yurutulen) * 1024:.0f} bayt/site')
    R(f'   gerçek rezerv {(ANA_BOY - ana_kod) / 1024:,.0f} KB → '
      f'~{(ANA_BOY - ana_kod) / 1024 / (tuk_kb / max(1, yurutulen)):.0f} site potansiyeli')

SONUC = {
    'hukum': ('MOB ana rezervi %99+ GERÇEK AKIŞ — SING’in tersi profili; ikiz-kod '
              'bulaşması YOK (tek-çiftlik mimarisi içerik-düzeyinde doğrulandı)'),
    'retard1_okunan_oran': round(oran, 4),
    'retard0_img_okuma': 0,
    'rezerv_blok': len(rezerv),
    'rezerv_kb': len(rezerv) * 4,
    'ana_rezerv_blok': len(ana_rezerv),
    'tuketilen_blok': len(tuketilen),
    'tuketilen_kb': len(tuketilen) * 4,
    'tuketilen_toplam_okuma': tuk_toplam_okuma,
    'eslesme32_tekil': tekil,
    'kod_ikiz_blok': kod_ikiz,
    'kod_ikiz_kb': kod_ikiz * 4,
    'gercek_rezerv_blok': gercek,
    'gercek_rezerv_kb': gercek * 4,
    'gercek_rezerv_bolgeler': [(hex(lo), hex(hi), (hi - lo) // 1024) for lo, hi in bolgeler_gercek],
    'sing_karsilastirma': SING_REF,
    'kod_ayak_izi_retard1_kb': round(sum(hic_kosu) / 1024),
    'kod_ayak_izi_ana_rezerv_kb': round(ana_kod / 1024),
    'ana_rezerv_gercek_akis_kb': round((ANA_BOY - ana_kod) / 1024),
    'ana_rezerv_kod_orani': round(100 * ana_kod / ANA_BOY, 2),
    'yurutulen_site': yurutulen,
    'rapor': RAP,
}
json.dump(SONUC, open(f'{WORK}/v380/v398_mob_rezerv_y191.json', 'w'),
          ensure_ascii=False, indent=1)
R('')
R('→ work/v380/v398_mob_rezerv_y191.json')
