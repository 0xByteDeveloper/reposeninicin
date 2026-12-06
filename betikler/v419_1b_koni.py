#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V419-1b: DOĞUM KONİ HARİTASI — statik veri-akış analizi (ses-sağlam).

Soru: adım j borusunda fetch penceresinin d. baytı, yeni_ebx'ye etki eder mi?
(delta = yeni^ebx olduğundan tek çıkış yeni'dir → koni = ebx'e akış)

Yöntem: muhafazakâr etki yayılımı — calistir'ın kesin aynası:
  - FETCH (d < boyut): hedef yazmaç etkiye girer
  - dondur_yapisal: 32-bit sabit yazma → etkiyi ÖLDÜRÜR
  - sabit_kosul cmov/setcc: iz-sabit koşul
  - alt yazmaç yazmaları: değer etkide değilse ebeveyn etkisi KORUNUR
    (32-bit tam yazma etkide değilse öldürür)
  - xor/sub aynı-yazmaç (32-bit): sonuç 0 → öldürür
  - and imm=0 / or imm=0xffffffff: sabit → öldürür
  - shr/sar imm ≥ genişlik: sabit → öldürür
  - bayraklar: cf/zf/sf/ofl — tam yazma (etkide değilse ölür)
SES: 'ölü' kararı = hiçbir veri-akış yolu yok → TÜM durumlar için geçerli.
     'canlı' kararı yanlış-pozitif olabilir (değer-bazlı iptal — sorun değil).

ÇIKTILAR:
  - koni haritası: (j,d) → canlı/ölü  · koni.json
  - doğum istatistiği: P_ILK doğumlarında koni-ölü oranı (A(j) ağırlıklı)
  - pozisyon bazında: ilk-canlı adım dağılımı · hep-ölü oranı
  - ampirik çapraz kontrol: örnek 'ölü' kararlarda 256-değer vektör testi
