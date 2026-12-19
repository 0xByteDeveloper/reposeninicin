#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-3e: SABİT-KÖKENİ TESTİ — gramer sabitleri kod-anlık değeri mi?
V433-3d: her kaçak imza ≤3 XOR sabitiyle kapanıyor (16 sabitlik sözlük).
Hipotez: sabitler veri-bağımlı DEĞİL — ailenin gövde kodundaki
`xor al, imm8` (ve kardeşleri) anlık-değerleri; yani sabit = kod-sitesi
karakteri. Test: her imzanın eip dizisini çözümle, gövdedeki xor/sub/add
anlık-değerlerini topla; minimal-G sabitleri bunların içinde mi?
Çıktı: v433_3e_sabit_kokeni.json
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
md.detail = False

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
# imza sözlüğünden G'ler (giris,cikis,uzunluk + G) — imzayı yeniden eşle
sozluk = {(s['giris'], s['cikis'], s['uzunluk']): s for s in d3d['imza_sozlugu']}

print('sabit-kökeni testi (imza bazında):')
sonuclar = []
kapanan_G = 0
toplam_G_deger = 0
for imza, ornekler_aile in aileler.items():
    anahtar = (hex(imza[0]), hex(imza[-1]), len(imza))
    s = sozluk.get(anahtar)
    if not s:
        continue
    G = [int(c, 16) for c in s['G']]
    # gövde kod anlık-değerleri: tüm eip'lerdeki xor/sub/add/or/and imm'leri
    imm_deger = Counter()
    for e in imza:
        o = va2off(e)
        if o is None:
            continue
        for insn in md.disasm(D[o:o + 15], e):
            op = insn.op_str
            if insn.mnemonic in ('xor', 'sub', 'add', 'or', 'and', 'cmp',
                                 'test') and ',' in op:
                parca = op.split(',')[1].strip()
                if parca.startswith('0x'):
                    try:
                        imm_deger[int(parca, 16) & 0xFF] += 1
                    except ValueError:
                        pass
            break   # yalnız ilk komut (eip dizisi komut-başı)
    imm_kume = set(imm_deger)
    icinde = [c for c in G if c in imm_kume]
    toplam_G_deger += len(G)
    kapanan_G += len(icinde)
    sonuclar.append({
        'giris': hex(imza[0]), 'uzunluk': len(imza), 'G': s['G'],
        'kodda_olan': [hex(c) for c in icinde],
        'kodda_olmayan': [hex(c) for c in G if c not in icinde],
        'govde_imm_sayisi': len(imm_kume),
        'tam': len(icinde) == len(G)})
    if len(sonuclar) <= 46:
        pass

tam_imza = sum(1 for r in sonuclar if r['tam'])
print(f'G-sabitleri kod-anlık değeri olan: {kapanan_G}/{toplam_G_deger} · '
      f'TAM imza: {tam_imza}/{len(sonuclar)}')

# detay: kodda bulunmayan sabitler
kodda_olmayan = Counter()
for r in sonuclar:
    for c in r['kodda_olmayan']:
        kodda_olmayan[c] += 1
print('kodda OLMAYAN sabitler:', dict(kodda_olmayan))

json.dump({
    'hipotez': 'gramer sabitleri = gövde kodundaki imm8 değerleri (kod-sitesi karakteri)',
    'G_kodda': f'{kapanan_G}/{toplam_G_deger}',
    'imza_tam': f'{tam_imza}/{len(sonuclar)}',
    'kodda_olmayan_sabitler': dict(kodda_olmayan),
    'imza_detay': sonuclar,
}, open(f'{W}/v433_3e_sabit_kokeni.json', 'w'), indent=1, ensure_ascii=False)
print('→ v433_3e_sabit_kokeni.json')
