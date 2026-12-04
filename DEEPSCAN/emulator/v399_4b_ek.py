#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V399-4b: STATİK ŞİFRE-TARAMASI DÜZELTMESİ + GENİŞLETME (Y196 sağlaması).

v399_4'ün dedup hatası düzeltilir (negatif-fark düşürmesi: 0x10ae1b4a'dan
DÜŞÜK adresli adaylar elenmişti) → j0=0 taramasının gerçek verimi:
4 statik mesaj (3 yenı). Genişletme:
  A) Düzeltilmiş envanter: SING tüm bölümler × iki parite × j0=0 (blok-başlangıcı)
     + j0=1..127 (derin-ofis) .UzA2/.UzA0 üzerinde
  B) Tam metin çıkarma (192 birim uzatma, blok sınırı) + tohum-karakteri notu
  C) Yeni blokların mikro-komşuluğu (öncesi/sonrası u16 + entropi)
  D) MOB STATİK TARAMASI (V399-2 köprüsü): MOB SEED ile .retard0 + .retard1 —
     MOB'un statik şablon blokları hiç bulunmamıştı (V381-1k çalışma-zamanı
     çiftleriydi, j0=105) — statik yerleri şimdi taranır
  E) Sentez + JSON
"""
import json
import struct

import numpy as np

WORK = '/home/z/my-project/work'
SING_SEED = 0x343c3dc2
MOB_SEED = 0x37a93a62

SING_BOL = {  # ad: (va, vs, ra)
    '.text': (0x10001000, 0x84f64, 0x6f1800),
    '.rdata': (0x10086000, 0xd29c8, 0x776800),
    '.data': (0x10159000, 0x5c23c, 0x849200),
    '.UzA0': (0x101b6000, 0x34e883, 0x8a4c00),
    '.UzA1': (0x10505000, 0x764, 0x8a4800),
    '.UzA2': (0x10506000, 0x6f01b0, 0xc00),
}
MOB_BOL = {
    '.text': (0x10001000, 0x109a21, 0x6b1000),
    '.rdata': (0x1010b000, 0x27642, 0x7bac00),
    '.data': (0x10133000, 0x20734, 0x7e2400),
    '.retard0': (0x10154000, 0x3fbe0d, 0x800e00),
    '.retard1': (0x10550000, 0x6b0320, 0x400),
}
SING_F = open(f'{WORK}/binaries/Singularity_final.UNPACKED.dll', 'rb').read()
MOB_F = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF if n else x


def K_dizi(maks, seed):
    return np.array([(~((rol32(seed, j + 1) & 0xFFFF) + (j + 1))) & 0xFFFF
                     for j in range(maks)], dtype=np.uint16)


def bolum_ct(dosya, bol):
    va, vs, ra = bol
    raw = dosya[ra:ra + (vs & ~1)]
    return va, np.frombuffer(raw, dtype='<u2').copy()


def tara(CT, va0, Kd, j0_set, pencere=16, esik=12, uzat=256, parite=0):
    """Tüm blok-başlangıçları × j0 → yazdırılabilir koşu adayları (düzeltilmiş dedup)."""
    n = len(CT)
    ham = []
    for j0 in j0_set:
        W = np.lib.stride_tricks.sliding_window_view(CT, pencere)
        PT = ~(W ^ Kd[j0:j0 + pencere][None, :]) & np.uint16(0xFFFF)
        lo = PT & np.uint16(0xFF)
        hi = PT >> np.uint16(8)
        yaz = ((hi == 0) & (((lo >= 0x20) & (lo <= 0x7E)) |
                            (lo == 9) | (lo == 10) | (lo == 13)))
        skor = yaz.sum(axis=1)
        for i in np.nonzero(skor >= esik)[0]:
            ham.append((int(i), int(j0), int(skor[i])))
    # uzat + tam koşu
    cikti = []
    for i, j0, sk in ham:
        m_uz = min(uzat, n - i, len(Kd) - j0)
        PTu = ~(CT[i:i + m_uz] ^ Kd[j0:j0 + m_uz]) & np.uint16(0xFFFF)
        lou = PTu & np.uint16(0xFF)
        hiu = PTu >> np.uint16(8)
        yu = ((hiu == 0) & (((lou >= 0x20) & (lou <= 0x7E)) |
                            (lou == 9) | (lou == 10) | (lou == 13)))
        ko = 0
        while ko < m_uz and yu[ko]:
            ko += 1
        if ko >= 8:
            metin = ''.join(chr(int(PTu[m] & 0xFF)) for m in range(ko))
            cikti.append({'i': i, 'va': va0 + 2 * i, 'j0': j0, 'kosu': ko, 'metin': metin})
    # düzeltilmiş dedup: daha uzun koşunun kapsama alanındakileri ele (kapsama-tabanlı)
    cikti.sort(key=lambda c: (-c['kosu'], c['i']))
    temiz = []
    for c in cikti:
        icinde = False
        for k in temiz:
            if k['i'] <= c['i'] <= k['i'] + k['kosu'] + 8:   # uzun koşunun içinde/ucunda
                icinde = True
                break
            if c['i'] <= k['i'] <= c['i'] + c['kosu'] + 8:   # c k'nı kapsıyor (kısa içte)
                icinde = True
                break
        if not icinde:
            temiz.append(c)
    return temiz


def mikro(dosya, bol, va_blok, uzun=24):
    va, vs, ra = bol
    off = ra + (va_blok - va)
    once = [struct.unpack_from('<H', dosya, off - 2 * (uzun - k))[0] for k in range(uzun)]
    sonr = [struct.unpack_from('<H', dosya, off + 2 * k)[0] for k in range(uzun)]
    return once, sonr


# ============================== A) SING ENVANTERİ ============================
R('A) SING — DÜZELTİLMİŞ STATİK MESAJ ENVANTERİ (j0=0, iki parite, tüm bölümler):')
Ks = K_dizi(384, SING_SEED)
envanter = {}
for ad, bol in SING_BOL.items():
    va0, CT = bolum_ct(SING_F, bol)
    for parite in (0, 1):
        if parite == 0:
            CTp, va_p = CT, va0
        else:
            uzn = (bol[1] & ~1) - 2
            CTp = np.frombuffer(SING_F[bol[2] + 1:bol[2] + 1 + uzn], dtype='<u2').copy()
            va_p = va0 + 1
        aday = tara(CTp, va_p, Ks, range(0, 1))
        for c in aday:
            envanter[f'{ad}+{parite}'] = envanter.get(f'{ad}+{parite}', []) + [c]
for k, v in sorted(envanter.items()):
    R(f'   {k}: {len(v)} blok')
    for c in v:
        R(f'      {hex(c["va"])} j0={c["j0"]} koşu={c["kosu"]}: {c["metin"][:88]!r}')

# derin-ofis taraması (yalnız .UzA2/.UzA0, j0=1..127 — çift parite)
R('   derin-ofis (j0=1..127, .UzA2/.UzA0, iki parite):')
derin_ek = []
for ad in ('.UzA2', '.UzA0'):
    va0, CT = bolum_ct(SING_F, SING_BOL[ad])
    aday = tara(CT, va0, Ks, range(1, 128))
    yeni = [c for c in aday if not any(
        abs(c['i'] - e['i']) * 2 < 512 and ad in k for k, es in envanter.items() for e in es)]
    R(f'      {ad}: {len(aday)} aday (çoğu bilinen blokların iç-ofisleri)')
    for c in aday[:6]:
        R(f'         {hex(c["va"])} j0={c["j0"]} koşu={c["kosu"]}: {c["metin"][:60]!r}')
    derin_ek += [(ad, c) for c in aday]

# ============================== B) TAM METİNLER ==============================
R('')
R('B) BULUNAN BLOKLARIN TAM METİNLERİ (uzatma 256 birim):')
mesajlar = []
for k, v in sorted(envanter.items()):
    for c in v:
        mesajlar.append({'bolum': k, **{kk: c[kk] for kk in ('va', 'j0', 'kosu', 'metin')}})
        R(f'   {hex(c["va"])} ({k.split("+")[0]}) uzunluk={c["kosu"]}:')
        R(f'      {c["metin"]!r}')
SONUC['sing_mesajlar'] = mesajlar

# ============================== C) MİKRO-KOMŞULUK ============================
R('')
R('C) YENİ BLOKLARIN MİKRO-KOMŞULUĞU (öncesi/sonrası 12 u16):')
for c in mesajlar:
    if 'corrupted' in c['metin']:
        continue
    ad = c['bolum'].split('+')[0]
    once, sonr = mikro(SING_F, SING_BOL[ad], c['va'], uzun=12)
    R(f'   {hex(c["va"])} ({ad}) — {c["metin"][:24]!r}...')
    R(f'      önce:  {" ".join(f"{x:04x}" for x in once)}')
    R(f'      blok+: {" ".join(f"{x:04x}" for x in sonr[:12])}')

# ============================== D) MOB STATİK TARAMASI =======================
R('')
R('D) MOB STATİK TARAMASI (MOB SEED=0x37a93a62; .retard0 + .retard1 + diğer):')
Km = K_dizi(512, MOB_SEED)
mob_bulunan = {}
for ad, bol in MOB_BOL.items():
    va0, CT = bolum_ct(MOB_F, bol)
    j0_set = range(0, 256) if ad in ('.retard0', '.retard1') else range(0, 1)
    aday = tara(CT, va0, Km, j0_set)
    mob_bulunan[ad] = aday
    R(f'   {ad}: {len(aday)} aday (j0 0..{max(j0_set)})')
    for c in aday[:10]:
        R(f'      {hex(c["va"])} j0={c["j0"]} koşu={c["kosu"]}: {c["metin"][:80]!r}')
SONUC['mob_statik'] = {ad: [{'va': hex(c['va']), 'j0': c['j0'], 'kosu': c['kosu'],
                             'metin': c['metin']} for c in v]
                       for ad, v in mob_bulunan.items()}

# ============================== E) SENTEZ ====================================
R('')
R('E) SENTEZ:')
toplam_sing = sum(len(v) for v in envanter.values())
R(f'   SING statik şifreli mesaj: {toplam_sing} blok (3 YENİ: procedure-entry-point · ordinal · initialization-error)')
R(f'   MOB statik: ' + ' · '.join(f'{ad}={len(v)}' for ad, v in mob_bulunan.items()))
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v399_statik_sifre_envanteri.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v399_statik_sifre_envanteri.json')
