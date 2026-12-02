#!/usr/bin/env python3
"""V379 Görev 1g: NİHAİ DOĞRULAYICI v2 — slot fazı (zehir yürüyüşü) tam kanıt.
Düzeltmeler: karışım continue-bug; kısmi yazarlar (xor bl,cl vb.);
esi-güncelleme talimatları değerlendirmede atlanır (load adresi = esi_log).
Model: load D=[esi] → karışım (reg^k) → boru → delta → k^=delta (tam/bayt).
Kanıt hedefi: 361 adımın TAMAMI k-zincirinde birebir."""
import re, json, struct
from collections import Counter

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
BASE = 0x10000000

img = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
e = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e+6:e+8])[0]; opts = struct.unpack('<H', img[e+20:e+22])[0]
so = e + 24 + opts; bol = []
for i in range(nsec):
    s = img[so+40*i:so+40*i+40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24]); bol.append((va, vs, ra, rs))
def bellek(adres, n):
    rva = adres - BASE
    for va, vs, ra, rs in bol:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if 0 <= d and d + n <= rs:
                return img[ra+d:ra+d+n]
    return None

def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
RIDX = {n: i for i, (n, a, t) in enumerate(ring)}

kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
slot = [r for r in kl if 128_056_200 <= r[0] <= 128_067_000 and 0x10615b00 <= r[3] <= 0x10616000]
print(f"slot fazı keylog kayıtları: {len(slot)}")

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
          'cmp','test','bsf','bsr','bt','seta','setb','setg','setl','sete','setne',
          'cmov','sahf','lahf','rcl','rcr','sar','adc','sbb','shld','shrd')

def esi_yazan(t):
    mn, ops = parcala(t)
    if mn is None: return False
    par = ops.split(',') if ops else []
    if not par: return False
    d = par[0]
    if mn in ('cmp','test','bt','push','pop','jmp','call','ret','seta','setb','sete','setg','setl','setne','setp','setnp'):
        return False
    return d in ('esi','si') or (mn == 'lea' and d == 'esi')

def birlesik_dilim(yazar_idx, hedef_reg, derinlik=120):
    zincir = []
    j = yazar_idx - 1
    for _ in range(derinlik):
        if j < 0: return None
        n, a, t = ring[j]
        mn, ops = parcala(t)
        if mn is None or ops == '': j -= 1; continue
        par = ops.split(',')
        yazan = par[0] == hedef_reg or (par[0] in ALT and ALT[par[0]][0] == hedef_reg)
        if yazan:
            if mn in ('mov','movzx','movsx') and len(par) == 2 and '[' in par[1]:
                zincir.append(t)
                zincir.reverse()
                return zincir
            if mn in ('mov','movzx','movsx') and len(par) == 2 and (par[1] in REGS or par[1] in ALT):
                zincir.append(t)
                zincir.reverse()
                return zincir       # reg kopyası — zincir sonu (değerlendirici halleder)
            if mn not in DESTEK:
                return None
            zincir.append(t)
            if mn in ('xor','add','sub','and','or','adc','sbb') and len(par) == 2:
                src = par[1]
                if src == 'ebx' or src in ('bl','bh','bx'):
                    pass            # karışım — takip AYNI (j -= 1'e düş)
                elif src in REGS and src != par[0]:
                    hedef_reg = src
                elif src in ALT and ALT[src][0] != (par[0] if par[0] in REGS else ALT[par[0]][0]):
                    hedef_reg = ALT[src][0]
            elif mn == 'xchg' and len(par) == 2 and par[1] in REGS and par[1] != par[0]:
                hedef_reg = par[1]
        j -= 1
    return None

