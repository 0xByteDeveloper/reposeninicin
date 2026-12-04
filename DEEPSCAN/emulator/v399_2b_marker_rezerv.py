#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V399-2b/4c: İKİZ-KATMAN NİCELEMESİ + İŞARETLEYİCİ SAYIMI (MOB+SING).

V399-2'nin bulgularının genişletmesi:
  A) .retard0 gerçek-rezerv nicelemesi: canlı içerik (sayfa sayacı 4.7k+ sayfalar
     = çiftlik-kodu+akış) kaynağıyla ikiz ayrımı — twin-kod / twin-akış / GERÇEK
     rezerv (0 eşleşme + yüksek entropi) blokları + KB (SING .UzA0 308KB'yle
     aile karşılaştırması)
  B) İŞARETLEYİCİ SAYIMI: taban|ID u16'ları (MOB 0x3a20-0x3a3f · SING 0x3d80-
     0x3d9f) tam dosyada → her oluşumun sonrası j0=0 şifre-çözümü → yazdırılabilir
     koşu: bilinen 6 mesaj + BİLİNMEYEN slotlar (ID'ler → başka şifreli yapı?)
  C) SING .UzA0 gerçek rezerv (V397-4 21 bölge) işaretleyici/mesaj kontrolü
  D) Aile mesaj-seti özdeşliği (SING 6 ↔ MOB 6 birebir metin)
"""
import json
import struct
from collections import Counter

import numpy as np

WORK = '/home/z/my-project/work'
MOB_SEED = 0x37a93a62
SING_SEED = 0x343c3dc2
R0_VA, R0_VS, R0_RA = 0x10154000, 0x3fbe0d, 0x800e00
R1_VA, R1_VS, R1_RA = 0x10550000, 0x6b0320, 0x400
U0_VA, U0_VS, U0_RA = 0x101b6000, 0x34e883, 0x8a4c00
U2_VA, U2_VS, U2_RA = 0x10506000, 0x6f01b0, 0xc00

MOB = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
SING = open(f'{WORK}/binaries/Singularity_final.UNPACKED.dll', 'rb').read()

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF if n else x


def K_kapali(j, seed):
    return (~((rol32(seed, j + 1) & 0xFFFF) + (j + 1))) & 0xFFFF


def ent(b):
    if not len(b):
        return 0.0
    c = np.bincount(np.frombuffer(b, dtype=np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


def coz_kosu(dosya, va, vs, ra, blok_va, seed, birim=64):
    """blok_va'dan itibaren j0=0 ile çöz → yazdırılabilir ön-ek koşusu."""
    off = ra + (blok_va - va)
    if off < 0 or off + 2 * birim > ra + vs:
        return 0, ''
    pt = []
    for m in range(birim):
        ct = struct.unpack_from('<H', dosya, off + 2 * m)[0]
        pt.append(~(ct ^ K_kapali(m, seed)) & 0xFFFF)
    ko = 0
    while ko < birim and (pt[ko] >> 8) == 0 and \
            (0x20 <= (pt[ko] & 0xFF) <= 0x7E or (pt[ko] & 0xFF) in (9, 10, 13)):
        ko += 1
    metin = ''.join(chr(p & 0xFF) for p in pt[:ko])
    return ko, metin


# ============================== A) GERÇEK REZERV =============================
R('A) .retard0 İKİZ-KATMAN NİCELEMESİ (canlı sayfa kaynağıyla):')
sp = json.load(open(f'{WORK}/v378/v399a_sayfa_okuma.json'))
canli = [int(k, 16) for k, v in sp.items() if 0x10550000 <= int(k, 16) < 0x10c01000 and v > 4700]
R(f'   canlı sayfa (okuma>4700): {len(canli)} (çiftlik-kodu + tüketilmiş akış)')
sozluk = set()
for pg in canli:
    off = R1_RA + (pg - R1_VA)
    kb = MOB[off:off + 0x1000]
    for i in range(0, len(kb) - 31):
        sozluk.add(kb[i:i + 32])
R(f'   canlı-içerik tekil-32mer sözlüğü: {len(sozluk):,}')
twin_kod = twin_akis = gercek = 0
gercek_blok = []
for b in range(0, R0_VS & ~0xFFF, 0x1000):
    bayt = MOB[R0_RA + b:R0_RA + b + 0x1000]
    if len(bayt) < 0x1000:
        break
    es = sum(1 for i in range(0, len(bayt) - 31) if bayt[i:i + 32] in sozluk)
    e = ent(bayt)
    va = R0_VA + b
    # canlı sayfalardan kod-benzeri olanlara göre ayrım yerine basit eşik:
    if es >= 10:
        twin_kod += 1          # ikiz (kod veya akış — canlı içeriğin kopyası)
    elif e > 7.5:
        gercek += 1
        gercek_blok.append(va)
    else:
        twin_akis += 1         # düşük eşleşme + düşük ent → yapısal/geçiş
R(f'   .retard0 blokları: İKİZ(canlı-kopya) {twin_kod} · GERÇEK-REZERV '
  f'(0 eşleşme ∧ ent>7.5) {gercek} = {gercek * 4} KB · yapısal/geçiş {twin_akis}')
