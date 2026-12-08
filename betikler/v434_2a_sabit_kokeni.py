#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V434-2a: İŞÇİ SABİTLERİNİN KÖKENİ — XOR-adım komut çözümlemesi.
V433-3 bulgusu: 25 sabitlik sözlük gövde kodunda imm DEĞİL (4/95) →
XOR adımı kaynağı yazmaç/bellek olmalı. İz (v427u2 özet, PRE-state):
  satır k: AL_k = x−1 · satır k+1: AL = (x−1)^C
  → k. satırdaki eip XOR-ADIM komutudur.
Yöntem:
  1) kaçak imzaların adaylarında XOR-adım eip'lerini bul,
  2) capstone çözümle: imm mi yazmaç mı bellek mi,
  3) yazmaç ise izden o anki değeri çek (== C mi?),
  4) yazmaç soyu: gövde penceresinde değerin son yüklenişi (kaynak komut).
Çıktı: v434_2a_sabit_kokeni.json
"""
import json
import pickle
import struct
from collections import Counter, defaultdict
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'

ADD_SITELERI = {0x106fb6d6, 0x1060afea, 0x105d44ad, 0x1054763d, 0x10543449,
                0x1077542c, 0x105ebafc, 0x10b79f82, 0x10b6283d}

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


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


md = Cs(CS_ARCH_X86, CS_MODE_32)


def coz(a):
    o = va2off(a)
    if o is None:
        return None
    i = next(md.disasm(D[o:o + 15], a), None)
    return i


with open(f'{W}/v427u2_iz_ozet.pkl', 'rb') as f:
    ham = pickle.load(f)
satirlar = [(n, e, [eax, ebx, ecx, 0, esi, edi, 0, ebp])
            for n, e, eax, ebx, ecx, esi, edi, ebp in ham]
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
aileler = defaultdict(list)
for g, i_add in kanuni:
    aileler[tuple(e for _, e, _ in g)].append((g, i_add))

d3d = json.load(open(f'{W}/v433_3d_minimal_gramer.json'))
sozluk = {(s['giris'], s['cikis'], s['uzunluk']): s for s in d3d['imza_sozlugu']}
d3a = json.load(open(f'{W}/v432_3a_isci_model_v3.json'))
kacak_anhtar = {(int(a['giris'], 16), int(a['cikis'], 16), a['uzunluk'])
                for a in d3a['aileler'] if a['sinif'] == 'İMZA-KAÇAĞI'}

REG_IDX = {'eax': 0, 'ebx': 1, 'ecx': 2, 'edx': 3, 'esi': 4, 'edi': 5,
           'ebp': 7}

# ---- XOR-adım bul + çözümle ----
adim_sayac = Counter()          # (eip, komut) → kaç kez XOR-adımı
kaynak_sayac = Counter()        # kaynak tipi
ornekler = []
islenen_imza = 0
for imza, ornekler_aile in aileler.items():
    anahtar = (hex(imza[0]), hex(imza[-1]), len(imza))
    s = sozluk.get(anahtar)
    if not s or (imza[0], imza[-1], len(imza)) not in kacak_anhtar:
        continue
    G = [int(c, 16) for c in s['G']]
    G_set = set(G)
    islenen_imza += 1
    for g, i_add in ornekler_aile:
        j = 0
        while j < len(g) - 1:
            r1, r2 = g[j][2], g[j + 1][2]
            al1, al2 = r1[0] & 0xFF, r2[0] & 0xFF
            if al2 == (al1 ^ (r1[1] & 0xFF)) & 0xFF and al1 != al2:
                x = al2
                # AL dizisi: x → x−1 → (x−1)^C ...
                # XOR-adım: satır k (AL=x−1) → satır k+1 (AL=(x−1)^C, C∈G)
                k = j + 1
                onceki_al = x
                while k < len(g) - 1 and k < j + 12:
                    al_k = g[k][2][0] & 0xFF          # satır k AL (pre insn k)
                    al_sonraki = g[k + 1][2][0] & 0xFF  # insn k sonrası
                    if onceki_al == ((x - 1) & 0xFF):
                        C = al_sonraki ^ ((x - 1) & 0xFF)
                        if C in G_set and al_sonraki != onceki_al:
                            eip = g[k][1]
                            insn = coz(eip)
                            komut = (f'{insn.mnemonic} {insn.op_str}'
                                     if insn else '(çözülemedi)')
                            adim_sayac[(hex(eip), komut)] += 1
                            if insn and insn.mnemonic in ('xor', 'or', 'and') \
                                    and ',' in insn.op_str:
                                src = insn.op_str.split(',')[1].strip()
                                if src.startswith('0x'):
                                    kaynak_sayac['imm:' + src] += 1
                                elif src in REG_IDX or src.rstrip('0123456789') in REG_IDX:
                                    kaynak_sayac['reg:' + src] += 1
                                    # yazmaç değeri == C mi? (izden)
                                    reg_ad = src.rstrip('0123456789')
                                    if reg_ad in REG_IDX:
                                        v = g[k][2][REG_IDX[reg_ad]] & 0xFF
                                        eslesti = v == C
                                        if len(ornekler) < 14:
                                            ornekler.append({
                                                'imza_giris': anahtar[0],
                                                'x': hex(x), 'C': hex(C),
                                                'xor_eip': hex(eip),
                                                'komut': komut,
                                                'reg': reg_ad,
                                                'reg_deger_al8': hex(v),
                                                'eslesti': eslesti})
                                else:
                                    kaynak_sayac['mem:' + src] += 1
                            break
                    onceki_al = al_sonraki
                    k += 1
            j += 1

print(f'işlenen kaçak imza: {islenen_imza}')
print('\nXOR-adım (eip, komut) dağılımı:')
for (e, k), n in adim_sayac.most_common(16):
    print(f'  {e} {k:34s} ×{n}')
print('\nkaynak tipi dağılımı:', dict(kaynak_sayac.most_common(10)))
print('\nyazmaç-eşleşme örnekleri:')
for o in ornekler[:10]:
    print(f"  {o['imza_giris']} x={o['x']} C={o['C']} · {o['xor_eip']} "
          f"{o['komut']} · {o['reg']}={o['reg_deger_al8']} "
          f"{'✓ EŞLEŞTİ' if o['eslesti'] else '✗'}")

json.dump({
    'sorulan_soru': 'XOR-adım komutunun kaynak operandı: imm mi yazmaç mı bellek mi',
    'xor_adim_dagilimi': [
        {'eip': e, 'komut': k, 'adet': n}
        for (e, k), n in adim_sayac.most_common()],
    'kaynak_dagilimi': dict(kaynak_sayac.most_common()),
    'yazmac_eslesme_ornekleri': ornekler,
}, open(f'{W}/v434_2a_sabit_kokeni.json', 'w'), indent=1, ensure_ascii=False)
print('→ v434_2a_sabit_kokeni.json')
