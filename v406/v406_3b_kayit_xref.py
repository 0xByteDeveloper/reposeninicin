#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V406-3b (Görev 3 statik kanat): fn2 GÖREV KAYDI bölgesinin çapraz-başvurusu.

Kayıt: [0x106e4c6e..0x106e4c9a] (12 dword) — fn2'nin el-sıkışma bağlamını
yazdığı blok. OK-yolda kim OKUYOR? Statik kanat: bu adresleri (ve yakın
komşularını) imm32 olarak içeren talimat bulup disasm — potansiyel okuyucu/
yazıcı/atlama hedefleri. VM chunk'ları mutlak adresleri 'mov reg, imm32'
(B8+r / C7 / 68 / E9...) ile taşıdığı için dword-araması anlamlıdır.
"""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

MOB = open('/home/z/my-project/work/binaries/metin2-mobware-v3.dll', 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

BASE = 0x10000000
KAYIT = list(range(0x106e4c6e, 0x106e4c9e, 4))   # 12 dword + 1 taşma
BOLGE_LO, BOLGE_HI = 0x10550000, 0x10c01000


def off2va(off):
    return 0x10550000 + (off - 0x400)


print("=== fn2 kayıt dwords'lerinin dosyada imm32 olarak geçişi ===")
toplam = {}
for va in KAYIT:
    pat = struct.pack('<I', va)
    yerler = []
    i = 0x400
    while True:
        i = MOB.find(pat, i, 0x6b0800)
        if i < 0:
            break
        yerler.append(off2va(i))
        i += 1
    toplam[va] = yerler
    if yerler:
        ilkyer = [hex(y) for y in yerler[:8]]
        print(f"  0x{va:08x}: {len(yerler)} yerde -> {ilkyer}")
    else:
        print(f"  0x{va:08x}: —")

# bulunan her konumu disasm et — bağlamı gör
print("\n=== geçen konumların disasm bağlamı ===")
gorulen = set()
for va, yerler in toplam.items():
    for y in yerler:
        if y in gorulen:
            continue
        gorulen.add(y)
        # imm'nin konumu y; talimat başı birkaç bayt geride olabilir —
        # 6 bayt geriye hizalama dene (mov r32, imm32 = 5 bayt)
        for geri in (1, 2, 5, 6):
            bas = y - geri
            off = 0x400 + (bas - 0x10550000)
            if off < 0x400:
                continue
            try:
                ins = next(md.disasm(MOB[off:off + 12], bas))
            except StopIteration:
                continue
            if ins.address <= y < ins.address + ins.size and \
               hex(va)[2:].lower() in ins.op_str.lower().replace('0x', ''):
                print(f"  0x{y:08x} (kayıt 0x{va:08x} için): "
                      f"0x{ins.address:08x}: {ins.mnemonic} {ins.op_str}")
                break

# ek: kayıt BLOĞUNU gösteren daha kaba işaretçiler (blok ortası dwords'leri)
print("\n=== blok-içi işaretçi özetleri ===")
for va in (0x106e4c6e, 0x106e4c76, 0x106e4c7e, 0x106e4c86, 0x106e4c8e, 0x106e4c96):
    print(f"  0x{va:08x}: {len(toplam[va])} başvuru")
