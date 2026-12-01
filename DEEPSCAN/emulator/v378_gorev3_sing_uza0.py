#!/usr/bin/env python3
"""V378 Görev 3: SING .UzA0 app-check bölgesi içerik analizi.
0x1036b5e0..0x1036c590 (4.017 bayt) — çatlağın karakteri: kod mu veri mi?
(1) bölüm konumu, (2) entropi/yapı, (3) disassemble denemesi, (4) desenler."""
import struct, math
from collections import Counter
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

WORK = '/home/z/my-project/work'
BASE = 0x10000000
BOLGE, UZUN = 0x1036b5e0, 4017

img = open(f'{WORK}/binaries/Singularity_final.UNPACKED.dll', 'rb').read()
e_lfanew = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e_lfanew+6:e_lfanew+8])[0]
opt_size = struct.unpack('<H', img[e_lfanew+20:e_lfanew+22])[0]
sec_off = e_lfanew + 24 + opt_size
bolumler = []
for i in range(nsec):
    s = img[sec_off+40*i:sec_off+40*i+40]
    ad = s[:8].rstrip(b'\0').decode(errors='replace')
    vsize, vaddr, rsize, raddr = struct.unpack('<IIII', s[8:24])
    bolumler.append((ad, vaddr, vsize, raddr, rsize))
    print(f"  {ad:8s} RVA=0x{vaddr:08x} VSize=0x{vsize:08x} RawOff=0x{raddr:08x} RawSz=0x{rsize:08x}")

def rva2off(rva):
    for ad, vaddr, vsize, raddr, rsize in bolumler:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            d = rva - vaddr
            if d < rsize:
                return raddr + d
    return None

# bölüm konumu
rva = BOLGE - BASE
hangi = None
for ad, vaddr, vsize, raddr, rsize in bolumler:
    if vaddr <= rva < vaddr + vsize:
        hangi = (ad, vaddr, rva - vaddr)
print(f"\nbölge 0x{BOLGE:08x} → {hangi[0]} bölümü, RVA-içi ofset 0x{hangi[2]:x}")

off = rva2off(rva)
veri = img[off:off+UZUN]
print(f"okundu: {len(veri)} bayt (dosya ofseti 0x{off:x})")

# entropi
def entropi(b):
    if not b: return 0
    c = Counter(b); n = len(b); e = 0
    for v in c.values():
        p = v/n
        e -= p * math.log2(p)
    return e
print(f"\nentropi: {entropi(veri):.3f} bit/bayt (8=rasgele, <5=yapısal, <2=skaler)")

# bayt dağılımı
c = Counter(veri)
sifir = c[0]; en_cok = c.most_common(5)
print(f"sıfır bayt oranı: %{100*sifir/UZUN:.1f}")
print(f"en sık baytlar: {[(hex(b), n) for b, n in en_cok]}")

# dword görünümü (ilk 16)
print("\nilk 16 dword:")
for i in range(16):
    dw = struct.unpack_from('<I', veri, i*4)[0]
    print(f"  +0x{i*4:04x}: 0x{dw:08x}")

# dword adres-ilişkisi: değerler imaj adresi mi? (0x10xxxxxx)
adres_say = 0
for i in range(0, UZUN-3, 4):
    dw = struct.unpack_from('<I', veri, i)[0]
    if 0x10000000 <= dw < 0x10c00000:
        adres_say += 1
top_dw = (UZUN-3)//4
print(f"\nimaj-adresi görünümlü dword: {adres_say}/{top_dw} (%{100*adres_say/top_dw:.1f})")

# disassemble denemesi (x86 32-bit, bölge başından)
md = Cs(CS_ARCH_X86, CS_MODE_32)
insnler = list(md.disasm(veri, BOLGE))
print(f"\ndisassemble (başlangıç hizalı): {len(insnler)} talimat / {len(veri)} bayt")
gecerli_uzun = sum(i.size for i in insnler)
print(f"geçerli bayt oranı: %{100*gecerli_uzun/UZUN:.1f}")
for i in insnler[:12]:
    print(f"  0x{i.address:08x}: {i.mnemonic} {i.op_str}")

# x86 talimat opcode dağılımı (kod karakteristiği)
mn = Counter(i.mnemonic for i in insnler)
print(f"en sık mnemonikler: {mn.most_common(10)}")

# ASCII dizeler
dizeler = []
cur = bytearray(); basla = 0
for i, b in enumerate(veri):
    if 32 <= b < 127:
        if not cur: basla = i
        cur.append(b)
    else:
        if len(cur) >= 6:
            dizeler.append((basla, cur.decode()))
        cur = bytearray()
print(f"\nASCII dizeler (≥6): {len(dizeler)}")
for o, d in dizeler[:12]:
    print(f"  +0x{o:04x}: {d!r}")

# karşılaştırma: aynı bölümde başka bölgeler (örneklem) — .UzA0'un genel karakteri
import random
random.seed(42)
b0 = next(b for b in bolumler if b[0] == '.UzA0')
ornek_ent = []
for _ in range(20):
    ro = random.randint(0, b0[2] - 5000)
    o2 = rva2off(b0[1] + ro)
    if o2:
        ornek_ent.append(entropi(img[o2:o2+4017]))
print(f"\n.UzA0 rastgele 20 örnek entropisi: min={min(ornek_ent):.2f} ort={sum(ornek_ent)/len(ornek_ent):.2f} max={max(ornek_ent):.2f}")
print(f"bölgemizin entropisi: {entropi(veri):.2f}")
