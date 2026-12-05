#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-0b: SVM akış okuyucu zincirlerinin STATİK deşifresi.

V407 bulgusu: [0x106ea6aa+) akışında 76×(dword,bayt) kaydı, 77 tekil okuma EIP'si.
dword-okuyucu: mov ecx,[edi]; add edi,4; xor ecx,ebx; ror ecx,1; sub ecx,0x31b03663
Bayt-okuyucu: movzx eax,[edi]; …; xor al,bl; ror al,1; inc al; xor al,0x8b; sub al,0x68; xor al,0xb

AMAÇ: her okuma EIP'sinden itibaren talimat zincirini UNPACKED dll'den çıkar →
(1) xor talimatlarının EIP'leri (V408 IZP kanalı hedefleri)
(2) zincir aileleri — V393/V377 mutasyon ailesiyle eşleme
(3) dword/bayt okuma sıralaması + kayıt yapısı [(dword,bayt) semantiği]
"""
import json
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

UP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
data = open(UP, 'rb').read()

okpreg = json.load(open('/home/z/my-project/work/v385/v407k2_oku_pencere_reg.json'))
kayit = [r for r in okpreg if r[1] != '0x10721d6d']
eip_sira = []
for r in kayit:
    if r[1] not in eip_sira:
        eip_sira.append(r[1])
print(f"okuyucu EIP'leri (ilk geçiş sırası): {len(eip_sira)}")

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

# Dosya-ofseti: PE'de RVA→file-offset eşlemesi gerekir. UNPACKED dll'de
# section'lar dosyaya hizalı; önce PE başlığından map kuralım.
import struct
pe_off = struct.unpack('<I', data[0x3c:0x40])[0]
nsec = struct.unpack('<H', data[pe_off+6:pe_off+8])[0]
opt_size = struct.unpack('<H', data[pe_off+0x14:pe_off+0x16])[0]
sec0 = pe_off + 0x18 + opt_size
secs = []
for i in range(nsec):
    o = sec0 + i*40
    name = data[o:o+8].rstrip(b'\0').decode('ascii', 'replace')
    vsz, va, rsz, ro = struct.unpack('<IIII', data[o+8:o+24])
    secs.append((name, va, vsz, ro, rsz))
    print(f"  {name:10s} VA=0x{va:08x} VSZ=0x{vsz:08x} RO=0x{ro:08x} RSZ=0x{rsz:08x}")


def va2off(va):
    rva = va - BASE
    for name, sva, vsz, ro, rsz in secs:
        if sva <= rva < sva + max(vsz, rsz):
            return ro + (rva - sva)
    return None


def disasm_at(eip, n=14):
    """EIP'den itibaren n talimat; talimat SIRASI doğrusal — jmp takip YOK."""
    off = va2off(eip)
    if off is None:
        return []
    out = []
    for insn in md.disasm(data[off:off+80], eip, count=n):
        out.append((insn.address, insn.mnemonic, insn.op_str, insn.bytes.hex()))
        if len(out) >= n:
            break
    return out


# İlk 10 zinciri yazdır
print("\n=== İLK 12 OKUYUCU ZİNCİRİ (doğrusal disasm) ===")
for eip in eip_sira[:12]:
    print(f"\n--- okuyucu EIP {eip} ---")
    for a, m, o, b in disasm_at(int(eip, 16), 12):
        print(f"  0x{a:08x}: {m:8s} {o:32s} [{b}]")
