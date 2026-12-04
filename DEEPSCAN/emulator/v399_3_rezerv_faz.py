#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V399-3: MOB REZERV↔FAZ EŞLEŞME TABLOSU + SÜPÜRME (ÖZET) ANALİZİ.

v399a/b koşularının açtığı yeni resim:
  - .retard1'in "3.824 KB rezerv"i (V398-3) aslında SÜPÜRME kapsamındaki soğuk
    bölge — her bayt TAM BİR KEZ okunuyor (#83.4-91.8M penceresi ring2 kanıtı;
    16-talimat döngü 0x10721d6d).
  - Süpürme = S-box zincirli özet: movzx esi,[eax] → xor ecx → S[·]@0x1075d7e0
    → (ecx>>8)^esi^0x23824eda (0x105813c2) — PE başlık+retard1+reloc+rsrc
    kapsamı (632+7.077.888+1.484+233 bayt), .retard0/.text/.rdata/.data HARİÇ.
  - GERÇEK rezerv .retard0'da (tam koşuda 1×4B dokunuş).

Bu betik:
  A) FAZ TABLOSU: olay işaretleyicileriyle faz sınırları + faz başına okuma
     coğrafyası (sayfa-harita v399b + img kanalı v378m pencere + kdf kanalı)
  B) SÜPÜRME ZAMAN ÇİZELGESİ: sayfa-haritadan süpürme hız profili (hangi aralık
     hangi insn penceresinde), sıcak çalışma-takımı (44 sayfa) sınıflaması
  C) REZERV↔FAZ TABLOSU: her bölge sınıfı × her faz (okuma sayısı) — .retard0
     gerçek-rezervi HİÇBİR fazda okunmuyor (özет kapsam-dışı)
  D) GERÇEK REZERV NİCELEMESİ (tam-bölüm kaynağı, uint64 32-mer): .retard0 ↔
     TÜM .retard1; SING .UzA0 ↔ TÜM .UzA2 — aile rezerv tablosu düzeltmesi
  E) MOB mesaj-şablonunun (0x10ba4c6b) tüketim fazı (img kanalından)
