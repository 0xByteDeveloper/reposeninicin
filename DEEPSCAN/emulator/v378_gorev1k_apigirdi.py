#!/usr/bin/env python3
"""V378 Görev 1k: API sonuçları anahtar zincirine giriyor mu?
#128,029,000-#128,058,000 arası EBX deltalarını çıkar; API-dönüş değerleri
(0x77a029f0, 0x77a02a60, 0x77802b40, yığın adresleri, 'Default'/'WinSta0'
baytları) ile eşleşen operand ara."""
import json
from collections import Counter

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
LO, HI = 128028000, 128058500
pencere = [r for r in kl if LO <= r[0] <= HI]
print(f"pencere #{LO:,}..#{HI:,}: {len(pencere)} EBX değişimi")

# API çağrı anları
API_ANLAR = [(128029202, 'GetProcessWindowStation'), (128042713, 'GetUserObjectInformationW'),
             (127477355, 'GetModuleFileNameW-2'), (120550965, 'GetModuleFileNameW-1')]

# EBX delta analizi (ardışık kayıtlar arası XOR ve ADD farkları)
deltalar = []
for i in range(1, len(pencere)):
    insn, yz, yeni = pencere[i][0], pencere[i][1], pencere[i][2]
    eski = pencere[i-1][2]
    dx = (yeni ^ eski) & M32
    da = (yeni - eski) & M32
    deltalar.append((insn, yz, eski, yeni, dx, da))

# hedef değerler (API-dönüş adayları)
hedefler = {0x77a029f0: 'GPWS-stub-adres', 0x77a02a60: 'GUOIW-stub-adres',
            0x77802b40: 'GMFNW-stub-adres', 0x2f7a58: 'yığın-fs0-aday'}
print("\n=== DELTA × API-DEĞER EŞLEŞMELERİ ===")
bulunan = 0
for insn, yz, eski, yeni, dx, da in deltalar:
    for h, ad in hedefler.items():
        if dx == h or da == h or dx == (h ^ (h >> 16)) or yeni == h:
            print(f"  #{insn:,} yazar 0x{yz:08x}: {eski:08x}→{yeni:08x} (Δxor={dx:08x} Δadd={da:08x}) ↔ {ad}")
            bulunan += 1
if not bulunan:
    print("  EŞLEŞME YOK — API değerleri doğrudan EBX'e girmiyor")

# API çağrıları civarındaki EBX aktivitesi (çağrı-sonrası 2000 talimat)
print("\n=== API ÇAĞRI CİVARINDA EBX AKTİVİTESİ ===")
for api_insn, ad in API_ANLAR[:2]:
    yakin = [r for r in kl if api_insn - 1500 <= r[0] <= api_insn + 2500]
    print(f"\n{ad} (#{api_insn:,}): ±pencerede {len(yakin)} EBX değişimi")
    for r in yakin[:10]:
        print(f"  #{r[0]:,}: EBX←0x{r[2]:08x} (yazar 0x{r[1]:08x})")

# walk başlangıcından GERİYE: son 20 değişim (walk girişi anahtarı)
print("\n=== WALK GİRİŞİ ÖNCESİ SON 15 EBX DEĞERİ ===")
walk_oncesi = [r for r in kl if r[0] < 128056249][-15:]
for r in walk_oncesi:
    print(f"  #{r[0]:,}: EBX=0x{r[2]:08x}")

# EN SIK DELTA DESENLERİ (pencere genelinde)
dx_sayac = Counter(f"{d[4]:08x}" for d in deltalar)
print("\n=== EN SIK 10 XOR-DELTA ===")
for dx, n in dx_sayac.most_common(10):
    print(f"  0x{dx}: {n} kez")
