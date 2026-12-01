#!/usr/bin/env python3
"""V378 Görev 1j (DECISIVE): kör pencerede anahtar zincirinin tükettiği TÜM imaj
verisinin statik/dinamik ayrımı. 167k kdf okumasının runtime değeri ↔ PE-eşlemeli
imaj değeri. Dinamik bölge = zehir adayı."""
import json, struct
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
BASE = 0x10000000

class PE:
    def __init__(self, yol):
        self.img = open(yol, 'rb').read()
        e_lfanew = struct.unpack('<I', self.img[0x3C:0x40])[0]
        nsec = struct.unpack('<H', self.img[e_lfanew+6:e_lfanew+8])[0]
        opt_size = struct.unpack('<H', self.img[e_lfanew+20:e_lfanew+22])[0]
        sec_off = e_lfanew + 24 + opt_size
        self.bolumler = []
        for i in range(nsec):
            s = self.img[sec_off + 40*i:sec_off + 40*i + 40]
            vsize, vaddr, rsize, raddr = struct.unpack('<IIII', s[8:24])
            self.bolumler.append((vaddr, vsize, raddr, rsize))
    def rva2off(self, rva):
        for vaddr, vsize, raddr, rsize in self.bolumler:
            if vaddr <= rva < vaddr + max(vsize, rsize):
                d = rva - vaddr
                if d < rsize:
                    return raddr + d
                return None
        return None

mob = PE(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll')

def statik_bayt(adres):
    off = mob.rva2off(adres - BASE)
    return mob.img[off] if off is not None else None

kr = json.load(open(f'{WORK}/v378/v378a_kdf_reads.json'))
print(f"{len(kr):,} okuma taranıyor...")

# Her okumanın: boyut tahmini (değerin kaç baytı anlamlı) + imajla karşılaştırma
# kdf değeri little-endian min(size,4) bayt — düşük baytlar anlamlı.
dinamik_bolge = Counter()
dinamik_ornek = defaultdict(list)
toplam = ayni = farkli = eslesme_yok = 0
for insn, adr, deger, eip in kr:
    deger &= M32
    if deger <= 0xFFFFFF:
        nbayt = 4 if deger <= 0xFFFFFFFF else 1
        # anlamlı bayt sayısı: değerin yüksek sıfır baytları sayılmaz
        if deger == 0: nbayt = 1
        elif deger <= 0xFF: nbayt = 1
        elif deger <= 0xFFFF: nbayt = 2
        elif deger <= 0xFFFFFF: nbayt = 3
        else: nbayt = 4
    else:
        nbayt = 4
    tamam = True
    for b in range(nbayt):
        sb = statik_bayt(adr + b)
        if sb is None:
            eslesme_yok += 1; tamam = False; break
        if sb != ((deger >> (8*b)) & 0xFF):
            tamam = False
            break
    if not tamam and b < 3:  # kısmi — tam kontrol edilmedi
        pass
    toplam += 1
    if tamam:
        ayni += 1
    else:
        # gerçekten farklı mı? tüm 4 baytı karşılaştır (imaj dword'ü ile)
        off = mob.rva2off(adr - BASE)
        if off is None:
            eslesme_yok += 1
            continue
        img_dw = struct.unpack('<I', mob.img[off:off+4])[0] if off <= len(mob.img)-4 else None
        if img_dw is not None and img_dw != deger:
            farkli += 1
            sayfa = (adr >> 16) << 16
            dinamik_bolge[sayfa] += 1
            if len(dinamik_ornek[sayfa]) < 4:
                dinamik_ornek[sayfa].append((insn, adr, deger, img_dw, eip))
        elif img_dw == deger:
            ayni += 1  # 4-bayt tam eşleşme (ilk bayt kontrolündeki hata)

print(f"\ntoplam={toplam:,}  STATİK-EŞLEŞEN={ayni:,}  FARKLI={farkli:,}  eşleşme-yok={eslesme_yok:,}")
print("\n=== RUNTIME ≠ İMAJ (DİNAMİK) BÖLGELER ===")
for p, n in dinamik_bolge.most_common(15):
    print(f"  0x{p:08x}: {n:,} okuma")
    for insn, adr, rt, im, eip in dinamik_ornek[p]:
        print(f"     #{insn:,} 0x{adr:08x}: runtime=0x{rt:08x} imaj=0x{im:08x} (okuyucu 0x{eip:08x})")
