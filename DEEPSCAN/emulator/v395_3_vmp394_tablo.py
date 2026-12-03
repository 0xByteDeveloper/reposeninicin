#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V395-3 (v2): VMP394 .qWo GÖSTERİCİ TABLOSU — düzeltilmiş derin çözümleme.

v1 bulgularının düzeltmeleri:
  - uint64 diff sarması → 'sıralı' sanısı YANLIŞ (gerçekte -1/-2 küçük düşüşler var)
  - u16_tanim sıralama hatası
Yeni analizler:
  - RVA küme haritası (sıcak bölgeler) + her kümenin KOD profili (64-bit çözümleme)
  - RVA→u16 ilişki matrisi (her RVA'nın u16 çokluğu, vektörel)
  - tablo akış yapısı: tekrar koşuları, küme-atlamaları, blok düzeni
"""
import json
from collections import Counter
import numpy as np
import capstone

WORK = '/home/z/my-project/work'
KOK = f'{WORK}/binaries'
QWO_YOL = f'{KOK}/cozulen/VMP394_ORJ_dst2549000.bin'
TEXT_YOL = f'{KOK}/cozulen/VMP394_ORJ_dst1000.bin'
TEXT_RVA0 = 0x1000

qwo = open(QWO_YOL, 'rb').read()
text = open(TEXT_YOL, 'rb').read()
TEXT_RVA1 = TEXT_RVA0 + len(text)

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


TAB0, TAB1 = 0x2c000, 0x239000
alan = qwo[TAB0:TAB1]
HIZA = 2
g_adet = (len(alan) - HIZA - 6) // 6
rva = np.zeros(g_adet, dtype=np.int64)
u16 = np.zeros(g_adet, dtype=np.int64)
for i in range(g_adet):
    o = HIZA + i * 6
    rva[i] = int.from_bytes(alan[o:o + 4], 'little')
    u16[i] = int.from_bytes(alan[o + 4:o + 6], 'little')

R('T1) TABLO ANATOMİSİ (düzeltme ile):')
text_ici = (rva >= TEXT_RVA0) & (rva < TEXT_RVA1)
sifir = rva == 0
R(f'   giriş {g_adet:,} · .text {text_ici.sum():,} · sıfır {sifir.sum():,} · '
  f'diğer {(~text_ici & ~sifir).sum():,}')
fark = np.diff(rva.astype(np.int64))
artan = int((fark > 0).sum())
azalan = int((fark < 0).sum())
esit = int((fark == 0).sum())
R(f'   ardışık fark: artan {artan:,} · azalan {azalan:,} · eşit {esit:,} '
  f'→ sıralı DEĞİL (akış)')
fk = Counter(fark.tolist()).most_common(10)
R(f'   en sık farklar: {[(int(a), int(b)) for a, b in fk]}')

# ---------- küme haritası ----------
R('')
R('T2) RVA KÜME HARİTASI:')
trva = rva[text_ici]
kutu = (trva // 4096)
ks = Counter(kutu.tolist())
R(f'   kaplanan 4KB-sayfa: {len(ks):,} · en yoğun 10 sayfa:')
for k, c in ks.most_common(10):
    R(f'     RVA ~{k*4096:#x} ({k*4096/1024:.0f}KB): {c:,} giriş')

# ---------- vektörel RVA→u16 çokluğu ----------
R('')
R('T3) RVA ↔ u16 İLİŞKİSİ (vektörel):')
urva, ters, say = np.unique(rva, return_inverse=True, return_counts=True)
# her tekil RVA'nın tekil u16 sayısı
cift_matris = np.zeros((len(urva), 2), dtype=np.int64)
cift_matris[:, 0] = urva
gorulen_u16 = [set() for _ in range(len(urva))]
for i in range(g_adet):
    gorulen_u16[ters[i]].add(int(u16[i]))
coklu_u16 = sum(1 for s in gorulen_u16 if len(s) > 1)
tek_u16 = sum(1 for s in gorulen_u16 if len(s) == 1)
R(f'   tekil RVA: {len(urva):,} · tek-u16\'li: {tek_u16:,} · '
  f'çok-u16\'lı: {coklu_u16:,}')
ort_cesit = np.mean([len(s) for s in gorulen_u16])
R(f'   RVA başına ortalama tekil u16: {ort_cesit:.1f}')
# u16 benzersizlik oranı: aynı (RVA,u16) çifti kaç kez?
cift_say = Counter(zip(rva.tolist(), u16.tolist()))
tekrar_dag = Counter(cift_say.values())
R(f'   (RVA,u16) çifti tekrar dağılımı: '
  f'{dict(sorted(tekrar_dag.items())[:8])}')
# u16 → RVA çokluğu (bir u16 kaç farklı RVA'da?)
u16_tekil = np.unique(u16)
R(f'   u16 tekil: {len(u16_tekil):,} · u16==0 sayısı: {(u16==0).sum():,}')

# ---------- sıcak bölge kod profili ----------
R('')
R('T4) SICAK BÖLGE KOD PROFİLİ (en yoğun 3 sayfa):')
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
for k, c in ks.most_common(3):
    sayfa_rva = k * 4096
    off = sayfa_rva - TEXT_RVA0
    blok = text[off:off + 4096]
    mn = Counter()
    for i in md.disasm(blok, sayfa_rva):
        mn[i.mnemonic] += 1
    R(f'   RVA {sayfa_rva:#x} ({c:,} giriş): ilk-20 mnemonic '
      f'{mn.most_common(12)}')

# ---------- hedef talimat profili (örneklem, düzeltilmiş) ----------
R('')
R('T5) HEDEF TALİMAT PROFİLİ (tekil RVA örneklemi 3.000):')
tidx = np.linspace(0, len(urva) - 1, 3000).astype(int)
prolog = Counter()
ilk_mn = Counter()
for j in tidx:
    rv = int(urva[j])
    if not (TEXT_RVA0 <= rv < TEXT_RVA1 - 16):
        continue
    off = rv - TEXT_RVA0
    ins = None
    for i in md.disasm(text[off:off + 16], rv):
        ins = (i.mnemonic, i.op_str)
        break
    if ins is None:
        prolog['çözülemedi'] += 1
        continue
    ilk_mn[ins[0]] += 1
    t = ins
    if t[0] == 'push' and 'rbp' in t[1]:
        prolog['push rbp (prolog)'] += 1
    elif t[0] in ('jmp', 'call'):
        prolog['dallanma hedefi'] += 1
    elif t[0] == 'ret':
        prolog['ret'] += 1
    elif t[0].startswith('mov') and 'rsp' in t[1]:
        prolog['çerçeve'] += 1
    else:
        prolog['gövde/ara'] += 1
R(f'   mnemonic: {ilk_mn.most_common(10)}')
R(f'   sınıf: {dict(prolog)}')

# ---------- tablo akış yapısı ----------
R('')
R('T6) TABLO AKIŞ YAPISI:')
# koşu uzunlukları (aynı RVA ardışık tekrarları)
koşu = []
bas = 0
for i in range(1, g_adet):
    if rva[i] != rva[bas]:
        koşu.append(i - bas)
        bas = i
koşu.append(g_adet - bas)
kd = Counter(koşu)
R(f'   aynı-RVA koşu uzunlukları: {dict(sorted(kd.items())[:10])} · '
  f'en uzun: {max(koşu)}')
# blok düzeni: 64 girişlik bloklar içinde RVA çeşit sayısı
blok_cesit = []
for b0 in range(0, g_adet - 64, 64):
    blok_cesit.append(len(set(rva[b0:b0 + 64].tolist())))
R(f'   64-girişlik blok başına tekil RVA: ort '
  f'{np.mean(blok_cesit):.1f} · min {min(blok_cesit)} · max {max(blok_cesit)}')

SONUC = {
    't1': {'giris': int(g_adet), 'text': int(text_ici.sum()),
           'sifir': int(sifir.sum()),
           'fark': {'artan': artan, 'azalan': azalan, 'esit': esit,
                    'en_sik': [[int(a), int(b)] for a, b in fk]},
           'hukum': 'sıralı değil — akış'},
    't2': {'sayfa_say': len(ks), 'en_yogun': [[int(k), int(c)] for k, c in ks.most_common(10)]},
    't3': {'tekil_rva': int(len(urva)), 'tek_u16_li': int(tek_u16),
           'cok_u16_li': int(coklu_u16), 'ortalama_cesit': round(float(ort_cesit), 2),
           'cift_tekrar_dagilimi': {str(k): int(v) for k, v in sorted(tekrar_dag.items())[:8]},
           'u16_tekil': int(len(u16_tekil))},
    't5': {'mnemonic': ilk_mn.most_common(10), 'sinif': dict(prolog)},
    't6': {'kosu_uzunluk': {str(k): int(v) for k, v in sorted(kd.items())[:10]},
           'en_uzun_kosu': int(max(koşu)),
           'blok_tekil_rva': {'ort': round(float(np.mean(blok_cesit)), 1),
                              'min': int(min(blok_cesit)), 'max': int(max(blok_cesit))}},
    'rapor': RAP,
}
json.dump(SONUC, open(f'{WORK}/v380/v395_vmp394_tablo.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v395_vmp394_tablo.json')
