#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V396-2: VMP394 .qWo GÖSTERİCİ TABLOSUNUN MOTOR TÜKETİM-KODU ANALİZİ.

V395-3'ün dürüst sınırı: 'kesin semantik (u16'in ne seçtiği) motor tüketim-kodu
analizi gerektirir'. Bu betik o analizi yapar:

  A) tablonun yeniden inşası + YAPI testleri (V395-3'te yapılmamış olanlar):
     - RVA koşu yapısı (tablo sıralı mı, akış mı, küme küme mi?)
     - u16 dizi testi: sarılı konum-sayacı hipotezi (u16[i+1] == u16[i]+1 mod 2^16)
     - küme-içi/küme-arası örgütlenme
  B) TÜKETİCİ ARANIŞI (yeni):
     - .pdata (RUNTIME_FUNCTION dizini) → .text VE .qWo içindeki GERÇEK işlev
       sınırları (x64 unwind kayıtları — yanlış-hizalamaya bağışık)
     - tüm işlevlerin çözümlemesi → tablo bölgesine [0x2578424, 0x2782FC2) işaret
       eden rip-göreli lea/mov + imm64 başvuruları
     - ham bayt-taraması (hizalamadan bağımsız): lea/mov [rip+disp32] kalıpları
       + veri bölümlerinde tablo-içi qword göstericiler
  C) bulunan tüketicinin semantiği + 121-bayt pencerelerin karşılaştırması