"""
import importlib.util
import json
import random
import sys
import time

import numpy as np

t0 = time.time()
spec = importlib.util.spec_from_file_location(
    'v2a', '/home/z/my-project/scripts/v417_2a_sing_tekbayt.py')
v2a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2a)

U32 = v2a.U32
N = v2a.N
LANE = v2a.LANE
REG32_SET = v2a.REG32_SET
vadimlar = v2a.vadimlar
FETCH_BZ = v2a.FETCH_BZ
FETCH_EA = [a.fetch['ea'] for a in v2a.borular]
FETCH_B4 = v2a.FETCH_B4
UZAY = v2a.UZAY
kapsam = v2a.kapsam
EBX_ORIG = v2a.EBX_ORIG

from capstone.x86_const import X86_OP_REG, X86_OP_IMM


def ebeveyn(ad):
    return ad if ad in REG32_SET else LANE[ad][0]


def genislik(ad):
    return 32 if ad in REG32_SET else LANE[ad][2]


def koni_analiz(v, d):
    """Adım j borusunda d. fetch baytının ebx'e akışı — True=canlı."""
    etkilenen = set()          # ebeveyn yazmaç adları + 'cf','zf','sf','ofl'
    bayraklar = {'cf', 'zf', 'sf', 'ofl'}

    def oku_op(op, t):
        if op.type == X86_OP_REG:
            return ebeveyn(t.reg_name(op.reg)) in etkilenen
        if op.type == X86_OP_IMM:
            return False
        raise RuntimeError('mem operand (lea dışı)')

    def oku_ad(ad):
        return ebeveyn(ad) in etkilenen

    def yaz(ad, deger_etkide):
        if deger_etkide:
            etkilenen.add(ebeveyn(ad))
        elif genislik(ad) == 32:
            etkilenen.discard(ebeveyn(ad))
        # alt yazmaç: ebeveynin diğer baytları etkide kalır

    def bayrak_yaz(adl, deger_etkide):
        if deger_etkide:
            etkilenen.add(adl)
        else:
            etkilenen.discard(adl)

    for (n, t, tur) in v.emul:
        if n in v.dondur_yapisal:
            for (ad, val) in v.dondur_yapisal[n]:
                if genislik(ad) == 32:
                    etkilenen.discard(ebeveyn(ad))
                # alt yazmaç donması: etkide kısmen kalır (muhafazakâr)
            continue
        mn, ops = t.mnemonic, t.operands
        if tur == 'FETCH':
            hedef = v.fetch['hedef']
            yaz(hedef, d < v.fetch['boyut'])
            continue
        if n in v.sabit_kosul:
            kosul = v.sabit_kosul[n]
            if mn.startswith('cmov'):
                if kosul:
                    yaz(t.reg_name(ops[0].reg), oku_op(ops[1], t))
                # kosul False → yazma yok
            else:  # setcc — sabit 0/1, 8-bit yazma
                yaz(t.reg_name(ops[0].reg), False)
            continue
        if mn == 'mov':
            yaz(t.reg_name(ops[0].reg), oku_op(ops[1], t))
        elif mn in ('movzx', 'movsx'):
            yaz(t.reg_name(ops[0].reg), oku_op(ops[1], t))
        elif mn == 'lea':
            mm = ops[1].mem
            e = False
            if mm.base != 0:
                e = e or oku_ad(t.reg_name(mm.base))
            if mm.index != 0:
                e = e or oku_ad(t.reg_name(mm.index))
            yaz(t.reg_name(ops[0].reg), e)
        elif mn in ('xor', 'or', 'and', 'add', 'sub', 'adc', 'sbb'):
            a1 = oku_op(ops[0], t)
            b1 = oku_op(ops[1], t)
            cf_girdi = etkilenen.__contains__('cf')
            s_etki = a1 or b1
            if mn == 'xor':
                # aynı 32-bit yazmaç: sonuç 0 → etki ölür
                if (ops[0].type == X86_OP_REG and ops[1].type == X86_OP_REG
                        and t.reg_name(ops[0].reg) == t.reg_name(ops[1].reg)
                        and genislik(t.reg_name(ops[0].reg)) == 32):
                    s_etki = False
            elif mn == 'and' and ops[1].type == X86_OP_IMM:
                if ops[1].imm & 0xFFFFFFFF == 0:
                    s_etki = False
            elif mn == 'or' and ops[1].type == X86_OP_IMM:
                if ops[1].imm & 0xFFFFFFFF == 0xFFFFFFFF:
                    s_etki = False
            elif mn in ('adc', 'sbb'):
                s_etki = s_etki or cf_girdi
            yaz(t.reg_name(ops[0].reg), s_etki)
            for f in bayraklar:
                bayrak_yaz(f, a1 or b1)
        elif mn == 'not':
            yaz(t.reg_name(ops[0].reg), oku_op(ops[0], t))
        elif mn == 'neg':
            a1 = oku_op(ops[0], t)
            yaz(t.reg_name(ops[0].reg), a1)
            for f in bayraklar:
                bayrak_yaz(f, a1)
        elif mn in ('inc', 'dec'):
            a1 = oku_op(ops[0], t)
            yaz(t.reg_name(ops[0].reg), a1)
            # #8: inc/dec bayrak yazmaz (CF korunur)
        elif mn in ('rol', 'ror', 'shl', 'sal', 'shr', 'sar', 'rcl', 'rcr'):
            hedef_ad = t.reg_name(ops[0].reg)
            a1 = oku_op(ops[0], t)
            k_etki = oku_op(ops[1], t) if ops[1].type != X86_OP_IMM else False
            g = genislik(hedef_ad)
            s_etki = a1 or k_etki
            if mn in ('shr', 'sar') and ops[1].type == X86_OP_IMM \
                    and ops[1].imm >= g:
                s_etki = False        # sabit 0 / işaret doldurma
            if mn in ('rcl', 'rcr'):
                s_etki = s_etki or etkilenen.__contains__('cf')
            yaz(hedef_ad, s_etki)
            bayrak_yaz('cf', a1 or k_etki)
            bayrak_yaz('zf', s_etki)
            bayrak_yaz('sf', s_etki)
            bayrak_yaz('ofl', False)
        elif mn in ('bts', 'btr', 'btc', 'bt'):
            hedef_ad = t.reg_name(ops[0].reg)
            a1 = oku_op(ops[0], t)
            b1 = oku_op(ops[1], t)
            if mn != 'bt':
                yaz(hedef_ad, a1 or b1)
            bayrak_yaz('cf', a1 or b1)
            bayrak_yaz('zf', a1 or b1)
            bayrak_yaz('sf', a1 or b1)
            bayrak_yaz('ofl', False)
        elif mn == 'bswap':
            yaz(t.reg_name(ops[0].reg), oku_op(ops[0], t))
        elif mn in ('shld', 'shrd'):
            hedef_ad = t.reg_name(ops[0].reg)
            a1 = oku_op(ops[0], t)
            b1 = oku_op(ops[1], t)
            k_etki = oku_op(ops[2], t) if ops[2].type != X86_OP_IMM else False
            yaz(hedef_ad, a1 or b1 or k_etki)
            bayrak_yaz('cf', False)
            bayrak_yaz('zf', a1 or b1 or k_etki)
            bayrak_yaz('sf', a1 or b1 or k_etki)
            bayrak_yaz('ofl', False)
        elif mn in ('bsf', 'bsr'):
            yaz(t.reg_name(ops[0].reg), oku_op(ops[1], t))
        elif mn == 'xadd':
            a1 = oku_op(ops[0], t)
            b1 = oku_op(ops[1], t)
            yaz(t.reg_name(ops[1].reg), a1 or b1)
            yaz(t.reg_name(ops[0].reg), a1)
            for f in bayraklar:
                bayrak_yaz(f, a1 or b1)
        elif mn == 'xchg':
            a1 = oku_op(ops[0], t)
            b1 = oku_op(ops[1], t)
            yaz(t.reg_name(ops[0].reg), b1)
            yaz(t.reg_name(ops[1].reg), a1)
        elif mn.startswith('cmov'):
            kosul_etki = any(f in etkilenen for f in bayraklar)
            d_e = oku_op(ops[1], t)
            m_e = oku_op(ops[0], t)
            yaz(t.reg_name(ops[0].reg), kosul_etki or d_e or m_e)
        elif mn.startswith('set'):
            kosul_etki = any(f in etkilenen for f in bayraklar)
            yaz(t.reg_name(ops[0].reg), kosul_etki)
        else:
            raise RuntimeError(f'analizör: {mn} {t.op_str} #{n}')
    return ebeveyn('ebx') in etkilenen


