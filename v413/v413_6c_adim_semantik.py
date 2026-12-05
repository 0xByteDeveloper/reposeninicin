#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-6c: VM ADIM DİZİSİNİN SEMANTİK ANALİZİ — hüküm karşılaştırması avı.
Sorular:
  S1 dec_dword popülasyonu: kaçtı görüntü-adresi (geçiş) / sabit / diğer?
  S2 slot-yazım değerleri: biriktirici (ADD) deseni var mı?
  S3 YUVAYAZ/OKU değer zincirleri: M2/M3-ADD ailesi ([s+4]=[s]+[s+4]) izi?
  S4 adım dizisi ile akış-A kayıt konumları birebir mi (kayıt↔adım bağlama)?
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

onbellek = {}
def talimat(eip):
    if eip not in onbellek:
        off = va2off(eip)
        onbellek[eip] = next(md.disasm(D[off:off+16], eip), None) if off else None
    return onbellek[eip]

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
    elif m == 'add' and o in ('esp,ecx', 'esp,eax', 'esp,edx'):
        olaylar.append(dict(insn=insn, eip=eip, tip='IMLEC', once=esp, sonra=nx[9]))
    elif m == 'add' and o in ('esi,ecx', 'esi,eax', 'esi,edx'):
        olaylar.append(dict(insn=insn, eip=eip, tip='IMLEC', once=esi, sonra=nx[6]))
    elif m == 'mov':
        if o.startswith('dwordptr[') and '],' in o:
            hedef = o.split('],')[0] + ']'
            olaylar.append(dict(insn=insn, eip=eip, tip='YUVAYAZ', hedef=hedef,
                                deger=nx[5], esp=esp, esi=esi, edi=edi, ebp=ebp))

adimlar = []
cur = None
for o in olaylar:
    t = o['tip']
    if t == 'XOR' and o['hedef'] in ('al', 'cl', 'dl'):
        if cur:
            adimlar.append(cur)
        cur = dict(insn=o['insn'], dec_bayt=o['decoded'], ebx=o['ebx_ani'])
    elif cur is None:
        continue
    elif t == 'XOR':
        cur['dec_dword'] = o['decoded']
    elif t == 'ANAHTAR':
        cur.setdefault('adx', []).append(o['ebx_once'] ^ o['ebx_sonra'])
    elif t == 'IMLEC':
        adimlar.append(cur)
        cur = None
    elif t == 'YUVAYAZ':
        cur.setdefault('yaz', []).append((o['hedef'], o['deger']))
if cur:
    adimlar.append(cur)
print(f'adım: {len(adimlar):,}')

# S1: dec_dword popülasyonu
IMG_SON = BASE + 0xc100000
img_adres = [a for a in adimlar if 'dec_dword' in a and BASE <= a['dec_dword'] < IMG_SON]
print(f"\nS1 — dec_dword'lu adım: {sum(1 for a in adimlar if 'dec_dword' in a):,}")
print(f'  görüntü-adresi (geçiş): {len(img_adres):,}')
img_sayfa = Counter((a["dec_dword"] >> 12) << 12 for a in img_adres)
print('  geçiş hedef sayfaları:', {hex(k): v for k, v in img_sayfa.most_common(8)})
diger = [a['dec_dword'] for a in adimlar if 'dec_dword' in a
         and not (BASE <= a['dec_dword'] < IMG_SON)]
print(f'  görüntü-dışı dword: {len(diger):,} · en sık:',
      Counter(diger).most_common(8))

# S2/S3: yazım değerleri + biriktirici
yaz_degerler = []
for a in adimlar:
    for h, v in a.get('yaz', []):
        yaz_degerler.append((a['insn'], h, v))
print(f'\nS2 — adım-içi yazım: {len(yaz_degerler):,}')
print('  hedef dağılımı:', Counter(h for _, h, _ in yaz_degerler).most_common(8))

# M2/M3-ADD ailesi: [slot+4] = [slot] + [slot+4] — izdeki gerçek ADD talimatları!
# (yazmaç-bazlı: add [mem],reg / add reg,[mem] formlarını ayrıca tara)
addlar = []
for i in range(len(iz) - 1):
    eip = iz[i][1]
    t = talimat(eip)
    if not t:
        continue
    if t.mnemonic == 'add' and 'ptr [' in t.op_str:
        addlar.append((iz[i][0], eip, t.op_str, iz[i][2], iz[i+1][2]))
print(f'\nS3 — bellek-ADD talimatları: {len(addlar)}')
for a in addlar[:15]:
    print(f'  #{a[0]:,} 0x{a[1]:08x}: add {a[2]}  EAX {a[3]:#x}→{a[4]:#x}')

# S4: adım insn'leri ile oku_pencere (akış-A okumaları) bağlama
oku = json.load(open(f'{W}/v413k5_oku_pencere.json'))
print(f"\nS4 — oku_pencere: {len(oku):,} (akış-A) · ilk: {oku[0]}")
# adım insn'leri civarındaki akış okumaları
ilk_adimlar = adimlar[:200]
for a in ilk_adimlar[:10]:
    civar = [r for r in oku if a['insn'] - 50 <= r[0] <= a['insn'] + 120]
    if civar:
        r = civar[0]
        print(f"  adım #{a['insn']:,}: akış okuma #{r[0]:,} @0x{int(r[1],16):08x} "
              f"(ofset {int(r[1],16)-0x10702d40:+d}) boyut {r[2]}")

json.dump([{k: v for k, v in a.items()} for a in adimlar[:20000]],
          open(f'{W}/v413_6c_adimlar_semantik.json', 'w'), default=str)
print('\nyazıldı: v413_6c_adimlar_semantik.json')
