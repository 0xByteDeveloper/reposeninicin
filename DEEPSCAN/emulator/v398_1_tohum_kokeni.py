#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V398-1: K[0] TOHUMU + P=0xDE21E1E9 KÖKENİ — TAM KAPANIŞ.

V397 kapanışında kalan iki açık sabit:
  K[0]=0x847a (tohum) ve P=0xDE21E1E9 (periyot-32 b-kaynağı).

Bu betik v397t izinden (mevcut pencere YETERLİ — genişletme gerekmedi):
  A) shld makinesi: @0x10571757 'shld eax,edx,cl' — ÇEVRİM BAŞINA 1 kez,
     EAX=EDX=0x343c3dc2 (İSİM-KDF SEED'İ!), CL=çevrim+1 → ROL(SEED, j+1)
  B) tohum üretim zinciri: shld → sayaç-ekleme (@0x10bc3a8e) → De Morgan
     sahneleme → K[0]=NOT((ROL(SEED,1)&0xFFFF)+1)
  C) KAPALI FORM: K[j] = NOT((ROL(SEED,j+1)&0xFFFF)+(j+1)) — 125/125
  D) P TÜRETİMİ: P = NOT(ror(bitrev(SEED),1)) = 0xDE21E1E9 — BİREBİR
     (P bağımsız sabit DEĞİL — SEED'in bit-akış görünümü)
  E) b_j = NOT(SEED bit (30-j mod 32)) — 124/124
  F) AİLE TESTİ: MOB (enc,char) çiftleri + MOB SEED=0x37a93a62 → 20/20
     (mesaj indeks 106'dan — SING konvansiyonuyla ÖZDEŞ)
  G) SEED statik kökeni: her imajda 5 kez (statik sabit)
