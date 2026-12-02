#!/usr/bin/env python3
"""V379 Görev 2b: BYTECODE FAZI v2 — yüklenen DEĞERLERİ kdf_reads'ten enjekte et.
İki akış: EDI (dword) + ESI (bayt) — aynı bölge 0x10b87ed3+, dönüşümlü [dword][bayt].
Değerler v378a kdf_reads'ten (flip ÖNCESİ = doğal).
Kanıt: 214 dword+bayt adımının k-zinciri birebir → motor faz-bağımsız."""
import re, json, struct
from collections import Counter

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
RIDX = {n: i for i, (n, a, t) in enumerate(ring)}

kr = json.load(open(f'{WORK}/v378/v378a_kdf_reads.json'))
kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
bc = [r for r in kl if 128_049_000 <= r[0] <= 128_056_230 and 0x10b87000 <= r[3] <= 0x10b90000]
print(f"bytecode fazı yazarları: {len(bc)}")

# her yazar için: kendisinden önceki SON kdf okuması (önceki yazardan sonra) = D
kr_sorted = sorted(kr, key=lambda r: r[0])
def d_bul(yazar_insn, onceki_insn):
    adaylar = [r for r in kr_sorted if onceki_insn < r[0] <= yazar_insn]
    return adaylar[-1] if adaylar else None

REGS = {'eax','ebx','ecx','edx','esi','edi','ebp','esp'}
ALT = {'al':('eax',0,8),'ah':('eax',8,8),'ax':('eax',0,16),
       'bl':('ebx',0,8),'bh':('ebx',8,8),'bx':('ebx',0,16),
       'cl':('ecx',0,8),'ch':('ecx',8,8),'cx':('ecx',0,16),
       'dl':('edx',0,8),'dh':('edx',8,8),'dx':('edx',0,16),
       'si':('esi',0,16),'di':('edi',0,16),'bp':('ebp',0,16),'sp':('esp',0,16)}

def parcala(t):
    mm = re.match(r'(\w+)\s+(.*)', t)
    if not mm: return None, None
    return mm.group(1), mm.group(2).replace(' ', '')

def get_reg(R, ad):
    if ad in REGS: return R[ad]
    tam, sh, n = ALT[ad]
    return (R[tam] >> sh) & ((1 << n) - 1)

def set_reg(R, ad, val):
    if ad in REGS: R[ad] = val & M32; return
    tam, sh, n = ALT[ad]
    mask = ((1 << n) - 1) << sh
    R[tam] = (R[tam] & ~mask & M32) | ((val & ((1 << n) - 1)) << sh)

DESTEK = ('mov','movzx','movsx','xor','add','sub','and','or','not','neg','inc','dec',
          'rol','ror','shl','shr','bswap','lea','btc','bts','btr','imul','xchg',
          'cmp','test','bt')

def esi_yazan(t):
    mn, ops = parcala(t)
    if mn is None: return False
    par = ops.split(',') if ops else []
    if not par: return False
    if mn in ('cmp','test','bt','push','pop','jmp','call','ret'): return False
    return par[0] in ('esi','si','edi','di')

def birlesik_dilim(yazar_idx, hedef_reg, derinlik=120):
    zincir = []; j = yazar_idx - 1
    for _ in range(derinlik):
        if j < 0: return None
        n, a, t = ring[j]
        mn, ops = parcala(t)
        if mn is None or ops == '': j -= 1; continue
        par = ops.split(',')
        yazan = par[0] == hedef_reg or (par[0] in ALT and ALT[par[0]][0] == hedef_reg)
        if yazan:
            if mn in ('mov','movzx','movsx') and len(par) == 2 and '[' in par[1]:
                zincir.append(t); zincir.reverse(); return zincir
            if mn in ('mov','movzx','movsx') and len(par) == 2 and (par[1] in REGS or par[1] in ALT):
                zincir.append(t); zincir.reverse(); return zincir
            if mn not in DESTEK: return None
            zincir.append(t)
            if mn in ('xor','add','sub','and','or') and len(par) == 2:
                src = par[1]
                if src == 'ebx' or src in ('bl','bh','bx'):
                    pass
                elif src in REGS and src != par[0]:
                    hedef_reg = src
                elif src in ALT and ALT[src][0] != (par[0] if par[0] in REGS else ALT[par[0]][0]):
                    hedef_reg = ALT[src][0]
            elif mn == 'xchg' and len(par) == 2 and par[1] in REGS and par[1] != par[0]:
                hedef_reg = par[1]
        j -= 1
    return None

