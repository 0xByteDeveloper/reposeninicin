#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V399-2: MOB .retard0 — 4 MB HİÇ-DOKUNULMAMIŞ BÖLGE (görev 2).

V398-3'ün yan bulgusu: ".retard0 img kanalında 0 okuma" — PENCERE-relafti (img
ring #118.5M+). v399a tam-koşu kanıtı: TAM KOŞUDA tek 4-bayt okuma (#50,110,
0x1017cf20). Bu görev .retard0'ın İÇERİĞİNİ çözer:

  A) Tam-koşu dokunuş kanıtı (v399a ring1) + statik=runtime değişmezliği
  B) İçerik profili: 4KB blok — entropi · sıfır-oranı · x86 talimat-yoğunluğu
     (Y192 kalibresi MOB örneklemiyle: .retard1 çiftlik-kodu referansı ↔ akış)
  C) Y191 içerik-ikizi testi: .retard0 yüksek-ent blokları ↔ .retard1 kod
     blokları + tüketilmiş akış blokları (32-mer çapraz-eşleşme)
  D) BİLİNEN-AÇIK-METİN ARAMASI (Y196b): ailenin 6 mesajı × j0=0..2047 ×
     TÜM DOSYA (bayt-arama — parite bağımsız) → MOB'un statik şablonları:
     bulunmuş 3 (debugger/procedure/ordinal) + aranan 3 (File-corrupted/
     initialization/VM) — .retard0'da statik şifreli mesaj VAR MI?
  E) İşaretleyici sayımı: mesaj bloklarının öncesindeki u16 (SING'de
     0x3d8x/0x3d9x deseni) — .retard0'da da blok-başı işaretleyicileri var mı?
  F) Hüküm: ikinci bekleyen-akış katmanı mı?
