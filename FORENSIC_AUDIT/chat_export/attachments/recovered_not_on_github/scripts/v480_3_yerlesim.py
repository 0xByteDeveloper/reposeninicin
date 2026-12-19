#!/usr/bin/env python3
# V480-3: isim-tablosu yerleşim aritmetiği — nameRVA'lar tanımlı düzen mi?
import struct, json

ORJ = '/home/z/my-project/work/vmpliproje/ImguimDemo.exe'
orz = open(ORJ, 'rb').read()
IDA_VA, IDA_RAW, IDA_RS = 0x4e4000, 0xdb400, 0x2000
ida = orz[IDA_RAW:IDA_RAW+IDA_RS]
def ro(rva): return rva - 0xe4000

o = ro(0xe4620)
descs = []
while True:
    oft, ts, fc, nameRVA, iat = struct.unpack_from('<IIIII', ida, o)
    if oft == 0 and nameRVA == 0: break
    no = ro(nameRVA)
    dll = ida[no:ida.index(b'\0', no)].decode('ascii', 'replace')
    descs.append((oft, iat, dll)); o += 20

# descriptor sırasıyla OFT girişleri → nameRVA sırası
print("descriptor sırasına göre nameRVA akışı:")
sira = []
for oft, iat, dll in descs:
    fo = ro(oft); i = 0
    while True:
        v = struct.unpack_from('<I', ida, fo + 4*i)[0]
        if v == 0: break
        io = ro(v)
        isim = ida[io+2:ida.index(b'\0', io+2)].decode('ascii', 'replace')
        sira.append((dll, i, v, isim))
        i += 1
print(f"toplam {len(sira)} giriş")

# nameRVA artan mı? gap = 3 + len (çift hizalı?)
print("\nilk 30 giriş (nameRVA · gap · isim):")
onceki = None
for dll, i, v, isim in sira[:30]:
    gap = (v - onceki) if onceki else 0
    print(f"  {v:#08x}  gap={gap:3d}  beklenen={3+len(isim)+(1 if (3+len(isim))%2 else 0):3d}  {dll[:14]:14s}#{i:<3d} {isim}")
    onceki = v
# tüm dizide doğrula
hata = 0; onceki = None
for dll, i, v, isim in sira:
    if onceki is not None:
        bek = 3 + len(isim)
        if bek % 2: bek += 1
        if v - onceki != bek:
            hata += 1
            if hata <= 8:
                print(f"  FARK: {v:#x} gap={v-onceki} beklenen={bek} ({dll}#{i} {isim})")
    onceki = v
print(f"\nyerleşim formülü hatası: {hata}/{len(sira)-1}")
json.dump(sira, open('/home/z/my-project/scripts/v480_isim_sirasi.json','w'))