def degerlendir(zincir, D, k):
    """Yükleme değeri DIŞARIDAN (kdf_reads); karışım için k (EBX) gerekli."""
    R = {'eax': 0, 'ebx': k, 'ecx': 0, 'edx': 0, 'esi': 0, 'edi': 0, 'ebp': 0, 'esp': 0}
    delta_reg = None
    karisim_sonrasi = False
    for t in zincir:
        if esi_yazan(t): continue
        mn, ops = parcala(t)
        if mn is None: return None
        par = ops.split(',') if ops else []
        try:
            if mn in ('mov','movzx','movsx') and len(par) == 2 and '[' in par[1]:
                set_reg(R, par[0], D)      # ENJEKTE
                delta_reg = par[0] if par[0] in REGS else ALT[par[0]][0]
            elif mn == 'mov' and len(par) == 2:
                if par[1] in REGS: v = R[par[1]]
                elif par[1] in ALT: v = get_reg(R, par[1])
                elif par[1].startswith('0x'): v = int(par[1], 16)
                else:
                    try: v = int(par[1])
                    except ValueError: return None
                set_reg(R, par[0], v)
                delta_reg = par[0] if par[0] in REGS else ALT[par[0]][0]
            elif mn in ('movzx','movsx') and len(par) == 2:
                v = R[par[1]] if par[1] in REGS else get_reg(R, par[1])
                set_reg(R, par[0], v)
                delta_reg = par[0] if par[0] in REGS else ALT[par[0]][0]
            elif mn in ('xor','add','sub','and','or') and len(par) == 2:
                d, s = par
                if s in REGS: sv = R[s]
                elif s in ALT: sv = get_reg(R, s)
                elif s.startswith('0x'): sv = int(s, 16)
                else:
                    try: sv = int(s)
                    except ValueError: return None
                if d in ALT:
                    bits = ALT[d][2]
                    dv = get_reg(R, d) & ((1<<bits)-1); sv &= (1<<bits)-1
                    if mn == 'xor': nv = dv ^ sv
                    elif mn == 'add': nv = (dv + sv) & ((1<<bits)-1)
                    elif mn == 'sub': nv = (dv - sv) & ((1<<bits)-1)
                    elif mn == 'and': nv = dv & sv
                    else: nv = dv | sv
                    set_reg(R, d, nv); delta_reg = ALT[d][0]
                else:
                    dv = R[d]
                    if mn == 'xor': R[d] = dv ^ sv
                    elif mn == 'add': R[d] = (dv + sv) & M32
                    elif mn == 'sub': R[d] = (dv - sv) & M32
                    elif mn == 'and': R[d] = dv & sv
                    else: R[d] = dv | sv
                    if d != 'ebx': delta_reg = d
            elif mn in ('rol','ror','shl','shr') and len(par) == 2:
                d, s = par
                if s == 'cl': return None
                nn = (int(s, 16) if s.startswith('0x') else int(s)) & 31
                v = R[d] if d in REGS else get_reg(R, d)
                if d in REGS:
                    if mn == 'rol': R[d] = ((v << nn) | (v >> (32-nn))) & M32 if nn else v
                    elif mn == 'ror': R[d] = ((v >> nn) | (v << (32-nn))) & M32 if nn else v
                    elif mn == 'shl': R[d] = (v << nn) & M32
                    else: R[d] = v >> nn
                    delta_reg = d
                else:
                    bits = ALT[d][2]; nn %= bits
                    if nn == 0: nv = v
                    elif mn == 'rol': nv = ((v << nn) | (v >> (bits-nn))) & ((1<<bits)-1)
                    elif mn == 'ror': nv = ((v >> nn) | (v << (bits-nn))) & ((1<<bits)-1)
                    elif mn == 'shl': nv = (v << nn) & ((1<<bits)-1)
                    else: nv = (v >> nn) & ((1<<bits)-1)
                    set_reg(R, d, nv); delta_reg = ALT[d][0]
            elif mn == 'bswap' and len(par) == 1 and par[0] in REGS:
                R[par[0]] = struct.unpack('<I', struct.pack('>I', R[par[0]]))[0]; delta_reg = par[0]
            elif mn in ('not','neg','inc','dec') and len(par) == 1:
                d = par[0]
                if d in REGS:
                    v = R[d]
                    R[d] = {'not':~v & M32,'neg':-v & M32,'inc':(v+1)&M32,'dec':(v-1)&M32}[mn]
                    delta_reg = d
                else:
                    bits = ALT[d][2]; v = get_reg(R, d)
                    nv = {'not':~v,'neg':-v,'inc':v+1,'dec':v-1}[mn] & ((1<<bits)-1)
                    set_reg(R, d, nv); delta_reg = ALT[d][0]
            elif mn == 'lea' and len(par) == 2:
                m2 = re.match(r'\[(\w+)([+-])(0x[0-9a-f]+|\d+)\]$', par[1])
                if not m2: return None
                base, isrt, disp = m2.groups()
                dv = int(disp, 16) if disp.startswith('0x') else int(disp)
                R[par[0]] = (R[base] + (dv if isrt == '+' else -dv)) & M32
                delta_reg = par[0]
            elif mn in ('btc','bts','btr') and len(par) == 2:
                d, s = par
                bit = (R[s] if s in REGS else (int(s,16) if s.startswith('0x') else int(s))) & 31
                if mn == 'btc': R[d] ^= (1 << bit)
                elif mn == 'bts': R[d] |= (1 << bit)
                else: R[d] &= (~(1<<bit)) & M32
                delta_reg = d
            elif mn == 'xchg' and len(par) == 2:
                d, s = par
                v1 = get_reg(R, d); v2 = get_reg(R, s)
                set_reg(R, d, v2); set_reg(R, s, v1)
                delta_reg = d if d in REGS else ALT[d][0]
            elif mn == 'imul' and len(par) == 2:
                d, s = par
                sv = R[s] if s in REGS else (int(s,16) if s.startswith('0x') else int(s))
                R[d] = (R[d] * sv) & M32; delta_reg = d
            elif mn in ('cmp','test','bt'):
                continue
            else:
                return None
        except (KeyError, ValueError):
            return None
    if delta_reg is None: return None
    return R[delta_reg]

