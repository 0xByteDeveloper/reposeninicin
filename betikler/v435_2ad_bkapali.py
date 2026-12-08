#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V435-2a/D: B = ~(P & Q) KAPALI FORMU — tam bant doğrulaması + P/Q kökeni.
Keşif (2ac): 0x1055ec91 'or eax,ecx' @B-üretim: B = ~([EBP] & [EBP+4]).
Bu betik:
  1) v433u1 + v434u1 izlerinde TÜM B-üretim olaylarını tarar (0x1055ec91);
  2) her olayda P=[EBP], Q=[EBP+4], B=~(P&Q) doğrular;
  3) P/Q değerlerini bilinen bantların B'leriyle eşleştirir;
  4) P/Q kökeni: yazma olaylarından son yazıcıları bulur (olay_yazma).
Çıktı: v435_2ad_b_kapali.json
"""
import gzip
import json
import time

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
t0 = time.time()

# ---- 1) B-üretim olayları (or eax,ecx @0x1055ec91) ----
uretimler = []
for et in ('v433u1', 'v434u1'):
    yol = f'{W}/{et}_tamiz.txt.gz'
    with gzip.open(yol, 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            eip = int(p[1], 16)
            if eip != 0x1055ec91:
                continue
            n = int(p[0])
            eax, ebx, ecx, edx = int(p[2], 16), int(p[3], 16), int(p[4], 16), int(p[5], 16)
            esi, edi, ebp = int(p[6], 16), int(p[7], 16), int(p[9], 16)
            uretimler.append({'et': et, 'insn': n, 'eax_once': eax, 'ecx_once': ecx,
                              'ebp': hex(ebp)})
print(f'{len(uretimler)} B-üretim adayı (or eax,ecx @0x1055ec91)')

# ---- 2) pencere: P/Q ve B'yi izden çek ----
# or eax,ecx satırında EAX=~P, ECX=~Q (PRE-state: not'lar yapılmış);
# B = EAX|ECX = ~P|~Q = ~(P&Q)
kayitlar = []
for u in uretimler:
    et, n0 = u['et'], u['insn']
    p_deger = q_deger = b_deger = None
    ebp = None
    with gzip.open(f'{W}/{et}_tamiz.txt.gz', 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n < n0 - 14:
                continue
            if n > n0 + 3:
                break
            eip = int(p[1], 16)
            eax, ecx = int(p[2], 16), int(p[4], 16)
            ebp = int(p[9], 16)
            if eip == 0x1055ec82:      # mov ecx,[ebp+4] — PRE: ECX eski
                pass
            if eip == 0x1055ec85:      # cmp ecx,imm — ECX = [EBP+4] = Q
                q_deger = ecx
            if eip == 0x1055ec8b:      # not eax — EAX hâlâ P (PRE)
                p_deger = eax
            if eip == 0x1055ec8d:      # not ecx — EAX = ~P
                pass
            if eip == 0x1055ec93:      # bswap — EAX = B (or yapıldı)
                b_deger = eax
    if p_deger is not None and q_deger is not None:
        formul_b = (~(p_deger & q_deger)) & M32
        kayitlar.append({
            'et': et, 'insn': n0, 'ebp': hex(ebp),
            'P': hex(p_deger), 'Q': hex(q_deger), 'B_iz': hex(b_deger) if b_deger else None,
            'B_formul': hex(formul_b), 'uyum': b_deger == formul_b})

print(f'P/Q çekilen: {len(kayitlar)} · formül uyumu: '
      f"{sum(1 for k in kayitlar if k['uyum'])}/{len(kayitlar)}")
for k in kayitlar[:40]:
    print(f"  {k['et']} @{k['insn']:,}: P={k['P']} Q={k['Q']} → B={k['B_formul']} "
          f"{'✓' if k['uyum'] else '✗ iz:' + str(k['B_iz'])}")

# ---- 3) bilinen bant B'leriyle eşleşme ----
bilinen = {int(r['B'], 16): r['blok'] for r in
           json.load(open(f'{W}/v435_2a_bpay_formul.json'))['bantlar']}
eslesen = 0
for k in kayitlar:
    b = int(k['B_formul'], 16)
    if b in bilinen:
        k['blok'] = bilinen[b]
        eslesen += 1
print(f'\nbilinen bant B-değerleriyle eşleşen: {eslesen} üretim')

# ---- 4) P/Q kökeni: yazma olaylarında geri-izleme ----
YAZLAR = {}
for et in ('v433u1', 'v434u1'):
    YAZLAR[et] = json.load(open(f'{W}/{et}_olay_yazma.json'))


def son_yazici(et, adres_hex, deger_hex, sinir):
    en_son = None
    for r in YAZLAR[et]:
        if r[0] >= sinir:
            break
        if r[1] == adres_hex and r[3] == deger_hex:
            en_son = r
    return en_son


koken = []
for k in kayitlar[:12]:
    if 'blok' not in k:
        continue
    for ad in ('P', 'Q'):
        # P → [EBP], Q → [EBP+4]
        hedef = int(k['ebp'], 16) if ad == 'P' else int(k['ebp'], 16) + 4
        yz = son_yazici(k['et'], f'0x{hedef:08x}', k[ad], k['insn'])
        koken.append({'blok': k['blok'], 'pay': ad, 'deger': k[ad],
                      'yazici_insn': yz[0] if yz else None,
                      'yazici_eip': yz[4] if yz else None})
        print(f"  b{k['blok']} {ad}={k[ad]}: son yazıcı @{yz[0]:,} eip {yz[4]}"
              if yz else f"  b{k['blok']} {ad}: yazıcı bulunamadı")

json.dump({'formul': 'B = ~(P & Q) · P=[EBP] Q=[EBP+4] @0x1055ec77-91',
           'uretimler': kayitlar, 'koken': koken},
          open(f'{W}/v435_2ad_b_kapali.json', 'w'), indent=1)
print(f'→ v435_2ad_b_kapali.json ({time.time()-t0:.0f} sn)')
