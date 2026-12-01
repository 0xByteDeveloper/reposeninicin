#!/usr/bin/env python3
"""V378 Görev 4: VIP statik devirt PROTOTİPİ — mutasyon modelinin statik doğrulaması.
v378a (flip'li) vs v377b (doğal) çöküş/akış verisiyle:
  site 0x105af17e-190: rol edx,1; add edx,0x24fe7638; ror edx,3; xor ebx,edx; add ebp,edx
  stream dword @0x10615f1e: doğal 0x5dbd48fc, flip'li 0x5dbd48fd
MODEL: delta = mutate(D). Doğrulama: delta_flipped - delta_natural == istatistik farkı.
Ayrıca: doğal akıştaki bir sonraki handler adresini ring'den bul → delta_natural'i kesinleştir."""
import re

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

def mutate(D):
    """0x105af17e-18d hattı: rol edx,1 → add edx,0x24fe7638 → ror edx,3"""
    e = ((D << 1) | (D >> 31)) & M32          # rol 1
    e = (e + 0x24fe7638) & M32                # add
    e = ((e >> 3) | (e << 29)) & M32          # ror 3
    return e

D_nat = 0x5dbd48fc   # v377b: [0x10615f1e] doğal
D_flip = 0x5dbd48fd  # v378a: flip'li (0xfc ^ 0x01 = 0xfd)
edx_nat = mutate(D_nat)
edx_flip = mutate(D_flip)
print(f"mutate(0x{D_nat:08x}) = 0x{edx_nat:08x}")
print(f"mutate(0x{D_flip:08x}) = 0x{edx_flip:08x}")
print(f"fark (flip etkisi) = 0x{(edx_nat ^ edx_flip):08x} (XOR) / {(edx_flip - edx_nat) & M32:+d} (ADD)")

# v378a keylog: EBX 0x2660c008 → 0x6660c008 = xor ebx, edx
# doğrulama 1: edx_flip, EBX farkını açıklamalı
ebx_delta = 0x6660c008 ^ 0x2660c008
print(f"\nEBX XOR-farkı (gözlem): 0x{ebx_delta:08x}")
print(f"edx_flip (model):       0x{edx_flip:08x}  {'✓ EŞLEŞTİ' if edx_flip == ebx_delta else '✗ farklı — model eksik'}")

# doğrulama 2: EBP ilerlemesi — v378a: çöküş hedefi 0x50bc3f64
# add ebp,edx → push ebp; ret → EIP=EBP. EBP_before = 0x50bc3f64 - edx_flip
ebp_before_v378a = (0x50bc3f64 - edx_flip) & M32
print(f"\nv378a EBP_before (modelden): 0x{ebp_before_v378a:08x}")

# v377b doğal akış: aynı dispatch'in hedefi — ring'den bul
# v377b keylog: #128,058,017 EBX←0x2660c008 (yazar 0x105af190) — aynı site!
# ring'de #128,058,017 sonrası push ebp/ret hedefini ara
def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), m.group(3).strip()))
    return kayit

vb_ring = ring_oku(f'{WORK}/v377/v377b_olay_ring.txt')
print("\n=== v377b ring: #128,058,017 civarı (doğal dispatch) ===")
pencere = [(n, t) for n, t in vb_ring if 128058015 <= n <= 128058060]
for n, t in pencere[:20]:
    print(f"  #{n:,}: {t}")

# push ebp/ret sonrası ilk farklı EIP = doğal hedef
hedef_nat = None
for i, (n, t) in enumerate(pencere):
    if t.startswith('ret') and i + 1 < len(pencere):
        hedef_nat = pencere[i+1][0]  # insn numarası değil — EIP lazım!
        break
# EIP'leri de almam lazım — yeniden oku (adresli)
def ring_oku2(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit
vb2 = ring_oku2(f'{WORK}/v377/v377b_olay_ring.txt')
pencere2 = [(n, a, t) for n, a, t in vb2 if 128058015 <= n <= 128058065]
print("\n=== v377b (adresli): dispatch sonrası akış ===")
ret_idx = None
for i, (n, a, t) in enumerate(pencere2):
    if t.strip() == 'ret' and i > 2:
        ret_idx = i
        break
if ret_idx:
    for n, a, t in pencere2[max(0,ret_idx-3):ret_idx+4]:
        print(f"  #{n:,} 0x{a:08x}: {t}")
    hedef_adr = pencere2[ret_idx+1][1]
    print(f"\nDOĞAL dispatch hedefi: 0x{hedef_adr:08x}")
    # delta_natural = hedef - EBP_before (v378a'dan modellediğimiz EBP_before ile)
    print(f"model delta_natural = 0x{edx_nat:08x}")
    hesap_hedef = (ebp_before_v378a + edx_nat) & M32
    print(f"EBP_before + delta_natural = 0x{hesap_hedef:08x} {'✓✓✓ STATİK MODEL DOĞRULANDI' if hesap_hedef == hedef_adr else '✗ uyumsuz'}")
    # alternatif: EBP_before'u hedef-EBP nat'tan geri çıkar
    ebp_doğal = (hedef_adr - edx_nat) & M32
    print(f"doğal-EBP_before (hedeften geri): 0x{ebp_doğal:08x} (v378a modeli: 0x{ebp_before_v378a:08x})")