site_zincir = {}
k_pred = None
istat = Counter()
hatalar = []
onceki_insn = 128_048_000
adimlar_bc = []

for rec in bc:
    insn, yazar, ebx_yeni, esi_log, ebp_log = rec
    idx = RIDX.get(insn)
    okuma = d_bul(insn, onceki_insn)
    onceki_insn = insn
    if idx is None or okuma is None:
        istat['veri-yok'] += 1; k_pred = ebx_yeni; continue
    D = okuma[2]
    yazar_t = ring[idx][2]
    mn_y, ops_y = parcala(yazar_t)
    par_y = ops_y.split(',') if ops_y else []
    if mn_y == 'mov' and par_y and par_y[0] == 'ebx':
        istat['mov-reset/kopya'] += 1; k_pred = ebx_yeni; continue
    if mn_y not in ('xor','add','sub') or len(par_y) != 2 or par_y[0] not in ('ebx','bl','bh','bx'):
        istat['destek-dışı'] += 1; k_pred = ebx_yeni; continue
    d_y, s_y = par_y
    hedef_reg = s_y if s_y in REGS else (ALT[s_y][0] if s_y in ALT else None)
    if hedef_reg is None:
        istat['imm-kaynak'] += 1; k_pred = ebx_yeni; continue
    if yazar not in site_zincir:
        site_zincir[yazar] = birlesik_dilim(idx, hedef_reg)
    zincir = site_zincir[yazar]
    if zincir is None:
        istat['dilimlenemedi'] += 1; k_pred = ebx_yeni; continue
    delta = degerlendir(zincir, D, k_pred if k_pred is not None else 0)
    if delta is None:
        istat['değerlendirilemedi'] += 1
        hatalar.append((insn, yazar, ' ; '.join(zincir[:7])[:150]))
        k_pred = ebx_yeni; continue
    if k_pred is not None:
        if d_y == 'ebx':
            beklenen = (k_pred ^ delta) if mn_y == 'xor' else ((k_pred + delta) if mn_y == 'add' else (k_pred - delta)) & M32
        else:
            bits = ALT[d_y][2]; maske = (1 << bits) - 1
            k_alt = k_pred & maske
            nv = ((k_alt ^ (delta & maske)) if mn_y == 'xor' else
                  ((k_alt + delta) & maske) if mn_y == 'add' else ((k_alt - delta) & maske))
            beklenen = (k_pred & ~maske & M32) | nv
        if beklenen == ebx_yeni:
            istat['k-DOĞRU'] += 1
            adimlar_bc.append({'insn': insn, 'site': yazar, 'D': D, 'delta': delta, 'ebx_yeni': ebx_yeni})
        else:
            istat['k-YANLIŞ'] += 1
            hatalar.append((insn, yazar, f'k: 0x{k_pred:08x} δ=0x{delta:08x} D=0x{D:x} → 0x{beklenen:08x} ≠ 0x{ebx_yeni:08x}'))
    else:
        istat['ilk (k yok)'] += 1
    k_pred = ebx_yeni

print("\n=== BYTECODE FAZI DOĞRULAMASI v2 (değer-enjekte) ===")
for s, n in istat.most_common():
    print(f"  {n:4d}× {s}")
print("\nhata örnekleri (ilk 6):")
for h in hatalar[:6]:
    print(f"  #{h[0]:,} 0x{h[1]:08x}: {h[2][:160]}")
json.dump(adimlar_bc, open(f'{WORK}/v379/v379_bytecode_adimlar.json', 'w'), indent=1)
