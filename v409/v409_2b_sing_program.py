#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-2b: SING SVM PROGRAM REKONSTRÜKSİYONU (Görev 2 — ana motor).

Genelleştirilmiş olay çıkarıcı (her iki DLL için ortak şema):
  xor <reg32>,ebx|bl      → XOR (decoded = sonraki satır değeri)
  xor ebx|bl,<reg>        → ANAHTAR_GUNCELLE
  add esi,<reg>           → ESI_ILERLE
  mov [ebp],<reg>         → EBP_YAZ
  mov <reg>,[ebp]         → EBP_OKU
  mov [esp+reg],<reg>     → SLOT_YAZ (slot = indeks_reg/4)
SING izi: work/v391/v409s2_izp_iz.json (503k kayıt, insn 150k-1.47M).
"""
import json
import struct
import re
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

REG32 = {'eax': 2, 'ebx': 3, 'ecx': 4, 'edx': 5, 'esi': 6, 'edi': 7,
         'ebp': 8, 'esp': 9}

iz = json.load(open('/home/z/my-project/work/v391/v409s2_izp_iz.json'))
kayitlar = [(int(r[0]), int(r[1], 16), *[int(x, 16) for x in r[2:]]) for r in iz]
print(f"SING iz: {len(kayitlar)} · insn {kayitlar[0][0]:,}-{kayitlar[-1][0]:,}")

olaylar = []
for i in range(len(kayitlar) - 1):
    insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp = kayitlar[i]
    t = talimat(eip)
    if not t:
        continue
    m, o = t
    osz = o.replace(' ', '')
    nx = kayitlar[i + 1]
    parca = [p.strip() for p in o.split(',')]
    if m == 'xor' and len(parca) == 2:
        h, k = parca[0], parca[1]
        if k in ('ebx', 'bl') and (h in REG32 or h in ('al', 'ah', 'cl', 'dl')):
            gen = 'eax' if h == 'al' else ('ecx' if h == 'cl' else
                    ('edx' if h == 'dl' else h))
            eski = kayitlar[i][REG32[gen]] if gen in REG32 else \
                   kayitlar[i][2] & 0xFF
            yeni = nx[REG32[gen]] if gen in REG32 else nx[2] & 0xFF
            olaylar.append(dict(insn=insn, eip=eip, tip='XOR', hedef=h,
                                ebx_ani=ebx, eski=eski, decoded=yeni))
        elif h in ('ebx', 'bl') and (k in REG32 or k in ('al', 'cl', 'dl')):
            olaylar.append(dict(insn=insn, eip=eip, tip='ANAHTAR_GUNCELLE',
                                ebx_once=ebx, ebx_sonra=nx[3]))
    elif m == 'add' and len(parca) == 2 and parca[0] == 'esi' \
            and parca[1] in REG32:
        olaylar.append(dict(insn=insn, eip=eip, tip='ESI_ILERLE',
                            esi_once=esi, esi_sonra=nx[6]))
    elif m == 'mov' and len(parca) == 2:
        h, k = parca[0], parca[1]
        if h == 'dword ptr [ebp]' and k in REG32:
            olaylar.append(dict(insn=insn, eip=eip, tip='EBP_YAZ', ebp=ebp,
                                deger=nx[REG32[k]]))
        elif k == 'dword ptr [ebp]' and h in REG32:
            olaylar.append(dict(insn=insn, eip=eip, tip='EBP_OKU', ebp=ebp,
                                okunan=nx[REG32[h]]))
        elif h.startswith('dword ptr [esp') and k in REG32:
            olaylar.append(dict(insn=insn, eip=eip, tip='SLOT_YAZ',
                                hedef=o, eax=nx[2], deger=nx[REG32[k]]))

print(f"olay: {len(olaylar)} · {Counter(o['tip'] for o in olaylar)}")

# adımlar: bayt-XOR (8-bit hedef) → ... → ESI_ILERLE kapanışı
adimlar = []
cur = None
for o in olaylar:
    t = o['tip']
    if t == 'XOR' and o['hedef'] in ('al', 'cl', 'dl'):
        if cur:
            adimlar.append(cur)
        cur = dict(insn_bayt=o['insn'], dec_bayt=o['decoded'],
                   ebx_bayt=o['ebx_ani'])
    elif cur is None:
        continue
    elif t == 'XOR':
        cur['dec_dword'] = o['decoded']
        cur['insn_dword'] = o['insn']
    elif t == 'ANAHTAR_GUNCELLE':
        cur.setdefault('anahtar_dx', []).append(o['ebx_once'] ^ o['ebx_sonra'])
    elif t == 'ESI_ILERLE':
        cur['esi_delta'] = (o['esi_sonra'] - o['esi_once']) & 0xFFFFFFFF
        cur['esi_yeni'] = o['esi_sonra']
        adimlar.append(cur)
        cur = None
    elif t == 'EBP_YAZ':
        cur.setdefault('ebp_yaz', []).append((o['ebp'], o['deger']))
    elif t == 'EBP_OKU':
        cur.setdefault('ebp_oku', []).append((o['ebp'], o['okunan']))
    elif t == 'SLOT_YAZ':
        cur.setdefault('slot_yaz', []).append((o['eax'], o['deger']))
if cur:
    adimlar.append(cur)
print(f"rekonstrükte adım: {len(adimlar)}")

# slot yazımları
slot_profili = defaultdict(list)
for a in adimlar:
    for eax, deger in a.get('slot_yaz', []):
        if eax % 4 == 0 and eax < 64:
            slot_profili[eax // 4].append(deger)
print('\n=== SING SLOT ROL TABLOSU ===')
for slot in sorted(slot_profili):
    vs = slot_profili[slot]
    c = Counter(vs)
    prof = []
    for v, n in c.most_common(4):
        etiket = ('İMAJ' if 0x10000000 <= v < 0x10c03000 else
                  ('YIĞIN' if 0x2f0000 <= v < 0x300000 else
                   ('küçük' if v < 0x10000 else 'değer')))
        prof.append(f"0x{v:x}×{n}({etiket})")
    print(f"  slot {slot:>2}: {len(vs):>3} yazım · {' · '.join(prof[:4])}")

# EBP çerçevesi
ebp_yaz = [(a['insn_bayt'], pos, deger) for a in adimlar
           for pos, deger in a.get('ebp_yaz', [])]
poz = defaultdict(list)
for insn, pos, deger in ebp_yaz:
    poz[pos].append((insn, deger))
print(f'\n=== SING EBP ÇERÇEVESİ ({len(poz)} konum, {len(ebp_yaz)} yazım) ===')
for pos in sorted(poz):
    vs = poz[pos]
    ornek = ' · '.join(f"0x{d:x}@#{i:,}" for i, d in vs[:3])
    print(f"  [0x{pos:08x}] ×{len(vs)}: {ornek}")

# akış segmentleri (adımları insn aralığına göre ayır — 2k+ insn boşluk = yeni)
segmentler = []
for a in adimlar:
    if segmentler and a['insn_bayt'] - segmentler[-1]['son_insn'] < 3000:
        segmentler[-1]['adimlar'].append(a)
        segmentler[-1]['son_insn'] = a['insn_bayt']
    else:
        segmentler.append(dict(ilk_insn=a['insn_bayt'], son_insn=a['insn_bayt'],
                               adimlar=[a]))
print(f'\n=== SING SEGMENTLERİ ({len(segmentler)}) ===')
for s in segmentler:
    n = len(s['adimlar'])
    slotlar = Counter()
    for a in s['adimlar']:
        for eax, dv in a.get('slot_yaz', []):
            if eax % 4 == 0 and eax < 64:
                slotlar[eax // 4] += 1
    print(f"  #{s['ilk_insn']:>9,}-#{s['son_insn']:>9,} adım={n:>4} "
          f"slot-yazım={sum(slotlar.values()):>4}")

json.dump(dict(adimlar=adimlar, ebp_yaz=ebp_yaz),
          open('/home/z/my-project/work/v391/v409_sing_svm_program.json', 'w'),
          default=lambda x: hex(x) if isinstance(x, int) else x)
print('\n→ work/v391/v409_sing_svm_program.json')
