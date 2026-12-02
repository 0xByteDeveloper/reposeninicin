#!/usr/bin/env python3
"""V381-1a: Sabit fazda çevrim başı tespiti + IV toplama.
Blok yapısı I(27)/S(688)/I(381) hizasıyla çevrim sınırları;
write-log kapsamındaki çevrimlerden biri için IV yazmaçları (EBP/EBX/ESI keylog'dan,
EDI kdf_reads'tan, ESP write-log push/pop'tan) ve snapshot tohum planı.
"""
import json, struct

WORK = '/home/z/my-project/work'
BASE = 0x10000000

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))   # [insn, addr(hex), size, value(hex), eip(hex)]
kr = json.load(open(f'{WORK}/v378/v378a_kdf_reads.json'))    # [insn, addr(int), value(int), eip(int)]
snap_idx = json.load(open(f'{WORK}/v378/v378a_snap_idx.json'))

# ---- 1) write-log aralığındaki keylog kayıtları ----
W0, W1 = yo[0][0], yo[-1][0]
alt = [k for k in kl if W0 <= k[0] <= W1]
print(f'keylog write-log aralığı: {len(alt)} kayıt (#{alt[0][0]:,}-#{alt[-1][0]:,})')

# ---- 2) I/S sınıflandırma: ESI yığında mı imajda mı ----
def tip(esi):
    return 'S' if 0x2f6000 <= esi < 0x2f8000 else 'I'

# I→S geçişleri = her çevrimde 1 kez (I:27 başında)
gecti = []   # (index, insn)
for i in range(1, len(alt)):
    if tip(alt[i-1][3]) == 'I' and tip(alt[i][3]) == 'S':
        gecti.append((i, alt[i][0]))
print(f'I→S geçişi: {len(gecti)} adet → {len(gecti)} çevrim')
# çevrim başı = I→S geçişinden 27 kayıt önce (I:27 bloğu)
cevrim_basi = []
for i, ins in gecti:
    j = i - 27
    if j >= 0:
        cevrim_basi.append(j)
# ardışık çevrimler arası kayıt mesafesi
mesafeler = [cevrim_basi[k+1]-cevrim_basi[k] for k in range(len(cevrim_basi)-1)]
from collections import Counter
print('çevrim başları arası kayıt mesafesi:', Counter(mesafeler).most_common(3))

# ---- 3) örnek çevrimler: ilk kayıt + insn aralığı ----
ornekler = []
for k, j in enumerate(cevrim_basi[:-1]):
    kayit = alt[j]
    sonraki = alt[cevrim_basi[k+1]]
    ornekler.append((kayit, sonraki[0] - kayit[0]))
print('\nwrite-log aralığında ilk 5 çevrim:')
for (k, delta) in ornekler[:5]:
    insn, yazar, ebx, esi, ebp = k
    print(f'  baş #{insn:,}: yazar={yazar:#x} EBX={ebx:#x} ESI={esi:#x} EBP={ebp:#x} | insn-uzunluğu={delta:,}')

# ---- 4) IV için: en rahat çevrim — snapshot'tan hemen sonra başlayan ----
# snapshot'lar: [insn, offset, size] — 0x2f6000 sayfası
snaps = sorted(snap_idx, key=lambda s: s[0])
for (k, delta) in ornekler:
    insn0 = k[0]
    onceki = [s for s in snaps if s[0] <= insn0]
    if onceki and insn0 - onceki[-1][0] < 100_000 and insn0 + delta < W1:
        print(f'\nSEÇİLEN ÇEVRİM: baş #{insn0:,} (uzunluk {delta:,} insn)')
        print(f'  snapshot: #{onceki[-1][0]:,} (offset {onceki[-1][1]}, {insn0-onceki[-1][0]:,} insn önce)')
        sInsn, sOfs, sSz = onceki[-1]
        snap = open(f'{WORK}/v378/v378a_snap.bin','rb').read()[sOfs:sOfs+sSz]
        print(f'  snapshot sayfa: 0x2f6000 + {sSz} bayt; nonzero oranı: {sum(1 for b in snap if b)/sSz:.2%}')
        # EBP hücresinin snapshot değeri (kontrol için)
        ebp = k[4]
        if 0x2f6000 <= ebp < 0x2f8000:
            ofs = ebp - 0x2f6000
            val = struct.unpack('<I', snap[ofs:ofs+4])[0] if ofs+4 <= sSz else None
            print(f'  EBP={ebp:#x} snapshot değeri: {val:#x}' if val is not None else f'  EBP={ebp:#x} snapshot dışı')
            # EBP civarı 16 bayt hexdump
            print('  EBP civarı:', snap[max(0,ofs-8):ofs+24].hex())
        # write-log: snapshot → çevrim başı arası yazma sayısı
        aradaki = [w for w in yo if sInsn < w[0] <= insn0]
        print(f'  snapshot→çevrim arası yazma: {len(aradaki):,}')
        # EDI: çevrim içindeki ilk dword okuma (kdf_reads)
        cevrim_sonu = insn0 + delta
        kdk = [r for r in kr if insn0 <= r[0] < cevrim_sonu]
        print(f'  kdf_reads çevrim içi: {len(kdk):,} okuma')
        if kdk:
            print(f'  ilk 5: {[(r[0], hex(r[1]), hex(r[2]), hex(r[3])) for r in kdk[:5]]}')
            print(f'  okunan adres aralığı: {min(r[1] for r in kdk):#x} - {max(r[1] for r in kdk):#x}')
            # yığın okumaları (EDI adayları): 0x2f7xxx okuyanlar
            yigin = [r for r in kdk if 0x2f6000 <= r[1] < 0x2f8000]
            print(f'  yığın okuması: {len(yigin):,}')
        break

# ---- 5) ESP tahmini: çevrim başı civarındaki yazma adresleri ----
if ornekler:
    insn0 = ornekler[0][0][0]
    yakin = [w for w in yo if insn0 - 5000 <= w[0] <= insn0 + 5000]
    adr = sorted(int(w[1],16) for w in yakin)
    print(f'\nçevrim başı ±5k insn yazma adres aralığı: {adr[0]:#x}-{adr[-1]:#x} ({len(adr)} yazma)')
    from collections import Counter as C2
    print('  en sık adresler:', [(hex(a), c) for a, c in C2(adr).most_common(5)])
