#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V434-2b: KAÇAK AİLELERDE VERİ-TABLOSU KÖKENİ — lodsb/cmpsb analizi.
V434-2a: XOR-adımlarının baskını BELLEK komutları (lodsb ×22 · cmpsb ×21 ·
sbb [ecx−0x28] ×15 · …) → 'C sabitleri' tablo baytları. Test:
  1) her adayın İLK AL-değişimini üreten komutu sınıflandır
     (bellek-yükleme / aritmetik-imm / yazmaç),
  2) bellek-yükleme ise kayıt adresini (lodsb: [ESI]) izden topla,
  3) aynı imzada adres/bayt tutarlı mı? adres imge içinde mi?
     imge baytı == geçiş değeri mi?
  4) tablo bölgesi haritası: hangi adresler, hangi imzalar.
Çıktı: v434_2b_tablo_kokeni.json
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


def oku_img(a, n=4):
    img = a - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return None


md = Cs(CS_ARCH_X86, CS_MODE_32)


def coz(a):
    o = None
    img = a - 0x10000000
    if 0 <= img < len(D):
        o = img
    else:
        for sva, vsz, rsz, rp in BOL:
            if sva <= img < sva + max(vsz, rsz) and img - sva < rsz:
                o = rp + (img - sva)
                break
    if o is None:
        return None
    return next(md.disasm(D[o:o + 15], a), None)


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

d3a = json.load(open(f'{W}/v432_3a_isci_model_v3.json'))
kacak_anhtar = {(int(a['giris'], 16), int(a['cikis'], 16), a['uzunluk'])
                for a in d3a['aileler'] if a['sinif'] == 'İMZA-KAÇAĞI'}

MEM_MN = {'lodsb', 'lodsd', 'lodsw', 'cmpsb', 'movsb', 'scasb', 'stosb'}

# ---- aday başına İLK AL-değişim komutunun sınıflandırması ----
sinif_dag = Counter()
imza_tablo = defaultdict(lambda: {'adres': Counter(), 'bayt': Counter(),
                                  'img_uyum': 0, 'toplam': 0})
ornek = []
for imza, ornekler_aile in aileler.items():
    anahtar = (imza[0], imza[-1], len(imza))
    if anahtar not in kacak_anhtar:
        continue
    for g, i_add in ornekler_aile:
        j = 0
        while j < len(g) - 1:
            r1, r2 = g[j][2], g[j + 1][2]
            al1, al2 = r1[0] & 0xFF, r2[0] & 0xFF
            if al2 == (al1 ^ (r1[1] & 0xFF)) & 0xFF and al1 != al2:
                # İLK AL-değişimi: satır k'daki komut üretir
                k = j + 1
                while k < len(g) - 1 and (g[k + 1][2][0] & 0xFF) == al2:
                    k += 1
                if k + 1 < len(g):
                    yeni_al = g[k + 1][2][0] & 0xFF
                    eip = g[k][1]
                    insn = coz(eip)
                    mn = insn.mnemonic if insn else '?'
                    op = insn.op_str if insn else ''
                    if mn in MEM_MN or ('[' in op and mn.startswith('mov')):
                        sinif = 'BELLEK-YÜKLEME'
                    elif mn in ('xor', 'sub', 'add', 'or', 'and') \
                            and op.split(',')[-1].strip().startswith('0x'):
                        sinif = 'ARİTMETİK-IMM'
                    elif mn in ('dec', 'inc', 'not', 'neg'):
                        sinif = 'TEK-OPERAND'
                    else:
                        sinif = f'DİĞER:{mn}'
                    sinif_dag[sinif] += 1
                    if sinif == 'BELLEK-YÜKLEME':
                        # lodsb → [ESI]: adres = satır k'daki ESI
                        esi = g[k][2][4]
                        veri = oku_img(esi, 1) or b'\x00'
                        kayit = imza_tablo[anahtar]
                        kayit['adres'][hex(esi)] += 1
                        kayit['bayt'][hex(yeni_al)] += 1
                        kayit['toplam'] += 1
                        if veri[0] == yeni_al:
                            kayit['img_uyum'] += 1
                        if len(ornek) < 12:
                            ornek.append({
                                'imza': hex(anahtar[0]), 'insn': f'{mn} {op}',
                                'esi': hex(esi), 'yeni_al': hex(yeni_al),
                                'img_bayt': hex(veri[0]),
                                'uyum': veri[0] == yeni_al})
            j += 1

print('İLK AL-değişim komut sınıfı:')
for s, n in sinif_dag.most_common(10):
    print(f'  {s:22s} ×{n}')
print('\nbellek-yükleme örnekleri (lodsb [ESI]):')
for o in ornek[:10]:
    print(f"  {o['imza']} · {o['insn']:28s} · ESI={o['esi']} · "
          f"AL={o['yeni_al']} · img={o['img_bayt']} "
          f"{'✓' if o['uyum'] else '✗'}")

# ---- tablo tutarlılığı ----
print('\nimza bazında tablo adres/bayt tutarlılığı:')
tablo_ozet = []
for anahtar, kayit in imza_tablo.items():
    if kayit['toplam'] < 2:
        continue
    ad_baskin = kayit['adres'].most_common(1)[0]
    byt_baskin = kayit['bayt'].most_common(1)[0]
    kayit_o = {
        'imza_giris': hex(anahtar[0]), 'ornek': kayit['toplam'],
        'adres_baskin': ad_baskin[0], 'adres_pay': round(ad_baskin[1] / kayit['toplam'], 2),
        'bayt_baskin': byt_baskin[0], 'bayt_pay': round(byt_baskin[1] / kayit['toplam'], 2),
        'img_uyum': f"{kayit['img_uyum']}/{kayit['toplam']}"}
    tablo_ozet.append(kayit_o)
    print(f"  {kayit_o['imza_giris']}: {kayit_o['ornek']} örnek · "
          f"adres {kayit_o['adres_baskin']} ({kayit_o['adres_pay']}) · "
          f"bayt {kayit_o['bayt_baskin']} ({kayit_o['bayt_pay']}) · "
          f"img-uyum {kayit_o['img_uyum']}")

json.dump({
    'bulgu': 'kaçak ailelerin İLK AL-değişimi bellek-yüklemeler (lodsb '
             '[ESI] ağırlıklı) — C sabitleri tablo baytları',
    'sinif_dagilimi': dict(sinif_dag.most_common()),
    'ornekler': ornek,
    'imza_tablo_ozeti': tablo_ozet,
}, open(f'{W}/v434_2b_tablo_kokeni.json', 'w'), indent=1, ensure_ascii=False)
print('→ v434_2b_tablo_kokeni.json')