# ==================== 1) TAM KONİ HARİTASI ====================
print('1) koni haritası hesaplanıyor...', flush=True)
koni = []          # koni[j][d] = bool
t0h = time.time()
for j in range(N):
    v = vadimlar[j]
    satir = [koni_analiz(v, d) for d in range(FETCH_BZ[j])]
    koni.append(satir)
print(f'   {N} adım · {time.time()-t0h:.1f} sn')

toplam_cep = sum(FETCH_BZ)
canli_cep = sum(sum(s) for s in koni)
print(f'   pencere-bayt cebi: {toplam_cep} · canlı: {canli_cep} '
      f'({100*canli_cep/toplam_cep:.1f}%) · ölü: {100*(1-canli_cep/toplam_cep):.1f}%')

# ==================== 2) POZİSYON BAZINDA İLK-CANLI ====================
print('2) pozisyon bazında ilk-canlı adım dağılımı...', flush=True)
P_ILK = {}
for p in UZAY:
    P_ILK.setdefault(min(kapsam[p]), []).append(p)

istat = {'hep_olu': 0, 'dogumda_olu_ilk_canli_gec': 0, 'dogumda_canli': 0}
gecikme_dag = {}     # ilk-canlı − doğum → pozisyon sayısı (doğumda-ölüler)
ornek_ilk_canli = []
for j in sorted(P_ILK):
    for p in P_ILK[j]:
        ea = FETCH_EA[j]
        d_dogum = p - ea
        # pencere adımlarında koni canlılığı (doğum dahil, sıralı)
        canlilar = []
        for jj in kapsam[p]:
            if jj < j:
                continue
            dd = p - FETCH_EA[jj]
            if 0 <= dd < FETCH_BZ[jj] and koni[jj][dd]:
                canlilar.append(jj)
        if not canlilar:
            istat['hep_olu'] += 1
        elif canlilar[0] > j:
            istat['dogumda_olu_ilk_canli_gec'] += 1
            gecikme_dag[canlilar[0] - j] = gecikme_dag.get(canlilar[0] - j, 0) + 1
            if len(ornek_ilk_canli) < 12:
                ornek_ilk_canli.append(
                    {'p': hex(p), 'j_dogum': j, 'j_ilk_canli': canlilar[0],
                     'gecikme': canlilar[0] - j,
                     'pencere_giris': sorted(kapsam[p])})
        else:
            istat['dogumda_canli'] += 1

top_p = sum(istat.values())
print(f'   pozisyon: {top_p} · doğumda-canlı {istat["dogumda_canli"]} '
      f'({100*istat["dogumda_canli"]/top_p:.1f}%) · doğumda-ölü '
      f'{istat["dogumda_olu_ilk_canli_gec"]} '
      f'({100*istat["dogumda_olu_ilk_canli_gec"]/top_p:.1f}%) · '
      f'hep-ölü {istat["hep_olu"]} ({100*istat["hep_olu"]/top_p:.1f}%)')
print(f'   gecikme dağılımı (doğumda-ölüler): '
      f'{dict(sorted(gecikme_dag.items())[:15])}')

# ==================== 3) DOĞUM AĞIRLIKLI (A(j) ile) ====================
# A(j) = j adımındaki canlı ebeveyn şerit sayısı (V418-3b modelinden)
# Burada kaba üst sınır: her P_ILK[j] doğumu eşit sayılır + 1-bayt sağkalım
# profili ile ağırlık (kabaca: erken adımlarda ebeveyn çok)
print('3) doğum-ağırlıklı ölü oranı (P_ILK büyüklüğü ile)...', flush=True)
ag_olu = ag_canli = ag_hep = 0
for j in sorted(P_ILK):
    for p in P_ILK[j]:
        ea = FETCH_EA[j]
        d_dogum = p - ea
        dogum_canli = koni[j][d_dogum] if 0 <= d_dogum < FETCH_BZ[j] else False
        if not dogum_canli:
            canli_var = any(
                0 <= p - FETCH_EA[jj] < FETCH_BZ[jj] and koni[jj][p - FETCH_EA[jj]]
                for jj in kapsam[p] if jj >= j)
            if canli_var:
                ag_olu += 1
            else:
                ag_hep += 1
        else:
            ag_canli += 1
