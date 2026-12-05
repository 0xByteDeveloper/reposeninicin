#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V410-3a — SING SVM YENİDEN-ÇIKARIM (genel gramer + düzeltilmiş slot indeksi)
================================================================================
V409-2b'nin hatası: her SLOT_YAZ'da indeks=EAX kaydedilmiş (indeks yazmacı
lehçeye göre değişir → 3.025/3.725 kayıt çöp indeksli). Bu betik:
  (1) genel gramer (xor ebx,REG anahtar-güncellemesi = çözülmüş değer)
  (2) DÜZELTİLMİŞ slot indeksi (talimatın gerçek indeks yazmacı)
  (3) akış-çift haritası: IZP tetiklerinden (dword@A, byte@A+4) yürüyen
      çiftler → alt-akış kümeleme (SING S-haritası)
  (4) alt-akış başına değer imzası + MOB şablonlarıyla karşılaştırma
Çıktı: work/v392/v410_3a_sing_program.json"""
import json
import struct
from collections import Counter, defaultdict
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

UP = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
BASE = 0x10000000
data = open(UP, 'rb').read()
pe_off = struct.unpack('<I', data[0x3c:0x40])[0]
nsec = struct.unpack('<H', data[pe_off+6:pe_off+8])[0]
opt_size = struct.unpack('<H', data[pe_off+0x14:pe_off+0x16])[0]
sec0 = pe_off + 0x18 + opt_size
secs = []
for i in range(nsec):
    o = sec0 + i*40
    vsz, va, rsz, ro = struct.unpack('<IIII', data[o+8:o+24])
    secs.append((va, vsz, ro, rsz))

def va2off(va):
    rva = va - BASE
    for sva, vsz, ro, rsz in secs:
        if sva <= rva < sva + max(vsz, rsz):
            return ro + (rva - sva)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
_cache = {}
def talimat(eip):
    if eip in _cache:
        return _cache[eip]
    off = va2off(eip)
    r = None
    if off is not None:
        try:
            insn = next(md.disasm(data[off:off+16], eip))
            r = (insn.mnemonic, insn.op_str)
        except StopIteration:
            r = None
    _cache[eip] = r
    return r

iz = json.load(open('/home/z/my-project/work/v391/v409s2_izp_iz.json'))
K = [(int(r[0]), int(r[1], 16), *[int(x, 16) for x in r[2:]]) for r in iz]
print(f"SING izi: {len(K)} kayıt · insn {K[0][0]:,}-{K[-1][0]:,}")

REG_ADI = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp']

olaylar = []
for i in range(len(K) - 1):
    insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp = K[i]
    t = talimat(eip)
    if not t:
        continue
    m, o = t
    osz = o.replace(' ', '')
    if m == 'xor':
        if osz.startswith('ebx,'):
            src = osz[4:]
            val = {'eax': eax, 'ecx': ecx, 'edx': edx, 'esi': esi, 'edi': edi}.get(src)
            if val is not None:
                olaylar.append(dict(insn=insn, eip=eip, tip='ANAHTAR32', cozumlu=val, src=src))
        elif osz.startswith('bl,'):
            src = osz[3:]
            val = {'al': eax & 0xFF, 'cl': ecx & 0xFF, 'dl': edx & 0xFF}.get(src)
            if val is not None:
                olaylar.append(dict(insn=insn, eip=eip, tip='ANAHTAR8', cozumlu=val, src=src))
    elif m == 'mov' and osz.startswith('dwordptr[esp'):
        try:
            kapat = osz.index(']')
            hedef = osz[:kapat+1]
            kaynak = osz[kapat+2:]
            idx_val = None
            if '+edx]' in hedef: idx_val = edx
            elif '+eax]' in hedef: idx_val = eax
            elif '+ecx]' in hedef: idx_val = ecx
            elif '+edi]' in hedef: idx_val = edi
            elif '+esi]' in hedef: idx_val = esi
            elif '+ebp]' in hedef: idx_val = ebp
            elif '+ebx]' in hedef: idx_val = ebx
            if idx_val is not None and kaynak in ('edx', 'eax', 'ecx', 'esi', 'edi', 'ebx', 'ebp'):
                # değer: kaynak yazmacın BU talimat anındaki değeri
                deger = {'edx': edx, 'eax': eax, 'ecx': ecx, 'esi': esi,
                         'edi': edi, 'ebx': ebx, 'ebp': ebp}[kaynak]
                olaylar.append(dict(insn=insn, eip=eip, tip='SLOT',
                                    indeks=idx_val, deger=deger, kaynak=kaynak))
        except ValueError:
            pass
    elif m == 'add' and (osz.startswith('esi,') or osz.startswith('edi,')):
        hedef = osz[:3]
        src = osz[4:]
        val = {'eax': eax, 'ecx': ecx, 'edx': edx, 'esi': esi, 'edi': edi}.get(src)
        if val is not None:
            olaylar.append(dict(insn=insn, eip=eip, tip='ILERLE', hedef=hedef,
                                miktar=val, src=src))

print(f"olaylar: {len(olaylar)} · {Counter(o['tip'] for o in olaylar)}")

# adımlar
adimlar = []
cur = None
for o in olaylar:
    t = o['tip']
    if t == 'ANAHTAR8':
        if cur:
            adimlar.append(cur)
        cur = dict(insn_bayt=o['insn'], dec_bayt=o['cozumlu'])
    elif cur is None:
        continue
    elif t == 'SLOT':
        cur.setdefault('slot_yaz', []).append((o['indeks'], o['deger']))
    elif t == 'ANAHTAR32':
        cur['dec_dword'] = o['cozumlu']
        cur['insn_dword'] = o['insn']
    elif t == 'ILERLE':
        cur['ilerleme'] = (o['hedef'], o['miktar'])
        adimlar.append(cur)
        cur = None
if cur:
    adimlar.append(cur)
print(f"adım: {len(adimlar)}")

# --- slot analizi (düzeltilmiş indeks) ---
idx = [(s[0], s[1]) for a in adimlar for s in a.get('slot_yaz', [])]
kucuk = [(i, v) for i, v in idx if i % 4 == 0 and i < 64]
print(f"slot-yazım: {len(idx)} · 16-slot alanına: {len(kucuk)}")
slot_prof = defaultdict(list)
for i, v in kucuk:
    slot_prof[i // 4].append(v)
print('=== DÜZELTİLMİŞ SLOT ROLLERİ (16 slot) ===')
for slot in sorted(slot_prof):
    c = Counter(slot_prof[slot])
    print(f"  slot {slot:>2}: {len(slot_prof[slot]):>3} yazım · " +
          ' · '.join(f"0x{v:x}×{n}" for v, n in c.most_common(4)))

# büyük indeksliler ne? (gerçek yığın-yazımı mı)
buyuk = [(i, v) for i, v in idx if not (i % 4 == 0 and i < 64)]
print(f"\n16-slot dışı yazım: {len(buyuk)}" + (" (YOK — V409 EAX-indeks hatası tamamen düzeltildi)" if not buyuk else ""))

# --- akış-çift haritası (tetiklerden) ---
t = json.load(open('/home/z/my-project/work/v391/v409s2_izp_tetik.json'))
tet = [(x[0], int(x[1], 16), x[2]) for x in t]
# (dword@A, byte@A+4) çiftleri
cift = []
i = 0
while i < len(tet) - 1:
    n1, a1, s1 = tet[i]
    n2, a2, s2 = tet[i+1]
    if s1 == 4 and s2 == 1 and a2 == a1 + 4 and n2 - n1 < 200:
        cift.append((n1, a1))
        i += 2
    else:
        i += 1
print(f"\nakış-çifti (dword,byte): {len(cift)}")
# alt-akış kümeleme: bitişik çiftler (A azalarak 5'er)
alt = []
if cift:
    bas = cift[0][1]
    onceki = cift[0][1]
    for n, a in cift[1:]:
        if onceki - a > 0x20:  # sıçrama → yeni alt-akış
            alt.append((bas, onceki))
            bas = a
        onceki = a
    alt.append((bas, onceki))
print(f"alt-akış sayısı: {len(alt)}")
for k, (b, s) in enumerate(alt[:50]):
    print(f"  A{k:02d}: 0x{b:08x}-0x{s:08x} ({(s-b)//5} çift)")

json.dump(dict(adimlar=adimlar, alt_akis=[[b, s] for b, s in alt]),
          open('/home/z/my-project/work/v392/v410_3a_sing_program.json', 'w'),
          default=lambda x: hex(x) if isinstance(x, int) else x)
print('\n→ work/v392/v410_3a_sing_program.json')
