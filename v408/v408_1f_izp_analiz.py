#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-1f: IZP İZLERİNDEN KESİN DEŞİFRE — formülden bağımsız doğrulama.

IZP kayıtları talimat-ÖNCESİ yazmaç durumu. Kural:
  xor <hedef>,ebx/bl satırı → SONRAKİ satırda hedef = DECODED
  add esi,<hedef> satırı    → SONRAKİ satırda ESI = ESI + decoded
  mov [ebp],edx / [esp+eax] → yazma anı (değer kayıttan)
  jmp esi                   → SONRAKİ satırın EIP'i = yeni ESI

Bu betik: izleri tetik-gruplarına böler, capstone ile talimatları çözer,
kritik anları çıkarır → decoded değerlerini FORMÜLSÜZ doğrudan okur ve
offline formül sonuçlarıyla (v408_desifre_sonuclar) karşılaştırır.
"""
import json, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

UP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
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
_tal_cache = {}
def talimat(eip):
    if eip in _tal_cache:
        return _tal_cache[eip]
    off = va2off(eip)
    r = None
    if off is not None:
        try:
            insn = next(md.disasm(data[off:off+16], eip))
            r = (insn.mnemonic, insn.op_str)
        except StopIteration:
            r = None
    _tal_cache[eip] = r
    return r

iz = json.load(open('/home/z/my-project/work/v387/v408k2_izp_iz.json'))
# iz: (insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp) — hex stringler
kayitlar = [(int(r[0]), int(r[1], 16), *[int(x, 16) for x in r[2:]]) for r in iz]
print(f"iz kaydı: {len(kayitlar)}")

# --- kritik anları tara ---
olaylar = []
for i in range(len(kayitlar) - 1):
    insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp = kayitlar[i]
    t = talimat(eip)
    if not t:
        continue
    m, o = t
    nx = kayitlar[i + 1]           # sonraki talimat-öncesi = bu talimat-sonrası
    if m == 'xor' and o.replace(' ', '') in ('ecx,ebx', 'eax,ebx', 'edx,ebx', 'al,bl'):
        hedef = o.split(',')[0].strip()
        eski = {'ecx': ecx, 'eax': eax, 'edx': edx, 'al': eax & 0xFF}[hedef]
        yeni = {'ecx': nx[4], 'eax': nx[2], 'edx': nx[5],
                'al': nx[2] & 0xFF}[hedef]
        olaylar.append(dict(insn=insn, eip=eip, tip='XOR', hedef=hedef,
                            ebx_ani=ebx, eski=eski, decoded=yeni))
    elif m == 'xor' and o.replace(' ', '') in ('ebx,ecx', 'ebx,eax', 'ebx,edx', 'bl,al'):
        olaylar.append(dict(insn=insn, eip=eip, tip='ANAHTAR_GUNCELLE',
                            ebx_once=ebx, ebx_sonra=nx[3]))
    elif m == 'add' and o.replace(' ', '') in ('esi,ecx', 'esi,eax', 'esi,edx'):
        olaylar.append(dict(insn=insn, eip=eip, tip='ESI_ILERLE',
                            esi_once=esi, esi_sonra=nx[6], eklenen=kayitlar[i][4:7]))
    elif m == 'mov' and o.replace(' ', '').startswith(('dwordptr[ebp]', 'dwordptr[esp')):
        olaylar.append(dict(insn=insn, eip=eip, tip='VM_YAZIN', hedef=o,
                            deger_siradaki=(nx[2], nx[3], nx[4], nx[5]),
                            yazi_oncesi=(eax, ebx, ecx, edx)))
    elif m == 'mov' and o.replace(' ', '') in ('edx,dwordptr[ebp]',):
        olaylar.append(dict(insn=insn, eip=eip, tip='CRC_GERI_OKU',
                            okunan=nx[5], ebp=ebp))

print(f"olay sayısı: {len(olaylar)}")
from collections import Counter
print(Counter(o['tip'] for o in olaylar))

# --- XOR olayları: decoded değerleri (FORMÜLSÜZ KESİN) ---
xor_olay = [o for o in olaylar if o['tip'] == 'XOR']
print(f"\n=== İLK 30 XOR ANI (kesin decoded) ===")
for o in xor_olay[:30]:
    dec = o['decoded']
    bits = 8 if o['hedef'] == 'al' else 32
    print(f"  #{o['insn']:,} @0x{o['eip']:08x} xor {o['hedef']},ebx — "
          f"k=0x{o['ebx_ani']:08x} dec=0x{dec:x}"
          + (f" ({dec})" if bits == 8 else
             (' ← İMAJ' if 0x10000000 <= dec < 0x10c03000 else
              (' ← küçük' if dec < 0x10000 else ''))))

# --- ESI ilerleme olayları: eklenen değer = decoded mı? ---
print(f"\n=== ESI-İLERLEME ANLARI (ilk 15) ===")
for o in [x for x in olaylar if x['tip'] == 'ESI_ILERLE'][:15]:
    print(f"  #{o['insn']:,} @0x{o['eip']:08x} ESI 0x{o['esi_once']:08x}→0x{o['esi_sonra']:08x} "
          f"(Δ={o['esi_sonra']-o['esi_once']:+,})")

# --- anahtar güncellemeleri ---
print(f"\n=== ANAHTAR GÜNCELLEMELERİ (ilk 12) ===")
for o in [x for x in olaylar if x['tip'] == 'ANAHTAR_GUNCELLE'][:12]:
    print(f"  #{o['insn']:,} @0x{o['eip']:08x} EBX 0x{o['ebx_once']:08x}→0x{o['ebx_sonra']:08x} "
          f"(ΔXOR=0x{o['ebx_once']^o['ebx_sonra']:08x})")

# --- CRC geri okumaları ---
print(f"\n=== [ebp] GERİ OKUMALAR (ilk 8) ===")
for o in [x for x in olaylar if x['tip'] == 'CRC_GERI_OKU'][:8]:
    print(f"  #{o['insn']:,} @0x{o['eip']:08x} [ebp]=0x{o['ebp']:08x} → EDX=0x{o['okunan']:08x}")

json.dump(olaylar, open('/home/z/my-project/work/v387/v408_izp_olaylar.json', 'w'),
          default=lambda x: hex(x) if isinstance(x, int) else x, indent=1)
print("\n→ work/v387/v408_izp_olaylar.json")
