#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-17: vAdd günlüğünde ÇEKİ deseni analizi — crack noktasının lokalizasyonu.

Çeki deseni: EDX=beklenen(E), EAX=hesaplanan(X) → toplam E+X küçükse GEÇTİ.
mtam6 15.586 vAdd kaydından:
  1) check-benzeri vAdd'ları bul (E-dizisinden değerler veya küçük toplam)
  2) İLK BAŞARISIZ çeki = crack sapması noktası
"""
import re, struct
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
BASE = 0x10000000
M = 0xFFFFFFFF
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            o = s.PointerToRawData + (rva - s.VirtualAddress)
            if o < s.PointerToRawData + s.SizeOfRawData:
                return o
    return None

def img_dword(va):
    off = rva2off(va - BASE)
    return struct.unpack_from('<I', data, off)[0] if off is not None else None

# E-dizisi (0x6CF710'dan 80 dword)
E = [img_dword(0x106CF710 + 4 * i) for i in range(80)]
Eset = {v: i for i, v in enumerate(E) if v}

recs = []
for line in open('/home/z/my-project/work/v375/log/mtam6.log'):
    m = re.match(r'\[V374-VADDLOG\] #([\d,]+) (0x[0-9a-f]+): add ([a-z]+, [a-z]+) EDX=(0x[0-9a-f]+) EAX=(0x[0-9a-f]+) \[esi\]=(0x[0-9a-f]+) \[esi\+4\]=(0x[0-9a-f]+) esi=(0x[0-9a-f]+)', line)
    if m:
        g = m.groups()
        recs.append((int(g[0].replace(',', '')), int(g[1], 16),
                     int(g[4], 16), int(g[5], 16), int(g[6], 16), int(g[7], 16)))
print(f"vAdd kaydı: {len(recs)}")

# vAdd semantiği: add edx, REG → EDX + REG → bayraklar [esi]'ye, değer [esi+4]'e
# CHECK deseni: EDX=E[i] (beklenen), REG-değeri=hesaplanan
# kayıt EDX ve EAX yazdırılıyor; gerçek işlenen REG = EAX mi EDX mi? — add edx, X: EDX=birinci
# işlenen (beklenen taraf), X=ikinci (hesaplanan). Log EDX= işlenen-öncesi EDX, EAX=context.
# mtam6'daki 5 başarılı çekte: EDX=E[i] ve EAX=X_i idi → EAX = ikinci işlenen değeri.
print("\n=== CHECK-BENZERİ vAdd'lar (EDX = E-dizisi değerlerinden biri) ===")
checks = []
for insn, eip, EDX, EAX, s0, s1 in recs:
    if EDX in Eset:
        i = Eset[EDX]
        toplam = (EDX + EAX) & M
        tsg = toplam - (1 << 32) if toplam > 0x7FFFFFFF else toplam
        checks.append((insn, eip, i, EDX, EAX, tsg))
print(f"E-dizisi EDX'li vAdd: {len(checks)}")
gecen = 0
for insn, eip, i, EDX, EAX, tsg in checks:
    durum = 'GEÇTİ ' if abs(tsg) < 100000 else 'BAŞARISIZ'
    if abs(tsg) < 100000: gecen += 1
    print(f"  #{insn:,} @0x{eip:08x} E[{i}] = 0x{EDX:08x} + X = 0x{EAX:08x} → {tsg:+d}  {durum}")
print(f"\nGEÇEN: {gecen}/{len(checks)}")

# E-dizisi kullanmayan ama küçük toplamlı çeki benzerleri (ilk 40'ta ve genel)
print("\n=== KÜÇÜK TOPLUMLU vAdd'lar (|EDX+EAX| < 64K, ilk 30) ===")
n = 0
for insn, eip, EDX, EAX, s0, s1 in recs:
    t = (EDX + EAX) & M
    ts = t - (1 << 32) if t > 0x7FFFFFFF else t
    if abs(ts) < 65536:
        print(f"  #{insn:,} @0x{eip:08x} EDX=0x{EDX:08x} EAX=0x{EAX:08x} → {ts:+d}")
        n += 1
        if n >= 30: break

# İLK büyük sapma: E-dizisi çekiplerinde ilk BAŞARISIZ
print("\n=== İLK BAŞARISIZ ÇEKİ (crack lokalizasyonu) ===")
for insn, eip, i, EDX, EAX, tsg in checks:
    if abs(tsg) >= 100000:
        print(f"  İLK BAŞARISIZ: #{insn:,} @0x{eip:08x} E[{i}]=0x{EDX:08x} X=0x{EAX:08x} toplam={tsg:+d}")
        break
