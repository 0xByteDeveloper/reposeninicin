#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V448-1b: TUR DEĞİŞKEN ÇEKİRDEĞİ — hangi kısımlar tur-sayacına bağımlı?

V448-1: turlar %83,6 özdeş; ilk fark ECX=0x106c0000+tour (kod işaretçisi).
BU BETİK:
  1) tur0↔tur1 satır-bazlı sütun fark analizi: hangi EIP'lerde hangi
     yazmaçlar değişiyor (değişken çekirdek haritası);
  2) tur içi imleç ayak izi: ebp/edi/esi değer aralıkları (tur sabit
     başlangıçtan ne kadar sapıyor?);
  3) fark zinciri: ilk eklemlenme noktası — sayacın ilk OKUNDUğu talimat
     (inc ecx değil, ecx'i veri olarak kullanan ilk talimat);
  4) kod bölgesi kimliği: 0x106c0000'dan itibaren 126 baytın dosya
     içindeki yeri ve hangi işlevlere denk geldiği (RVA bağlamı).
"""
import gzip
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()
BAS = 123231316
ADIM = 33488
REG_ADLARI = ['eip', 'eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']

# ---- 1) tur0 vs tur1 fark analizi ----
seg = {0: [], 1: []}
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if n < BAS:
            continue
        if n >= BAS + 2 * ADIM:
            break
        i = (n - BAS) // ADIM
        seg[i].append(p[1:])

a, b = seg[0], seg[1]
assert len(a) == len(b), f'uzunluk farkı {len(a)} vs {len(b)}'
fark_kolon = Counter()
fark_eip = Counter()
ilk_farklar = []
for i, (x, y) in enumerate(zip(a, b)):
    if x == y:
        continue
    farkli = [REG_ADLARI[j] for j in range(9) if x[j] != y[j]]
    fark_kolon[tuple(farkli)] += 1
    fark_eip[x[0]] += 1
    if len(ilk_farklar) < 40:
        ilk_farklar.append({'satir': i, 'eip': x[0], 't0': x[1:],
                            't1': y[1:], 'fark': farkli})

print(f'1) {len(a):,} satır · {sum(1 for x,y in zip(a,b) if x!=y):,} farklı '
      f'({100*sum(1 for x,y in zip(a,b) if x!=y)/len(a):.1f}%)')
print('   fark-kolon desenleri:', fark_kolon.most_common(8))
print(f'   tekil fark EIP: {len(fark_eip)} · en sık: '
      f'{fark_eip.most_common(6)}')

# ---- 2) tur içi imleç ayak izi (tur-0) ----
for reg_i, ad in ((6, 'edi'), (8, 'ebp'), (5, 'esi'), (1, 'eax')):
    degerler = [int(x[reg_i], 16) for x in a]
    imaj = [v for v in degerler if 0x10000000 <= v < 0x10c00000]
    yigin = [v for v in degerler if v < 0x1000000]
    print(f'2) {ad}: imaj aralığı '
          f'{hex(min(imaj))}-{hex(max(imaj))} ({len(imaj):,} satır) · '
          f'yığın {hex(min(yigin))}-{hex(max(yigin))} '
          f'({len(yigin):,})' if imaj and yigin else
          f'2) {ad}: min {hex(min(degerler))} maks {hex(max(degerler))}')

# ---- 3) fark zinciri ilk düğümü: ecx'in VERİ olarak okunduğu yer ----
# ilk fark satırı zaten bulundu (satır 222 civarı) — ilk 5 farkı yaz
print('3) ilk 5 fark:')
for f in ilk_farklar[:5]:
    print(f"   satır {f['satir']} · eip 0x{f['eip']} · fark {f['fark']}")
    print(f"     t0: {' '.join(f['t0'])[:90]}")
    print(f"     t1: {' '.join(f['t1'])[:90]}")

# ---- 4) kod bölgesi bağlamı ----
D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
         'rb').read()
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
            d = img - sva
            if d < rsz:
                return rp + d
    return None


kod = D[va2off(0x106c0000):va2off(0x106c0000) + 128]
print(f'4) 0x106c0000+128 kod: {kod[:64].hex()}')
# 126 tur × 1 bayt → 0x106c0000..0x106c007d; tur0'ın okuduğu bayt t=0: 0xff
print(f'   tur-t okunan bayt: [0x106c0000+t] · t0: 0x{kod[0]:02x} · '
      f't1: 0x{kod[1]:02x} · t125: 0x{kod[125]:02x}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'tur_uzunluk': ADIM,
    'fark_orani': round(sum(1 for x, y in zip(a, b) if x != y) / len(a), 4),
    'fark_kolon': {str(k): v for k, v in fark_kolon.most_common(10)},
    'fark_eip_sayisi': len(fark_eip),
    'fark_eip_en_sik': [[e, c] for e, c in fark_eip.most_common(15)],
    'ilk_farklar': ilk_farklar[:12],
    'kod_bolge_0x106c0000': kod.hex(),
}
json.dump(SONUC, open(f'{W}/v448_1b_tur_degisken_cekirdek.json', 'w'),
          indent=1, ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn)')
