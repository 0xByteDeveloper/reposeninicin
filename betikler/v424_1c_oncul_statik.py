#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V424-1c: ÖNCÜL FAZ (b1-b28) STATİK ÖZ-CHECKSUM TESTİ.
v424_1b zemin testi öncül fazın 28 commit'ini haritaladı (#840.756-#7.951.789).
Soru: M1-öncesi bölgeler de yürüyüş-başı taban/boyut → statik crc ==
commit crc ÖZ-CHECKSUM kuralına uyuyor mu? (b29-b100 ve b101-b110
kanıtlandı; b6 crc=0xffffffff aykırı aday.)
Girdi: v424_1b_zemin_testi.json (commit_listesi + yürüyüş_listesi).
Çıktı: v424_1c_oncul_statik.json
"""
import json
import struct
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()
d = json.load(open(f'{W}/v424_1b_zemin_testi.json'))

commitler = [tuple(c) for c in d['iz']['commit_listesi']]
yuruyus = [tuple(y) for y in d['iz']['yuruyus_listesi']]
K0 = d['zemin_testi']['hizalama_indisi']          # 28

# statik okuyucu (v424_1b ile birebir aynı)
D = open('/home/z/my-project/work/binaries/'
         'metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            dd = img - sva
            if dd < rsz:
                al = min(n, rsz - dd)
                return D[rp + dd:rp + dd + al] + b'\x00' * (n - al)
    return b'\x00' * n


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def crc_aile(data):
    s = 0
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF


SONUC = {'kaynak': 'v424_1b_zemin_testi.json', 'hizalama': K0,
         'test': 'öncül faz (b1-b28) yürüyüş-başı → statik crc == commit crc'}
bolgeler = []
eslesen = 0
kural_disi = []
onceki = 0
for k in range(K0):
    ci, crc = commitler[k]
    aday = [y for y in yuruyus if onceki < y[0] <= ci]
    kayit = {'bolge': k + 1, 'commit_insn': ci, 'crc': hex(crc)}
    if aday:
        _, taban, boyut = aday[0]
        statik = crc_aile(oku(taban, boyut))
        kayit.update(taban=hex(taban), boyut=boyut,
                     statik_crc=hex(statik), statik_eslesti=statik == crc)
        if statik == crc:
            eslesen += 1
        else:
            kural_disi.append(kayit)
    else:
        kayit['yuruyus_basi'] = None
        kural_disi.append(kayit)
    bolgeler.append(kayit)
    onceki = ci

SONUC['bolgeler'] = bolgeler
SONUC['ozet'] = {'toplam': K0, 'statik_eslesti': eslesen,
                 'kural_disi': len(kural_disi),
                 'kural_disi_liste': kural_disi}
print(f"öncül faz: {K0} bölge · statik öz-checksum {eslenen if False else eslesen}/{K0}")
for b in bolgeler:
    isaret = '✓' if b.get('statik_eslesti') else '✗'
    print(f"  b{b['bolge']:>2} @{b['commit_insn']:>9,} crc {b['crc']} "
          f"taban {b.get('taban', '—')} boyut {b.get('boyut', '—')} "
          f"statik {b.get('statik_crc', '—')} {isaret}")
json.dump(SONUC, open(f'{W}/v424_1c_oncul_statik.json', 'w'), indent=1)
print(f"→ v424_1c_oncul_statik.json ({time.time()-t0:.1f} sn)")
