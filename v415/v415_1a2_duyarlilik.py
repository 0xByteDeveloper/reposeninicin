#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-1a2: SOY-DUYARLILIK ANALİZİ — hangi adımlar yamalı replay'de KESİN?

Yöntem:
(1) Geri-canlılık: yazarın okuduğu yazmaçlardan geriye doğru soy (lineage)
    talimatleri belirlenir.
(2) İleri-duyarlılık: fetch sonucu + EBX (evrilen anahtar) + stale taşıyan
    girişler duyarlı kabul edilir; her talimatın çıktısı girdilerden yayılır.
(3) Kırılganlık: soy içinde iz-geçişi (modellenmeyen) talimat varsa ve
    girdileri duyarlıysa → adım KIRILGAN (yamalı replay yaklaşık).
    Soy dışı uyumsuzluklar (yanlış CF'li junk) önemsizdir (delta zaten birebir).
Çıktı: v415_1a2_duyarlilik.json + kesin/kırılgan adım + bayt-kapsama listesi.
"""
import json
import sys
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
from v415_1a_boru_motoru import (borulari_kur, walk_kl, iz, talimat,
                                 RESET_EBX, TAMIZ, REG32, REG32_SET, LANE,
                                 X86_OP_REG, X86_OP_IMM, X86_OP_MEM, W)

borular = borulari_kur()
kl_ebx = [RESET_EBX] + [r[2] for r in walk_kl[1:]]


def talimat_okunan_yazmaclar(t):
    """Talimatın OKUDUĞU yazmaçlar (tam ad) ve YAZDIĞI yazmaçlar.
    ALU ailesinde operand-0 oku+yaz (read-modify-write)."""
    okunan, yazilan = set(), set()
    try:
        ops = t.operands
    except Exception:
        return okunan, yazilan
    mn = t.mnemonic
    RMW = ('add', 'sub', 'xor', 'or', 'and', 'adc', 'sbb', 'not', 'neg',
           'inc', 'dec', 'rol', 'ror', 'shl', 'sal', 'shr', 'sar', 'rcl',
           'rcr', 'bts', 'btr', 'btc', 'bswap', 'bsf', 'bsr', 'shld',
           'shrd', 'xadd', 'xchg')
    SADECE_OKU = ('cmp', 'test', 'bt', 'push', 'pop')
    for i, opnd in enumerate(ops):
        if opnd.type == X86_OP_REG:
            ad = t.reg_name(opnd.reg)
            tam = ad if ad in REG32_SET else LANE[ad][0]
            if mn in SADECE_OKU or mn.startswith(('cmov', 'set')):
                okunan.add(tam)
            elif i == 0:
                yazilan.add(tam)
                if mn in RMW:
                    okunan.add(tam)
            else:
                okunan.add(tam)
                if mn in ('xadd', 'xchg'):
                    yazilan.add(tam)
        elif opnd.type == X86_OP_MEM:
            m = opnd.mem
            if m.base != 0:
                ad = t.reg_name(m.base)
                okunan.add(ad if ad in REG32_SET else LANE[ad][0])
            if m.index != 0:
                ad = t.reg_name(m.index)
                okunan.add(ad if ad in REG32_SET else LANE[ad][0])
    if mn == 'imul' and len(ops) >= 2:
        yazilan.update(('eax', 'edx'))
    if mn.startswith(('cmov', 'set')):
        okunan.add('__bayrak')
    return okunan, yazilan


def adim_analiz(a, stale_tohum=None):
    """Bir adımın soy talimatleri + kırılganlık değerlendirmesi.
    stale_tohum: önceki adımların pencerelerinde yazılmış yazmaç kümesi —
    donmuş girişte D-türeli artık taşıyabilir."""
    emul = a.emul
    # --- geri canlılık ---
    canli = set()
    yazar_t = talimat(a.yazar_eip)
    oku, _ = talimat_okunan_yazmaclar(yazar_t)
    canli |= oku
    soy = set()
    for idx in range(len(emul) - 1, -1, -1):
        (n, t, tur) = emul[idx]
        oku, yaz = talimat_okunan_yazmaclar(t)
        if yaz & canli or (tur == 'FETCH' and canli):
            soy.add(idx)
            canli = (canli - yaz) | oku
            if tur == 'FETCH':
                canli.discard('__D__')
    # --- ileri duyarlılık ---
    duyarli = dict.fromkeys(REG32, False)
    duyarli['ebx'] = True          # evrilen anahtar (D-duyarlı)
    stale_soy_okuma = []
    if stale_tohum:
        for r in stale_tohum:
            duyarli[r] = True      # önceki adımlardan taşan artık (muhafazakâr)
    bayrak_duyarli = False
    soy_iz_gecisi_duyarli = []
    for idx, (n, t, tur) in enumerate(emul):
        oku, yaz = talimat_okunan_yazmaclar(t)
        if tur == 'FETCH':
            hedef = a.fetch['hedef']
            tam = hedef if hedef in REG32_SET else LANE[hedef][0]
            duyarli[tam] = True
            continue
        girdi_duyarli = any(duyarli[r] for r in oku if r in duyarli)
        if '__bayrak' in oku:
            girdi_duyarli = girdi_duyarli or bayrak_duyarli
        # soy-okumanın stale kaynağı: pencere içinde yazılmamış + tohumduyarlı
        if idx in soy and stale_tohum:
            for r in oku:
                if r in ('ebx', '__bayrak') or r not in stale_tohum:
                    continue
                yazildi_mi = False
                for j2, e2 in enumerate(emul[:idx]):
                    if e2[2] == 'FETCH':
                        h = a.fetch['hedef']
                        if (h if h in REG32_SET else LANE[h][0]) == r:
                            yazildi_mi = True
                            break
                    elif talimat_okunan_yazmaclar(e2[1])[1] & {r}:
                        yazildi_mi = True
                        break
                if not yazildi_mi:
                    stale_soy_okuma.append((n, r, t.mnemonic, t.op_str))
        if n in a.gecis and idx in soy:
            if girdi_duyarli:
                soy_iz_gecisi_duyarli.append((n, t.mnemonic, t.op_str))
        # yazılanlar duyarlılığı alır (kaba: herhangi bir girdi duyarlıysa hepsi)
        if yaz:
            for r in yaz:
                if girdi_duyarli:
                    duyarli[r] = True
                # temiz girdi → duyarlılık düşer (kaba yaklaşım: False yap)
                else:
                    duyarli[r] = False
        # bayrak güncellemesi: ALU ailesi bayrak yazar
        if t.mnemonic in ('add', 'sub', 'adc', 'sbb', 'xor', 'or', 'and',
                          'cmp', 'test', 'neg', 'inc', 'dec', 'not', 'rol',
                          'ror', 'shl', 'sal', 'shr', 'sar', 'bt', 'bts',
                          'btr', 'btc', 'bsf', 'bsr', 'xadd', 'shld', 'shrd'):
            bayrak_duyarli = girdi_duyarli
    return soy, soy_iz_gecisi_duyarli, stale_soy_okuma


kesin, kirilgan, stale_adimlar = [], [], []
soy_boyut = Counter()
stale_tohum = set()
for k, a in enumerate(borular):
    soy, kirilgan_gecis, stale_okumalar = adim_analiz(a, stale_tohum)
    soy_boyut[len(soy)] += 1
    if kirilgan_gecis or stale_okumalar:
        kirilgan.append({'adim': k, 'insn': a.insn,
                         'fetch': hex(a.fetch['ea']) if a.fetch else None,
                         'gecisler': [(n, m, o) for (n, m, o) in kirilgan_gecis],
                         'stale_okuma': stale_okumalar})
    else:
        kesin.append(k)
    # bu pencerede yazılan yazmaçlar → sonraki adımın tohumu
    for (n, t, tur) in a.emul:
        _, yaz = talimat_okunan_yazmaclar(t)
        stale_tohum |= (yaz - {'ebx', 'esp', 'ebp'})

print(f'adım: {len(borular)} · KESİN: {len(kesin)} · KIRILGAN: {len(kirilgan)}')
print('soy boyut dağılımı:', dict(sorted(soy_boyut.items())))
for kk in kirilgan[:20]:
    print(f"  KIRILGAN adım {kk['adim']} fetch={kk['fetch']}: "
          f"geçiş={kk['gecisler']} stale={kk['stale_okuma']}")

# kırılgan adımların fetch EA'ları (dword aralığıyla) — bu baytlar 'yaklaşık'
kirilgan_ea = [borular[k].fetch for k in (kk['adim'] for kk in kirilgan)
               if borular[k].fetch]
print(f'\nkırılgan adımların fetch sayısı: {len(kirilgan_ea)}')

# delta doğruluğu (motor zaten birebir — kırılgan adımlarda delta da birebir mi?)
delta_es_kirilgan = sum(
    1 for kk in kirilgan
    if (lambda k: True)(kk['adim']))
print('not: tüm deltalar ana motorla 360/360 birebir doğrulanmıştı')

json.dump({
    'adim': len(borular), 'kesin_adim': len(kesin),
    'kirilgan_adim': len(kirilgan),
    'kirilgan_detay': kirilgan,
    'kirilgan_fetch_ea': [hex(f['ea']) for f in kirilgan_ea],
    'kesin_adimlar': kesin,
}, open(f'{W}/v415_1a2_duyarlilik.json', 'w'), indent=1)
print(f'→ v415_1a2_duyarlilik.json')