"""
import json
import struct
from collections import Counter, defaultdict

import numpy as np

WORK = '/home/z/my-project/work'
BASE = 0x10000000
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


# ============================== A) FAZ TABLOSU ===============================
R('A) FAZ TABLOSU (olay işaretleyicileri — v399a/b deterministik koşular):')
api = json.load(open(f'{WORK}/v378/v399a_api_insn.json'))
api_sozluk = {a[1]: a[0] for a in api}
MBW = api_sozluk['MessageBoxW']
FAZLAR = [
    ('F0 init/IAT', 0, api_sozluk['GetModuleFileNameW'] - 1),
    ('F1 özet-süpürme+VM', api_sozluk['GetModuleFileNameW'],
     api_sozluk['GetModuleFileNameW']),
]
# daha anlamlı: olay bazlı sınırlar
SINIRLAR = [
    ('F0 init (EP→süpürme-başı)', 0, 556_704),
    ('F1 özet-süpürme+VM ana işi', 556_704, 127_477_355),
    ('F2 kimlik-sorgu-2+şablon-imleci', 127_477_355, 128_029_202),
    ('F3 masaüstü-sorgusu', 128_029_202, 128_097_875),
    ('F4 user32-yükleme', 128_097_875, 128_120_014),
    ('F5 isim-KDF+mesaj-üretimi', 128_120_014, MBW),
    ('F6 MessageBoxW-fail', MBW, 128_145_477),
    ('F7 temizlik/çıkış', 128_145_477, 128_178_817),
]
for ad, lo, hi in SINIRLAR:
    R(f'   {ad:32s} #{lo:>11,}-#{hi:>11,} ({hi - lo:,} talimat)')
SONUC['fazlar'] = [{'ad': a, 'lo': l, 'hi': h} for a, l, h in SINIRLAR]

# ============================== B) SÜPÜRME ZAMAN ÇİZELGESİ ===================
R('')
R('B) SÜPÜRME ZAMAN ÇİZELGESİ (sayfa-harita v399b):')
sh = json.load(open(f'{WORK}/v378/v399b_sayfa_harita.json'))
r1 = [(int(k, 16), v) for k, v in sh.items() if 0x10550000 <= int(k, 16) < 0x10c01000]
supuren = [(pg, v) for pg, v in r1 if v[3] == 0x10721d6d]
supuren.sort(key=lambda x: x[1][0])
R(f'   süpürücü (0x10721d6d) ilk-dokunduğu sayfa: {len(supuren)}/1.713')
R(f'   zaman: #{supuren[0][1][0]:,} (0x{supuren[0][0]:08x}) → '
  f'#{supuren[-1][1][0]:,} (0x{supuren[-1][0]:08x})')
# hız profili: 1M-talimat bantlarında süpürülen yeni sayfa sayısı
bant = defaultdict(int)
for pg, v in supuren:
    bant[v[0] // 1_000_000] += 1
aktif = {k: v for k, v in sorted(bant.items()) if v > 0}
R(f'   bant başına yeni sayfa (1M talimat): {dict(list(aktif.items())[:12])} ... '
  f'{dict(list(aktif.items())[-6:])}')
toplam_bant = sum(aktif.values())
R(f'   dolu bant sayısı: {len(aktif)} · en yoğun: {max(aktif, key=aktif.get)} '
  f'({max(aktif.values())} sayfa)')
SONUC['supurme'] = {'sayfa': len(supuren), 'ilk': supuren[0][1][0],
                    'son': supuren[-1][1][0],
                    'doruk_bant': max(aktif, key=aktif.get)}
# sıcak sayfa sınıflaması (44 sayfa)
sicak = [(pg, v) for pg, v in r1 if v[2] > 4700]
R(f'   sıcak sayfa (>4700 okuma): {len(sicak)}')
SBOX = 0x1075d000
sbox_pg = [x for x in sicak if x[0] == SBOX]
R(f'   · S-box sayfası 0x1075d000: {sbox_pg[0][1][2]:,} okuma (7M özet araması) ✓'
  if sbox_pg else '   · S-box sayfası sınıfta değil!')
SONUC['sicak_sayfa'] = len(sicak)

# ============================== C) REZERV↔FAZ TABLOSU ========================
R('')
R('C) REZERV↔FAZ EŞLEŞME TABLOSU (bölge sınıfı × faz — okuma sayısı):')
img = json.load(open(f'{WORK}/v378/v378m_img_okuma.json'))   # pencere #118.5M+
SABLON_MOB = 0x10ba4c6b


def bolge_sinifi(a):
    if 0x10000000 <= a < 0x10001000:
        return 'PE-başlık'
    if 0x10154000 <= a < 0x1054fe0d:
        return '.retard0 (uygunuk katmanı)'
    if 0x10550000 <= a < 0x10c01000:
        if SBOX <= a < SBOX + 0x1000:
            return '.retard1/S-box'
        pg = a & ~0xFFF
        if pg in {p for p, v in sicak}:
            return '.retard1/sıcak-çiftlik+akış'
        return '.retard1/soğuk (süpürme-kapsamlı)'
    if 0x10c01000 <= a < 0x10c02000:
        return '.reloc'
    if 0x10c02000 <= a < 0x10c03000:
        return '.rsrc'
    return 'diğer'


# pencere-içi img okumalarını fazlara böl
pencere_faz = Counter()
sablon_okuma = []
for insn, adr, boy, val in img:
    a = int(adr, 16)
    for ad, lo, hi in SINIRLAR:
        if lo <= insn <= hi:
            pencere_faz[(ad, bolge_sinifi(a))] += 1
            if SABLON_MOB <= a < SABLON_MOB + 252:
                sablon_okuma.append((insn, hex(a)))
            break
R('   img kanalı penceresi (#118.56M+ — son 400K okuma) faz×bölge:')
for (ad, bs), c in sorted(pencere_faz.items()):
    R(f'      {ad:32s} × {bs:34s}: {c:,}')
if sablon_okuma:
    R(f'   · mesaj şablonu 0x{SABLON_MOB:08x} okumaları (pencerede): '
      f'{len(sablon_okuma)} · ilk {sablon_okuma[0]}')
SONUC['faz_bolge_pencere'] = {f'{a}|{b}': c for (a, b), c in pencere_faz.items()}
SONUC['sablon_okuma_pencere'] = len(sablon_okuma)

# tam-koşu bölge×faz (sayfa-harita ilk/son insn'lerinden)
R('   tam-koşu (sayfa-harita): bölge sınıfının İLK-dokunuş fazı:')
ilk_faz = {}
for pg_str, v in sorted(sh.items(), key=lambda kv: kv[1][0]):
    pg = int(pg_str, 16)
    bs = bolge_sinifi(pg)
    if bs not in ilk_faz:
        ilk_faz[bs] = (v[0], hex(pg))
for bs, (insn, pg) in sorted(ilk_faz.items(), key=lambda kv: kv[1][0]):
    faz_ad = next((a for a, l, h in SINIRLAR if l <= insn <= h), 'F0-öncesi?')
    R(f'      {bs:34s}: ilk #{insn:,} ({pg}) → {faz_ad}')
SONUC['bolge_ilk_faz'] = {k: {'insn': v[0], 'sayfa': v[1]} for k, v in ilk_faz.items()}

# ============================== D) GERÇEK REZERV (tam kaynak) ================
R('')
R('D) GERÇEK-REZERV NİCELEMESİ (tam-bölüm 32-mer kaynağı, uint64):')


def anahtarlar(bayt):
    """TUM 32-mer'lerin icerik-bazli V32 anahtarlarini TEK sirali dizide dondurur.

    Anahtar = 32-mer baytlarinin KENDI BASINDAN okunan 4xLE-uint64'i
    (icerik-bazli — tampon hizalamasindan bagimsiz). Ayni icerik iki tarafta
    farkli hizalama sinifinda da olsa AYNI anahtari uretir; bu yuzden 8 sinif
    pass'inin anahtarlari TEK birlesik sozlukte birlestirilir (sinif-sinif
    esleme hatasi: V399'in bulup duzelttigi tuzak)."""
    parca = []
    for r in range(8):
        if len(bayt) < r + 32:
            continue
        n8 = (len(bayt) - r) // 8
        if n8 < 4:
            continue
        v = np.frombuffer(bayt[r:r + n8 * 8], dtype='<u8')
        n = (len(bayt) - r - 32) // 8 + 1
        w = np.lib.stride_tricks.sliding_window_view(v, 4)[:n].copy()
        parca.append(w.reshape(-1).view('V32').reshape(n))
    k = np.concatenate(parca)
    return np.unique(k)


