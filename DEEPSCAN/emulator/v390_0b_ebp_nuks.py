#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V390-1 keşif: ardışık dispatch olayları arasındaki EBP ilerlemesi.
Akış haritasındaki (1096 olay) her ardışık çift için ring'den gerçek yolu çıkar:
  - add ebp,R (δ-katkısı) · add ebp,imm / lea ebp,[ebp±imm] (sabitler)
  - mov ebp / xchg ebp / sub ebp / inc-dec ebp (yazar sınıflaması)
  - kuyruk (jmp ebp / push ebp;ret) + İNİŞ ADRESİ (ring'deki sonraki eip)
  - nüks: ebp@xor_{n+1} == ebp@xor_n + δ_n + K_n ?
"""
import json, re
from collections import Counter

WORK = '/home/z/my-project/work'
KAYIT = re.compile(r'^#(\d+) 0x([0-9a-f]+): (.*)$')
M32 = 0xFFFFFFFF

satir = []
for line in open(f'{WORK}/v378/v378m_olay_ring.txt'):
    m = KAYIT.match(line.strip())
    if m:
        satir.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
idx = {s[0]: i for i, s in enumerate(satir)}
print(f'ring: {len(satir)} insn ({satir[0][0]:,}..{satir[-1][0]:,})')

akis = json.load(open(f'{WORK}/v380/v389_failpath_akis.json'))
print(f'akış haritası: {len(akis)} olay')

EBP_YAZ = re.compile(r'^(add|sub|xor|or|and|mov|lea|xchg|inc|dec|adc|sbb)\s+ebp')
IMM_RE = re.compile(r'^(0x[0-9a-f]+|\d+)$')

sonuc = Counter()
kapanan, kapanmayan = 0, []
sabit_adresler = Counter()
kuyruk_gorulen = Counter()
inis_hedef = Counter()
sabit_ornek = []
inişler = []

for n in range(len(akis) - 1):
    A, B = akis[n], akis[n + 1]
    i0, i1 = idx.get(A['insn']), idx.get(B['insn'])
    if i0 is None or i1 is None or i1 <= i0:
        sonuc['ring-dilimi-yok'] += 1
        continue
    ebp = int(A['ebp@xor'], 16)          # xor anında EBP (add ebp,R'den ÖNCE)
    delta = int(A['delta'], 16)
    bekleyen_delta = None
    K = 0                                 # sabit katkı toplamı
    gorulen_delta_add = False
    tail_jmp = None
    # A.add_eip'i bul: xor'dan sonraki ilk add ebp,R_A
    yol = satir[i0:i1 + 1]
    for j, (insn, eip, t) in enumerate(yol):
        if not EBP_YAZ.match(t):
            # kuyruk tespiti (EBP yazmaz)
            if t == 'jmp ebp' and tail_jmp is None:
                tail_jmp = ('jmp-ebp', eip, j)
            elif t == 'push ebp':
                if j + 1 < len(yol) and yol[j + 1][2] == 'ret':
                    tail_jmp = ('push-ebp-ret', eip, j)
            continue
        mn, _, rest = t.partition(' ')
        if mn == 'add' and IMM_RE.match(rest.split(', ')[-1]):
            pass
        # sınıfla
        if t == f"add ebp, {A['R']}":
            ebp = (ebp + delta) & M32
            gorulen_delta_add = True
            continue
        if mn in ('add', 'sub') and rest.startswith('ebp, '):
            arg = rest[4:].strip()
            if IMM_RE.match(arg):
                v = int(arg, 0)
                ebp = (ebp + (v if mn == 'add' else -v)) & M32
                K += (v if mn == 'add' else -v)
                sabit_adresler[eip] += 1
                if len(sabit_ornek) < 12:
                    sabit_ornek.append((hex(eip), t, f'olay#{n}'))
                continue
            # add ebp, REG (başka R — iç içe δ)
            sonuc['add-ebp-baska-reg'] += 1
            ebp = None
            break
        if mn == 'lea' and rest.startswith('ebp, [ebp '):
            m = re.match(r'^ebp, \[ebp ([+-]) (0x[0-9a-f]+|\d+)\]$', rest)
            if m:
                v = int(m.group(2), 0) * (1 if m.group(1) == '+' else -1)
                ebp = (ebp + v) & M32
                K += v
                sabit_adresler[eip] += 1
                continue
            ebp = None
            break
        if mn in ('inc', 'dec') and rest == 'ebp':
            v = 1 if mn == 'inc' else -1
            ebp = (ebp + v) & M32
            K += v
            sabit_adresler[eip] += 1
            continue
        # mov ebp / xchg / xor ebp / ... → zincir kırılır
        sonuc[f'EBP-YAZ-{mn}'] += 1
        ebp = None
        break
    if ebp is None:
        kapanmayan.append((n, 'ebp-yazıcı-kırıldı'))
        continue
    if not gorulen_delta_add:
        sonuc['delta-add-yok'] += 1
        continue
    ebp_beklenen = ebp
    ebp_gercek = int(B['ebp@xor'], 16)
    if tail_jmp:
        kuyruk_gorulen[tail_jmp[0]] += 1
        # iniş adresi: kuyruktan sonraki ilk ring satırı
        jj = i0 + tail_jmp[2] + (2 if tail_jmp[0] == 'push-ebp-ret' else 1)
        if tail_jmp[0] == 'push-ebp-ret':
            jj = i0 + tail_jmp[2] + 2
        if jj < len(satir):
            iniş = satir[jj][1]
            inişler.append((n, hex(iniş), hex(ebp_beklenen), hex(ebp_gercek),
                            B['load_eip'], B['site']))
            inis_hedef[iniş == ebp_beklenen] += 1
    if ebp_beklenen == ebp_gercek:
        kapanan += 1
    else:
        if len(kapanmayan) < 10:
            kapanmayan.append((n, f'ebp {ebp_beklenen:08x} != {ebp_gercek:08x} '
                                  f'(K={K:+d}, δ={delta:+d})'))

print(f'\nNÜKS KAPANAN: {kapanan}/{len(akis)-1} ardışık çift')
print('sayaçlar:', dict(sonuc))
print('kuyruklar:', dict(kuyruk_gorulen))
print('iniş == ebp@kuyruk?', dict(inis_hedef))
print('sabit adres sayıları:', sabit_adresler.most_common(10))
print('sabit örnekler:', sabit_ornek[:6])
print('\nkapanmayan örnekler:')
for k in kapanmayan[:8]:
    print('  ', k)
print('\niniş örnekleri (iniş, ebp@kuyruk, sonraki load, sonraki site):')
for r in inişler[:6]:
    print('  olay#%d iniş=%s ebp@kuyruk=%s ebp@sonraki=%s load=%s %s' % r)
json.dump({'inis': [[r[0], r[1], r[2], r[3], r[4], r[5]] for r in inişler]},
          open(f'{WORK}/v380/v390_0b_inis.json', 'w'))