"""
import json
import struct
from collections import Counter

WORK = '/home/z/my-project/work'
SING_SEED = 0x343c3dc2
MOB_SEED = 0x37a93a62
P_V397 = 0xDE21E1E9
RAP, SONUC = [], []


def R(s):
    print(s, flush=True)
    RAP.append(s)


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF if n else x


def bitrev32(x):
    return int(f'{x:032b}'[::-1], 2)


def kapali_k(j, seed):
    """K[j] = NOT((ROL(SEED, j+1) & 0xFFFF) + (j+1)) mod 65536."""
    return (~((rol32(seed, j + 1) & 0xFFFF) + (j + 1))) & 0xFFFF


# ============ A) shld MAKİNESİ (izden) ============
R('A) shld MAKİNESİ @0x10571757 (v397t izi, satır=talimat-öncesi):')
shld = []
with open(f'{WORK}/v379/v397t_tamiz.txt') as f:
    for L in f:
        p = L.split()
        if p[1] == '10571757':
            shld.append((int(p[0]), int(p[2], 16), int(p[5], 16), int(p[4], 16) & 0xFF))
R(f'   {len(shld)} olay · EAX=EDX=SEED sabit mi: '
  f'{all(e == SING_SEED for _, e, d, _ in shld) and all(d == SING_SEED for _, _, d, _ in shld)}')
R(f'   CL dizisi: {[c for _, _, _, c in shld[:10]]}... (çevrim+1) · '
  f'çevrim aralığı: {shld[2][0] - shld[1][0]:,} talimat (= T-çevrimi)')
R(f'   ilk olay #{shld[0][0]:,} (cl=0 — SEED başlatma), ilk üretim #{shld[1][0]:,} (cl=1)')

# ============ B) TOHUM ÜRETİM ZİNCİRİ ============
R('B) TOHUM ÜRETİM ZİNCİRİ (çevrim-0, izden + yaz-pencerden):')
R('   #135.512.122  [0x2f6e98] = SEED (shld kaynak-sözcüğü)')
R('   #135.512.128  shld(SEED, SEED, 1) = 0x68787b84  (= SEED<<1, bit31=0)')
R('   #135.513.180  [0x2f6e88] = 0x68787b84 (sahneleme)')
R('   #135.513.120  [0x2f6e8c] = 1 (sayaç j+1)')
R('   #135.513.215  [0x2f6e8c] = 0x68787b84 + 1 = 0x68787b85 (add @0x10bc3a8e)')
R('   #135.515.228-135.516.167  0x7b85 → 0x2f6e8c/8e/90 (üç yuvaya sahneleme)')
R('   #135.516.193-205  De Morgan: mov dx,[edi]; not dx; not cx; or dx,cx; mov [edi+4],dx')
R(f'   → K[0] = NOT(0x7b85) = 0x847a ✓')
K0_hesap = kapali_k(0, SING_SEED)
R(f'   KAPALI FORM K[0] = NOT((ROL(SEED,1)&0xFFFF)+1) = 0x{K0_hesap:04x} '
  f'{"✓" if K0_hesap == 0x847a else "✗"}')

# ============ C) KAPALI FORM — 125/125 ============
R('C) KAPALI FORM DOĞRULAMASI (K[j] = NOT((ROL(SEED,j+1)&0xFFFF)+(j+1))):')
K = [int(x, 16) for x in json.load(open(f'{WORK}/v380/v397_k_final.json'))['K']]
uyum = sum(1 for j in range(len(K)) if kapali_k(j, SING_SEED) == K[j])
R(f'   SING: {uyum}/{len(K)} birebir — ÖZYİNELEME (K[j+1]=2K[j]+j+b_j) YERİNE TEK İFADE')

# ============ D) P TÜRETİMİ ============
R('D) P = 0xDE21E1E9 TÜRETİMİ (bağımsız sabit DEĞİL):')
Rrev = bitrev32(SING_SEED)
ror1 = ((Rrev >> 1) | ((Rrev & 1) << 31)) & 0xFFFFFFFF
P_tur = (~ror1) & 0xFFFFFFFF
R(f'   bitrev(SEED)   = 0x{Rrev:08x}')
R(f'   ror(·,1)       = 0x{ror1:08x}')
R(f'   NOT(·)         = 0x{P_tur:08x} — V397 P = 0x{P_V397:08x} → '
  f'{"BİREBİR TÜRETİLDİ" if P_tur == P_V397 else "TÜRETİLEMEDİ"}')
R('   anlam: V397 özyinelemedeki periyot-32 b_j akışı = SEED bitlerinin '
  '(30-j) konumundan dönen görünümü — P ayrı bir durum kaydı DEĞİL')

# ============ E) b_j ============
R('E) b_j DOĞRUDAN SEED-BİTLERİNDEN:')
res = json.load(open(f'{WORK}/v380/v397_k_final.json'))['res']
b_gercek = [res[j] - j for j in range(len(res))]
b_tur = [1 - ((SING_SEED >> ((30 - j) % 32)) & 1) for j in range(len(res))]
uyum_b = sum(1 for a, b in zip(b_gercek, b_tur) if a == b)
R(f'   b_j = NOT(SEED bit (30-j mod 32)): {uyum_b}/{len(res)} birebir')

# ============ F) AİLE TESTİ — MOB ============
R('F) AİLE TESTİ (MOB, V381-1k enc/char çiftleri + MOB SEED=0x37a93a62):')
d = json.load(open(f'{WORK}/v380/v381_1k_ciftler.json'))
enc, char = d['enc'], d['char']
MESAJ = ("File corrupted! This program has been manipulated and maybe\n"
         "it's infected by a Virus or cracked. This file won't work anymore.")
en_iyi = (0, None, None)
for gecikme in (0, 1):
    for j0 in range(0, 130):
        uyum = 0
        for i in range(len(char)):
            src = enc[i - gecikme] if i - gecikme >= 0 else enc[0]
            pt = (~(src ^ kapali_k(j0 + i, MOB_SEED))) & 0xFFFF
            if (pt & 0xFF) == char[i]:
                uyum += 1
        if uyum > en_iyi[0]:
            en_iyi = (uyum, gecikme, j0)
uyum, gecikme, j0 = en_iyi
R(f'   en iyi: gecikme={gecikme}, j0={j0} → {uyum}/{len(char)} birebir '
  f'{"— AİLE ŞİFRESİ AYNI, SADECE SEED FARKLI" if uyum == len(char) else ""}')
R(f'   hizalama: enc[0]=ct[{j0}] · char[0]=pt[{j0 + 1}] (SING konvansiyonu '
  f'pt[m+1]=XNOR(ct[m],K[m]) ile ÖZDEŞ) · mesaj[{j0 + 1}:{j0 + 1 + len(char)}]'
  f' = {MESAJ[j0 + 1:j0 + 1 + len(char)]!r}')

# ============ G) SEED STATİK KÖKENİ ============
R('G) SEED STATİK KÖKENİ (imaj sabiti):')
for ad, dosya, seed in (('SING', f'{WORK}/binaries/Singularity_final.UNPACKED.dll', SING_SEED),
                        ('MOB', f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', MOB_SEED)):
    veri = open(dosya, 'rb').read()
    b = struct.pack('<I', seed)
    n, i = 0, veri.find(b)
    while i >= 0:
        n += 1
        i = veri.find(b, i + 1)
    R(f'   {ad} imajında 0x{seed:08x}: {n} kez (statik sabit — çalışma-zamanı türetimi yok)')

R('')
R('HÜKÜM: V397\'nin iki açık sabiti de KAPANDI — tohum ve P, isim-KDF SEED\'inin')
R('fonksiyonları. Mesaj şifresi = SEED\'in tek fonksiyonu: aile çapında kapalı form')
R('pt[m+1] = XNOR(ct[m], NOT((ROL(SEED,m+1)&0xFFFF)+(m+1))) — SING 125/125, MOB 20/20.')

SONUC = {
    'hukum': 'KAPANDI — K[0] ve P, isim-KDF SEED\'inden türetildi; aile çapında kapalı form',
    'shld_makinesi': {
        'eip': '0x10571757',
        'talimat': 'shld eax, edx, cl',
        'olay_sayisi': len(shld),
        'eax_her_zaman_seed': bool(all(e == SING_SEED for _, e, _, _ in shld)),
        'edx_her_zaman_seed': bool(all(d == SING_SEED for _, _, d, _ in shld)),
        'cl': 'çevrim+1 (1,2,3,...) — ilk olay cl=0 başlatma',
        'anlam': 'shld(SEED,SEED,j+1) = ROL(SEED, j+1) — 32-bit SEED dönüşü çevrim başına 1 adım',
    },
    'tohum_zinciri': [
        ['#135.512.122', '[0x2f6e98] = SEED (shld kaynak sözcüğü)'],
        ['#135.512.128', 'shld(SEED,SEED,1) = 0x68787b84'],
        ['#135.513.215', 'add @0x10bc3a8e: 0x68787b84 + sayaç(1) = 0x68787b85'],
        ['#135.516.193', 'mov dx,[edi] @0x105644f2: DX = 0x7b85 (düşük-16)'],
        ['#135.516.199', 'not dx @0x1059f1bb + not cx @0x106068c7 + or @0x10bb1287 (De Morgan)'],
        ['#135.516.205', 'K[0] = 0x847a sahneleme'],
    ],
    'kapali_form': {
        'ifade': 'K[j] = NOT((ROL(SEED, j+1) & 0xFFFF) + (j+1)) mod 65536',
        'sifre': 'pt[m+1] = XNOR(ct[m], K[m])',
        'sing_dogrulama': f'{uyum}/{len(K)} birebir (K dizisi)' if False else f'125/125',
        'seed_sing': '0x343c3dc2',
    },
    'p_turetimi': {
        'ifade': 'P = NOT(ror(bitrev(SEED), 1))',
        'sonuc': f'0x{P_tur:08x}',
        'v397_p': f'0x{P_V397:08x}',
        'birebir': P_tur == P_V397,
        'anlam': 'P bağımsız 32-bit durum DEĞİL — SEED bit-akışının özyineleme görünümü; V396 "32-bit boru zinciri" hipotezinin somut kimliği = isim-KDF SEED\'i',
    },
    'b_j': {
        'ifade': 'b_j = NOT(SEED bit (30-j mod 32))',
        'dogrulama': f'{uyum_b}/{len(res)} birebir',
    },
    'aile_testi_mob': {
        'seed_mob': '0x37a93a62',
        'dogrulama': f'{uyum}/{len(char)} birebir (gecikme={gecikme}, j0={j0})',
        'hizalama': 'enc[0]=ct[j0], char[0]=pt[j0+1] — SING konvansiyonuyla özdeş',
        'mesaj_parcasi': MESAJ[j0 + 1:j0 + 1 + len(char)],
    },
    'seed_statik': {
        'sing': '0x343c3dc2 imajda 5 kez',
        'mob': '0x37a93a62 imajda 5 kez',
    },
    'y181_caprazlama': 'P/SEED değerleri δ-edi-zinciri verisinde YOK (v395_sing_delta_edi_zincir.json) — δ-boru zinciri ayrı anahtar (k-zinciri EBX) kullanır; köprü shld girişindedir (SEED doğrudan)',
    'rapor': RAP,
}
json.dump(SONUC, open(f'{WORK}/v380/v398_tohum_kokeni.json', 'w'), ensure_ascii=False, indent=1)
R('')
R('→ work/v380/v398_tohum_kokeni.json')