def degerlendir(zincir, esi, ebx):
    R = {'eax': 0, 'ebx': ebx, 'ecx': 0, 'edx': 0, 'esi': esi, 'edi': 0, 'ebp': 0, 'esp': 0}
    delta_reg = None
    for t in zincir:
        if esi_yazan(t):      # esi güncelleme — defter tutma, atla
            continue
        mn, ops = parcala(t)
        if mn is None: return None, None
        par = ops.split(',') if ops else []
        try:
            if mn in ('mov','movzx','movsx') and len(par) == 2 and '[' in par[1]:
                m2 = re.match(r'(byte|word|dword)?ptr\[(\w+)([+-]0x[0-9a-f]+|[+-]\d+|)\]$', par[1])
                if not m2: return None, None
                boyut, base, disp = m2.group(1), m2.group(2), m2.group(3)
                adr = (R[base] + (int(disp, 16) if disp.startswith('0x') else (int(disp) if disp else 0))) & M32
                n = {'byte':1,'word':2,'dword':4,None:4}[boyut]
                ham = bellek(adr, n)
                if ham is None: return None, None
                v = int.from_bytes(ham, 'little')
                if mn == 'movsx':
                    bits = n*8
                    if v & (1 << (bits-1)): v -= (1 << bits)
                set_reg(R, par[0], v & M32)
                delta_reg = par[0] if par[0] in REGS else ALT[par[0]][0]
            elif mn == 'mov' and len(par) == 2:
                if par[1] in REGS: v = R[par[1]]
                elif par[1] in ALT: v = get_reg(R, par[1])
                elif par[1].startswith('0x'): v = int(par[1], 16)
                else:
                    try: v = int(par[1])
                    except ValueError: return None, None
                set_reg(R, par[0], v)
                delta_reg = par[0] if par[0] in REGS else ALT[par[0]][0]
            elif mn in ('movzx','movsx') and len(par) == 2:
                v = R[par[1]] if par[1] in REGS else get_reg(R, par[1])
                if mn == 'movsx' and par[1] in ALT and ALT[par[1]][2] < 32:
                    bits = ALT[par[1]][2]
                    if v & (1 << (bits-1)): v -= (1 << bits)
                set_reg(R, par[0], v & M32)
                delta_reg = par[0] if par[0] in REGS else ALT[par[0]][0]
            elif mn in ('xor','add','sub','and','or','adc','sbb') and len(par) == 2:
                if mn in ('adc','sbb'): return None, None
                d, s = par
                if s in REGS: sv = R[s]
                elif s in ALT: sv = get_reg(R, s)
                elif s.startswith('0x'): sv = int(s, 16)
                else:
                    try: sv = int(s)
                    except ValueError: return None, None
                if d in ALT:
                    bits = ALT[d][2]
                    dv = get_reg(R, d) & ((1<<bits)-1)
                    sv &= (1<<bits)-1
                    if mn == 'xor': nv = dv ^ sv
                    elif mn == 'add': nv = (dv + sv) & ((1<<bits)-1)
                    elif mn == 'sub': nv = (dv - sv) & ((1<<bits)-1)
                    elif mn == 'and': nv = dv & sv
                    else: nv = dv | sv
                    set_reg(R, d, nv)
                    delta_reg = ALT[d][0]
                else:
                    dv = R[d]
                    if mn == 'xor': R[d] = dv ^ sv
                    elif mn == 'add': R[d] = (dv + sv) & M32
                    elif mn == 'sub': R[d] = (dv - sv) & M32
                    elif mn == 'and': R[d] = dv & sv
                    else: R[d] = dv | sv
                    if d != 'ebx': delta_reg = d
            elif mn in ('rol','ror','shl','shr','sar','rcl','rcr') and len(par) == 2:
                if mn in ('sar','rcl','rcr'): return None, None
                d, s = par
                if s == 'cl' or s == 'cl': return None, None
                nn = (int(s, 16) if s.startswith('0x') else int(s)) & 31
                v = R[d] if d in REGS else get_reg(R, d)
                if d in REGS:
                    if mn == 'rol': R[d] = ((v << nn) | (v >> (32-nn))) & M32 if nn else v
                    elif mn == 'ror': R[d] = ((v >> nn) | (v << (32-nn))) & M32 if nn else v
                    elif mn == 'shl': R[d] = (v << nn) & M32
                    else: R[d] = v >> nn
                    delta_reg = d
                else:
                    bits = ALT[d][2]
                    if nn >= bits: nn %= bits
                    if mn == 'rol': nv = ((v << nn) | (v >> (bits-nn))) & ((1<<bits)-1) if nn else v
                    elif mn == 'ror': nv = ((v >> nn) | (v << (bits-nn))) & ((1<<bits)-1) if nn else v
                    elif mn == 'shl': nv = (v << nn) & ((1<<bits)-1)
                    else: nv = (v >> nn) & ((1<<bits)-1)
                    set_reg(R, d, nv)
                    delta_reg = ALT[d][0]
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
                if not m2: return None, None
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
                if d in REGS and s in REGS:
                    R[d], R[s] = R[s], R[d]; delta_reg = d
                elif d in ALT or s in ALT:
                    a1 = d if d in REGS else ALT[d][0]; a2 = s if s in REGS else ALT[s][0]
                    v1 = get_reg(R, d); v2 = get_reg(R, s)
                    set_reg(R, d, v2); set_reg(R, s, v1)
                    delta_reg = a1
                else: return None, None
            elif mn == 'imul' and len(par) == 2:
                d, s = par
                sv = R[s] if s in REGS else (int(s,16) if s.startswith('0x') else int(s))
                R[d] = (R[d] * sv) & M32; delta_reg = d
            elif mn in ('cmp','test','bt','bsf','bsr','sahf','lahf'):
                if mn in ('bsf','bsr') and len(par) == 2:
                    # bsf eax, ebx — eax'e yazar! junk ama deterministik değil (ZF bağımlı)
                    return None, None
                continue
            elif mn.startswith('set') or mn.startswith('cmov'):
                return None, None    # bayrak bağımlı — statik dışı
            else:
                return None, None
        except (KeyError, ValueError):
            return None, None
    if delta_reg is None: return None, None
    return R[delta_reg], delta_reg

