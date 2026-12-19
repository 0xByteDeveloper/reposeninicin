#!/usr/bin/env python3
# V480-4: Y474 — 5 boşluk yuvasının çağrı-bağlam semantiği (referanssız isim türetme)
# Yöntem: (a) IAT komşu yuvalarının bilinen isimleriyle örüntü (mesaj-döngüsü üçlüsü),
#         (b) çağrı argüman bağlamı (CRT semantiği), (c) vftable referansı (_purecall)
import struct, json

FU = '/home/z/my-project/download/TEK_PROJE/out/3338c473bc26c066e88c3e9ece938d360a8784ee20639ad013f29e16708e04f7/FULLUNPACK_v2.exe'
fu = open(FU, 'rb').read()
e = struct.unpack_from('<I', fu, 0x3c)[0]
n = struct.unpack_from('<H', fu, e+6)[0]; osz = struct.unpack_from('<H', fu, e+20)[0]
ib = struct.unpack_from('<I', fu, e+24+28)[0]
secs = []; o = e+24+osz
for i in range(n):
    nm = fu[o:o+8].rstrip(b'\0').decode(errors='replace')
    vs, va, rs, raw = struct.unpack_from('<IIII', fu, o+8)
    secs.append((nm, ib+va, vs, raw, rs)); o += 40
text = None; rdata = None
for nm, sva, vs, raw, rs in secs:
    if nm == '.text': text = (sva, fu[raw:raw+rs])
    if nm == '.rdata': rdata = (sva, fu[raw:raw+rs])

# bilinen atamalar (V479 sonucu): yuva RVA → isim — referanssız türetilenler + 5 hedef
# hedef yuvalar:
hedefler = {
    0xe4254: ('USER32.dll', 27),        # TranslateMessage
    0xe42ec: ('VCRUNTIME140.dll', 5),   # __std_terminate
    0xe4314: ('VCRUNTIME140.dll', 15),  # _purecall
    0xe44a8: ('api-ms-win-crt-runtime-l1-1-0.dll', 22),  # _wassert
    0xe4518: ('api-ms-win-crt-stdio-l1-1-0.dll', 11),    # fclose
}
# (a) IAT komşuları: her hedef yuvadan önce/sonraki 2 yuvanın çağrı sitelerini bul
IDA_LO, IDA_HI = 0xe4000, 0xe4000 + 0x1e0e
sva_t, tdata = text
print("=== (a) IAT komşuluk analizi ===")
for yuva in sorted(hedefler):
    dll, idx = hedefler[yuva]
    print(f"\n{dll} yuva#{idx} (RVA {hex(yuva)}):")
    for komsu in [yuva - 8, yuva - 4, yuva + 4, yuva + 8]:
        # komşu yuvaya çağrı siteleri + çağrı sayısı
        pat = b'\xff\x15' + struct.pack('<I', komsu)
        adet = tdata.count(pat)
        # komşunun kendisi de ff25 olabilir
        pat2 = b'\xff\x25' + struct.pack('<I', komsu)
        adet += tdata.count(pat2)
        print(f"   komşu {hex(komsu)}: {adet} çağrı")
    pat = b'\xff\x15' + struct.pack('<I', yuva)
    print(f"   KENDİSİ: {tdata.count(pat)} ff15 çağrı + {tdata.count(b'\xff\x25'+struct.pack('<I',yuva))} ff25")

# (b) _wassert çağrı bağlamı: ilk 3 çağrının argümanlarını çözümle (capstone)
print("\n=== (b) _wassert (0xe44a8) çağrı bağlamları ===")
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
md = Cs(CS_ARCH_X86, CS_MODE_32)
pat = b'\xff\x15' + struct.pack('<I', 0xe44a8)
i = 0; gosterilen = 0
while gosterilen < 3:
    j = tdata.find(pat, i)
    if j < 0: break
    # çağrıdan önceki 64 baytı çözümle — push'ları topla
    bas = max(0, j - 80)
    pushes = []
    for insn in md.disasm(tdata[bas:j], sva_t + bas):
        if insn.mnemonic == 'push':
            pushes.append(insn.op_str)
    print(f"  çağrı @{hex(sva_t+j)}: son push'lar: {pushes[-6:]}")
    i = j + 1; gosterilen += 1

# (c) _purecall vftable referansı: .rdata'da 0xe4314 değerini ara
print("\n=== (c) _purecall (0xe4314) vftable referansı ===")
sva_r, rdata_data = rdata
ptr = struct.pack('<I', 0xe4314 + ib)  # VA olarak mı saklanıyor?
hits = []
i = 0
while True:
    j = rdata_data.find(ptr, i)
    if j < 0: break
    hits.append(sva_r + j); i = j + 1
print(f"  .rdata'da VA {hex(0xe4314+ib)} işaretçisi: {len(hits)} yer")
for h in hits[:6]:
    # vftable deseni: işaretçi dizisinin konumu — çevresini göster
    o2 = h - sva_r
    cevre = rdata_data[max(0,o2-16):o2+20]
    print(f"    @{hex(h)}: {cevre.hex(' ')}")
# RVA olarak da ara
ptr2 = struct.pack('<I', 0xe4314)
i = 0; hits2 = []
while True:
    j = rdata_data.find(ptr2, i)
    if j < 0: break
    hits2.append(sva_r + j); i = j + 1
print(f"  .rdata'da RVA 0xe4314: {len(hits2)} yer")
