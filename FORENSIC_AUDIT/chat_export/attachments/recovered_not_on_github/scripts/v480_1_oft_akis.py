#!/usr/bin/env python3
# V480: .idata OFT isim-tablosu şifresine saldırı
# Akış = enc(OFT) ⊕ orig(OFT) — 168 çift; 5 düzmetin çapa; formül arayışı
import struct, json

FU = '/home/z/my-project/download/TEK_PROJE/out/3338c473bc26c066e88c3e9ece938d360a8784ee20639ad013f29e16708e04f7/FULLUNPACK_v2.exe'
ORJ = '/home/z/my-project/work/vmpliproje/ImguimDemo.exe'

fu = open(FU, 'rb').read()
orz = open(ORJ, 'rb').read()

def sections(d):
    e = struct.unpack_from('<I', d, 0x3c)[0]
    n = struct.unpack_from('<H', d, e+6)[0]; osz = struct.unpack_from('<H', d, e+20)[0]
    ib = struct.unpack_from('<I', d, e+24+28)[0]
    out = []; o = e+24+osz
    for i in range(n):
        nm = d[o:o+8].rstrip(b'\0').decode(errors='replace')
        vs, va, rs, raw = struct.unpack_from('<IIII', d, o+8)
        out.append((nm, ib+va, vs, raw, rs)); o += 40
    return out

def rd_idata(d):
    for nm, sva, vs, raw, rs in sections(d):
        if nm == '.idata' and rs:
            return d[raw:raw+rs], sva
    return None, None

ida_fu, sva_fu = rd_idata(fu)
ida_or, sva_or = rd_idata(orz)
print(f"FULLUNPACK_v2 .idata: {len(ida_fu)} B @VA {hex(sva_fu)}")
print(f"özgün          .idata: {len(ida_or)} B @VA {hex(sva_or)}")

# özgün descriptor'lar (RVA 0xe4620)
def ro_or(rva): return rva - (sva_or - 0x400000)
def ro_fu(rva): return rva - (sva_fu - 0x400000)

o = ro_or(0xe4620)
descs = []
while True:
    oft, ts, fc, nameRVA, iat = struct.unpack_from('<IIIII', ida_or, o)
    if oft == 0 and nameRVA == 0: break
    no = ro_or(nameRVA)
    dll = ida_or[no:ida_or.index(b'\0', no)].decode('ascii', 'replace')
    descs.append((oft, iat, dll)); o += 20

# her descriptor için: özgün OFT girişleri + FULLUNPACK'taki karşılıkları
kayitlar = []
for oft, iat, dll in descs:
    fo_or = ro_or(oft); fo_fu = ro_fu(oft)
    n = 0
    while struct.unpack_from('<I', ida_or, fo_or + 4*n)[0]:
        n += 1
    for i in range(n + 1):  # NULL sonlandırıcı dahil
        orj_v = struct.unpack_from('<I', ida_or, fo_or + 4*i)[0]
        fu_v = struct.unpack_from('<I', ida_fu, fo_fu + 4*i)[0] if fo_fu + 4*i + 4 <= len(ida_fu) else None
        kayitlar.append({'dll': dll, 'oft': oft, 'idx': i, 'rva': oft + 4*i,
                         'orij': orj_v, 'fu': fu_v})
print(f"toplam OFT girdisi (null'lı): {len(kayitlar)}")

# akış = fu ⊕ orij
akan = []
for k in kayitlar:
    if k['fu'] is None: continue
    k['akis'] = (k['fu'] ^ k['orij']) & 0xffffffff
    k['aeslesme'] = (k['fu'] == k['orij'])
    akan.append(k)
print(f"düz-eşit (şifresiz): {sum(1 for k in akan if k['aeslesme'])}")
print(f"örnek akış değerleri (ilk 24):")
for k in akan[:24]:
    print(f"  {k['dll'][:20]:20s} #{k['idx']:2d} orij={k['orij']:08x} fu={k['fu']:08x} akış={k['akis']:08x} {'DÜZ' if k['aeslesme'] else ''}")

json.dump(akan, open('/home/z/my-project/scripts/v480_oft_akis.json', 'w'))
print("\n→ scripts/v480_oft_akis.json")
