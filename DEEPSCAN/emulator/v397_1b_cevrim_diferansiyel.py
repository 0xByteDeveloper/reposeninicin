#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V397-1b: ÇEVRİM-DİFERANSİYELİ BELLEK ANALİZİ — anahtar durumunu bulma.

V397-1 bulgusu: yazıcı anında TÜM yazmaçlar sabit (EBX/EDX/ESI/EDI/ESP/EBP) —
anahtar durumu BELLEKTE. Bu betik yaz-penceredeki (30.320 yazma, değer+EIP'li)
çevrimler-arası yapıyı çözer:

  A) çevrim hizalama: yazıcı anları W_j = 135.500.249 + j×33.934 (22 çevrim)
  B) adres → çevrim-başı değer dizisi: SABİT / EVRİLEN / TEKİL sınıflaması
  C) evrilen adresler: değer dizisi ↔ ks[j] / ct[j] / pt[j] / j ilişkileri
  D) anahtar-evrim formülü: aday[j+1] = F(aday[j]) testleri
  E) kayıt-tamponu kurulumu: 0x2f6e94 kaydına yazan talimatlar (EIP) +
     izde yazmaç kaynağı
  F) mesaj-fazı şablon okumaları (img kanalı, insn>=135.4M)

Çıktı: work/v380/v397_cevrim_diferansiyel.json
"""
import json
import struct
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
TAG = 'v397t'
BASE = 0x10000000
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()
SABLON_VA = 0x10ae1b4a
MESAJ_VA = 0x2f6eac
MESAJ = ("File corrupted! This program has been manipulated and maybe\n"
         "it's infected by a Virus or cracked. This file won't work anymore.")
CEVRIM = 33934
W0 = 135500249
NCEVRIM = 21          # yaz-pencere #136.25M'e kadar ~22 çevrim

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


pt = [ord(c) for c in MESAJ]
ct = [struct.unpack('<H', DUMP[SABLON_VA - BASE + 2 * k:
                                SABLON_VA - BASE + 2 * k + 2])[0] for k in range(126)]
ks = [ct[k] ^ pt[k] for k in range(126)]

# ============================== A) YAZ-PENCERE + ÇEVRİM HİZALAMA ==============
yp = json.load(open(f'{WORK}/v379/{TAG}_yaz_pencere.json'))
R(f'A) YAZ-PENCERE: {len(yp):,} yazma')
kayit = []          # (cevrim, ofset_ins, addr, size, value, eip)
for n, a, s, v, e in yp:
    n, a, v, e = int(n), int(a, 16), int(v, 16), int(e, 16)
    j = (n - W0) // CEVRIM
    if 0 <= j < NCEVRIM and n >= W0:
        kayit.append((j, n - W0 - j * CEVRIM, a, s, v, e))
R(f'   çevrim-0 sonrası hizalanan: {len(kayit):,} (çevrim başına '
  f'{len(kayit) / NCEVRIM:.0f})')

# ============================== B) ADRES SINIFLAMASI ==========================
adres_yaz = defaultdict(list)      # addr → [(cevrim, ofset, size, value, eip)]
for j, ofs, a, s, v, e in kayit:
    adres_yaz[a].append((j, ofs, s, v, e))
sabit, evrilen, tekil = [], [], []
for a, lst in adres_yaz.items():
    cevrimler = {x[0] for x in lst}
    degerler = {x[3] for x in lst if x[2] <= 4}
    if len(cevrimler) == NCEVRIM:
        (sabit if len(degerler) == 1 else evrilen).append((a, lst))
    elif len(cevrimler) == 1:
        tekil.append((a, lst))
R(f'B) ADRES SINIFLARI: her-çevrim-yazılan {len(sabit) + len(evrilen)} '
  f'(sabit-değer {len(sabit)} · evrilen-değer {len(evrilen)}) · tek-çevrim {len(tekil)}')

# ============================== C) EVRİLEN ADRESLER ===========================
R('C) EVRİLEN ADRESLER (her çevrimde yazılan, değeri değişen):')
adaylar = []
for a, lst in sorted(evrilen, key=lambda x: x[0]):
    diz = {x[0]: (x[3], x[1], x[4]) for x in lst}
    degerler = [diz[j][0] for j in range(NCEVRIM) if j in diz]
    ofsetler = {diz[j][1] for j in diz}
    eipler = {diz[j][2] for j in diz}
    R(f'   0x{a:x}: boyut {lst[0][2]} · ofset {sorted(ofsetler)[:3]} · '
      f'EIP {sorted(hex(e) for e in list(eipler)[:3])}')
    R(f'      değerler: {[hex(v) for v in degerler[:10]]}')
    adaylar.append((a, degerler, lst))
# ilişki testleri
R('   — ilişki testleri (ilk 12 değer × çevrim j):')
for a, degerler, lst in adaylar:
    dd = degerler[:NCEVRIM]
    iliski = []
    for ad, hedef in (('ks[j]', ks[:len(dd)]), ('ct[j]', ct[:len(dd)]),
                      ('pt[j]', pt[:len(dd)]), ('j', list(range(len(dd))))):
        try:
            esit = sum(1 for x, y in zip(dd, hedef) if x == y)
            if esit:
                iliski.append(f'{ad}=={esit}')
            # xor ilişkisi
            xs = sum(1 for x, y in zip(dd, hedef) if (x ^ y) == (dd[0] ^ hedef[0]))
            if xs > len(dd) * 0.7 and xs > esit:
                iliski.append(f'{ad}⊕sabit={xs}')
        except Exception:
            pass
    if iliski:
        R(f'      0x{a:x}: {" · ".join(iliski)}')

# ============================== D) ANAHTAR-EVRİM ==============================
R('D) EVRİM FORMÜLÜ (aday[j+1] = F(aday[j])):')
for a, degerler, lst in adaylar:
    dd = degerler[:NCEVRIM]
    if len(dd) < 6:
        continue
    # XOR zinciri
    xor_fark = [dd[i + 1] ^ dd[i] for i in range(len(dd) - 1)]
    add_fark = [(dd[i + 1] - dd[i]) & 0xFFFFFFFF if dd[i] > 0xFFFF else
                dd[i + 1] - dd[i] for i in range(len(dd) - 1)]
    if len(set(xor_fark)) == 1:
        R(f'   0x{a:x}: SABİT-XOR zinciri (fark 0x{xor_fark[0]:x}) — LFSR/LCG adayı!')
    if len(set(add_fark)) == 1:
        R(f'   0x{a:x}: SABİT-ADD zinciri (adım {add_fark[0]}) — sayaç/adayı')
    # ks ile doğrudan: dd[j] dilimi ks[j] mi?
    for ad, maske, kay in (('lo16', 0xFFFF, 0), ('hi16', 0xFFFF, 16)):
        isabet = sum(1 for j in range(min(len(dd), NCEVRIM))
                     if (dd[j] >> kay) & maske == ks[j])
        if isabet > 3:
            R(f'   0x{a:x}: {ad} == ks[j] → {isabet}/{min(len(dd), NCEVRIM)}')

# ============================== E) KAYIT-TAMPONU ==============================
R('E) KAYIT-TAMPONU (0x2f6e94 kaydı) KURULUMU:')
kayit_yaz = [k for k in kayit if 0x2f6e94 <= k[2] < 0x2f6e9a]
for j, ofs, a, s, v, e in kayit_yaz[:14]:
    R(f'   çevrim {j} ofset {ofs}: 0x{a:x} ← 0x{v:x} (boyut {s}, EIP 0x{e:x})')
# değer alanı yazısı (pt): EIP'ini izde bul
deger_yaz = [k for k in kayit if k[2] == 0x2f6e98]
R(f'   değer-alanı (0x2f6e98) yazıları: {len(deger_yaz)}')

# ============================== F) ŞABLON OKUMALARI ===========================
R('F) ŞABLON OKUMA ZAMANLARI:')
import numpy as np
z = np.load(f'{WORK}/v379/{TAG}_img_okuma.npz')
n_, a_, s_ = z['n'], z['a'], z['s']
m = (a_ >= SABLON_VA) & (a_ < SABLON_VA + 252)
so = sorted(zip(n_[m].tolist(), a_[m].tolist(), s_[m].tolist()))
erken = [t for t in so if t[0] < 135000000]
mesaj_faz = [t for t in so if t[0] >= 135000000]
R(f'   toplam {len(so)}: erken (≤#135M) {len(erken)} · mesaj-fazı {len(mesaj_faz)}')
for t in mesaj_faz[:12]:
    R(f'      #{t[0]:,} @0x{t[1]:x} boyut {t[2]}')
if mesaj_faz:
    R(f'   mesaj-fazı boyut dağılımı: {Counter(t[2] for t in mesaj_faz)}')
    R(f'   mesaj-fazı adres sırası (ilk 8): {[hex(t[1]) for t in mesaj_faz[:8]]}')

SONUC['evrilen_adresler'] = [
    {'addr': hex(a), 'degerler': [hex(v) for v in dv[:NCEVRIM]],
     'eipler': sorted({hex(x[4]) for x in lst})}
    for a, dv, lst in adaylar]
SONUC['kayit_yaz'] = [{'cevrim': j, 'ofset': ofs, 'addr': hex(a), 'size': s,
                       'value': hex(v), 'eip': hex(e)} for j, ofs, a, s, v, e in kayit_yaz]
SONUC['mesaj_fazi_okuma'] = [[int(t[0]), hex(t[1]), int(t[2])] for t in mesaj_faz]
SONUC['erken_okuma_say'] = len(erken)
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v397_cevrim_diferansiyel.json', 'w'),
          ensure_ascii=False, indent=1)
R(f'→ work/v380/v397_cevrim_diferansiyel.json')
