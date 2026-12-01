#!/usr/bin/env python3
"""V378 Görev 2-hazırlık: walk yazar sitelerinin dispatch-bağlantı analizi.
Her yazarın ±8 talimat bağlamını disassemble et:
- 'add ebp, X' / 'push ebp; ret' yakınında → DISPATCH-BAĞLI (dokunma!)
- yalnız xor → KEY-ONLY (güvenli yama hedefi)
Sonra: key-only 32-bit sitenin mutasyonunu çıkar, tersine çevir,
Δk=0x8a231d78 kaydırmalı stream dword'ünü hesapla."""
import json, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

WORK = '/home/z/my-project/work'
BASE = 0x10000000
M32 = 0xFFFFFFFF

mob = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
e_lfanew = struct.unpack('<I', mob[0x3C:0x40])[0]
nsec = struct.unpack('<H', mob[e_lfanew+6:e_lfanew+8])[0]
opt_size = struct.unpack('<H', mob[e_lfanew+20:e_lfanew+22])[0]
sec_off = e_lfanew + 24 + opt_size
bolumler = []
for i in range(nsec):
    s = mob[sec_off+40*i:sec_off+40*i+40]
    vsize, vaddr, rsize, raddr = struct.unpack('<IIII', s[8:24])
    bolumler.append((vaddr, vsize, raddr, rsize))
def baytlar(adres, n=48):
    rva = adres - BASE
    for vaddr, vsize, raddr, rsize in bolumler:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            d = rva - vaddr
            if d < rsize:
                return mob[raddr+d:raddr+d+n]
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
kl = json.load(open(f'{WORK}/v377/v377b_keylog.json'))
kr = json.load(open(f'{WORK}/v377/v377b_kdf_reads.json'))

# walk güncellemeleri: #128,056,235 (reset) sonrası verdict'e kadar
walk = [r for r in kl if 128056235 <= r[0] <= 128066700]
print(f"walk güncellemeleri: {len(walk)}")

# XOR zinciri doğrulaması: reset ^ tüm operandlar = k@verdict?
k = 0x10615fe0
operandlar = []
for i in range(1, len(walk)):
    op = (walk[i][2] ^ walk[i-1][2]) & M32
    operandlar.append((walk[i][0], walk[i][1], op, walk[i][2]))
    k ^= op
print(f"simülasyon: reset(0x10615fe0) ^ Σoperand = 0x{k:08x} (hedef 0xf3faa6e0) {'✓ DOĞRULANDI' if k == 0xf3faa6e0 else '✗ HATA'}")

# yazarların dispatch-bağlantısı: bağlamda 'ebp' geçiyor mu?
from collections import defaultdict
yazar_baglam = {}
islenen = set()
for insn, yazar, op, yeni in operandlar:
    if yazar in islenen:
        continue
    islenen.add(yazar)
    b = baytlar(yazar - 20, 60)
    if b is None:
        continue
    # yazar-20'den itibaren disassemble, yazmaç komutlarını topla
    try:
        insnler = list(md.disasm(b, yazar - 20))
    except Exception:
        continue
    metinler = [f"{i.mnemonic} {i.op_str}" for i in insnler]
    # yazmaç talimatını bul (adres == yazar)
    yaz_idx = None
    for j, ii in enumerate(insnler):
        if ii.address == yazar:
            yaz_idx = j; break
    if yaz_idx is None:
        continue
    # sonraki 6 talimat: dispatch belirtisi (add ebp / push ebp)
    sonraki = metinler[yaz_idx:yaz_idx+6]
    dispatch = any(('ebp' in s and ('add' in s or 'push' in s)) for s in sonraki)
    onceki = metinler[max(0,yaz_idx-6):yaz_idx]
    yazar_baglam[yazar] = (dispatch, metinler[yaz_idx], onceki, sonraki)

disp_say = sum(1 for v in yazar_baglam.values() if v[0])
print(f"\nbenzersiz yazar: {len(yazar_baglam)}, dispatch-bağlı: {disp_say}, key-only: {len(yazar_baglam)-disp_say}")

# 32-bit key-only xor siteleri (xor ebx, X — bl/bx değil) — yama adayları
print("\n=== KEY-ONLY 32-BİT XOR SİTELERİ (yama adayı) ===")
adaylar = []
for yazar, (dispatch, tam, onceki, sonraki) in sorted(yazar_baglam.items()):
    if not dispatch and tam.startswith('xor ebx'):
        adaylar.append((yazar, tam, onceki, sonraki))
print(f"toplam {len(adaylar)} aday; ilk 6'sı:")
for yazar, tam, onceki, sonraki in adaylar[:6]:
    print(f"\n  0x{yazar:08x}: {tam}")
    print(f"    önceki: {onceki}")
    print(f"    sonraki: {sonraki}")

json.dump([[a[0], a[1]] for a in adaylar], open(f'{WORK}/v378/gorev2_keyonly_adaylar.json', 'w'))
print(f"\n→ adaylar kaydedildi ({len(adaylar)} site)")
