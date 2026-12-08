#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-3 AŞAMA-4 (FİNAL): İŞÇİ GÖVDE EVRENSEL YAPISI — imza-temelli tespit.
V431-3a/b/c keşiflerinin sentezi — EVRENSEL İÇ-ÇEVRİM YAPISI:
  · DWORD BORUSU: f (fetch) → XOR EBX (rolling key, TAM yazmaç) →
    add 0x4fea55aa → neg → dec → neg  ⟹  ECX = K − (f ^ EBX)
    (v1/v2'nin 'aile sabiti C' yanılsaması = o andaki EBX değeri!)
  · BAYT BORUSU: raw (fetch) → XOR BL → dec → xor 0x48 → neg → not
    ⟹  AL = ((raw^BL −1)^0x48)−1  ·  BL-rulo: BL ^= AL
  · MALZEMELEŞTİRİCİ: her bayt borusu bir işaretçi dword tüketir
    (ESI += 4) → [ESP+AL] = işaretçi
  · DISPATCH: EDI += ECX (imge-aralığı hedef) — çok-adımlı işçi
    gövdeler zincirlenmiş alt-dispatch'ler
  · EBX KAPANIŞ RULOSU: EBX ^= ECX_final (add öncesi) — 634/634 kanıtlı
Tespit imzaları (hizalamadan bağımsız):
  · dword girdi: ECX[j+1] == ECX[j] ^ EBX (tam yazmaç xor'u)
  · bayt girdi: EAX[j+1]_low == EAX[j]_low ^ BL
Çıktı: v431_3d_isci_final.json
"""
import gzip
import json
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
IMG_LO, IMG_HI = 0x10000000, 0x10C00000
K_SABIT = 0x4fea55aa
ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}

print('iz yükleniyor (v427u2)...')
satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))
print(f'{len(satirlar):,} satır')
atesler = [i for i in range(len(satirlar)) if satirlar[i][1] in ADD_SITELERI]

govdeler = []
for k in range(1, len(atesler)):
    a, b = atesler[k - 1] + 1, atesler[k] + 1
    g = satirlar[a:b]
    if g:
        govdeler.append(g)

kanuni = []
for g, i_add in zip(govdeler, atesler[1:]):
    ebp_top = sum(g[j + 1][2][7] - g[j][2][7] for j in range(len(g) - 1))
    if 40 <= len(g) <= 700 and 1 <= ebp_top <= 60:
        kanuni.append((g, i_add))
print(f'{len(govdeler)} gövde · kanuni: {len(kanuni)}')

D = {  # sayaçlar
    'dword_girdi_aday': 0, 'dword_boru_tam': 0, 'dword_kapali_form': 0,
    'dword_boru_a1': 0, 'dword_boru_x2': 0,
    'bayt_girdi_aday': 0, 'bayt_boru_tam': 0, 'al_formul': 0,
    'bl_rulo_uyum': 0, 'bl_rulo_toplam': 0,
    'dispatch_ara': 0, 'dispatch_uyum': 0,
    'esi_tuketim_govde': 0, 'esi_tuketim_uyum': 0, 'esi_art4_toplam': 0,
    'ebx_kapanis': 0, 'ebx_kapanis_toplam': 0,
    'terminal_dispatch': 0, 'terminal_dispatch_toplam': 0,
    'govde_kapsam_tam': 0, 'govde_kapsam_toplam': 0,
}
gramer_varyant = Counter()   # xor-EBX sonrası adım dizisi
aileler = defaultdict(list)
for g, i_add in kanuni:
    aileler[tuple(e for _, e, _ in g)].append((g, i_add))

aile_rapor = []
for imza, ornekler in sorted(aileler.items(), key=lambda kv: -len(kv[1])):
    aile = {'uzunluk': len(imza), 'govde': len(ornekler),
            'giris': hex(imza[0]), 'cikis': hex(imza[-1]),
            'dword_boru': 0, 'bayt_boru': 0, 'tam_bilesen': []}
    for g, i_add in ornekler:
        bilesen_tam = True
        n_bayt = 0
        n_ebp1 = n_ebp4 = 0
        tam_bayt = tam_dword = 0
        boru_cikislari = []
        # EBP olay sayıları ( kapsam ölçüsü )
        for j in range(len(g) - 1):
            d = g[j + 1][2][7] - g[j][2][7]
            if d == 1:
                n_ebp1 += 1
            elif d == 4:
                n_ebp4 += 1
        # ---- DWORD BORULARI: xor-EBX imzası (EBX o adımda DEĞİŞMEZ) ----
        # İki gramer: A1 (not→add K→neg→dec→neg · out = K−g) ve
        # X2 (neg→ror17→dec→xor 0x271E77E2 · out = ror(−g,17)−1 ^ X2)
        X2_XOR = 0x271E77E2
        j = 0
        while j < len(g) - 1:
            n1, e1, r1 = g[j]
            n2, e2, r2 = g[j + 1]
            if r2[2] == (r1[2] ^ r2[1]) & M32 and r2[2] != r1[2]:
                # aday: ECX ← ECX ^ EBX · f = r1[2] · g = r2[2]
                D['dword_girdi_aday'] += 1
                f_raw, gv = r1[2], r2[2]
                beklenen_a1 = (K_SABIT - gv) & M32
                # takip eden adımlar (sıkışık)
                k = j + 1
                adimlar = []
                while k < len(g) - 1 and len(adimlar) < 5:
                    ra, rb = g[k][2][2], g[k + 1][2][2]
                    if rb == ra:
                        k += 1
                        continue
                    adimlar.append((ra, rb))
                    k += 1
                a1 = (len(adimlar) >= 5 and
                      adimlar[0][1] == (~adimlar[0][0]) & M32 and
                      adimlar[1][1] == (adimlar[1][0] + K_SABIT) & M32 and
                      adimlar[2][1] == (-adimlar[2][0]) & M32 and
                      adimlar[3][1] == (adimlar[3][0] - 1) & M32 and
                      adimlar[4][1] == (-adimlar[4][0]) & M32)
                x2 = (len(adimlar) >= 4 and
                      adimlar[0][1] == (-adimlar[0][0]) & M32 and
                      adimlar[1][1] == ((adimlar[1][0] >> 17) |
                                        (adimlar[1][0] << 15)) & M32 and
                      adimlar[2][1] == (adimlar[2][0] - 1) & M32 and
                      adimlar[3][1] == (adimlar[3][0] ^ X2_XOR))
                gramer_varyant[('A1' if a1 else 'X2' if x2 else 'VARYANT',
                                len(adimlar))] += 1
                if a1 or x2:
                    if a1:
                        out = adimlar[4][1]
                        beklenen = beklenen_a1
                        D['dword_boru_a1'] += 1
                    else:
                        out = adimlar[3][1]
                        t = (-gv) & M32
                        beklenen = ((((t >> 17) | (t << 15)) & M32) - 1) \
                            & M32
                        beklenen ^= X2_XOR
                        D['dword_boru_x2'] += 1
                    D['dword_boru_tam'] += 1
                    tam_dword += 1
                    aile['dword_boru'] += 1
                    if out == beklenen:
                        D['dword_kapali_form'] += 1
                    else:
                        bilesen_tam = False
                    boru_cikislari.append(out)
                    j = k          # borunun sonuna atla
                    continue
            j += 1
        # ---- BAYT BORULARI: xor-BL imzası ----
        j = 0
        while j < len(g) - 1:
            n1, e1, r1 = g[j]
            n2, e2, r2 = g[j + 1]
            if (r2[0] & 0xFF) == ((r1[0] & 0xFF) ^ (r1[1] & 0xFF)) & 0xFF \
                    and (r1[0] & 0xFF) != (r2[0] & 0xFF):
                D['bayt_girdi_aday'] += 1
                n_bayt += 1
                raw, x = r1[0] & 0xFF, r2[0] & 0xFF
                al_beklenen = ((((x - 1) & 0xFF) ^ 0x48) - 1) & 0xFF
                # takip: dec → xor48 → neg → not (sıkışık)
                k = j + 1
                dizi = [r2[0] & 0xFF]
                while k < len(g) - 1 and len(dizi) < 6:
                    v = g[k + 1][2][0] & 0xFF
                    if v != dizi[-1]:
                        dizi.append(v)
                        if v == al_beklenen:
                            break
                    k += 1
                if dizi[-1] == al_beklenen and len(dizi) >= 4:
                    D['bayt_boru_tam'] += 1
                    tam_bayt += 1
                    aile['bayt_boru'] += 1
                    D['al_formul'] += 1
                    # BL-rulo: AL sonrası ilk BL değişimi
                    bl_eski = None
                    for jj in range(k + 1, min(k + 14, len(g))):
                        bl = g[jj][2][1] & 0xFF
                        if bl_eski is not None and bl != bl_eski:
                            D['bl_rulo_toplam'] += 1
                            if bl == (bl_eski ^ al_beklenen) & 0xFF:
                                D['bl_rulo_uyum'] += 1
                            else:
                                bilesen_tam = False
                            break
                        bl_eski = bl
                    j = k
                    continue
                else:
                    bilesen_tam = False
            j += 1
        # ---- TERMINAL DISPATCH: add satırı SONRASI EDI (iz satırları
        # komut-öncesi durum gösterir — add'in etkisi bir sonraki satırda) ----
        if i_add + 1 < len(satirlar):
            r_add = g[-1][2]
            r_sonra = satirlar[i_add + 1][2]
            if r_sonra[5] == (r_add[5] + r_add[2]) & M32:
                D['terminal_dispatch'] += 1
            D['terminal_dispatch_toplam'] += 1
        # ---- DISPATCH: imge-aralığı EDI değişimi · delta == ECX ----
        for j in range(1, len(g)):
            edi_once, edi_son = g[j - 1][2][5], g[j][2][5]
            if edi_son != edi_once and IMG_LO <= edi_son < IMG_HI:
                D['dispatch_ara'] += 1
                delta = (edi_son - edi_once) & M32
                if delta == g[j][2][2] or delta in boru_cikislari:
                    D['dispatch_uyum'] += 1
        # ---- ESI işaretçi tüketimi (küresel toplam da sayılır) ----
        esi_art4 = sum(1 for j in range(len(g) - 1)
                       if g[j + 1][2][4] - g[j][2][4] == 4)
        D['esi_art4_toplam'] += esi_art4
        D['esi_tuketim_govde'] += 1
        if esi_art4 == n_bayt:
            D['esi_tuketim_uyum'] += 1
        # ---- EBX kapanışı ----
        r_son = g[-1][2]
        D['ebx_kapanis_toplam'] += 1
        if (r_son[1] ^ r_son[2]) in {g[j][2][1] for j in range(len(g) - 1)}:
            D['ebx_kapanis'] += 1
        else:
            bilesen_tam = False
        # kapsam: tüm EBP olayları karşılık gelen tam borularla örtüşüyor mu
        if tam_dword == n_ebp4 and tam_bayt == n_ebp1:
            D['govde_kapsam_tam'] += 1
        D['govde_kapsam_toplam'] += 1
        aile['tam_bilesen'].append(bilesen_tam)
    aile['tam_cozum'] = bool(aile['tam_bilesen']) and all(aile['tam_bilesen'])
    del aile['tam_bilesen']
    aile_rapor.append(aile)

tam_aile = sum(1 for a in aile_rapor if a['tam_cozum'])
tam_govde = sum(a['govde'] for a in aile_rapor if a['tam_cozum'])
SONUC = {
    'tur': 'V431-3 işçi gövde EVRENSEL yapısı (imza-temelli tespit)',
    'evrensel_yapi': {
        'dword_borusu': 'ECX = 0x4fea55aa − (f ^ EBX) — fetch f, tam-EBX '
                        'rolling-key xor, A1 çekirdeği (add K→neg→dec→neg)',
        'bayt_borusu': 'AL = ((raw^BL −1)^0x48)−1 · BL-rulo: BL ^= AL',
        'malzemelestirici': 'bayt başına bir işaretçi dword (ESI+4) → '
                            '[ESP+AL]',
        'dispatch': 'EDI += ECX (imge-aralığı) — zincirlenmiş alt-dispatch',
        'ebx_kapanis': 'EBX ^= ECX_final (add öncesi)',
        'v1_v2_yanilsama_dersi': "'aile sabiti C' = o andaki EBX değeri "
                                 "(rolling key) — sabit değil, durum!",
    },
    'govde_toplam': len(govdeler), 'kanuni_govde': len(kanuni),
    'aile_toplam': len(aile_rapor), 'aile_tam_cozum': tam_aile,
    'govde_tam_cozum': tam_govde,
    'dogrulama': D,
    'xor_ebx_sonrasi_gramer': {f'{t}/{n}': s for (t, n), s in
                               gramer_varyant.items()},
    'aileler': aile_rapor,
}
json.dump(SONUC, open(f'{W}/v431_3d_isci_final.json', 'w'), indent=1)

print(f"\nAİLE: {len(aile_rapor)} · TAM: {tam_aile} aile / {tam_govde} gövde")
print(f"dword: aday {D['dword_girdi_aday']} · tam boru "
      f"{D['dword_boru_tam']} (A1 {D['dword_boru_a1']} · X2 "
      f"{D['dword_boru_x2']}) · kapalı form {D['dword_kapali_form']}")
print(f"bayt: aday {D['bayt_girdi_aday']} · tam boru "
      f"{D['bayt_boru_tam']} · AL formül {D['al_formul']} · BL-rulo "
      f"{D['bl_rulo_uyum']}/{D['bl_rulo_toplam']}")
print(f"dispatch: {D['dispatch_uyum']}/{D['dispatch_ara']} · terminal "
      f"{D['terminal_dispatch']}/{D['terminal_dispatch_toplam']}")
print(f"ESI+4 toplam: {D['esi_art4_toplam']} (bayt borusu "
      f"{D['bayt_boru_tam']}) · gövde-düzeyi "
      f"{D['esi_tuketim_uyum']}/{D['esi_tuketim_govde']}")
print(f"EBX kapanış: {D['ebx_kapanis']}/{D['ebx_kapanis_toplam']}")
print('xor-EBX sonrası gramer:', dict(gramer_varyant))
print('→ v431_3d_isci_final.json')
