#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-1c: DOĞRU bölüm eşlemesiyle statik CRC doğrulamaları (V411-1b'nin düzeltilmesi).
Ders: UNPACKED dll bölümleri RAW düzende (RP≠VA) — VA→dosya-ofseti dönüşümü
bölüm tablosu üzerinden ZORUNLU. Bu dosyada:
  .text   VA=0x001000 RP=0x6b1000 · .rdata VA=0x10b000 RP=0x7bac00
  .data   VA=0x133000 RP=0x7e2400 · .retard0 VA=0x154000 RP=0x800e00
  .retard1 VA=0x550000 RP=0x400 (RSZ=0x6b0400) — imaj-ofseti doğrudan RP+Δ
Testler:
  T1 bölge-1 [0x105d9984, 0x105ddedd) CRC == 0xba42e463 (gömülü beklenen)
  T2 dev bölge [0x1078a33b, 0x10b4501e) CRC == 0x389ecd08 (yazım#84)
  T3 motor formülü: init=0 + final^0xFFFFFFFF (K1'den)
  T4 tanımlayıcı-akış [0x106f10dc+) yeniden çözüm (düz eşleme hatası düzeltilmiş)
  T5 motor-2/3 statik disasm (0x10b77b24, 0x105824db) — bu kez doğru baytlarla
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
bolumler = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode()
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    bolumler.append((isim, va, vsz, rsz, rp))
    print(f'{isim:10s} VA=0x{va:06x} VSZ=0x{vsz:06x} RSZ=0x{rsz:06x} RP=0x{rp:06x}')


def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in bolumler:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d, isim
            return None, isim + '(sanal-sıfır)'
    return None, '?'


def oku(va, n):
    parca = []
    while n > 0:
        off, isim = va2off(va)
        if off is None:
            parca.append(b'\x00' * n)
            break
        # bölüm içi kalan
        isim2, sva, vsz, rsz, rp = next(b for b in bolumler if b[0] == isim.split('(')[0])
        kalan = rsz - (off - rp)
        al = min(n, kalan)
        parca.append(D[off:off + al])
        va += al
        n -= al
    return b''.join(parca)


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def m1_crc(data, init=0):
    s = init
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF


# ---- T1: bölge-1 ----
b1 = oku(0x105d9984, 0x105ddedd - 0x105d9984)
print(f'\n[T1] bölge-1 [{hex(0x105d9984)}, {hex(0x105ddedd)}) = {len(b1)} B')
print(f'  CRC(init=0,fin-FF) = {hex(m1_crc(b1))}  (beklenen gömülü 0xba42e463)')
print(f'  ilk 16 B: {b1[:16].hex()}')

# ---- T2: dev bölge ----
DEV_BAS, DEV_SON = 0x1078a33b, 0x10b4501e
b2 = oku(DEV_BAS, DEV_SON - DEV_BAS)
print(f'\n[T2] dev bölge = {len(b2):,} B')
print(f'  CRC(init=0,fin-FF) = {hex(m1_crc(b2))}  (beklenen yazım#84 0x389ecd08)')

# ---- T2b: k2 CRCFETCH değerleriyle statik karşılaştırma (doğru eşleme) ----
cf = json.load(open('/home/z/my-project/work/v393/v411k2_crc_fetch.json'))
veri = [r for r in cf if r[1] == '0x10721d6d']
uyum = sum(1 for r in veri[:3000] if oku(int(r[2], 16), 1)[0] == int(r[4], 16))
print(f'\n[T2b] ilk 3000 okuma statik-uyum: {uyum}/3000')

# ---- T4: tanımlayıcı-akış yeniden çözüm ----
AKIS, AKIS_SON = 0x106f10dc, 0x106f14cd
abin = oku(AKIS, AKIS_SON - AKIS)
print(f'\n[T4] tanımlayıcı-akış = {len(abin)} B · ilk 40 B: {abin[:40].hex()}')
n5 = len(abin) // 5
ciftler = [(abin[i*5], struct.unpack_from('<I', abin, i*5+1)[0]) for i in range(n5)]
print(f'  5-bayt çift: {n5} + {len(abin)%5}')
print('  ilk 8 (bayt,dword):', [(hex(b), hex(d)) for b, d in ciftler[:8]])
dws = [d for _, d in ciftler]
icte = sum(1 for d in dws if BASE <= d < BASE + 0xc03000)
print(f'  dword imaj-içi: {icte}/{n5}')
k3 = json.load(open('/home/z/my-project/work/v392/v410k3_crc_write.json'))
eaxset = {int(r[5], 16) for r in k3}
print(f'  dword == CRCWRITE eax: {sum(1 for d in dws if d in eaxset)}/{n5}')

# ---- T5: motor-2/3 disasm (doğru baytlar) ----
md = Cs(CS_ARCH_X86, CS_MODE_32)


def dis(va, n=12):
    kod = oku(va, 160)
    return [(i.address, i.mnemonic, i.op_str) for i in md.disasm(kod, va)][:n]


print('\n[T5] MOTOR-2 okuyucu 0x10b77b24 (doğru eşleme):')
for a, m, o in dis(0x10b77b24, 10):
    print(f'  {a:08x}: {m:8s} {o}')
print('MOTOR-2 maske-kaldırma 0x10758680:')
for a, m, o in dis(0x10758680, 8):
    print(f'  {a:08x}: {m:8s} {o}')
print('MOTOR-3 okuyucu 0x105824db:')
for a, m, o in dis(0x105824db, 18):
    print(f'  {a:08x}: {m:8s} {o}')
print('MOTOR-3 döngü kuyruğu 0x1060b347:')
for a, m, o in dis(0x1060b347, 8):
    print(f'  {a:08x}: {m:8s} {o}')
