#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-4: SING 2-GRAM DÖNGÜ GÖVDELERİ → VM-PROGRAM HARİTASI.

V425-3a (Y360) bulgusu: dispatch hedef dizisinde 29-31 tekrarlı 2-gramlar
= VM döngü gövdeleri. Bu tur DERİNLİK:
  1. TAM ÇEVRİM ÇIKARIMI: hedef dizisinde en uzun yüksek-tekrarlı motifi
     bul (döngü gövdesi = VM programının ana çevrimi).
  2. ÇEVRİM HARİTASI: çevrim içindeki her .UzA2 girişi → bölüm ofseti +
     ilk talimat (capstone) + rol (rdtsc/normal) + kaç kez tekrar.
  3. ÇEVRİM-DIŞI YAPı: döngü gövdesine girmeyen hedefler = prolog/
     epilog/ara-kod; röle merkezleriyle (0x86, 0x2...) ilişki.
  4. VM-PROGRAM YORUMU: tekrar sayısı = çevrim tur sayısı; gövde uzunluğu
     = VM program uzunluğu; sapmalar = koşullu dallanma noktaları.
Girdi: v421s5_olay_yazma.json (60k yığın-yazma, pencere #139.66M-#140.34M)
       + SING UNPACKED imajı.
Çıktı: v426_4a_sing_vm_program_haritasi.json
"""
import json
import struct
import time
from collections import Counter, defaultdict

import capstone

W = '/home/z/my-project/work/v393'
t0 = time.time()

# ---- SING imajı ----
D = open('/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    ad = D[o:o + 8].rstrip(b'\x00').decode('ascii', 'replace')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((ad, va, vsz, rsz, rp))
BOLIDX = {b[0]: b for b in BOL}


def bolum_bul(off):
    for ad, va, vsz, rsz, rp in BOL:
        if va <= off < va + max(vsz, rsz):
            return ad
    return '?'


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)


def ilk_talimat(va):
    """va adresindeki ilk talimatı (mnemonic + op_str) döndür."""
    off = va - 0x10000000
    ad = bolum_bul(off)
    b = BOLIDX.get(ad)
    if b is None:
        return None
    _, va0, vsz, rsz, rp = b
    d = off - va0
    if not (0 <= d < rsz):
        return None
    try:
        i1 = next(md.disasm(D[rp + d:rp + d + 16], va))
        return f'{i1.mnemonic} {i1.op_str}'.strip()
    except StopIteration:
        return None


# ---- dispatch akışı ----
yy = json.load(open(f'{W}/v421s5_olay_yazma.json'))
akis = [(int(e[0]), int(e[3], 16), int(e[4], 16)) for e in yy
        if int(e[1], 16) == 0x2f6de8]
akis.sort(key=lambda x: x[0])
img = [(n, v, y) for n, v, y in akis if 0x10000000 <= v < 0x11000000]
hedef_dizisi = [v for _, v, _ in img]
print(f'dispatch olayı: {len(akis):,} · imaj-içi: {len(img):,}')

# ---- 1) tam çevrim çıkarımı: en uzun yüksek-tekrarlı motif ----
# Yöntem: 2-gram çekirdeğinden büyütme — motif M k kez geçiyorsa M'nin
# uzantıları da ~k kez geçmeli; tekrar ≥ 20 eşiğiyle en uzun motifi bul.
def sayac(dizi, motif):
    m = tuple(motif)
    return sum(1 for i in range(len(dizi) - len(m) + 1)
               if tuple(dizi[i:i + len(m)]) == m)


def uzat(motif, yon, min_tekrar=20):
    motif = list(motif)
    while True:
        if yon == 'sag':
            adaylar = Counter(
                hedef_dizisi[i + len(motif)]
                for i in range(len(hedef_dizisi) - len(motif))
                if tuple(hedef_dizisi[i:i + len(motif)]) == tuple(motif))
        else:
            adaylar = Counter(
                hedef_dizisi[i - 1]
                for i in range(1, len(hedef_dizisi) - len(motif) + 1)
                if tuple(hedef_dizisi[i:i + len(motif)]) == tuple(motif))
        if not adaylar:
            break
        (sonraki, tekrar), = adaylar.most_common(1)
        if tekrar < min_tekrar:
            break
        motif = ([sonraki] + motif) if yon == 'sol' else (motif + [sonraki])
    return motif


cekirdekler = [
    [0x105c0c0b, 0x10aecb0b], [0x10519296, 0x105c7477],
    [0x10603d65, 0x1077bdab], [0x10ad7031, 0x10536807],
    [0x1055f930, 0x10596f71], [0x1057cb56, 0x10b36c5f]]
govdeler = []
for c in cekirdekler:
    m = uzat(uzat(c, 'sol'), 'sag')
    govdeler.append((m, sayac(hedef_dizisi, m)))
print('\n1) DÖNGÜ GÖVDELERİ (çekirdekten büyütülmüş en uzun motif):')
for m, k in govdeler:
    print(f'  uzunluk {len(m)} · tekrar {k} · '
          f'{" → ".join(hex(x) for x in m[:6])}{" …" if len(m) > 6 else ""}')

# en uzun gövde = ana VM çevrimi adayı
ana = max(govdeler, key=lambda g: len(g[0]))
ana_motif, ana_tekrar = ana
SONUC = {
    'kaynak': 'v421s5_olay_yazma.json · dispatch 0x2f6de8 · pencere '
              f'#{akis[0][0]:,}-#{akis[-1][0]:,}',
    'olay': len(akis), 'imaj_ici': len(img),
    'govdeler': [{'uzunluk': len(m), 'tekrar': k,
                  'motif': [hex(x) for x in m]} for m, k in govdeler],
}

# ---- 2) çevrim haritası: ana gövdedeki her giriş ----
# tekrar düzeni: gövdenin dizideki KONUMLARI → tur yapısı
konumlar = []
m = tuple(ana_motif)
for i in range(len(hedef_dizisi) - len(m) + 1):
    if tuple(hedef_dizisi[i:i + len(m)]) == m:
        konumlar.append(i)
tur_araliklari = [konumlar[i + 1] - konumlar[i] for i in range(len(konumlar) - 1)]
aralik_sayaci = Counter(tur_araliklari)
print(f"\n2) ANA GÖVDE: uzunluk {len(ana_motif)} · {len(konumlar)} tam eşleşme · "
      f'tur aralıkları {dict(aralik_sayaci.most_common(4))}')

harita = []
for ad_i, va in enumerate(ana_motif):
    off = va - 0x10000000
    bolum = bolum_bul(off)
    i1 = ilk_talimat(va)
    # bu hedef tüm dizide kaç kez dispatch edildi
    toplam = hedef_dizisi.count(va)
    harita.append({
        'sira': ad_i, 'hedef': hex(va), 'bolum': bolum,
        'ofset': hex(off), 'ilk_talimat': i1,
        'pencerede_toplam_dispatch': toplam,
        'govdede_tekrar': 1})
SONUC['ana_govde'] = {
    'uzunluk': len(ana_motif), 'tam_eslesme': len(konumlar),
    'tur_araligi_dagilimi': {str(k): v for k, v in aralik_sayaci.most_common(6)},
    'harita': harita}
print('   çevrim haritası (ilk 10 giriş):')
for h in harita[:10]:
    print(f"    {h['sira']:2d}. {h['hedef']} [{h['bolum']}] "
          f"{str(h['ilk_talimat'])[:36]:38s} ×{h['pencerede_toplam_dispatch']}")

# ---- 3) çevrim-dışı yapı ----
# gövde konum kümeleri → gövde DIŞI hedefler
icinde = set()
for i in konumlar:
    icinde.update(range(i, i + len(ana_motif)))
dis_hedefler = Counter(hedef_dizisi[i] for i in range(len(hedef_dizisi))
                       if i not in icinde)
print(f"\n3) ÇEVRİM-DIŞI: {sum(dis_hedefler.values()):,} olay · "
      f'{len(dis_hedefler)} benzersiz hedef · en çok: '
      f'{[(hex(v), c) for v, c in dis_hedefler.most_common(5)]}')
# çevrim-dışı olayların gövdeye göre konumu (tur aralıklarında nerede?)
dis_konum_dagilimi = Counter()
for i in range(len(hedef_dizisi)):
    if i not in icinde:
        # en yakın önceki gövde başlangıcına göre öteleme
        onceki = [k for k in konumlar if k <= i]
        if onceki:
            dis_konum_dagilimi[i - onceki[-1]] += 1
SONUC['cevrim_disi'] = {
    'olay': sum(dis_hedefler.values()), 'benzersiz': len(dis_hedefler),
    'en_cok': [(hex(v), c) for v, c in dis_hedefler.most_common(10)],
    'govde_sonrasi_ofset_dagilimi':
        {str(k): v for k, v in dis_konum_dagilimi.most_common(10)}}

# ---- 4) sapma analizi: turlar arası farklar (koşullu dallanma izi) ----
# tur aralığı == gövde uzunluğu → saf tekrar; değilse araya kod girmiş
saf = aralik_sayaci.get(len(ana_motif), 0)
sapma = sum(aralik_sayaci.values()) - saf
SONUC['yorum'] = {
    'govde_uzunlugu': len(ana_motif), 'tam_tur': saf, 'sapmali_tur': sapma,
    'not': 'tur aralığı > gövde uzunluğu → araya çevrim-dışı dispatch '
           'girmiş (VM koşullu dallanması); = ise saf tekrar'}
print(f"4) SAPMA: saf tur {saf} · sapmalı tur {sapma} · "
      f"çevrim-dışı toplam {sum(dis_hedefler.values()):,}")

json.dump(SONUC, open(f'{W}/v426_4a_sing_vm_program_haritasi.json', 'w'), indent=1)
print(f'\n→ v426_4a_sing_vm_program_haritasi.json ({time.time()-t0:.0f} sn)')
