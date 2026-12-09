#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V448-1: TUR VERİ-AKIŞI + 126 KÖKENİ + TUR VERİ TABANI.

V447: tur = 238 dispatch, süre 32.730 sabit. SORULAR:
  a) imleçler turdan tura SABİT mı ilerliyor? (tur başı/başı edi/ebp/esi)
  b) 126 turun toplam veri hacmi = imleç toplam ilerlemesi (126'nın kökeni);
  c) 0x10702ec6 (tur veri tabanı = başlangıç anahtarı) imajda NE?

YÖNTEM:
  1) izden tur sınırları (kayma 1, periyot 238) — her tur başında
     yazmaç anlık görüntüsü (edi, ebp, esi, ebx) → tur-dışı profil;
  2) tur başına imleç delta'ları → sabitlik testi (Δ=0 benzeri);
  3) toplam ilerleme: (son tur sonu − ilk tur başı) imleç başına;
  4) 0x10702ec6 imaj içeriği: 256 bayt döküm + imaj-okuma olaylarında
     bu adresin görünümü.
"""
import gzip
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt.gz'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0

dispatchler = []
with gzip.open(IZ, 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip == L1_DISP or eip == L2_DISP:
            dispatchler.append({
                'n': int(p[0]),
                'kat': 'L1' if eip == L1_DISP else 'L2',
                'eax': int(p[2], 16), 'ebx': int(p[3], 16),
                'esi': int(p[6], 16), 'edi': int(p[7], 16),
                'esp': int(p[8], 16), 'ebp': int(p[9], 16)})

BAS, SON = 123_230_564, 127_450_058
bolge = [d for d in dispatchler if BAS <= d['n'] <= SON]
N = len(bolge)
PERIYOT = 238
kayma = N % PERIYOT
tur_sayisi = N // PERIYOT
print(f'bölge {N:,} · {tur_sayisi} tur · kayma {kayma}')

# ---- a) tur başı yazmaç profili ----
profiler = []
for t in range(tur_sayisi):
    a = kayma + t * PERIYOT
    profiler.append(bolge[a])
# tur başları arası imleç deltaları
for reg in ('edi', 'ebp', 'esi', 'eax'):
    dizi = [p[reg] for p in profiler]
    farklar = [(dizi[i + 1] - dizi[i]) & 0xffffffff for i in
               range(len(dizi) - 1)]
    isaretli = [f - 0x100000000 if f >= 0x80000000 else f
                for f in farklar]
    ist = Counter(isaretli)
    print(f'{reg}: ilk {dizi[0]:#x} → son {dizi[-1]:#x} · '
          f'tur-delta top: {ist.most_common(4)}')
    # toplam ilerleme (işaretli toplam)
    toplam = sum(isaretli)
    print(f'   toplam ilerleme: {toplam:+,} (126 tur) · '
          f'tur başına {toplam/max(1,tur_sayisi-1):+.2f}')

# tur SONU değerleri de (son dispatch + 237)
sonlar = [bolge[kayma + t * PERIYOT + PERIYOT - 1] for t in
          range(tur_sayisi)]
print('\ntur sonu profili (ilk/son):')
for reg in ('edi', 'ebp', 'esi'):
    print(f'  {reg}: {sonlar[0][reg]:#x} → {sonlar[-1][reg]:#x}')

# ---- b) veri hacmi: tur içindeki L1/L2 fetch imleç hareketi ----
# L1: [ebp]+1 (bayt) · L2: [edi]+4 (dword çoğunluk) — V446-1 şablonu
# tur içinde ebp (L1 giriş imleci) baş→son ve edi (L2 girişi) baş→son
t0_disp = bolge[kayma]
t_son = bolge[kayma + PERIYOT - 1]
print(f'\ntur-0 içinde: ebp {t0_disp["ebp"]:#x} → {t_son["ebp"]:#x} · '
      f'edi {t0_disp["edi"]:#x} → {t_son["edi"]:#x}')

# ---- c) 0x10702ec6 imaj içeriği ----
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
            if img - sva < rsz:
                return rp + (img - sva)
    return None


hedef = 0x10702ec6
off = va2off(hedef)
print(f'\n0x10702ec6 → dosya konumu {hex(off) if off else None}')
if off:
    parc = D[off:off + 64]
    print('ilk 64 bayt:', parc[:32].hex())
    print('             ', parc[32:64].hex())
    # dword yorumu
    dws = struct.unpack('<16I', parc)
    print('dword[0..15]:', [hex(x) for x in dws[:8]])

# imaj-okuma olaylarında 0x10702ec6 civarı (±64) görünüyor mu?
okuma = json.load(open(f'{W}/v445u1_olay_okuma.json'))
civ = [r for r in okuma
       if abs((int(r[1], 16) if isinstance(r[1], str) else r[1]) -
              0x2f7000) < 0x2000]
print(f'(not: olay_okuma yalnız <16MB adresler — imaj okuması kayıtsız)')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'tur_sayisi': tur_sayisi,
    'periyot': PERIYOT,
    'tur_basi_profil': {reg: {'ilk': hex(profiler[0][reg]),
                              'son': hex(profiler[-1][reg]),
                              'tur_delta_top':
                                  [f'{k:+d}×{v}' for k, v in
                                   Counter(
                                       [(profiler[i+1][reg] -
                                         profiler[i][reg]) & 0xffffffff
                                        for i in range(len(profiler)-1)]
                                   ).most_common(4)]}
                        for reg in ('edi', 'ebp', 'esi', 'eax')},
    'tur0_ic': {'ebp': [hex(t0_disp['ebp']), hex(t_son['ebp'])],
                'edi': [hex(t0_disp['edi']), hex(t_son['edi'])]},
    'taban_0x10702ec6': {
        'dosya_konum': hex(off) if off else None,
        'ilk64_hex': D[off:off + 64].hex() if off else None,
    },
}
json.dump(SONUC, open(f'{W}/v448_1_tur_veri_akisi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn)')
