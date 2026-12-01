#!/usr/bin/env python3
"""V378 Görev 1c: SLOT TABLOSU (0x10615xxx) statik mi runtime mı?
kdf_reads çalışma-anı değerleri ↔ UNPACKED imaj baytları karşılaştırması.
Ayrıca: ESI yürüyüşünün tam haritası + slot değerlerinin karışım serisi."""
import json
from collections import Counter

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

kr = json.load(open(f'{WORK}/v377/v377b_kdf_reads.json'))
kl = json.load(open(f'{WORK}/v377/v377b_keylog.json'))

# 1) ESI yürüyüş haritası (keylog pencere #128,058,000-#128,067,000)
LO, HI = 128058000, 128067000
pencere = [r for r in kl if LO <= r[0] <= HI]
esi_deger = sorted(set(r[3] for r in pencere))
print(f"pencerede {len(pencere)} EBX değişimi")
print(f"ESI aralığı: 0x{min(esi_deger):08x}..0x{max(esi_deger):08x} ({(max(esi_deger)-min(esi_deger))//4+1} dword)")

# 2) kdf_reads'ten slot bölgesi okumaları (0x10610000 sayfası, pencere içinde)
slot_okuma = [r for r in kr if LO <= r[0] <= HI and 0x10610000 <= r[1] < 0x10620000]
print(f"\nslot bölgesi (0x1061xxxx) kdf okuması: {len(slot_okuma)}")
adres_sayac = Counter(r[1] for r in slot_okuma)
print(f"benzersiz adres: {len(adres_sayac)}")

# 3) UNPACKED imajdan aynı adreslerin statik değerleri
img = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
BASE = 0x10000000
def img_dword(rva):
    off = rva - BASE
    if 0 <= off <= len(img) - 4:
        return int.from_bytes(img[off:off+4], 'little')
    return None

print("\n=== SLOT OKUMALARI: runtime değer ↔ imaj değeri ===")
ayni, farkli = 0, 0
farkli_kayit = []
for r in slot_okuma:
    insn, adr, deger, eip = r
    statik = img_dword(adr)
    if statik is None:
        continue
    if statik == (deger & M32):
        ayni += 1
    else:
        farkli += 1
        farkli_kayit.append((insn, adr, deger & M32, statik, eip))
print(f"AYNI: {ayni}  FARKLI: {farkli}")
for k in farkli_kayit[:15]:
    print(f"  #{k[0]:,} 0x{k[1]:08x}: runtime=0x{k[2]:08x} imaj=0x{k[3]:08x} (okuyucu 0x{k[4]:08x})")

# 4) Slot değerlerinin kaynak analizi: imaj değerleri zehir katkısı mı?
# En kritik: verdict slotu 0x10615b63'ün imaj değeri
for a in [0x10615b63, 0x10615b67, 0x10615b6b]:
    print(f"imaj[0x{a:08x}] = 0x{img_dword(a):08x}")

# 5) ESI yürüyüşündeki TÜM adreslerin imaj değerleri (karışım girdi tablosu)
print("\n=== ESI YÜRÜYÜŞ SLOT DEĞERLERİ (imajdan) ===")
girdiler = []
for e in esi_deger:
    v = img_dword(e)
    girdiler.append((e, v))
for e, v in girdiler[:40]:
    print(f"  0x{e:08x} = 0x{v:08x}")
json.dump([[e, v] for e, v in girdiler], open(f'{WORK}/v378/gorev1_slot_degerleri.json', 'w'))
print(f"\n→ {len(girdiler)} slot değerleri kaydedildi (gorev1_slot_degerleri.json)")
