#!/usr/bin/env python3
"""V378 Görev 1d-v2: düzeltilmiş PE bölüm eşlemesi ile SBOX doğrulaması
+ slot bölgesi (0x10615b63-0x10615f1e) gerçek statik değerleri."""
import struct, json
from collections import Counter

WORK = '/home/z/my-project/work'
BASE = 0x10000000

def crc32_tablo():
    tab = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ (0xEDB88320 if c & 1 else 0)
        tab.append(c)
    return tab
CRC = crc32_tablo()

class PE:
    def __init__(self, yol):
        self.img = open(yol, 'rb').read()
        e_lfanew = struct.unpack('<I', self.img[0x3C:0x40])[0]
        self.nsec = struct.unpack('<H', self.img[e_lfanew+6:e_lfanew+8])[0]
        opt_size = struct.unpack('<H', self.img[e_lfanew+20:e_lfanew+22])[0]
        sec_off = e_lfanew + 24 + opt_size
        self.bolumler = []
        for i in range(self.nsec):
            s = self.img[sec_off + 40*i:sec_off + 40*i + 40]
            ad = s[:8].rstrip(b'\0').decode(errors='replace')
            vsize, vaddr, rsize, raddr = struct.unpack('<IIII', s[8:24])
            self.bolumler.append((ad, vaddr, vsize, raddr, rsize))
    def rva2off(self, rva):
        for ad, vaddr, vsize, raddr, rsize in self.bolumler:
            if vaddr <= rva < vaddr + max(vsize, rsize):
                d = rva - vaddr
                if d < rsize:
                    return raddr + d
                return None  # bölüm içi ama ham veri dışı (sıfır dolgu)
        return None
    def dword(self, adres):  # mutlak adres (BASE dahil)
        off = self.rva2off(adres - BASE)
        if off is None: return None
        return struct.unpack('<I', self.img[off:off+4])[0]
    def bayt(self, adres, n=1):
        off = self.rva2off(adres - BASE)
        if off is None: return None
        return self.img[off:off+n]

# === MOB SBOX testi ===
mob = PE(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll')
sbox_adr = 0x10572628
eslesen = 0
for i in range(256):
    v = mob.dword(sbox_adr + 4*i)
    if v == (CRC[i] ^ 0x6426319e) & 0xFFFFFFFF:
        eslesen += 1
print(f"MOB SBOX @0x{sbox_adr:08x}: {eslesen}/256 eşleşti (K=0x6426319e)")

# === SING SBOX testi ===
sing = PE(f'{WORK}/binaries/Singularity_final.UNPACKED.dll')
sbox_adr2 = 0x1048c704
eslesen2 = 0
for i in range(256):
    v = sing.dword(sbox_adr2 + 4*i)
    if v == (CRC[i] ^ 0x71847985) & 0xFFFFFFFF:
        eslesen2 += 1
print(f"SING SBOX @0x{sbox_adr2:08x}: {eslesen2}/256 eşleşti (K=0x71847985)")

# === MOB slot bölgesi: gerçek statik değerler ===
print("\n=== SLOT BÖLGESİ GERÇEK STATİK DEĞERLER (PE eşlemeli) ===")
for a in [0x10615b63, 0x10615b67, 0x10615b6b, 0x10615f1e]:
    print(f"  imaj[0x{a:08x}] = 0x{mob.dword(a):08x}")

# kdf_reads'teki slot okumalarını YENİDEN karşılaştır
kr = json.load(open(f'{WORK}/v377/v377b_kdf_reads.json'))
LO, HI = 128058000, 128067000
slot_okuma = [r for r in kr if LO <= r[0] <= HI and 0x10610000 <= r[1] < 0x10620000]
ayni = farkli = yok = 0
farkli_kayit = []
for r in slot_okuma:
    insn, adr, deger, eip = r
    statik = mob.dword(adr)
    if statik is None:
        yok += 1; continue
    if statik == (deger & 0xFFFFFFFF):
        ayni += 1
    else:
        farkli += 1
        farkli_kayit.append((insn, adr, deger & 0xFFFFFFFF, statik, eip))
print(f"\nslot okuma karşılaştırma: AYNI={ayni} FARKLI={farkli} EŞLEME-YOK={yok}")
for k in farkli_kayit[:12]:
    print(f"  #{k[0]:,} 0x{k[1]:08x}: runtime=0x{k[2]:08x} imaj=0x{k[3]:08x} (okuyucu 0x{k[4]:08x})")

# w (verdict girdisi) kontrolü: 0xe4af1223 imajda VAR MI? (tarama)
hedef = struct.pack('<I', 0xe4af1223)
konumlar = []
off = 0
while True:
    i = mob.img.find(hedef, off)
    if i < 0: break
    # hangi RVA'ya denk gelir? ters eşleme
    for ad, vaddr, vsize, raddr, rsize in mob.bolumler:
        if raddr <= i < raddr + rsize:
            rva = vaddr + (i - raddr)
            konumlar.append((BASE + rva, ad))
    off = i + 1
print(f"\n0xe4af1223 değeri imajda {len(konumlar)} yerde: {[(hex(a), b) for a, b in konumlar[:8]]}")
