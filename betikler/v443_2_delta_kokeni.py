#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V443-2: δ KÖKENİ — in1 = P|δ üretim zinciri + Q|δ=gövde bölüşüm testi.
V442-2 kanıtları: Q = gövde & ~in1 · in2 = ~gövde · in1 = P|δ · δ⊆gövde ·
P∩gövde=0 (13/13). YENİ hipotez (V443): Q|δ = gövde (gövde bitleri Q ve
δ arasında BÖLÜŞÜM — aritmetik ~w=P+Q yasasının gövde-yanı muadili).

BU BETİK:
  1) Q|δ = gövde testi (v442_2 verisi + v443u1 yeni blokları);
  2) in1 yazarlarının izi: [ebp]'ye in1 (=P|δ) yazan talimatın kaynağına
     geri yürüyüş (yazmac-diff) → δ ENJEKSİYON komutu;
  3) enjeksiyon komutlarının çözümlemesi (capstone) + seri.
Çıktı: v443_2_delta_kokeni.json
"""
import json
import struct
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v443u1_tamiz.txt'
M32 = 0xFFFFFFFF
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)
md = Cs(CS_ARCH_X86, CS_MODE_32)


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


def coz(a):
    o = va2off(a)
    if o is None:
        return '(imge-dışı)'
    i = next(md.disasm(D[o:o + 15], a), None)
    return f'{i.mnemonic} {i.op_str}' if i else '(çözülemedi)'


BOLGE = (0x10be9651, 0x10be966c)

# ---- 1) Q|δ = gövde testi (v442_2 verisi) ----
V442 = json.load(open(f'{W}/v442_2_q_girdi.json'))
print('1) Q|δ = gövde bölüşüm testi (V442-2 verisi):')
bolusum_v442 = []
for k in V442['kapali_yapi']['kanitlar']:
    if not k.get('eslesti'):
        continue
    qs = next(q for q in V442['q_blok_serisi'] if q['blok'] == k['blok'])
    govde = qs['govde']
    Q = int(qs['Q'], 16)
    delta = int(k['delta'], 16)
    esit = (Q | delta) == govde
    bolusum_v442.append({'blok': k['blok'], 'govde': govde, 'Q': Q,
                         'delta': delta, 'Q_ve_delta_bolusum': esit})
    print(f"  b{k['blok']}: gövde={govde:,} = Q({Q:,}) | δ({delta:,}) "
          f"{'✓' if esit else '✗'}")
n1 = sum(1 for b in bolusum_v442 if b['Q_ve_delta_bolusum'])
print(f"  → {n1}/{len(bolusum_v442)} bölüşüm TAM")

# ---- 2) v443u1: bölge olayları + yeni blokların P/Q ----
T1 = json.load(open(f'{W}/v443_1_b193_test.json'))
donguler = T1['donguler']
govdeler = {193 + i: d['boyut'] for i, d in enumerate(donguler)}

olaylar = []
komsu = {}
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        eip = int(p[1], 16)
        if BOLGE[0] - 40 <= eip <= BOLGE[1] + 40:
            komsu[n] = (eip, int(p[2], 16), int(p[3], 16), int(p[4], 16),
                        int(p[5], 16), int(p[6], 16), int(p[7], 16),
                        int(p[8], 16), int(p[9], 16))
        if eip == BOLGE[0]:
            olaylar.append(n)
print(f'2) v443u1 bölge: {len(olaylar)} üretim olayı ({time.time()-t0:.0f} sn)')

kayitlar = []
for n0 in olaylar:
    satir = {m: komsu[m] for m in range(n0, n0 + 12) if m in komsu}
    if not satir:
        continue
    ebp = satir[n0][8]
    in1 = in2 = son_ecx = None
    for m in sorted(satir):
        eip, eax, ebx, ecx, edx, esi, edi, esp, ebp2 = satir[m][:9]
        if eip == 0x10be9655:
            in1 = ecx
        if eip == 0x10be965f:
            in2 = eax
        if eip == 0x10be966b:
            son_ecx = ecx
    kayitlar.append({'insn': n0, 'ebp': ebp, 'in1': in1, 'in2': in2,
                     'son_ecx': son_ecx})

# w-site P/Q sahneleme (yeni bloklar)
staging_pencereleri = []
for i, d in enumerate(donguler):
    blok = 193 + i
    staging = d['yuruyus_basi'] - 4_590
    staging_pencereleri.append((blok, staging - 260, staging + 60))
sig = sorted(staging_pencereleri, key=lambda x: x[1])
w_pq = {}
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if n < sig[0][1]:
            continue
        if n > sig[-1][2]:
            break
        eip = int(p[1], 16)
        for blok, lo, hi in sig:
            if lo <= n <= hi and eip in (0x105a1088, 0x105a108a):
                w_pq.setdefault(blok, {})[eip] = (
                    n, int(p[2], 16), int(p[4], 16))
print(f'3) w-site P/Q: {len(w_pq)}/{len(donguler)} blok')

print('4) yeni blok serisi (Q = gövde & ~in1 · bölüşüm):')
yeni_seriler = []
for i, d in enumerate(donguler):
    blok = 193 + i
    staging = d['yuruyus_basi'] - 4_590
    wp = w_pq.get(blok, {})
    P = wp.get(0x105a1088, (None, None, None))[2]
    Q = wp.get(0x105a108a, (None, None, None))[1]
    if Q is None:
        continue
    adaylar = [k for k in kayitlar
               if k['son_ecx'] is not None
               and staging - 12_000 <= k['insn'] <= staging]
    eslesen = [k for k in adaylar if k['son_ecx'] == Q]
    govde = govdeler.get(blok)
    kayit = {'blok': blok, 'govde': govde, 'P': P, 'Q': Q,
             'eslesti': bool(eslesen)}
    if eslesen:
        k = eslesen[-1]
        delta = k['in1'] & ~P & M32 if P is not None else None
        kayit.update({
            'in1': k['in1'], 'in2': k['in2'],
            'in2_tumlegovde': (~k['in2']) & M32 == govde,
            'P_in1_altkumesi': P is not None and (P & ~k['in1']) == 0,
            'delta': delta,
            'delta_govde_altkumesi': delta is not None
            and (delta & ~govde) == 0,
            'q_formul': Q == (govde & ~k['in1'] & M32),
            'q_delta_bolusum': (Q | delta) == govde if delta is not None
            else None,
            'bolge_insn': k['insn'], 'ebp': k['ebp']})
    yeni_seriler.append(kayit)
    if kayit.get('eslesti'):
        print(f"  b{blok}: gövde={govde:,} · Q={Q:,} · δ={kayit['delta']:,} · "
              f"in2=~gövde {kayit['in2_tumlegovde']} · P⊆in1 "
              f"{kayit['P_in1_altkumesi']} · δ⊆gövde "
              f"{kayit['delta_govde_altkumesi']} · bölüşüm "
              f"{kayit['q_delta_bolusum']}")
    else:
        print(f"  b{blok}: gövde={govde:,} · Q={Q} — bölge eşleşmesi YOK "
              f"({len(adaylar)} aday)")

eslesenler = [k for k in yeni_seriler if k.get('eslesti')]
print(f"4-ÖZET: eşleşme {len(eslesenler)}/{len(yeni_seriler)} · "
      f"in2=~gövde {sum(1 for k in eslesenler if k['in2_tumlegovde'])}/"
      f"{len(eslesenler)} · bölüşüm "
      f"{sum(1 for k in eslesenler if k.get('q_delta_bolusum'))}/"
      f"{len(eslesenler)}")

# ---- 5) in1 yazar izleme: δ enjeksiyon noktası ----
print('5) in1 (=P|δ) yazarlarının izi — δ enjeksiyonu:')
YAZ = json.load(open(f'{W}/v443u1_olay_yazma.json'))
# önce TÜM blokların yazarlarını bul (olay_yazma üzerinden — ucuz)
yazar_bilgi = []
for k in eslesenler[:10]:
    ebp_adres = k['ebp']
    in1 = k['in1']
    yazarlar = [r for r in YAZ
                if r[1] == hex(ebp_adres) and r[3] == f'0x{in1:08x}'
                and r[0] < k['bolge_insn']]
    if not yazarlar:
        yazar_bilgi.append((k, None))
    else:
        yazar_bilgi.append((k, yazarlar[-1]))

# tek geçişle tüm geri-pencerelerini topla
pencereler = []
for k, y in yazar_bilgi:
    if y is not None:
        pencereler.append((y[0] - 400, y[0]))
if pencereler:
    lo0 = min(p[0] for p in pencereler)
    hi0 = max(p[1] for p in pencereler)
    geri_satirlar = []
    with open(IZ) as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n < lo0:
                continue
            if n > hi0:
                break
            geri_satirlar.append((n, int(p[1], 16), int(p[2], 16),
                                  int(p[4], 16), int(p[5], 16)))
    print(f'  geri-pencereleri: {len(pencereler)} blok · '
          f'{len(geri_satirlar)} satır [{lo0:,}, {hi0:,}]')
else:
    geri_satirlar = []

enjeksiyonlar = []
for k, y in yazar_bilgi:
    if y is None:
        enjeksiyonlar.append({'blok': k['blok'], 'yazar': 'bulunamadı'})
        continue
    in1 = k['in1']
    y_insn, y_eip = y[0], int(y[4], 16)
    geri = [g for g in geri_satirlar
            if y_insn - 400 <= g[0] <= y_insn]
    tasiyan = [g for g in geri if g[4] == in1 or g[2] == in1]
    ilk_tasiyan = tasiyan[0] if tasiyan else None
    kayit = {
        'blok': k['blok'], 'in1': hex(in1), 'delta': k['delta'],
        'yazar_insn': y_insn, 'yazar_eip': hex(y_eip),
        'yazar_komut': coz(y_eip)}
    if ilk_tasiyan:
        n2, eip2, eax2, ecx2, edx2 = ilk_tasiyan
        kayit['ilk_tasiyan'] = {'insn': n2, 'eip': hex(eip2),
                                'komut': coz(eip2),
                                'edx_mi': edx2 == in1, 'eax_mi': eax2 == in1}
        onceki = [g for g in geri if g[0] == n2 - 1]
        if onceki:
            g0 = onceki[0]
            kayit['onceki_satir'] = {'insn': g0[0], 'eip': hex(g0[1]),
                                     'komut': coz(g0[1])}
    enjeksiyonlar.append(kayit)
    print(f"  b{k['blok']}: yazar {coz(y_eip)} @{y_insn:,} ({hex(y_eip)})")
    if kayit.get('ilk_tasiyan'):
        it = kayit['ilk_tasiyan']
        print(f"    ilk taşıyan: {it['komut']} @{it['insn']:,} ({it['eip']})")
        if kayit.get('onceki_satir'):
            o = kayit['onceki_satir']
            print(f"    önceki: {o['komut']} @{o['insn']:,}")

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'bolusum_testi_v442': {'ozet': f"{n1}/{len(bolusum_v442)}",
                           'kanitlar': bolusum_v442},
    'yeni_blok_serisi': [{**k, 'in1': hex(k['in1']) if k.get('in1') else None,
                          'in2': hex(k['in2']) if k.get('in2') else None,
                          'P': hex(k['P']) if k.get('P') is not None else None,
                          'Q': k['Q']}
                         for k in yeni_seriler],
    'enjeksiyon_zinciiri': enjeksiyonlar,
    'hipotez_notu': 'Q|δ = gövde bölüşümü + δ enjeksiyon komutu — '
                    'w = ~(P|Q) ile birlikte gövde-yanı cebir tamamlanıyor',
}
json.dump(SONUC, open(f'{W}/v443_2_delta_kokeni.json', 'w'), indent=1)
print(f'→ v443_2_delta_kokeni.json ({time.time()-t0:.0f} sn)')