"""
import json
import struct
from collections import Counter

import capstone
import numpy as np

WORK = '/home/z/my-project/work'
BASE = 0x10000000
MOB_SEED = 0x37a93a62
SING_SEED = 0x343c3dc2
R0_VA, R0_VS, R0_RA = 0x10154000, 0x3fbe0d, 0x800e00
R1_VA, R1_VS, R1_RA = 0x10550000, 0x6b0320, 0x400

MOB = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
DUMP = open(f'{WORK}/v378/sing_runtime_dump.bin', 'rb').read()   # MOB runtime dökümü
md32 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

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


# ============================== A) DOKUNUŞ KANITI ============================
R('A) .retard0 TAM-KOŞU DOKUNUŞ KANITI (v399a ring1 — img filtre retard0):')
r1 = json.load(open(f'{WORK}/v378/v399a_img_okuma.json'))
R(f'   kayıt: {len(r1)} → {r1}')
tek = r1[0] if r1 else None
if tek:
    insn, adr, boy = tek[0], int(tek[1], 16), tek[2]
    off = R0_RA + (adr - R0_VA)
    deger = int.from_bytes(MOB[off:off + boy], 'little')
    R(f'   tek okuma: #{insn:,} @0x{adr:08x} ({boy} bayt) · statik değer '
      f'0x{deger:08x} (dosya ofseti 0x{off:x})')
    rt = DUMP[adr - BASE:adr - BASE + boy]
    R(f'   statik==runtime: {MOB[off:off + boy] == rt}')
SONUC['dokunus'] = {'kayit': len(r1), 'tek': (r1[0] if r1 else None),
                    'statik_deger': hex(deger) if tek else None}

# ============================== B) İÇERİK PROFİLİ ============================
R('')
R('B) .retard0 İÇERİK PROFİLİ (4KB blok · Y192 kalibresi MOB örneklemiyle):')
# kalibrasyon referansları (MOB .retard1'den):
#  çiftlik-kodu: 0x10550000 civarı yürütülen VM kodu; akış: 0x10b86000 civarı
KOD_REF = MOB[R1_RA + 0x70000:R1_RA + 0x71000]     # 0x105c0000 — çiftlik kodu bölgesi
AKIS_REF = MOB[R1_RA + 0x636000:R1_RA + 0x637000]  # 0x10b86000 — tüketilmiş akış


def insn_yogunluk(b, mod=md32):
    iyi = top = bayt = 0
    for i in mod.disasm(b, 0):
        top += 1
        bayt += i.size
        if bayt >= 512:
            break
    return top


R(f'   kalibrasyon: çiftlik-kodu {insn_yogunluk(KOD_REF)} insn/512B · '
  f'ent {ent(KOD_REF):.2f} · akış {insn_yogunluk(AKIS_REF)} insn/512B · ent {ent(AKIS_REF):.2f}')
sinif = Counter()
blok_prof = []
for b in range(0, R0_VS & ~0xFFF, 0x1000):
    bayt = MOB[R0_RA + b:R0_RA + b + 0x1000]
    if len(bayt) < 0x1000:
        break
    e = ent(bayt)
    n = insn_yogunluk(bayt[:512])
    s = float((np.frombuffer(bayt, dtype=np.uint8) == 0).mean())
    if e > 7.5 and n < 60:
        c = 'ŞİFRELİ/AKIŞ-benzeri'
    elif n >= 80 and e <= 7.35:
        c = 'KOD-benzeri'
    else:
        c = 'GEÇİŞ'
    sinif[c] += 1
    blok_prof.append((R0_VA + b, e, n, s, c))
top = R0_VS // 0x1000 + 1
R(f'   {len(blok_prof)} blok: ' + ' · '.join(f'{k} {v}' for k, v in sinif.most_common()))
ent_ort = float(np.mean([x[1] for x in blok_prof]))
ent_dusuk = [x for x in blok_prof if x[1] < 6.0]
R(f'   entropi ort {ent_ort:.3f} · min {min(x[1] for x in blok_prof):.2f} · '
  f'maks {max(x[1] for x in blok_prof):.2f} · <6.0 olan blok: {len(ent_dusuk)}')
if ent_dusuk:
    R(f'   düşük-ent örnekleri: {[(hex(a), round(e,2)) for a, e, n, s, c in ent_dusuk[:6]]}')
SONUC['profil'] = {'blok': len(blok_prof), 'sinif': dict(sinif),
                   'ent_ort': ent_ort, 'dusuk_ent_blok': len(ent_dusuk)}

# ============================== C) Y191 İKİZ TESTİ ===========================
R('')
R('C) Y191 İÇERİK-İKİZİ TESTİ (.retard0 ↔ .retard1 kod + akış blokları):')
# .retard1 kaynak blokları: 0x105c000 (kod) + 0x10b86000 (akış) çevresi 32 blok
kaynak = []
for va in list(range(0x10560000, 0x105d0000, 0x1000)) + list(range(0x10b80000, 0x10bc0000, 0x1000)):
    off = R1_RA + (va - R1_VA)
    kaynak.append(MOB[off:off + 0x1000])
tekil32 = set()
for kb in kaynak:
    for i in range(0, len(kb) - 32 + 1, 1):
        tekil32.add(kb[i:i + 32])
R(f'   kaynak tekil-32mer sözlüğü: {len(tekil32):,} (64 blok: çiftlik-kodu + akış)')
eslesen_blok = 0
toplam_es = 0
for b in range(0, R0_VS & ~0xFFF, 0x1000):
    bayt = MOB[R0_RA + b:R0_RA + b + 0x1000]
    if len(bayt) < 0x1000:
        break
    es = sum(1 for i in range(0, len(bayt) - 32 + 1) if bayt[i:i + 32] in tekil32)
    toplam_es += es
    if es >= 10:
        eslesen_blok += 1
R(f'   .retard0 bloklarında ≥10 eşleşme: {eslesen_blok} · toplam eşleşme: {toplam_es} '
  f'→ {"İKİZ KOD VAR" if eslesen_blok else "İKİZ YOK — .retard0 içerik olarak .retard1'den BAĞIMSIZ"}')
SONUC['ikiz_test'] = {'eslesen_blok': eslesen_blok, 'toplam_eslesme': toplam_es}

# ============================== D) BİLİNEN-AÇIK-METİN ========================
R('')
R('D) BİLİNEN-AÇIK-METİN ARAMASI (Y196b — 6 aile mesajı × j0=0..2047 × tüm dosya):')
MESAJLAR = [
    ('file-corrupted', "File corrupted! This program has been manipulated and maybe\n"
                       "it's infected by a Virus or cracked. This file won't work anymore."),
    ('debugger', "A debugger has been found running in your system.\n"
                 "Please, unload it from memory and restart your program."),
    ('procedure', "The procedure entry point %c could not be located in the dynamic link library %c"),
    ('ordinal', "The ordinal %d could not be located in the dynamic link library %c"),
    ('init', "Initialization error %d"),
    ('vm', "Sorry, this application cannot run under a Virtual Machine."),
]
bulunan = []
for ad, metin in MESAJLAR:
    pt = [ord(c) for c in metin]
    # her j0 için ct bayt-dizisi üret (pt[1..] — ilk karakter tohum'dan) ve ara
    hit = None
    for j0 in range(0, 2048):
        ct = b''.join(struct.pack('<H', (~(pt[m + 1] ^ K_kapali(j0 + m, MOB_SEED)) & 0xFFFF))
                      for m in range(len(pt) - 1))
        i = MOB.find(ct[:64])
        if i >= 0:
            # tam uzunluk doğrula
            j = MOB.find(ct)
            if j >= 0:
                hit = (j0, j)
                break
    if hit:
        j0, off = hit
        va = None
        for nm, (bva, bvs, bra) in (('retard0', (R0_VA, R0_VS, R0_RA)),
                                    ('retard1', (R1_VA, R1_VS, R1_RA))):
            if bra <= off < bra + bvs:
                va = bva + (off - bra)
                bulunan.append({'ad': ad, 'bolum': nm, 'va': hex(va), 'j0': j0,
                                'off': hex(off), 'uzunluk': len(pt) - 1})
                R(f'   {ad:16s}: BULUNDU — {nm} 0x{va:08x} (dosya 0x{off:x}) j0={j0} '
                  f'uzunluk={len(pt) - 1}')
                break
        if va is None:
            bulunan.append({'ad': ad, 'bolum': 'dosya-dışı-bölüm', 'va': hex(off), 'j0': j0})
            R(f'   {ad:16s}: BULUNDU — dosya ofseti 0x{off:x} (bölüm dışı!) j0={j0}')
    else:
        R(f'   {ad:16s}: YOK (j0=0..2047 tarandı)')
SONUC['bilinen_acik_metin'] = bulunan

# ============================== E) İŞARETLEYİCİ SAYIMI =======================
R('')
R('E) BLOK-İŞARETLEYİCİ SAYIMI (SING deseni: blok öncesi u16 = 0x3d8x/0x3d9x):')
for b in bulunan:
    if 'va' in b and b['bolum'] in ('retard0', 'retard1'):
        bva, bvs, bra = (R0_VA, R0_VS, R0_RA) if b['bolum'] == 'retard0' else (R1_VA, R1_VS, R1_RA)
        va = int(b['va'], 16)
        off = bra + (va - bva)
        onceki = struct.unpack_from('<H', MOB, off - 2)[0]
        R(f'   {b["ad"]:16s} @0x{va:08x}: önceki u16 = 0x{onceki:04x} '
          f'{"(0x3d8x/0x3d9x ✓)" if 0x3d80 <= onceki <= 0x3d9f else ""}')
# .retard0'da 0x3d80-0x3d9f u16'ların yoğunluğu (beklenen: seyrek)
r0_raw = MOB[R0_RA:R0_RA + (R0_VS & ~1)]
u16s = np.frombuffer(r0_raw, dtype='<u2')
mark = int(((u16s >= 0x3d80) & (u16s <= 0x3d9f)).sum())
R(f'   .retard0 içinde 0x3d80-0x3d9f aralığındaki u16: {mark:,}/{len(u16s):,} '
  f'(oran %{100 * mark / len(u16s):.3f} — rastgele beklenen ~%0.78)')
SONUC['isaretleyici'] = {'r0_mark sayısı': mark, 'r0_u16': len(u16s)}

# ============================== F) HÜKÜM =====================================
R('')
R('F) HÜKÜM:')
r0_mesaj = [b for b in bulunan if b.get('bolum') == 'retard0']
R(f'   - .retard0 dokunuş: 1×4B okuma / 4 MB (tam koşu) — statik katman')
R(f'   - içerik: {dict(sinif)} · ikiz: {"VAR" if eslesen_blok else "YOK"}')
R(f'   - .retard0 içinde statik şifreli mesaj: {len(r0_mesaj)} '
  f'({"İKİNCİ BEKLEYEN-AKIŞ KATMANI KANITI" if r0_mesaj else "mesaj-yok — akış katmanı değil"})')
SONUC['hukum'] = ('.retard0 = statik, tam koşuda dokunulmayan (1×4B) 4 MB katman; '
                  'içerik profili ' + str(dict(sinif)) + '; ikiz ' +
                  ('VAR' if eslesen_blok else 'YOK') + '; statik mesaj ' +
                  str(len(r0_mesaj)))
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v399_retard0.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v399_retard0.json')