# ---------- ana döngü ----------
site_zincir = {}
k_pred = None
istat = Counter()
hatalar = []
adimlar = []

for rec in slot:
    insn, yazar, ebx_yeni, esi_log, ebp_log = rec
    idx = RIDX.get(insn)
    if idx is None: istat['ring-dışı'] += 1; continue
    yazar_t = ring[idx][2]
    mn_y, ops_y = parcala(yazar_t)
    par_y = ops_y.split(',') if ops_y else []

    # --- yazar sınıfı ---
    if mn_y == 'mov' and par_y and par_y[0] == 'ebx' and par_y[1] == 'esi':
        # RESET: k = esi
        if esi_log == ebx_yeni:
            istat['reset-DOĞRU'] += 1
        else:
            istat['reset-YANLIŞ'] += 1
            hatalar.append((insn, yazar, f'reset: ESI=0x{esi_log:08x} ≠ EBX=0x{ebx_yeni:08x}'))
        k_pred = ebx_yeni
        continue
    # xor ebx,reg | xor bl,cl | add ebx,reg | ...
    if mn_y not in ('xor','add','sub') or len(par_y) != 2 or par_y[0] not in ('ebx','bl','bh','bx'):
        istat['destek-dışı-yazar'] += 1
        hatalar.append((insn, yazar, yazar_t))
        k_pred = ebx_yeni
        continue
    d_y, s_y = par_y
    hedef_reg = s_y if s_y in REGS else (ALT[s_y][0] if s_y in ALT else None)
    if hedef_reg is None:
        istat['imm-kaynaklı-yazar'] += 1
        k_pred = ebx_yeni
        continue
    if yazar not in site_zincir:
        site_zincir[yazar] = birlesik_dilim(idx, hedef_reg)
    zincir = site_zincir[yazar]
    if zincir is None:
        istat['dilimlenemedi'] += 1
        hatalar.append((insn, yazar, 'dilim-yok: ' + yazar_t))
        k_pred = ebx_yeni
        continue
    delta, dreg = degerlendir(zincir, esi_log, k_pred if k_pred is not None else 0)
    if delta is None:
        istat['değerlendirilemedi'] += 1
        hatalar.append((insn, yazar, 'eval-yok: ' + ' ; '.join(zincir[:7])[:160]))
        k_pred = ebx_yeni
        continue
    if k_pred is not None:
        # yazar uygulaması: xor/add/sub ebx|bl, delta
        if d_y == 'ebx':
            if mn_y == 'xor': beklenen = k_pred ^ delta
            elif mn_y == 'add': beklenen = (k_pred + delta) & M32
            else: beklenen = (k_pred - delta) & M32
        else:   # kısmi: bl/bh/bx
            bits = ALT[d_y][2]
            maske = (1 << bits) - 1
            k_alt = k_pred & maske
            if mn_y == 'xor': nv = k_alt ^ (delta & maske)
            elif mn_y == 'add': nv = (k_alt + delta) & maske
            else: nv = (k_alt - delta) & maske
            beklenen = (k_pred & ~maske & M32) | nv
        if beklenen == ebx_yeni:
            istat['k-DOĞRU'] += 1
        else:
            istat['k-YANLIŞ'] += 1
            hatalar.append((insn, yazar, f'k: k=0x{k_pred:08x} δ=0x{delta:08x} → 0x{beklenen:08x} ≠ 0x{ebx_yeni:08x} | {yazar_t}'))
    else:
        istat['ilk (k yok)'] += 1
    k_pred = ebx_yeni
    adimlar.append({'insn': insn, 'site': yazar, 'esi': esi_log, 'delta': delta,
                    'yazar': yazar_t, 'ebx_yeni': ebx_yeni, 'ebp': ebp_log, 'zincir': zincir})

print("\n=== SLOT FAZI DOĞRULAMASI v2 ===")
for s, n in istat.most_common():
    print(f"  {n:4d}× {s}")
print("\nhata örnekleri (ilk 8):")
for h in hatalar[:8]:
    print(f"  #{h[0]:,} 0x{h[1]:08x}: {h[2][:170]}")

json.dump(adimlar, open(f'{WORK}/v379/v379_slot_adimlar.json', 'w'), indent=1)
print(f"\n→ v379/v379_slot_adimlar.json ({len(adimlar)} doğrulanmış adım)")
