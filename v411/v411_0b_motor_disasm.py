#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-0b: Üç CRC motorunun statik disassembly'si.
Motor-1 (süpürme): okuyucu 0x10721d6d · MASKED tablo 0x10721d7f · maske kaldırma 0x105813cb
Motor-2 (kaskad): okuyucu 0x10b77b24 · tablo 0x10780a9c · maske 0x3c791347
Motor-3 (kaskad): okuyucu 0x105824db · tablo 0x10572628 · maske 0x6426319e
Amaç: (a) veri-okuyucu talimatların kesin adresleri (CRCFETCH için);
(b) motor-2/3 döngü yapısı + SONUÇ YAZIM EIP'leri (CRCWRITE2 için);
(c) motor-1 güncelleme formülü (statik CRC yeniden-hesabı için).
"""
import sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

BASE = 0x10000000
UNP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(UNP, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False


def dis(va, n=14, geri=0):
    """VA'dan n talimat çöz; geri>0 ise VA'dan geriye doğru k扫 (scan-back)."""
    if geri:
        # geri tarama: en az geri*16 bayt önceden çöz ve VA'ya denk gelen satırı bul
        start = va - geri * 16
        off = start - BASE
        seen = []
        for i in md.disasm(D[off:va - BASE + 16], start):
            seen.append((i.address, i.mnemonic, i.op_str))
            if i.address >= va:
                break
        return seen[-n:] if len(seen) >= n else seen
    off = va - BASE
    return [(i.address, i.mnemonic, i.op_str) for i in md.disasm(D[off:off + 200], va)][:n]


def goster(baslik, va, **kw):
    print(f'\n=== {baslik} @ {hex(va)} ===')
    for a, m, o in dis(va, **kw):
        print(f'  {a:08x}: {m:8s} {o}')


# ---------- MOTOR-2 ----------
goster('M2 okuyucu (son-20 izinde)', 0x10b77b24, n=10)
goster('M2 maske-kaldırma çevresi', 0x10758680, n=8, geri=6)
goster('M2 jne sonrası (döngü çıkışı = sonuç yazımı?)', 0x10700577, n=24)
# döngü çıkışı: jne 0x10b77b24 düşerse 0x10700577'den devam
for a, m, o in dis(0x10700575, n=2):
    print(f'  {a:08x}: {m:8s} {o}')

# ---------- MOTOR-3 ----------
goster('M3 okuyucu', 0x105824db, n=10, geri=4)
# M3 tablo kullanımı: tablo 0x10572628, maske 0x6426319e — bu sabiti xref'le
hedef3 = b'\x9e\x31\x26\x64'  # 0x6426319e little-endian
konum3 = []
i = D.find(hedef3)
while i != -1 and len(konum3) < 12:
    konum3.append(i)
    i = D.find(hedef3, i + 1)
print(f'\n0x6426319e sabiti dosyada {len(konum3)} kez: {[hex(BASE+k) for k in konum3]}')
for k in konum3[:6]:
    goster('M3 maske sabiti çevresi', BASE + k, n=8, geri=8)

# motor-2 maskesi de
hedef2 = b'\x47\x13\x79\x3c'  # 0x3c791347
konum2 = []
i = D.find(hedef2)
while i != -1 and len(konum2) < 12:
    konum2.append(i)
    i = D.find(hedef2, i + 1)
print(f'\n0x3c791347 sabiti dosyada {len(konum2)} kez: {[hex(BASE+k) for k in konum2]}')
for k in konum2[:6]:
    goster('M2 maske sabiti çevresi', BASE + k, n=8, geri=8)

# motor-1 maskesi
hedef1 = b'\xda\x4e\x82\x23'  # 0x23824eda
konum1 = []
i = D.find(hedef1)
while i != -1 and len(konum1) < 12:
    konum1.append(i)
    i = D.find(hedef1, i + 1)
print(f'\n0x23824eda sabiti dosyada {len(konum1)} kez: {[hex(BASE+k) for k in konum1]}')

# ---------- MOTOR-1 (süpürme motoru) ----------
goster('M1 veri bloğu 0x10721d6d', 0x10721d6d, n=8, geri=6)
goster('M1 MASKED tablo okuma 0x10721d7f', 0x10721d7f, n=8, geri=6)
goster('M1 maske kaldırma 0x105813cb', 0x105813cb, n=10, geri=8)
# M1 sonucu nereye yazılıyor? 0x105813cb'den ileriye — [0x2f7b58] yazan 0x106141e9'u bul
goster('M1 sonuç yazımı 0x106141e9', 0x106141e9, n=8, geri=8)
