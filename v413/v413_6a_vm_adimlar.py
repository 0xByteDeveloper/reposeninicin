#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-6a: K5 SABİT-DÖNGÜ İZİNDEN VM PROGRAM ADIMLARI (V409 gramer uyarlaması).
Kaynak: v413k5_tamiz.txt — 120.000 talimat tam yazmaç izi (#123.3M+).
V409 olay tipleri: XOR (fetch+çöz) · ANAHTAR_GUNCELLE (EBX) · ESI_ILERLE ·
  EBP_YAZ/OKU · SLOT_YAZ. Buradaki dialekt: ESP=akış imleci → ESP_ILERLE.
Çıktı: adım dizisi (kayıt, çözülmüş dword/bayt, slot yazımları) + istatistik.
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from collections import Counter

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))

def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
iz = []
with open(f'{W}/v413k5_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            iz.append([int(p[0])] + [int(x, 16) for x in p[1:10]])
print(f'iz: {len(iz):,}  #{iz[0][0]:,}-#{iz[-1][0]:,}')

# disasm önbelleği
onbellek = {}
def talimat(eip):
    if eip not in onbellek:
        off = va2off(eip)
        if off is None:
            onbellek[eip] = None
        else:
            try:
                onbellek[eip] = next(md.disasm(D[off:off+16], eip))
            except StopIteration:
                onbellek[eip] = None
    return onbellek[eip]

# olay çıkarımı (V409 1f uyarlaması + ESP_ILERLE)
olaylar = []
for i in range(len(iz) - 1):
    insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp = iz[i]
    t = talimat(eip)
    if not t:
        continue
    m, o = t.mnemonic, t.op_str.replace(' ', '')
    nx = iz[i + 1]
    if m == 'xor':
        if o in ('ecx,ebx', 'eax,ebx', 'edx,ebx', 'al,bl', 'cl,bl', 'dl,bl'):
            hedef = o.split(',')[0]
            eski = {'ecx': ecx, 'eax': eax, 'edx': edx,
                    'al': eax & 0xFF, 'cl': ecx & 0xFF, 'dl': edx & 0xFF}[hedef]
            yeni = {'ecx': nx[4], 'eax': nx[2], 'edx': nx[5],
                    'al': nx[2] & 0xFF, 'cl': nx[4] & 0xFF, 'dl': nx[5] & 0xFF}[hedef]
            olaylar.append(dict(insn=insn, eip=eip, tip='XOR', hedef=hedef,
                                ebx_ani=ebx, decoded=yeni))
        elif o in ('ebx,ecx', 'ebx,eax', 'ebx,edx', 'bl,al', 'bl,cl', 'bl,dl'):
            olaylar.append(dict(insn=insn, eip=eip, tip='ANAHTAR',
                                ebx_once=ebx, ebx_sonra=nx[3]))
    elif m == 'add' and o in ('esp,ecx', 'esp,eax', 'esp,edx', 'esi,ecx', 'esi,eax'):
        olaylar.append(dict(insn=insn, eip=eip, tip='IMLECLERLE',
                            imlec='esp' if o.startswith('esp') else 'esi',
                            once=esp if o.startswith('esp') else esi,
                            sonra=nx[9] if o.startswith('esp') else nx[6]))
    elif m == 'mov':
        if o.startswith('dwordptr[ebp],') or o.startswith('dwordptr[esi],') or o.startswith('dwordptr[edi],'):
            olaylar.append(dict(insn=insn, eip=eip, tip='YUVAYAZ',
                                hedef=o.split('],')[0] + ']', deger=nx[5]))
        elif o in ('edx,dwordptr[ebp]', 'eax,dwordptr[ebp]', 'ecx,dwordptr[esi]'):
            olaylar.append(dict(insn=insn, eip=eip, tip='YUVAOKU', okunan=nx[5]))

tur_say = Counter(o['tip'] for o in olaylar)
print(f'olay: {len(olaylar):,} · {dict(tur_say)}')

# adım kurulumu: bayt-XOR → dword-XOR → ... → İMLEÇ kapanışı
adimlar = []
cur = None
for o in olaylar:
    t = o['tip']
    if t == 'XOR' and o['hedef'] in ('al', 'cl', 'dl'):
        if cur:
            adimlar.append(cur)
        cur = dict(insn_bayt=o['insn'], dec_bayt=o['decoded'], ebx_bayt=o['ebx_ani'],
                   eip_bayt=o['eip'])
    elif cur is None:
        continue
    elif t == 'XOR':
        cur['dec_dword'] = o['decoded']
        cur['insn_dword'] = o['insn']
        cur['ebx_dword'] = o['ebx_ani']
        cur['eip_dword'] = o['eip']
    elif t == 'ANAHTAR':
        cur.setdefault('anahtar_dx', []).append(o['ebx_once'] ^ o['ebx_sonra'])
    elif t == 'IMLECLERLE':
        cur['imlec'] = o['imlec']
        cur['imlec_sonra'] = o['sonra']
        adimlar.append(cur)
        cur = None
    elif t == 'YUVAYAZ':
        cur.setdefault('yuva_yaz', []).append((o['hedef'], o['deger']))
    elif t == 'YUVAOKU':
        cur.setdefault('yuva_oku', []).append(o['okunan'])
if cur:
    adimlar.append(cur)
print(f'adım: {len(adimlar):,}')

# adım istatistikleri
dec_baytlar = Counter(a.get('dec_bayt') for a in adimlar if 'dec_bayt' in a)
print('\ndec_bayt dağılımı (top 12):', dec_baytlar.most_common(12))
dwordlu = sum(1 for a in adimlar if 'dec_dword' in a)
print(f"dword'lu adim: {dwordlu}/{len(adimlar)}")

# ilk 20 adım
print('\nİLK 20 ADIM:')
for a in adimlar[:20]:
    db = a.get('dec_bayt')
    dd = a.get('dec_dword')
    print(f"  #{a['insn_bayt']:,} bayt=0x{db:02x}"
          + (f" dword=0x{dd & 0xFFFFFFFF:08x}" if dd is not None else '')
          + (f" imlec→0x{a.get('imlec_sonra', 0):08x}" if 'imlec_sonra' in a else ''))

json.dump([{k: (v if not isinstance(v, list) else
                [(x if isinstance(x, (int, str)) else hex(x)) for x in v])
            for k, v in a.items()} for a in adimlar[:50000]],
          open(f'{W}/v413_6a_vm_adimlar.json', 'w'))
print('\nyazıldı: v413_6a_vm_adimlar.json (ilk 50k adım)')
