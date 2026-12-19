#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V473-1: Singularity.vmp.dll çift-doğrulama (özgün çift YOK → yapısal iç-tutarlılık
+ eski SING_final.UNPACKED referansıyla sürüm-taşınabilirlik).

Ölçümler:
  A. .rsrc içerik karşılaştırması: yeni paketli vs eski paketli (aynı yazılım kanıtı)
  B. decode .text ↔ eski UNPACKED .text ortak-blok örtüşmesi (sürüm akrabalığı)
  C. CRT imza taraması (Ö40 deseni) — yeni dosyanın decode .text'inde
  D. .fyb1 → .fyb2 işaret hedeflerinin doğası (EP-thunk koçanları mı?)
  E. .reloc 0x1337 işaretleyici envanteri (yeni profil alanı)
"""
import json
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394 import pe32

KOK = '/home/z/my-project'
YENI = open(f'{KOK}/upload/Singularity.vmp.dll', 'rb').read()
ESKI_P = open(f'{KOK}/work/binaries/Singularity_final.dll', 'rb').read()
ESKI_U = open(f'{KOK}/work/binaries/Singularity_final.UNPACKED.dll', 'rb').read()

py = pe32.PE32(YENI)
pe_ = pe32.PE32(ESKI_P)
pu = pe32.PE32(ESKI_U)

S = {}  # sonuçlar

# --- A. .rsrc karşılaştırması (paketli iki dosya) ---
def bolum(veri, p, ad):
    b = [x for x in p.bolumler if x.ad == ad][0]
    return veri[b.ham:b.ham + b.rsz]

r_y = bolum(YENI, py, '.rsrc')
r_e = bolum(ESKI_P, pe_, '.rsrc')
S['rsrc_ayni'] = (r_y == r_e)
print('A. .rsrc yeni==eski paketli:', S['rsrc_ayni'], f'({len(r_y)} vs {len(r_e)} B)')

# --- B. decode .text ↔ eski UNPACKED .text örtüşmesi ---
# decode .text: LZMA akışı dst_rva=0x1000, uzunluk 837120
import lzma
mf = json.load(open(f'{KOK}/out/ec54b642cbf5d166210a8523df3b902750f23bb60ad27ab99e3a49f352dc8832/manifest.json'))
akislar = mf['asamalar']['lzma']['akislar']
text_akis = [a for a in akislar if int(a['dst_rva'], 16) == 0x1000][0]
# src RVA->ham dönüşümü
def rva_ham(p, rva):
    for b in p.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None

src_ham = rva_ham(py, int(text_akis['src_rva'], 16))
dec = lzma.LZMADecompressor(format=lzma.FORMAT_RAW,
                            filters=[{'id': lzma.FILTER_LZMA1,
                                      'dict_size': 1 << 24, 'lc': 3, 'lp': 0, 'pb': 2}])
text_y = dec.decompress(YENI[src_ham:src_ham + 0x2000000])
print(f'B. decode .text: {len(text_y)} B (beklenen {text_akis["uzunluk"]})')

text_e = bolum(ESKI_U, pu, '.text')  # eski UNPACKED .text (ham)
# ortak 64-blok örtüşmesi (hızlı yöntem: 4096'lık blok başlıklarının kesişimi)
BLOK = 4096
def bloklar(v):
    return {v[i:i + BLOK] for i in range(0, len(v) - BLOK + 1, BLOK)}
by, be = bloklar(text_y), bloklar(text_e)
ortak = by & be
S['text_blok_ortusme'] = f'{len(ortak)}/{len(by)} blok (%{100*len(ortak)/len(by):.1f})'
print('   4K-blok örtüşmesi (yeni↔eski-özgün):', S['text_blok_ortusme'])

# --- C. CRT imzası (Ö40): e8????????e9????????cccc ---
adet, adaylar = 0, []
i = 0
while True:
    i = text_y.find(b'\xe8', i)
    if i < 0 or i + 12 > len(text_y):
        break
    if text_y[i + 5] == 0xe9 and text_y[i + 10:i + 12] == b'\xcc\xcc':
        adet += 1
        adaylar.append(hex(0x1000 + i))
    i += 1
S['crt_aday'] = f'{adet}: {adaylar[:6]}'
print('C. CRT (Ö40) adayları decode .text @RVA:', S['crt_aday'])

# --- D. .fyb1 hedefleri .fyb2 içinde nereye düşüyor? ---
fyb1_b = [x for x in py.bolumler if x.ad == '.fyb1'][0]
fyb1 = bolum(YENI, py, '.fyb1')
dw = struct.unpack('<%dI' % (len(fyb1) // 4), fyb1[:len(fyb1) // 4 * 4])
fyb2 = [x for x in py.bolumler if x.ad == '.fyb2'][0]
hedefler = sorted({d for d in dw if fyb2.va <= d < fyb2.va + fyb2.vsz})
S['fyb1_hedef_aralik'] = (hex(hedefler[0]), hex(hedefler[-1]), len(hedefler))
print('D. .fyb1→.fyb2 hedefleri:', S['fyb1_hedef_aralik'],
      '| EP rva:', hex(py.ep_rva),
      '| hedefler EP±:', hex(abs(hedefler[0] - py.ep_rva)))

# EP'den ilk 64 bayt — VM girişi deseni
ep_ham = rva_ham(py, py.ep_rva)
S['ep_ilk32'] = YENI[ep_ham:ep_ham + 32].hex()
print('   EP ilk-32:', S['ep_ilk32'])

# --- E. .reloc 0x1337 envanteri ---
rel_b = [x for x in py.bolumler if x.ad == '.reloc'][0]
rel = bolum(YENI, py, '.reloc')
n1337 = 0
i = 0
while True:
    i = rel.find(b'\x37\x13', i)
    if i < 0:
        break
    # hizalı dword kontrolü: (i-2) % 4 == 0
    if (i - 2) % 4 == 0 and struct.unpack_from('<H', rel, i - 2)[0] == 0x1337:
        n1337 += 1
    i += 1
S['reloc_1337'] = n1337
print('E. .reloc 0x1337 işaretleyici sayısı:', n1337, '/', rel_b.rsz // 4, 'dword')

# --- F. eski UNPACKED .UzA1 dwords → nereye işaret ediyor (rol paraleli) ---
uz1 = bolum(ESKI_P, pe_, '.UzA1')
dw_e = struct.unpack('<%dI' % (len(uz1) // 4), uz1[:len(uz1) // 4 * 4])
uz2 = [x for x in pe_.bolumler if x.ad == '.UzA2'][0]
hedef_e = [d for d in dw_e if uz2.va <= d < uz2.va + uz2.vsz]
print('F. eski .UzA1→.UzA2 (EP bölümü) işaret:', len(hedef_e), '/', len([d for d in dw_e if d]))

json.dump(S, open(f'{KOK}/work/v473_1_cift_dogrulama.json', 'w'), ensure_ascii=False, indent=1)
print()
print('kaydedildi → work/v473_1_cift_dogrulama.json')
