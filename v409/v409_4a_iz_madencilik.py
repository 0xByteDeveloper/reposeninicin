#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-4a: V408k2 İZ-ARŞİVİ DERİN MADENCİLİĞİ (Görev 4).

7.654 iz kaydındaki olay türlerinin tam envanteri:
  (1) EIP geçiş sınıflandırması — dispatch (jmp reg) / koşullu dal (taken/not)
      / call / ret / doğrusal;
  (2) her talimatın YAZMAÇ ETKİSİ iz deltalarıyla ÇAPRAZ DOĞRULAMASI
      (statik bayt = çalışma-anı bayt kanıtı — öngörü-doğrula);
  (3) CMP/TEST + izleyen koşullu dal çiftleri — SVM içi verdict dallanmaları;
  (4) talimat-mnemnonik dağılımı + zincir yapıları.

İz formatı: [insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp] (talimat-öncesi).
"""
import json
import struct
from collections import Counter, defaultdict
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000

# PE: bölüm tablosu → dosya-ofset dönüşümü
d = open(DLL, 'rb').read()
e_lfanew = struct.unpack_from('<I', d, 0x3c)[0]
nsec = struct.unpack_from('<H', d, e_lfanew + 6)[0]
opt_sz = struct.unpack_from('<H', d, e_lfanew + 20)[0]
secs = []
off = e_lfanew + 24 + opt_sz
for i in range(nsec):
    nm = d[off:off+8].rstrip(b'\0').decode('latin1')
    vsz, va, rsz, ro = struct.unpack_from('<IIII', d, off + 8)
    secs.append((nm, va, max(vsz, rsz), ro, rsz))
    off += 40

def bayt(a, n=16):
    r = a - BASE
    for nm, va, sz, ro, rsz in secs:
        if va <= r < va + sz:
            o = ro + (r - va)
            return d[o:o+n] if o < len(d) else b''
    return b''

md = Cs(CS_ARCH_X86, CS_MODE_32)
iz = json.load(open('/home/z/my-project/work/v387/v408k2_izp_iz.json'))

def R(x):
    return int(x, 16) if isinstance(x, str) else x

REGS = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp']

# --- (1) EIP geçiş sınıflandırma ---
gondermeler = []          # (insn, eip, sonraki_eip, tur)
kosullu = []              # (insn, eip, mnemonic, hedef, alindi_mi)
for i in range(len(iz) - 1):
    q, w = iz[i], iz[i + 1]
    e1, e2 = R(q[1]), R(w[1])
    if e2 == e1:            # aynı EIP tekrar — iz kaydı ön-talimat, atla
        continue
    insn1 = q[0]
    byt = bayt(e1)
    if not byt:
        gondermeler.append((insn1, hex(e1), hex(e2), 'kod-dışı', ''))
        continue
    ins = next(md.disasm(byt, e1), None)
    if ins is None:
        gondermeler.append((insn1, hex(e1), hex(e2), 'çözülemedi', ''))
        continue
    m = ins.mnemonic
    uzunluk_ile = (e1 + ins.size == e2)
    if m == 'jmp':
        if ins.op_str.startswith(('e', 'E')):      # jmp reg — DISPATCH
            gondermeler.append((insn1, hex(e1), hex(e2), 'DISPATCH', ins.op_str))
        elif not uzunluk_ile:
            gondermeler.append((insn1, hex(e1), hex(e2), 'jmp-imm', ins.op_str))
    elif m.startswith('j') and m != 'jmp':          # koşullu
        alindi = not uzunluk_ile
        kosullu.append((insn1, hex(e1), m, ins.op_str, alindi))
        gondermeler.append((insn1, hex(e1), hex(e2),
                            'koşullu-ALINDI' if alindi else 'koşullu-düştü', m))
    elif m in ('call', 'ret', 'loop', 'loope', 'loopne'):
        gondermeler.append((insn1, hex(e1), hex(e2), m, ins.op_str))
    elif not uzunluk_ile:
        gondermeler.append((insn1, hex(e1), hex(e2), 'kesinti', m))

turc = Counter(g[3] for g in gondermeler)
print('=== EIP GEÇİŞ DAĞILIMI ===')
for t, c in turc.most_common():
    print(f'  {t:<16} {c}')

# --- (2) yazmaç-etkisi çapraz doğrulaması ---
# her kayıtta talimatı çöz; sonraki kayıtla yazmaç farkı → etki sınıfı
dogrulama = Counter()
ornek_uyusmaz = []
for i in range(len(iz) - 1):
    q, w = iz[i], iz[i + 1]
    e1 = R(q[1])
    if w[0] != q[0] + 1:      # kesintisiz değil (pencere sınırı) — atla
        continue
    byt = bayt(e1)
    ins = next(md.disasm(byt, e1), None) if byt else None
    if ins is None:
        dogrulama['çözülemedi'] += 1
        continue
    m, ops = ins.mnemonic, ins.op_str
    once = dict(zip(REGS, [R(x) for x in q[2:10]]))
    sonra = dict(zip(REGS, [R(x) for x in w[2:10]]))
    degisen = {k for k in REGS if once[k] != sonra[k]}
    m32 = (0xFFFFFFFF)
    # basit etki modeli
    beklenen = set()
    if m == 'mov':
        hedef = ops.split(',')[0].strip()
        if hedef in REGS:
            beklenen.add(hedef)
    elif m in ('xor', 'add', 'sub', 'and', 'or', 'adc', 'sbb', 'lea'):
        hedef = ops.split(',')[0].strip()
        if hedef in REGS:
            beklenen.add(hedef)
    elif m in ('not', 'neg', 'inc', 'dec', 'bswap'):
        if ops.strip() in REGS:
            beklenen.add(ops.strip())
    elif m in ('rol', 'ror', 'shl', 'shr', 'sar'):
        hedef = ops.split(',')[0].strip()
        if hedef in REGS:
            beklenen.add(hedef)
    elif m in ('cmp', 'test', 'push', 'nop', 'jmp', 'leave'):
        if m == 'push':
            beklenen.add('esp')
        if m == 'leave':
            beklenen |= {'esp', 'ebp'}
    elif m == 'pop':
        beklenen |= {'esp', ops.strip()}
    elif m.startswith('j') or m in ('call', 'ret'):
        if m in ('call', 'ret'):
            beklenen.add('esp')
    if degisen == beklenen or not beklenen:
        dogrulama['TUTARLI' if beklenen else 'etkisiz-tutarlı'] += 1
    else:
        dogrulama['UYUŞMAZ'] += 1
        if len(ornek_uyusmaz) < 15:
            ornek_uyusmaz.append((q[0], hex(e1), m, ops, sorted(degisen),
                                  sorted(beklenen)))

print('\n=== YAZMAÇ-ETKİSİ ÇAPRAZ DOĞRULAMA (statik=canlı kanıtı) ===')
for t, c in dogrulama.most_common():
    print(f'  {t:<18} {c}')
for o in ornek_uyusmaz[:10]:
    print('  UYUŞMAZ örnek:', o)

# --- (3) CMP/TEST + koşullu dal çiftleri ---
cmp_nokta = Counter()
for k in kosullu:
    cmp_nokta[(k[1], k[2])] += 1
print(f'\n=== KOŞULLU DALLAR (SVM içi karar noktaları): {len(kosullu)} ===')
for (eip, m), c in cmp_nokta.most_common(12):
    print(f'  {eip} {m} ×{c}')

# koşullu dal ALINMA oranları
al = Counter()
for k in kosullu:
    al[(k[2], k[4])] += 1
print('\nALINMA durumu:', dict(al))

# --- (4) mnemonik dağılım (izdeki tüm talimatlar) ---
mnc = Counter()
for q in iz:
    byt = bayt(R(q[1]))
    ins = next(md.disasm(byt, R(q[1])), None) if byt else None
    mnc[ins.mnemonic if ins else '???'] += 1
print('\n=== MNEMONİK DAĞILIMI (ilk 20) ===')
for m, c in mnc.most_common(20):
    print(f'  {m:<10} {c}')

# kaydet
json.dump({
    'gondermeler': gondermeler,
    'kosullu': kosullu,
    'dogrulama': dict(dogrulama),
    'mnemonik': dict(mnc),
}, open('/home/z/my-project/work/v390/v409_iz_madencilik.json', 'w'), indent=1)
print('\n→ work/v390/v409_iz_madencilik.json')