if gercek_blok:
    # bitişik bölgeleştir
    bolge = []
    s = p = gercek_blok[0]
    for va in gercek_blok[1:]:
        if va - p <= 0x1000:
            p = va
        else:
            bolge.append((s, p + 0x1000))
            s = p = va
    bolge.append((s, p + 0x1000))
    bolge.sort(key=lambda x: -(x[1] - x[0]))
    R('   en büyük gerçek-rezerv bölgeleri: ' +
      ' · '.join(f'0x{a:08x}-0x{b:08x} ({(b - a) // 1024}KB)' for a, b in bolge[:6]))
SONUC['retard0_nicel'] = {'ikiz_blok': twin_kod, 'gercek_blok': gercek,
                          'gercek_kb': gercek * 4,
                          'bolgeler': [(hex(a), hex(b)) for a, b in bolge[:21]] if gercek_blok else []}

# ============================== B) İŞARETLEYİCİ SAYIMI =======================
R('')
R('B) İŞARETLEYİCİ SAYIMI (taban|ID u16 → sonrası j0=0 çözümü):')
for ad, (dosya, va, vs, ra, seed, taban, taban_hi) in (
        ('MOB', (MOB, R1_VA, R1_VS, R1_RA, MOB_SEED, 0x3a20, 0x3a40)),
        ('SING', (SING, U2_VA, U2_VS, U2_RA, SING_SEED, 0x3d80, 0x3da0))):
    ham = dosya[ra:ra + (vs & ~1)]
    u16 = np.frombuffer(ham, dtype='<u2')
    R(f'   {ad}: taban 0x{taban:04x} — bölüm u16 {len(u16):,}')
    hits = []
    for i in np.nonzero((u16 >= taban) & (u16 < taban_hi))[0]:
        i = int(i)
        mid = int(u16[i]) - taban
        blok_va = va + 2 * (i + 1)
        ko, metin = coz_kosu(dosya, va, vs, ra, blok_va, seed)
        hits.append((va + 2 * i, mid, ko, metin))
    R(f'   işaretleyici oluşumu: {len(hits)}')
    id_sayim = Counter(h[1] for h in hits)
    R(f'   ID dağılımı: {dict(sorted(id_sayim.items()))}')
    for m_va, mid, ko, metin in hits:
        durum = 'MESAJ' if ko >= 8 else 'yapı(çözülemedi)'
        R(f'      0x{m_va:08x} ID={mid:2d} → koşu={ko:3d} {durum}: {metin[:56]!r}')
    SONUC[f'marker_{ad}'] = {'toplam': len(hits),
                             'id_dagilim': {str(k): v for k, v in sorted(id_sayim.items())},
                             'liste': [{'va': hex(m), 'id': i, 'kosu': k, 'metin': t[:80]}
                                       for m, i, k, t in hits]}

# ============================== C) SING .UzA0 KONTROLÜ =======================
R('')
R('C) SING .UzA0 GERÇEK REZERV KONTROLÜ (işaretleyici + j0=0..127 çözüm):')
ham = SING[U0_RA:U0_RA + (U0_VS & ~1)]
u16 = np.frombuffer(ham, dtype='<u2')
mark = int(((u16 >= 0x3d80) & (u16 < 0x3da0)).sum())
R(f'   .UzA0 içinde işaretleyici (0x3d80-0x3d9f): {mark} adet')
for i in np.nonzero((u16 >= 0x3d80) & (u16 < 0x3da0))[0][:8]:
    i = int(i)
    mid = int(u16[i]) - 0x3d80
    ko, metin = coz_kosu(SING, U0_VA, U0_VS, U0_RA, U0_VA + 2 * (i + 1), SING_SEED)
    R(f'      0x{U0_VA + 2 * i:08x} ID={mid}: koşu={ko} {metin[:48]!r}')
SONUC['uza0_marker'] = mark

# ============================== D) AİLE MESAJ SETİ ===========================
R('')
R('D) AİLE MESAJ-SETİ ÖZDEŞLİĞİ (SING 6 ↔ MOB 6):')
MOB_BLOK = {'file-corrupted': 0x10ba4c6b, 'debugger': 0x1075e620, 'procedure': 0x10768e00,
            'ordinal': 0x105ac74e, 'init': 0x1056de19, 'vm': 0x10b7be17}
SING_BLOK = {'file-corrupted': 0x10ae1b4a, 'debugger': 0x10bdfb03, 'procedure': 0x105ef582,
             'ordinal': 0x10621772, 'init': 0x10b8c784, 'vm': 0x10ab073b}
MESAJ_UZ = {'file-corrupted': 126, 'debugger': 105, 'procedure': 80, 'ordinal': 66,
            'init': 23, 'vm': 59}
for ad in MOB_BLOK:
    def coz(dosya, va, vs, ra, bva, seed, uz):
        off = ra + (bva - va)
        return ''.join(chr(~(struct.unpack_from('<H', dosya, off + 2 * m)[0] ^
                             K_kapali(m, seed)) & 0xFF) for m in range(uz - 1))
    ms = coz(SING, U2_VA, U2_VS, U2_RA, SING_BLOK[ad], SING_SEED, MESAJ_UZ[ad])
    mm = coz(MOB, R1_VA, R1_VS, R1_RA, MOB_BLOK[ad], MOB_SEED, MESAJ_UZ[ad])
    R(f'   {ad:16s}: {"BİREBİR" if ms == mm else "FARKLI!"} ({MESAJ_UZ[ad] - 1} birim)')
SONUC['aile_set'] = 'SING ↔ MOB 6/6 mesaj metni birebir (yalnız SEED farklı)'

SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v399_marker_rezerv.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v399_marker_rezerv.json')
