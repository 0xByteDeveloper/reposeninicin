#!/usr/bin/env python3
# Singularity.vmp.UNPACKED.dll .data string-tablolarını çıkar
# Yapı: [başlık][uint16 artan ofset dizisi][00 00][havuz: ofsetlerle bölünmüş şifreli stringler]
import struct, json, sys

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
DATA_VA, DATA_RAW, DATA_SZ = 0x1017a000, 0xaade00, 0x5eb0dc
dd = data[DATA_RAW:DATA_RAW+0x400000]  # ilk 4MB .data yeter

def u16(o): return struct.unpack_from('<H', dd, o)[0]

# 1) Ofset-dizisi imzası tara: en az 3 artan uint16, hepsi < 0x800, dizi 00 00 ile biter
adaylar = []
i = 0
while i < len(dd) - 8:
    # dizi başlangıcı: bir önceki uint16 ya 0 ya >= 0x800 ya da dizinin ilki değil
    prev = u16(i-2) if i >= 2 else 0xFFFF
    v0 = u16(i)
    if not (0 < v0 < 0x800): i += 1; continue
    # en az 2 artan daha
    offs = [v0]; j = i
    ok = True
    while True:
        nx = u16(j+2) if j+2 < len(dd)-2 else None
        if nx is None: ok = False; break
        if nx == 0:
            break  # sonlandırıcı
        if offs[-1] < nx < 0x800:
            offs.append(nx); j += 2
            if len(offs) > 200: ok = False; break
        else:
            ok = False; break
    if ok and len(offs) >= 3:
        # havuz başlangıcı: sonlandırıcıdan 2 bayt sonra (00 00'dan sonra)
        pool_off = i + 2*len(offs) + 2
        # bazı yapılarda 00 00'dan sonra +1 '01' baytı var — iki durumu da dene
        adaylar.append((i, offs, pool_off))
        i = pool_off + offs[-1]
    else:
        i += 1

print(f"ofset-dizisi adayı: {len(adaylar)}")
tablo = []
for (off, offs, pool_off) in adaylar:
    va = DATA_VA + off
    # havuz uzunluğu = son ofset (kaba)
    pool_len = offs[-1]
    # başlangıç düzeltmesi: bazılarında 00 00 01 → havuz 1 ileride
    # dene: havuz[0] her iki durumda da olsun, string sayısı = len(offs)+1 (ilk string 0'dan)
    sn = len(offs)  # +1 implicit ilk
    tablo.append({'va': va, 'ofs_raw': off, 'offs': offs, 'pool_off': pool_off, 'pool_len': pool_len})
    if len(tablo) < 40:
        print(f"  {hex(va)}: {len(offs)} ofset, son={offs[-1]}, havuz={hex(DATA_VA+pool_off)}")
json.dump([{'va':t['va'],'offs':t['offs'],'pool_off':t['pool_off'],'pool_len':t['pool_len']} for t in tablo],
          open('/home/z/my-project/scripts/tablolr.json','w'))
print("kaydedildi: scripts/tablolr.json")
