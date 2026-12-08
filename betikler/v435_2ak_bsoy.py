#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/K: B-SOY AĞACI — yığın röleleriyle tam üretim DAG'ı.
Düzeltme (Y396 dersi): 2ai penceresinde ESI, EBP sanıldı — u/v YIĞIN
değerleri. Gerçek zincir:
  B = ~(P&Q)   (üst birleştirme @0x1055ec91, P/Q = [EBP]/[EBP+4])
  P = ~(a&b)   (P-sitesi) · Q = ~(u&v) (Q-sitesi)
  (a,b) = (~u,~v) → B = XNOR(u,v) = ~(u⊕v)
Bu betik u/v'nin SOYUNU kurar: olay-yazma günlüğünden son-yazıcı geri-izleme,
ta ki yapraklar (boru çıktıları / çizelge X/Y / iz-dışı) bulunana dek.
Çıktı: v435_2ak_b_soy_dag.json
"""
import gzip
import json
import time

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
t0 = time.time()

YAZ = {}
for et in ('v433u1', 'v434u1'):
    YAZ[et] = json.load(open(f'{W}/{et}_olay_yazma.json'))
print(f"yazma olayları: v433u1 {len(YAZ['v433u1']):,} · v434u1 {len(YAZ['v434u1']):,}")


def iz_pencere(et, bas, son):
    out = []
    with gzip.open(f'{W}/{et}_tamiz.txt.gz', 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > son:
                break
            if n >= bas:
                out.append({'insn': n, 'eip': int(p[1], 16),
                            'eax': int(p[2], 16), 'ebx': int(p[3], 16),
                            'ecx': int(p[4], 16), 'edx': int(p[5], 16),
                            'esi': int(p[6], 16), 'edi': int(p[7], 16),
                            'ebp': int(p[9], 16)})
    return out


def son_yazma(et, adres, deger, sinir):
    """adres'e deger yazan sinir'dan önceki SON yazma olayı."""
    hedef_ad = f'0x{adres:x}'
    hedef_dg = f'0x{deger:08x}'
    en_son = None
    for r in YAZ[et]:
        if r[0] >= sinir:
            break
        if r[1] == hedef_ad and r[3] == hedef_dg:
            en_son = r
    return en_son


# ---- b121 B-üretimi: üç olayın EBP'leri ----
# üst: @101,080,616 (or eax,ecx) · Q-sitesi: @101,080,172 · P-sitesi: @101,080,514
pencere = iz_pencere('v433u1', 101_080_150, 101_080_630)
for ad, n in (('Q-or', 101_080_172), ('P-or', 101_080_514), ('B-or', 101_080_616)):
    satir = next((s for s in pencere if s['insn'] == n), None)
    if satir:
        print(f"{ad} @{n:,}: EBP={satir['ebp']:#x} EAX={satir['eax']:#010x} "
              f"ECX={satir['ecx']:#010x}")

# ---- soy ağacı kurucu ----
def soy(et, deger, adres, sinir, derinlik=0, yol=None, maks=8):
    if yol is None:
        yol = []
    if derinlik >= maks:
        return yol + [{'tip': 'DERİNLİK-SINIRI', 'deger': hex(deger)}]
    yz = son_yazma(et, adres, deger, sinir)
    if not yz:
        return yol + [{'tip': 'İZ-DIŞI', 'deger': hex(deger),
                       'adres': hex(adres), 'not': 'daha eski yazma/iz dışı'}]
    yol.append({'tip': 'YAZMA', 'deger': hex(deger), 'adres': hex(adres),
                'insn': yz[0], 'yazici_eip': yz[4]})
    # yazıcının penceresi: yazma anından 40 insn geriye — üretim komutu bul
    w = iz_pencere(et, yz[0] - 45, yz[0] + 2)
    yaz_satiri = next((s for s in w if s['insn'] == yz[0] - 1), None)
    if yaz_satiri is None and w:
        yaz_satiri = w[-1]
    if yaz_satiri:
        eip_y = yaz_satiri['eip']
        # üreticinin girdileri: yazıcıdan önceki mov eax,[ebp] / mov ecx,[ebp+4]
        # (not/not/or deseni) — pencerede ara
        gir_1 = gir_2 = None
        for i, s in enumerate(w):
            if s['insn'] >= yz[0] - 1:
                break
            if s['eip'] in (0x1055ec77, 0x106ba7fc, 0x106e12b1, 0x1078a8d2,
                            0x1055ec82, 0x106ba800, 0x106e12b5, 0x1078a8d5):
                pass
        # genel: değer yazmaçta ilk ne zaman göründü (yazıcıdan geriye)
        for i in range(len(w) - 1, 0, -1):
            s = w[i]
            if deger in (s['eax'], s['ecx'], s['edx']):
                onceki = w[i - 1]
                uretici = onceki['eip']
                yol[-1]['uren_eip'] = hex(uretici)
                yol[-1]['uren_insn'] = onceki['insn']
                # eğer üretici not-echo ise: kaynak değer = yazmaçtaki önceki değer
                kaynak = None
                for ad_r in ('eax', 'ecx', 'edx'):
                    if s[ad_r] == deger:
                        kaynak = onceki[ad_r]
                        break
                if kaynak is not None and kaynak != deger:
                    yol[-1]['kaynak_deger'] = hex(kaynak)
                    # kaynağın soyu: aynı yazmaçta üretildi → yazma olayı ara
                    return soy(et, kaynak, adres, onceki['insn'], derinlik + 1,
                               yol, maks)
                break
    return yol


# b121 u/v soyu: u=0xeac18c53 (Q-sitesi [ebp]) · v=0xec9973b9 ([ebp+4])
# Q-sitesi EBP'si yukarıda yazılır — adresleri oradan al
U, V = 0xeac18c53, 0xec9973b9
SONUC = {}
print(f'\n--- u={U:#010x} soyu ---')
SONUC['u'] = soy('v433u1', U, 0x2f7b58, 101_080_166)
for adim in SONUC['u']:
    print('  ', adim)
print(f'--- v={V:#010x} soyu ---')
SONUC['v'] = soy('v433u1', V, 0x2f7b5c, 101_080_166)
for adim in SONUC['v']:
    print('  ', adim)

json.dump(SONUC, open(f'{W}/v435_2ak_b_soy_dag.json', 'w'), indent=1)
print(f'→ v435_2ak_b_soy_dag.json ({time.time()-t0:.0f} sn)')