Çıktı: work/v380/v396_vmp394_tuketim.json
"""
import json
import struct
from collections import Counter

import numpy as np
import capstone

WORK = '/home/z/my-project/work'
KOK = f'{WORK}/binaries/cozulen'
QWO_YOL = f'{KOK}/VMP394_ORJ_dst2549000.bin'
TEXT_YOL = f'{KOK}/VMP394_ORJ_dst1000.bin'
RDATA_YOL = f'{KOK}/VMP394_ORJ_dst1045000.bin'
DATA_YOL = f'{KOK}/VMP394_ORJ_dst241e000.bin'
PDATA_YOL = f'{KOK}/VMP394_ORJ_dst245a000.bin'
GFIDS_YOL = f'{KOK}/VMP394_ORJ_dst2547000.bin'
RDATA_RVA0 = 0x1045000
DATA_RVA0 = 0x241e000
PDATA_RVA0 = 0x245a000
GFIDS_RVA0 = 0x2547000
TEXT_RVA0 = 0x1000
QWO_RVA0 = 0x2549000

qwo = open(QWO_YOL, 'rb').read()
text = open(TEXT_YOL, 'rb').read()
rdata = open(RDATA_YOL, 'rb').read()
data = open(DATA_YOL, 'rb').read()
pdata = open(PDATA_YOL, 'rb').read()
gfids = open(GFIDS_YOL, 'rb').read()

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


# ============================== A) TABLO YAPISI ==============================
TAB0, TAB1 = 0x3f424, 0x239fc2
alan = qwo[TAB0:TAB1]
g_adet = len(alan) // 6
rva = np.zeros(g_adet, dtype=np.int64)
u16 = np.zeros(g_adet, dtype=np.int64)
for i in range(g_adet):
    o = i * 6
    rva[i] = int.from_bytes(alan[o:o + 4], 'little')
    u16[i] = int.from_bytes(alan[o + 4:o + 6], 'little')

R('A) TABLO YENİDEN İNŞASI:')
R(f'   bölge [{TAB0:#x},{TAB1:#x}) = {len(alan):,} bayt · giriş {g_adet:,}')
R(f'   (V395-3: 345.925 — {"UYUM" if g_adet == 345925 else "FARKLI: " + str(g_adet-345925)})')
text_rva1 = TEXT_RVA0 + len(text)
text_ici = (rva >= TEXT_RVA0) & (rva < text_rva1)
R(f'   .text-içi: {text_ici.sum():,} · sıfır: {(rva==0).sum():,} · '
  f'.text-dışı sıfır-olmayan: {((~text_ici)&(rva!=0)).sum():,}')

# A1: koşu yapısı (ardışık aynı-RVA)
kosular = []
bas = 0
for i in range(1, g_adet):
    if rva[i] != rva[bas]:
        kosular.append(i - bas)
        bas = i
kosular.append(g_adet - bas)
kd = Counter(kosular)
R(f'A1) aynı-RVA koşuları: {len(kosular):,} koşu · uzunluk dağılımı '
  f'(ilk 8): {dict(sorted(kd.items())[:8])} · en uzun {max(kosular):,}')

# A2: koşu-içi RVA monotonluğu — tablo sıralı mı?
fark = np.diff(rva)
R(f'A2) ardışık RVA farkı: artan {(fark>0).sum():,} · azalan {(fark<0).sum():,} · '
  f'eşit {(fark==0).sum():,}')

# A3: u16 SARILI KONUM-SAYACI testi (tablo = olay günlüğü hipotezi)
d16 = (u16[1:] - u16[:-1]) & 0xFFFF
art1 = int((d16 == 1).sum())
R(f'A3) u16 ardışık farkı == +1 (mod 2^16): {art1:,}/{g_adet-1:,} '
  f'(%{100*art1/(g_adet-1):.2f}) → sarılı sayaç hipotezi '
  f'{"KABUL" if art1 > (g_adet-1)*0.5 else "RED"}')
# u16 ile giriş indeksi korelasyonu (sarılı konum)
idx_mod = np.arange(g_adet) & 0xFFFF
eslesen = int((idx_mod == u16).sum())
R(f'    u16 == index mod 2^16: {eslesen:,}/{g_adet:,} (%{100*eslesen/g_adet:.2f})')

# A4: küme örgütlenme — tablo küme-küme ardışık mı?
blok = rva >> 19  # 512KB blok
blok_degisim = int((np.diff(blok) != 0).sum())
tekil_blok = np.unique(blok)
R(f'A4) 512KB-blok kimlik değişimi: {blok_degisim:,} · tekil blok sayısı '
  f'{len(tekil_blok)} → {"KÜME-KÜME ARDIŞIK (blok-yapılı)" if blok_degisim < 200 else "KARIŞIK (akış)"}')
kume_say = Counter(blok.tolist())
R(f'    kümeler (blok-RVA → giriş): '
  f'{[(hex(int(b)), int(c)) for b, c in kume_say.most_common(30)]}')

# A5: u16 küresel istatistik
u16_tekil = np.unique(u16)
R(f'A5) u16 tekil değer: {len(u16_tekil):,} / 65.536 · min {u16.min()} · max {u16.max()}')
# en sıcak RVA'nın u16 dağılımı
en_sicak = Counter(rva.tolist()).most_common(1)[0]
sicak_u16 = sorted(set(u16[rva == en_sicak[0]].tolist()))
R(f'    en sıcak RVA {en_sicak[0]:#x} ({en_sicak[1]:,} giriş): {len(sicak_u16)} tekil u16')
if len(sicak_u16) > 100:
    d = np.diff(sicak_u16)
    R(f'    u16 boşlukları: ort {d.mean():.1f} · min {d.min()} · max {d.max()} · '
      f'tekrar(boşluk=1) oranı %{100*(d==1).mean():.1f}')

# ========================== B) TÜKETİCİ ARANIŞI ==========================
TABLO_RVA0 = QWO_RVA0 + TAB0
TABLO_RVA1 = QWO_RVA0 + TAB1
R('')
R('B) TÜKETİCİ ARANIŞI:')
R(f'   hedef bölge RVA [{TABLO_RVA0:#x},{TABLO_RVA1:#x}) '
  f'VA [0x142578424, 0x142782fc2)')

# B1: .pdata → işlev sınırları (GEÇERLİLİK filtresiyle: end>start, span<1MB,
# imaj-içi; zincir-unwind bayrağı olan atla)
IMG_SON = 0x5ac0000
fn_text, fn_qwo, fn_diger, fn_gecersiz = [], [], [], 0
for o in range(0, len(pdata) - 12, 12):
    s, e, u = struct.unpack_from('<III', pdata, o)
    if s == 0 and e == 0:
        break
    if not (0x1000 <= s < e <= IMG_SON and (e - s) <= 0x100000):
        fn_gecersiz += 1
        continue
    if u & 1:   # chained unwind — kapsam değil
        continue
    if TEXT_RVA0 <= s < TEXT_RVA0 + len(text):
        fn_text.append((s, e))
    elif QWO_RVA0 <= s < QWO_RVA0 + len(qwo):
        fn_qwo.append((s, e))
    else:
        fn_diger.append((s, e))
R(f'B1) .pdata işlevleri (geçerli): .text {len(fn_text):,} · .qWo {len(fn_qwo):,} · '
  f'diğer {len(fn_diger):,} · geçersiz {fn_gecersiz:,}')

# B2: hizalamadan-bağımsız bayt-taraması — rip-göreli lea/mov kalıpları
# lea r64,[rip+d32]: 48 8D /r (mod=00, rm=101) → hedef = RVA(tarama_ofseti)+insn_uzunluğu+d
# mov r64,[rip+d32]: 48 8B /r · call/jmp [rip+d32]: FF 15/25
def rip_tara(buf, rva0, etiket, tablo_only=True):
    """tarama konumu → (hedef_rva, kalıp_tipi, kod_rva) listesi — tablo bölgesine düşenler"""
    n = len(buf)
    hits = []
    # lea: 48 8D xx 05 dd dd dd dd (uzunluk 7)  — xx = 8*C+reg alanları
    # mov-yükleme: 48 8B xx 05 ... (uzunluk 7)
    # çağrı: FF 15 dd dd dd dd (uzunluk 6) · dallanma: FF 25 ...
    dizi = np.frombuffer(buf, dtype=np.uint8)
    for kalip, uzun, tip in ((b'\x48\x8d', 7, 'lea'), (b'\x48\x8b', 7, 'mov'),
                             (b'\xff\x15', 6, 'call'), (b'\xff\x25', 6, 'jmp')):
        aday = np.flatnonzero((dizi[:n - uzun] == kalip[0]) &
                              (dizi[1:n - uzun + 1] == kalip[1]))
        for pos in aday.tolist():
            modrm = buf[pos + 2]
            if tip in ('lea', 'mov'):
                if (modrm & 0xC7) != 0x05:
                    continue
            disp = struct.unpack_from('<i', buf, pos + uzun - 4)[0]
            hedef_rva = rva0 + pos + uzun + disp
            if TABLO_RVA0 <= hedef_rva < TABLO_RVA1:
                hits.append((hedef_rva, tip, rva0 + pos))
    return hits

hits_text = rip_tara(text, TEXT_RVA0, '.text')
hits_qwo = rip_tara(qwo, QWO_RVA0, '.qWo')
hits_rdata = rip_tara(rdata, RDATA_RVA0, '.rdata')
R(f'B2) rip-göreli tablo başvuruları: .text {len(hits_text)} · .qWo {len(hits_qwo)} · '
  f'.rdata {len(hits_rdata)}')
for h in hits_text[:10]:
    R(f'    .text {h[2]:#x}: {h[1]} → tablo+{h[0]-TABLO_RVA0:#x}')
for h in hits_qwo[:10]:
    R(f'    .qWo  {h[2]:#x}: {h[1]} → tablo+{h[0]-TABLO_RVA0:#x}')

# B3: imm64 gösterici taraması (movabs) + veri bölümlerinde tablo-içi qword
VA0, VA1 = 0x140000000 + TABLO_RVA0, 0x140000000 + TABLO_RVA1
def qword_tara(buf, rva0, etiket):
    dizi = np.frombuffer(buf, dtype=np.uint64)
    m = (dizi >= VA0) & (dizi < VA1)
    return [(rva0 + 8 * i, int(dizi[i])) for i in np.flatnonzero(m).tolist()]

q_rdata = qword_tara(rdata, RDATA_RVA0, '.rdata')
q_data = qword_tara(data, DATA_RVA0, '.data')
q_pdata = qword_tara(pdata, PDATA_RVA0, '.pdata')
R(f'B3) veri bölümlerinde tablo-içi qword gösterici: .rdata {len(q_rdata)} · '
  f'.data {len(q_data)} · .pdata {len(q_pdata)}')
for a, v in (q_rdata + q_data)[:10]:
    R(f'    {a:#x}: → 0x{v:x} (tablo+{v - VA0:#x})')

# B4: .text/.qWo içinde movabs imm64 (48 B8-BF) — ham tarama
def imm64_tara(buf, rva0):
    dizi = np.frombuffer(buf, dtype=np.uint8)
    hits = []
    n = len(dizi)
    aday = np.flatnonzero((dizi[:n-10] == 0x48) & (dizi[1:n-9] >= 0xB8) & (dizi[1:n-9] <= 0xBF))
    for pos in aday.tolist():
        v = struct.unpack_from('<Q', buf, pos + 2)[0]
        if VA0 <= v < VA1:
            hits.append((rva0 + pos, v))
    return hits

i_text = imm64_tara(text, TEXT_RVA0)
i_qwo = imm64_tara(qwo, QWO_RVA0)
R(f'B4) movabs imm64 tablo-içi: .text {len(i_text)} · .qWo {len(i_qwo)}')

# B5: tablo BAŞLIĞI mı? — tablo öncesi 0x3e000-0x3f424 bölgesinin dökümü
R('B5) tablo öncesi özek (0x3e000-0x3f424):')
oncek = qwo[0x3e000:0x3f424]
# qword/dword görünümü — anlamlı sayı ara (giriş sayısı 0x54815 = 345.925?)
GIRIS_HEX = f'{g_adet:x}'
for ad, fmt, boy in (('qword', '<Q', 8), ('dword', '<I', 4)):
    for o in range(0, len(oncek) - boy, boy):
        v = struct.unpack_from(fmt, oncek, o)
        v = v[0] if isinstance(v, tuple) else v
        if v in (g_adet, g_adet + 1, len(alan), len(alan) + 6):
            R(f'    0x{0x3e000+o:x}: {ad} = {v:,} (giriş/bayt sayısı!)')
# son 96 bayt oncesi hex
R(f'    0x3f3c4-0x3f424 son-96: {oncek[-96:].hex()}')
# tablo SONRASI 0x239fc2-0x23a100
sonrasi = qwo[0x239fc2:0x23a100]
R(f'    0x239fc2 sonrası ilk-96: {sonrasi[:96].hex()}')

# B6: .text içinden .qWo'ya TÜM rip-göreli başvurular (tablo dışı dahil)
QWO_RVA1 = QWO_RVA0 + len(qwo)
def rip_tara_bolum(buf, rva0, hedef_lo, hedef_hi):
    dizi = np.frombuffer(buf, dtype=np.uint8)
    hits = []
    n = len(buf)
    for kalip, uzun, tip in ((b'\x48\x8d', 7, 'lea'), (b'\x48\x8b', 7, 'mov'),
                             (b'\xff\x15', 6, 'call'), (b'\xff\x25', 6, 'jmp')):
        aday = np.flatnonzero((dizi[:n - uzun] == kalip[0]) & (dizi[1:n - uzun + 1] == kalip[1]))
        for pos in aday.tolist():
            modrm = buf[pos + 2]
            if tip in ('lea', 'mov') and (modrm & 0xC7) != 0x05:
                continue
            disp = struct.unpack_from('<i', buf, pos + uzun - 4)[0]
            hedef = rva0 + pos + uzun + disp
            if hedef_lo <= hedef < hedef_hi:
                hits.append((hedef, tip, rva0 + pos))
    return hits

text_qwo_ref = rip_tara_bolum(text, TEXT_RVA0, QWO_RVA0, QWO_RVA1)
R(f'B6) .text → .qWo rip-göreli başvuru (TÜM bölüm): {len(text_qwo_ref)}')
for h in text_qwo_ref[:15]:
    R(f'    .text {h[2]:#x}: {h[1]} → .qWo+{h[0]-QWO_RVA0:#x}')

# B7: .text içinde tablo-RVA / giriş-sayısı imm32'leri (RVA-aritmetiğiyle erişim)
sabitler = {'tablo_bas_rva': 0x2588424, 'qwo_rva0': 0x2549000,
            'giris_say': g_adet, 'giris_say_arti': g_adet + 1,
            'bayt_uzunluk': len(alan), 'tablo_son_rva': 0x2782fc2}
dizi_t = np.frombuffer(text, dtype=np.uint32)
sabit_hits = {}
for ad, deger in sabitler.items():
    m = np.flatnonzero(dizi_t == deger)
    sabit_hits[ad] = [[int(x) for x in m[:8]], int(len(m))]
    if len(m):
        R(f'B7) .text imm32 {ad} = {deger:#x}: {len(m)} konum — ilk: '
          f'{[hex(TEXT_RVA0 + 4*i) for i in m[:6].tolist()]}')

# B8: .qWo içinden tabloya TÜM rip-göreli (tablo-içi kod-sanısı hariç) —
# tablo DIŞINDAKİ .qWo kodundan gelenler
qwo_dis_ref = [h for h in rip_tara_bolum(qwo, QWO_RVA0, TABLO_RVA0, TABLO_RVA1)
               if not (TABLO_RVA0 <= h[2] < TABLO_RVA1)]
R(f'B8) .qWo(tablo-dışı) → tablo rip-göreli: {len(qwo_dis_ref)}')
for h in qwo_dis_ref[:15]:
    R(f'    .qWo {h[2]:#x}: {h[1]} → tablo+{h[0]-TABLO_RVA0:#x}')

# ========================== C) PENCERE ANALİZİ ==========================
R('')
R('C) 121-BAYT PENCERE KARŞILAŞTIRMASI:')
md64 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
kume_rva = [int(b) << 19 for b, _ in kume_say.most_common()]
pencere_prof = []
for blok_rva in kume_rva[:8]:
    # blok-içi pencere: blok+744..blok+864
    p0, p1 = blok_rva + 744, blok_rva + 864
    if not (TEXT_RVA0 <= p0 and p1 < text_rva1):
        continue
    blok_byt = text[p0 - TEXT_RVA0:p1 - TEXT_RVA0]
    mn = Counter()
    for i in md64.disasm(blok_byt, p0):
        mn[i.mnemonic] += 1
    pencere_prof.append((hex(p0), mn.most_common(6), blok_byt[:16].hex()))
for p, m, b in pencere_prof:
    R(f'   {p}: {m}')
    R(f'      ilk-16-bayt: {b}')
# bloklar-arası bayt benzerliği (en sıcak 2 pencere)
if len(pencere_prof) >= 2:
    b0 = text[int(pencere_prof[0][0], 16) - TEXT_RVA0: int(pencere_prof[0][0], 16) - TEXT_RVA0 + 121]
    b1 = text[int(pencere_prof[1][0], 16) - TEXT_RVA0: int(pencere_prof[1][0], 16) - TEXT_RVA0 + 121]
    ayni = sum(1 for x, y in zip(b0, b1) if x == y)
    R(f'   en sıcak 2 pencere bayt-örtüşmesi: {ayni}/121 '
      f'(%{100*ayni/121:.0f}) → {"AYNI kod (kopya)" if ayni > 100 else "FARKLI kod (öbek-başı im)"})')

SONUC = {
    'a_yapi': {
        'giris': int(g_adet), 'text_ici': int(text_ici.sum()),
        'kosu_say': len(kosular), 'kosu_dagilim': {str(k): int(v) for k, v in sorted(kd.items())[:10]},
        'en_uzun_kosu': int(max(kosular)),
        'rva_fark': {'artan': int((fark > 0).sum()), 'azalan': int((fark < 0).sum()),
                     'esit': int((fark == 0).sum())},
        'u16_art1': art1, 'u16_index_mod': eslesen,
        'blok_degisim': blok_degisim, 'tekil_blok': len(tekil_blok),
        'kumeler': [[hex(int(b)), int(c)] for b, c in kume_say.most_common(30)],
        'u16_tekil': int(len(u16_tekil)),
        'en_sicak_rva': hex(int(en_sicak[0])), 'en_sicak_giris': int(en_sicak[1]),
        'en_sicak_tekil_u16': len(sicak_u16),
    },
    'b_tuketici': {
        'pdata_fn': {'text': len(fn_text), 'qwo': len(fn_qwo), 'diger': len(fn_diger)},
        'qwo_fn_kapsam_bayt': int(sum(e - s for s, e in fn_qwo)),
        'qwo_fn_ilk': [[hex(s), hex(e)] for s, e in fn_qwo[:40]],
        'rip_ref': {'text': len(hits_text), 'qwo': len(hits_qwo), 'rdata': len(hits_rdata)},
        'rip_ref_text': [[hex(h[0]), h[1], hex(h[2])] for h in hits_text[:20]],
        'rip_ref_qwo': [[hex(h[0]), h[1], hex(h[2])] for h in hits_qwo[:20]],
        'qword_isaret': {'rdata': len(q_rdata), 'data': len(q_data), 'pdata': len(q_pdata)},
        'qword_ornek': [[hex(a), hex(v)] for a, v in (q_rdata + q_data)[:20]],
        'imm64': {'text': len(i_text), 'qwo': len(i_qwo)},
    },
    'c_pencere': pencere_prof,
    'rapor': RAP,
}
json.dump(SONUC, open(f'{WORK}/v380/v396_vmp394_tuketim.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v396_vmp394_tuketim.json')
