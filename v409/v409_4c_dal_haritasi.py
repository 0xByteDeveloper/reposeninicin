#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-4c: GÖREV 4 FİNAL — v409k1 izinin AKIŞ kısmında (insn 400k-557k,
tüm 22 segment) geçiş sınıflandırması + koşullu dal envanteri.
Ayrıca CRC-gürültü EIP'leri hariç tutularak temiz SVM-ici dal haritası."""
import json
import struct
from collections import Counter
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
_cache = {}

def talimat(eip):
    if eip in _cache:
        return _cache[eip]
    off = va2off(eip)
    r = None
    if off is not None:
        try:
            insn = next(md.disasm(data[off:off+16], eip))
            r = (insn.mnemonic, insn.op_str, insn.size)
        except StopIteration:
            r = None
    _cache[eip] = r
    return r

iz = json.load(open('/home/z/my-project/work/v390/v409k1_izp_iz.json'))
kayitlar = [(int(r[0]), int(r[1], 16), *[int(x, 16) for x in r[2:]]) for r in iz
            if 400000 <= int(r[0]) <= 557000]
print(f'akış kısmı iz kaydı: {len(kayitlar)}')

gecis = Counter()
kosullu = []
dispatch = []
for i in range(len(kayitlar) - 1):
    q, w = kayitlar[i], kayitlar[i + 1]
    if w[0] != q[0] + 1:          # pencere sınırı — atla
        continue
    e1, e2 = q[1], w[1]
    t = talimat(e1)
    if not t:
        gecis['çözülemedi'] += 1
        continue
    m, o, sz = t
    dogrusal = (e1 + sz == e2)
    if m == 'jmp':
        if o.startswith(('e', 'E')):
            gecis['DISPATCH-jmp-reg'] += 1
            dispatch.append((q[0], e1, o, e2))
        else:
            gecis['jmp-imm' if not dogrusal else 'jmp-sonraki'] += 1
    elif m.startswith('j') and m != 'jmp':
        alindi = not dogrusal
        kosullu.append((q[0], e1, m, o, alindi, q[8]))
        gecis['koşullu-' + ('ALINDI' if alindi else 'düştü')] += 1
    elif m == 'ret':
        gecis['ret'] += 1
    elif m in ('call', 'loop', 'loope', 'loopne'):
        gecis[m] += 1
    elif not dogrusal:
        gecis['diger-kontrol-akışı'] += 1

print('=== GEÇİŞ DAĞILIMI (akış kısmı) ===')
for k, c in gecis.most_common():
    print(f'  {k:<22} {c}')

print(f'\n=== KOŞULLU DALLAR: {len(kosullu)} ===')
site = Counter()
for insn, eip, m, o, alindi, ebp in kosullu:
    site[(hex(eip), m, 'ALINDI' if alindi else 'düştü')] += 1
for (eip, m, durum), c in site.most_common(15):
    print(f'  {eip} {m} {durum} ×{c}')

print(f'\n=== DISPATCH (jmp reg): {len(dispatch)} ===')
opc = Counter(d[2] for d in dispatch)
print('operand dağılımı:', dict(opc))
hedef = Counter(hex(d[3]) for d in dispatch)
print('en sık dispatch hedefleri:', dict(list(hedef.most_common(8))))

# dispatch EIP benzersizliği — polimorfizm ölçümü
eipset = {hex(d[1]) for d in dispatch}
print(f'benzersiz dispatch EIP: {len(eipset)}')
json.dump(dict(gecis=dict(gecis), kosullu=[(i, hex(e), m, o, a, ep)
                                           for i, e, m, o, a, ep in kosullu],
               dispatch=[(i, hex(e), o, hex(t)) for i, e, o, t in dispatch]),
          open('/home/z/my-project/work/v390/v409_svm_dal_haritasi.json', 'w'),
          indent=1)
print('→ work/v390/v409_svm_dal_haritasi.json')
