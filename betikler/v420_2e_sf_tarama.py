#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-2e: BSF/BSR → SF-OKUYUCU pin taraması (motor #11'in SF bacağının
iz-doğrulaması için). V420-2a'nın PF tarayıcısının SF varyantı:
bsf/bsr sonrası ilk bayrak-okuyucu sets/setns/js/jns/cmovs/cmovns ise
SF'yi izden çıkar, 'SF = kaynak-MSB (genişlik-bazlı)' hipotezini sına.
"""
import sys
from array import array

sys.path.insert(0, '/home/z/my-project/scripts')
import capstone
import struct

W = '/home/z/my-project/work/v393'
IMG_YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000

img = open(IMG_YOL, 'rb').read()
e = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e+6:e+8])[0]
opts = struct.unpack('<H', img[e+20:e+22])[0]
so = e + 24 + opts
SEC = []
for i in range(nsec):
    s = img[so+40*i:so+40*i+40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24])
    SEC.append((va, vs, ra, rs))


def img_read(adres, n):
    rva = adres - BASE
    for va, vs, ra, rs in SEC:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if 0 <= d and d + n <= rs:
                return img[ra+d:ra+d+n]
    return None


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False

INSN = array('L'); EIP = array('L'); OFS = array('L')
with open(f'{W}/v415t1_tamiz.txt', 'rb') as f:
    ofs = 0
    for satir in f:
        p = satir.split()
        if len(p) >= 10 and p[0].isdigit():
            INSN.append(int(p[0])); EIP.append(int(p[1], 16)); OFS.append(ofs)
        ofs += len(satir)
N = len(INSN)
print(f'iz: {N:,}')

SF_OKUYUCU = {'sets', 'setns', 'js', 'jns', 'cmovs', 'cmovns'}
PF_OKUYUCU = {'setp', 'setnp', 'jp', 'jnp', 'jpe', 'jpo', 'cmovp', 'cmovnp',
              'lahf', 'pushf', 'pushfd'}
BAYRAK_YAZAR = {
    'add', 'sub', 'adc', 'sbb', 'and', 'or', 'xor', 'cmp', 'test', 'neg',
    'inc', 'dec', 'mul', 'imul', 'div', 'idiv',
    'shl', 'sal', 'shr', 'sar', 'rol', 'ror', 'rcl', 'rcr', 'shld', 'shrd',
    'bsf', 'bsr', 'bt', 'bts', 'btr', 'btc',
    'cmpsb', 'cmpsw', 'cmpsd', 'scasb', 'scasw', 'scasd',
    'aad', 'aam', 'das', 'aaa', 'aas', 'sahf', 'popf', 'popfd',
    'xadd', 'cmpxchg', 'lar', 'lsl', 'arpl', 'verr', 'verw',
}
GUVENLI = {
    'mov', 'movzx', 'movsx', 'xchg', 'lea', 'push', 'pop', 'jmp', 'call',
    'ret', 'retf', 'leave', 'nop', 'bswap', 'cdq', 'cwde', 'cbw', 'cwd',
    'movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd', 'lodsb', 'lodsw',
    'lodsd', 'xlat', 'loop', 'loope', 'loopne', 'jecxz',
    'clc', 'stc', 'cmc', 'cld', 'std', 'not', 'rdtsc',
}
for ek in ('set', 'j', 'cmov'):
    for koca in ('a', 'ae', 'b', 'be', 'c', 'e', 'g', 'ge', 'l', 'le',
                 'na', 'nae', 'nb', 'nbe', 'nc', 'ne', 'ng', 'nge', 'nl',
                 'nle', 'no', 'ns', 'nz', 'o', 's', 'z'):
        GUVENLI.add(ek + koca)
GUVENLI |= {'pusha', 'popa', 'pushad', 'popad', 'enter', 'hlt', 'wait',
            'fwait', 'int3', 'int1', 'ud2', 'cpuid'}

uniq = sorted(set(EIP))
DEC = {}
for a in uniq:
    ham = img_read(a, 16)
    if ham is None:
        DEC[a] = (None, None, 0, 'disarida'); continue
    i_ = next(md.disasm(ham, a), None)
    if i_ is None:
        DEC[a] = (None, None, 0, 'cozulemedi'); continue
    mn = i_.mnemonic
    if mn.startswith('rep '):
        alt = mn[4:]
        if alt in ('movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd',
                   'lodsb', 'lodsw', 'lodsd'):
            mn = alt
    if mn in ('bsf', 'bsr'):
        cls = 'bsfbsr'
    elif mn in SF_OKUYUCU:
        cls = 'sfokuyucu'
    elif mn in PF_OKUYUCU:
        cls = 'pfokuyucu'
    elif mn in BAYRAK_YAZAR:
        cls = 'yazar'
    elif mn in GUVENLI:
        cls = 'guvenli'
    else:
        cls = 'bilinmeyen'
    DEC[a] = (mn, i_.op_str, i_.size, cls)


def iz_satir(i):
    with open(f'{W}/v415t1_tamiz.txt', 'rb') as f:
        f.seek(OFS[i])
        p = f.readline().split()
    return [int(x, 16) for x in p[1:10]]


REG_SIRA = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
R8_MAP = {'al': ('eax', 0), 'bl': ('ebx', 0), 'cl': ('ecx', 0), 'dl': ('edx', 0),
          'ah': ('eax', 8), 'bh': ('ebx', 8), 'ch': ('ecx', 8), 'dh': ('edx', 8)}
R16_MAP = {'ax': 'eax', 'bx': 'ebx', 'cx': 'ecx', 'dx': 'edx', 'si': 'esi',
           'di': 'edi', 'sp': 'esp', 'bp': 'ebp'}

bsf_idx = [i for i in range(N) if DEC[EIP[i]][3] == 'bsfbsr']
print(f'bsf/bsr: {len(bsf_idx):,}')
pinler = []
for i in bsf_idx:
    j = i + 1
    adim = 0
    while j < N and adim < 256:
        cls = DEC[EIP[j]][3]
        if cls == 'sfokuyucu':
            mn_y, op_y, size_y, _ = DEC[EIP[j]]
            once = iz_satir(j)
            sonra = iz_satir(j + 1) if j + 1 < N else None
            sf_go = None
            belirsiz = False
            if mn_y in ('sets', 'setns'):
                h8 = op_y.split(',')[0].strip()
                if h8 in R8_MAP and sonra is not None:
                    r32, kay = R8_MAP[h8]
                    yeni = (sonra[1 + REG_SIRA.index(r32)] >> kay) & 0xFF
                    if mn_y == 'sets':
                        sf_go = yeni if yeni in (0, 1) else None
                    else:
                        sf_go = (1 - yeni) if yeni in (0, 1) else None
                else:
                    belirsiz = True
            elif mn_y in ('js', 'jns'):
                try:
                    hedef = int(op_y, 16)
                except ValueError:
                    hedef = None
                if hedef is not None and sonra is not None:
                    alindi = sonra[0] == hedef
                    duseyi = sonra[0] == EIP[j] + size_y
                    if alindi and not duseyi:
                        sf_go = 1 if mn_y == 'js' else 0
                    elif duseyi and not alindi:
                        sf_go = 0 if mn_y == 'js' else 1
                else:
                    belirsiz = True
            elif mn_y in ('cmovs', 'cmovns'):
                parca = op_y.split(',')
                if len(parca) == 2 and sonra is not None:
                    h32 = parca[0].strip(); k32 = parca[1].strip()
                    h32_ = R16_MAP.get(h32, h32); k32_ = R16_MAP.get(k32, k32)
                    if h32_ in REG_SIRA and k32_ in REG_SIRA:
                        r_h = 1 + REG_SIRA.index(h32_)
                        r_k = 1 + REG_SIRA.index(k32_)
                        if sonra[r_h] != once[r_h]:
                            alindi = True
                        else:
                            belirsiz = True
                        if not belirsiz:
                            sf_go = (1 if mn_y == 'cmovs' else 0) if alindi \
                                else (0 if mn_y == 'cmovs' else 1)
                    else:
                        belirsiz = True
            # kaynak
            mn0, op0, _, _ = DEC[EIP[i]]
            parc0 = op0.split(',')
            src_op = parc0[1].strip() if len(parc0) == 2 else None
            once_b = iz_satir(i)
            src32 = None; bits = 16
            if src_op:
                if src_op in R16_MAP:
                    src32 = once_b[1 + REG_SIRA.index(R16_MAP[src_op])]; bits = 16
                elif src_op in REG_SIRA:
                    src32 = once_b[1 + REG_SIRA.index(src_op)]; bits = 32
            if not belirsiz and sf_go is not None and src32 is not None:
                hip_sf = (src32 >> (bits - 1)) & 1
                pinler.append({'insn': INSN[i], 'op': f'{mn0} {op0}',
                               'okuyucu': f'{mn_y} {op_y}',
                               'sf_gozlenen': sf_go,
                               'kaynak': hex(src32), 'bits': bits,
                               'hip_sf_kaynakMSB': hip_sf,
                               'uyum': sf_go == hip_sf})
            break
        if cls in ('yazar', 'bsfbsr', 'pfokuyucu', 'bilinmeyen', 'cozulemedi',
                   'disarida'):
            break
        j += 1; adim += 1

print(f'SF pini: {len(pinler)}')
uyum = sum(1 for p in pinler if p['uyum'])
print(f'SF = kaynak-MSB hipotezi: {uyum}/{len(pinler)} uyum')
for p in pinler[:12]:
    print(f"  #{p['insn']:,} {p['op']} | {p['okuyucu']} → SF={p['sf_gozlenen']} "
          f"(kaynak={p['kaynak']} {p['bits']}b → hip={p['hip_sf_kaynakMSB']}) "
          f"{'✓' if p['uyum'] else '✗'}")
import json
json.dump({'sf_pinler': pinler,
           'hipotez_sf_kaynakMSB': f'{uyum}/{len(pinler)}'},
          open(f'{W}/v420_2e_sf_pinler.json', 'w'), indent=1)
print(f'→ v420_2e_sf_pinler.json')