print(f'   ağırlıksız tekrar (tutarlılık): canlı={ag_canli} '
      f'ölü-gec={ag_olu} hep-ölü={ag_hep}')

# ==================== 4) AMPİRİK ÇAPRAZ KONTROL ====================
print('4) ampirik çapraz kontrol (256-değer vektör testi)...', flush=True)
random.seed(419)
olu_kararlar = [(j, d) for j in range(N) for d in range(FETCH_BZ[j])
                if not koni[j][d]]
canli_kararlar = [(j, d) for j in range(N) for d in range(FETCH_BZ[j])
                  if koni[j][d]]
print(f'   örneklem: {len(olu_kararlar)} ölü · {len(canli_kararlar)} canlı cep')
test_olu = random.sample(olu_kararlar, min(400, len(olu_kararlar)))
test_canli = random.sample(canli_kararlar, min(200, len(canli_kararlar)))
ihlal = 0
yanlis_pozitif = 0
for (j, d) in test_olu + test_canli:
    v = vadimlar[j]
    for ornek_ebx in (EBX_ORIG[j], (EBX_ORIG[j] * 2654435761 + 12345) & 0xFFFFFFFF,
                      random.getrandbits(32)):
        bz4 = np.tile(FETCH_B4[j].astype(np.uint8), (256, 1))
        bz4[:, d] = np.arange(256, dtype=np.uint8)
        ebx = np.full(256, ornek_ebx, dtype=U32)
        dl, yeni = v.calistir(bz4, ebx)
        ayni = bool(np.all(yeni == yeni[0]) and np.all(dl == dl[0]))
        if (j, d) in set(test_olu):
            if not ayni:
                ihlal += 1
                print(f'   İHLAL: ölü karar canlı çıktı! j={j} d={d} '
                      f'ebx=0x{ornek_ebx:08x}')
                break
        else:
            if ayni:
                yanlis_pozitif += 1   # beklenen (değer-bazlı iptal)
print(f'   ölü karar ihlali: {ihlal}/{len(test_olu)} (0 OLMALI)')
print(f'   canlı kararında değer-iptali: {yanlis_pozitif}/{len(test_canli)} '
      f'(yanlış-pozitif — sorun değil)')

# ==================== 5) KAZANÇ MODELİ ====================
# gecikmeli fan-out ile tasarruf: doğum→ilk-canlı arası adımlar 255 yerine 1 şerit
# Üst sınır kestirimi: doğumda-ölü ailelerde tasarruf edilen şerit-oranı
print('5) kazanç üst sınırı (kaba model)...', flush=True)
# kabaca: aile ömrü ~ min(sonraki inişler, ~3.5 adım ort) — erken ölümler baskın
# gecikme ≥ 4 adım olan ailelerde doğum-ölüm zaten gecikmeden önce olabilir
# → gerçek kazanç ampirik eşdeğerlik testiyle ölçülecek; burada üst sınır:
gelistirilebilir = istat['dogumda_olu_ilk_canli_gec'] + istat['hep_olu']
print(f'   gecikmeli fan-out potansiyeli olan pozisyon: {gelistirilebilir}/{top_p} '
      f'({100*gelistirilebilir/top_p:.1f}%)')
print(f'   bunların gecikme dağılımı: {dict(sorted(gecikme_dag.items()))}')

json.dump({
    'mod': 'V419-1b koni haritası (statik veri-akış)',
    'pencere_bayt_cebi': toplam_cep,
    'canli_cep': canli_cep,
    'olu_cep_orani': round(1 - canli_cep / toplam_cep, 4),
    'pozisyon_istat': istat,
    'gecikme_dagilimi': {str(k): v for k, v in sorted(gecikme_dag.items())},
    'ornek_ilk_canli': ornek_ilk_canli,
    'ampirik_kontrol': {'test_olu': len(test_olu), 'ihlal': ihlal,
                        'test_canli': len(test_canli),
                        'yanlis_pozitif': yanlis_pozitif},
    'koni_ozet': [[bool(x) for x in satir] for satir in koni],
    'sure_sn': round(time.time() - t0, 1),
}, open('/home/z/my-project/work/v393/v419_1b_koni.json', 'w'))
print('\n→ v419_1b_koni.json yazıldı')
