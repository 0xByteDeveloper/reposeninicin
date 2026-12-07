#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-4b: 662 İŞARETÇİNİN KOD-GİRİŞİ OLDUĞUNUN DİSASM KANITI.
V423-4a: 662/662 → .UzA2 · içerik ikili · statik tablo yok · monotone 0.487.
Bu adım: hedeflerin ilk 6 talimatını disassemble et — geçerli kod akışı
oranı; hedef delta dağılımı; yazma-konak EIP'lerin bölümü; kod-girişi
hizalama deseni. Sonuç: 'korunan fonksiyon tablosu' değil, VM dispatch
blok-işaretçileri hipotezinin kanıt durumu.
"""
import json
import struct
import sys
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
import capstone

W = '/home/z/my-project/work/v393'
D = open('/home/z/my-project/work/binaries/'
         'Singularity_final.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    ad = D[o:o + 8].rstrip(b'\x00').decode('ascii', 'replace')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((ad, va, vsz, rsz, rp))


def dosya_konum(va_):
    """imaj VA (0x10000000 bazlı) → dosya ofisi; yoksa None"""
    off = va_ - 0x10000000
    for ad, va, vsz, rsz, rp in BOL:
        if va <= off < va + max(vsz, rsz):
            d = off - va
            if d < rsz:
                return rp + d
    return None


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

yy = json.load(open(f'{W}/v421s5_olay_yazma.json'))
akis = [(e[0], int(e[3], 16), int(e[4], 16)) for e in yy
        if int(e[1], 16) == 0x2f6de8]
hedefler = sorted(set(v for _, v, _ in akis
                      if 0x10000000 <= v < 0x11000000))
print(f'hedef sayısı: {len(hedefler)}')

# ---- 1) disasm kanıtı: ilk 6 talimat geçerli mi? ----
tamamen_gecerli = 0
talimat_sayilari = Counter()
ilk_talimatlar = Counter()
ornekler = []
for v in hedefler:
    fo = dosya_konum(v)
    if fo is None:
        continue
    kod = D[fo:fo + 32]
    insnler = list(md.disasm(kod, v))
    talimat_sayilari[min(len(insnler), 6)] += 1
    if len(insnler) >= 6:
        tamamen_gecerli += 1
    if insnler:
        ilk_talimatlar[insnler[0].mnemonic] += 1
    if len(ornekler) < 6 and len(insnler) >= 4:
        ornekler.append((hex(v), [f'{i.mnemonic} {i.op_str}'
                                  for i in insnler[:4]]))
print(f'\n1) ilk-32-bayt disasm talimat sayısı dağılımı: '
      f'{dict(sorted(talimat_sayilari.items()))}')
print(f'   ≥6 geçerli talimat: {tamellen_gecerli if False else tamamen_gecerli}'
      f'/{len(hedefler)}')
print(f'   ilk-talimat mnemonik dağılımı (ilk 10): '
      f'{ilk_talimatlar.most_common(10)}')
for v, insn in ornekler:
    print(f'   {v}: {insn}')

# ---- 2) hedef delta dağılımı (sıralı komşu farkları) ----
deltalar = [b - a for a, b in zip(hedefler, hedefler[1:])]
medyan = sorted(deltalar)[len(deltalar) // 2]
print(f'\n2) hedef delta: medyan {medyan} · min {min(deltalar)} · '
      f'maks {max(deltalar)} · sıfır {deltalar.count(0)}')
kutu = Counter(d // 256 * 256 for d in deltalar)
print(f'   256-kutuları (ilk 10): '
      f'{dict(sorted(kutu.items())[:10])}')

# hizalama: 16-ya-hizalı oranı
hiza16 = sum(1 for v in hedefler if v % 16 == 0)
hiza4 = sum(1 for v in hedefler if v % 4 == 0)
print(f'   hizalama: %16={hiza16}/{len(hedefler)} · %4={hiza4}/{len(hedefler)}')

# ---- 3) yazma-konak EIP bölüm eşlemesi ----
eip_bolum = Counter()
for _, _, e in akis:
    off = e - 0x10000000
    for ad, va, vsz, rsz, rp in BOL:
        if va <= off < va + max(vsz, rsz):
            eip_bolum[ad] += 1
            break
    else:
        eip_bolumnone = eip_bolum.get('?', 0) + 1
        eip_bolum['?'] = eip_bolumnone
print(f'\n3) yazma-konak EIP bölümü: {dict(eip_bolum)}')

# ---- 4) değerlendirme ----
print(f'\n4) SONUÇ: {"KOD-GİRİŞİ KANITLI" if tamamen_gecerli >= len(hedefler)*0.9 else "KARIŞIK"}'
      f' — {tamamen_gecerli}/{len(hedefler)} hedef ilk 6 talimat geçerli')

json.dump({'disasm_talimat_dagilim': {str(k): v for k, v in
                                      sorted(talimat_sayilari.items())},
           'tamamen_gecerli': tamamen_gecerli, 'hedef_sayisi': len(hedefler),
           'ilk_talimat_dagilim': dict(ilk_talimatlar.most_common(10)),
           'ornekler': [(v, i) for v, i in ornekler],
           'delta_medyan': medyan, 'hiza16': hiza16, 'hiza4': hiza4,
           'eip_bolum': dict(eip_bolum)},
          open(f'{W}/v423_4b_sing_isaretci_disasm.json', 'w'), indent=1)
print(f'→ v423_4b_sing_isaretci_disasm.json')