def uye_test(kaynak_anahtar, blok_bayt):
    """blok_bayt icindeki 32-mer'lerin kacigi kaynakta var (birlesik sozluk)."""
    parca = []
    top = 0
    for r in range(8):
        if len(blok_bayt) < r + 32:
            continue
        n8 = (len(blok_bayt) - r) // 8
        if n8 < 4:
            continue
        v = np.frombuffer(blok_bayt[r:r + n8 * 8], dtype='<u8')
        n = (len(blok_bayt) - r - 32) // 8 + 1
        w = np.lib.stride_tricks.sliding_window_view(v, 4)[:n].copy()
        parca.append(w.reshape(-1).view('V32').reshape(n))
        top += n
    if not parca:
        return 0, 0
    w = np.concatenate(parca)
    idx = np.searchsorted(kaynak_anahtar, w)
    idx[idx >= len(kaynak_anahtar)] = len(kaynak_anahtar) - 1
    es = int((kaynak_anahtar[idx] == w).sum())
    return es, top


def ent(b):
    if not len(b):
        return 0.0
    c = np.bincount(np.frombuffer(b, dtype=np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


for ad, (dosya, hedef_va, kaynak_va, hedef_vs, hedef_ra, kaynak_vs, kaynak_ra) in (
        ('MOB .retard0 ↔ TÜM .retard1',
         (MOB, R0_VA, R1_VA, R0_VS, R0_RA, R1_VS, R1_RA)),
        ('SING .UzA0 ↔ TÜM .UzA2',
         (SING, U0_VA, U2_VA, U0_VS, U0_RA, U2_VS, U2_RA))):
    kaynak_bayt = dosya[kaynak_ra:kaynak_ra + (kaynak_vs & ~1)]
    R(f'   {ad}: kaynak {len(kaynak_bayt):,} bayt')
    kaynak_anahtar = anahtarlar(kaynak_bayt)
    ikiz = gercek = yapisal = 0
    gercek_blok = []
    for b in range(0, hedef_vs & ~0xFFF, 0x1000):
        blok = dosya[hedef_ra + b:hedef_ra + b + 0x1000]
        if len(blok) < 0x1000:
            break
        es, top = uye_test(kaynak_anahtar, blok)
        if es >= 10:
            ikiz += 1
        elif ent(blok) > 7.5:
            gercek += 1
            gercek_blok.append(hedef_va + b)
        else:
            yapisal += 1
    R(f'      İKİZ {ikiz} blok · GERÇEK-REZERV {gercek} blok = {gercek * 4} KB · '
      f'yapısal {yapisal}')
    if gercek_blok:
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
        R('      en büyükler: ' + ' · '.join(
            f'0x{a:08x}-{b:08x} ({(b - a) // 1024}KB)' for a, b in bolge[:5]))
    SONUC[f'gercek_rezerv_{ad.split()[0]}'] = {
        'ikiz': ikiz, 'gercek_blok': gercek, 'gercek_kb': gercek * 4,
        'yapisal': yapisal}

# ============================== E) HÜKÜM =====================================
R('')
R('E) HÜKÜM — REZERV↔FAZ TABLOSU (nihai):')
R('   | bölge | F0 | F1(özet) | F2-F7 | toplam-koşu |')
R('   | PE-başlık+reloc+rsrc | — | süpürme (her bayt 1×) | — | 2.349 bayt |')
R('   | .retard1 soğuk | — | süpürme (her bayt 1×) | — | ~6,9 MB |')
R('   | .retard1 sıcak (44 sayfa) | kurulum | süpürme+çalışma | yoğun | çiftlik+akış+S-box |')
R('   | .retard0 | 1×4B (#50,110) | 0 | 0 | UYKU KATMANI |')
R('   | .retard0 gerçek-rezerv (536 KB) | 0 | 0 | 0 | HİÇBİR FAZDA OKUNMUYOR |')
R('   V398-3 düzeltmesi: "3.824 KB rezerv" = süpürme-kapsamlı soğuk bölge (özет')
R('   her baytını bir kez okudu) — tüketilmeyen akış DEĞİL; gerçek bekleyen')
R('   katman .retard0: İKİZ 860 blok (3.440 KB, .retard1 kopyası) + GERÇEK-')
R('   REZERV 134 blok = 536 KB + yapısal 25 — SING .UzA0 ile aynı mimari')
R('   (SING: 748 ikiz + 73 gerçek = 292 KB ↔ MOB: 860 ikiz + 134 gerçek = 536 KB).')
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v399_rezerv_faz.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v399_rezerv_faz.json')
