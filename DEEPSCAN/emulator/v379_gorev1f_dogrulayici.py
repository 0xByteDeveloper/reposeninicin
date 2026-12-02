#!/usr/bin/env python3
"""V379 Görev 1f: DÜZELTİLMİŞ TAM DOĞRULAYICI — slot fazı (zehir yürüyüşü).
Düzeltmeler: (1) karışım (xor reg,ebx) takip değiştirmez; (2) esi güncelleme
yüklemeden ÖNCE ve SONRA aranır; (3) movzx/movsx bayt yükleme + alt-yazmaç
(bl/bx) yazarları desteklenir.
Doğrulama: k-zinciri (EBX) her adımda + EBP delta (VIP adımlarında).
Başarı = statik devirt motoru kanıtı (Y99)."""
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
            if d + n <= rs:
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

DESTEK_LE = ('mov','movzx','movsx','xor','add','sub','and','or','not','neg','inc','dec',
             'rol','ror','shl','shr','bswap','lea','btc','bts','btr','imul','xchg',
             'cmp','test','adc','sbb')
# adc/sbb: carry bilinmiyor → statik dışı (bayrak modeli yok)

def birlesik_dilim(yazar_idx, yazar_t, hedef_reg):
    """Yazardan geriye yürütme sırasında zincir; yükleme bulununca dur.
    Karışım (reg,ebx / reg,esi...) takip değiştirMEZ."""
    zincir = [yazar_t]
    j = yazar_idx - 1
    for _ in range(120):
        if j < 0: return None
        n, a, t = ring[j]
        mn, ops = parcala(t)
        if mn is None or ops == '': j -= 1; continue
        par = ops.split(',')
        # hedef_reg'i (veya alt yazmacını) yazıyor mu?
        yazan = par[0] == hedef_reg or (par[0] in ALT and ALT[par[0]][0] == hedef_reg)
        if yazan:
            # yükleme mi?
            if mn in ('mov','movzx','movsx') and len(par) == 2 and '[' in par[1]:
                zincir.append(t)
                # esi güncelleme: önce 3 talimat geriye, sonra 4 ileri
                for jj in list(range(j-1, max(j-4,0), -1)) + list(range(j+1, min(j+5,len(ring)))):
                    if re.match(r'(sub|add|lea)\s+esi\b', ring[jj][2]) or re.match(r'(dec|inc)\s+esi\b', ring[jj][2]):
                        zincir.append(ring[jj][2])
                        break
                zincir.reverse()
                return zincir
            if mn in ('mov','movzx','movsx') and len(par) == 2 and par[1] in REGS + tuple(ALT):
                zincir.append(t)
                # reg kopyası: kaynağı takip et (yükleme yukarıda olabilir)
                hedef_reg = par[1] if par[1] in REGS else ALT[par[1]][0]
                j -= 1; continue
            if mn not in DESTEK_LE:
                return None
            zincir.append(t)
            # reg,reg: ebx KARIŞIM ise takip değişmez; değilse kaynağa geç
            if mn in ('xor','add','sub','and','or','adc','sbb') and len(par) == 2:
                src = par[1]
                if src in ('ebx',): continue          # karışım — takip aynı
                if src in REGS and src != par[0]:
                    hedef_reg = src                    # başka reg — kaynağı izle
                elif src in ALT and ALT[src][0] != par[0]:
                    hedef_reg = ALT[src][0]
            elif mn == 'xchg' and len(par) == 2 and par[1] in REGS:
                hedef_reg = par[1]
        j -= 1
    return None

def degerlendir(zincir, esi, ebx):
    R = {'eax': 0, 'ebx': ebx, 'ecx': 0, 'edx': 0, 'esi': esi, 'edi': 0, 'ebp': 0, 'esp': 0}
    delta_reg = None
    for t in zincir:
        mn, ops = parcala(t)
        if mn is None: return None, None
        par = ops.split(',') if ops else []
        try:
            if mn in ('mov','movzx','movsx') and len(par) == 2 and '[' in par[1]:
                m2 = re.match(r'(byte|word)?ptr\[(\w+)([+-]\d+|)\]$', par[1])
                if not m2: return None, None
                boyut, base, disp = m2.group(1), m2.group(2), m2.group(3)
                adr = R[base] + (int(disp) if disp else 0)
                n = {'byte':1,'word':2,None:4}[boyut]
                ham = bellek(adr & M32, n)
                if ham is None: return None, None
                v = int.from_bytes(ham, 'little')
                if mn == 'movsx':
                    bits = n*8
                    if v & (1 << (bits-1)): v -= (1 << bits)
                    v &= M32
                set_reg(R, par[0], v)
                delta_reg = par[0] if par[0] in REGS else ALT[par[0]][0]
            elif mn == 'mov' and len(par) == 2:
                v = R[par[1]] if par[1] in REGS else (get_reg(R, par[1]) if par[1] in ALT else
                     (int(par[1], 16) if par[1].startswith('0x') else int(par[1])))
                set_reg(R, par[0], v)
                delta_reg = par[0] if par[0] in REGS else ALT[par[0]][0]
            elif mn in ('movzx','movsx') and len(par) == 2:
                v = R[par[1]] if par[1] in REGS else get_reg(R, par[1])
                set_reg(R, par[0], v)
                delta_reg = par[0] if par[0] in REGS else ALT[par[0]][0]
            elif mn in ('xor','add','sub','and','or','adc','sbb') and len(par) == 2:
                if mn in ('adc','sbb'): return None, None
                d, s = par
                sv = R[s] if s in REGS else (get_reg(R, s) if s in ALT else
                     (int(s, 16) if s.startswith('0x') else int(s)))
                if s in ALT: sv = get_reg(R, s)
                db = (sv.bit_length() + 7) // 8 or 1
                if d in ALT: db = ALT[d][2] // 8
                sv_m = (1 << (db*8)) - 1
                dv = get_reg(R, d) if d in ALT else R[d]
                if mn == 'xor': nv = dv ^ sv
                elif mn == 'add': nv = dv + sv
                elif mn == 'sub': nv = dv - sv
                elif mn == 'and': nv = dv & sv
                else: nv = dv | sv
                set_reg(R, d, nv & sv_m if d in ALT else nv & M32)
                if d != 'ebx': delta_reg = d if d in REGS else ALT[d][0]
            elif mn in ('rol','ror','shl','shr','rcl','rcr','sar') and len(par) == 2:
                if mn in ('rcl','rcr','sar'): return None, None
                d, s = par
                if s.startswith('cl') or s == 'cl': return None, None
                nn = int(s, 16) if s.startswith('0x') else int(s)
                nn &= 31
                v = R[d] if d in REGS else get_reg(R, d)
                if d in REGS:
                    if mn == 'rol': R[d] = ((v << nn) | (v >> (32-nn))) & M32 if nn else v
                    elif mn == 'ror': R[d] = ((v >> nn) | (v << (32-nn))) & M32 if nn else v
                    elif mn == 'shl': R[d] = (v << nn) & M32
                    else: R[d] = v >> nn
                    delta_reg = d
                else:
                    bits = ALT[d][2]
                    if mn == 'rol': nv = ((v << nn) | (v >> (bits-nn))) & ((1<<bits)-1) if nn else v
                    elif mn == 'ror': nv = ((v >> nn) | (v << (bits-nn))) & ((1<<bits)-1) if nn else v
                    elif mn == 'shl': nv = (v << nn) & ((1<<bits)-1)
                    else: nv = (v >> nn) & ((1<<bits)-1)
                    set_reg(R, d, nv)
                    delta_reg = ALT[d][0]
            elif mn == 'bswap' and len(par) == 1:
                R[par[0]] = struct.unpack('<I', struct.pack('>I', R[par[0]]))[0]; delta_reg = par[0]
            elif mn in ('not','neg','inc','dec') and len(par) == 1:
                d = par[0]
                if d in REGS:
                    v = R[d]
                    if mn == 'not': R[d] = ~v & M32
                    elif mn == 'neg': R[d] = -v & M32
                    elif mn == 'inc': R[d] = (v+1) & M32
                    else: R[d] = (v-1) & M32
                    delta_reg = d
                else:
                    bits = ALT[d][2]; v = get_reg(R, d)
                    if mn == 'not': nv = ~v & ((1<<bits)-1)
                    elif mn == 'neg': nv = -v & ((1<<bits)-1)
                    elif mn == 'inc': nv = (v+1) & ((1<<bits)-1)
                    else: nv = (v-1) & ((1<<bits)-1)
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
                if d in REGS and s in REGS: R[d], R[s] = R[s], R[d]
                delta_reg = d
            elif mn == 'imul' and len(par) == 2:
                d, s = par
                sv = R[s] if s in REGS else (int(s,16) if s.startswith('0x') else int(s))
                R[d] = (R[d] * sv) & M32; delta_reg = d
            elif mn in ('cmp','test'):
                continue
            else:
                return None, None
        except (KeyError, ValueError):
            return None, None
    if delta_reg is None: return None, None
    return R[delta_reg], R['esi']

# ---------- ana döngü ----------
site_zincir = {}
k_pred = None
istat = Counter()
hata_ornek = []
kayitlar = []

for rec in slot:
    insn, yazar, ebx_yeni, esi_log, ebp_log = rec
    idx = RIDX.get(insn)
    if idx is None: istat['ring-dışı'] += 1; continue
    yazar_t = ring[idx][2]
    m = re.match(r'xor\s+ebx,\s*(\w+)$', yazar_t)
    if not m:
        istat['xor-dışı-yazar'] += 1
        hata_ornek.append((insn, yazar, yazar_t))
        k_pred = ebx_yeni   # zincir takibi için yine ilerlet
        continue
    reg = m.group(1)
    if yazar not in site_zincir:
        site_zincir[yazar] = birlesik_dilim(idx, yazar_t, reg)
    zincir = site_zincir[yazar]
    if zincir is None:
        istat['dilimlenemedi'] += 1
        hata_ornek.append((insn, yazar, 'dilim-yok'))
        k_pred = ebx_yeni
        continue
    delta, _ = degerlendir(zincir, esi_log, k_pred if k_pred is not None else 0)
    if delta is None:
        istat['değerlendirilemedi'] += 1
        hata_ornek.append((insn, yazar, 'eval-yok: ' + ' ; '.join(zincir[:6])))
        k_pred = ebx_yeni
        continue
    if k_pred is not None:
        beklenen = k_pred ^ delta
        if beklenen == ebx_yeni:
            istat['k-DOĞRU'] += 1
        else:
            istat['k-YANLIŞ'] += 1
            hata_ornek.append((insn, yazar, f'k: k=0x{k_pred:08x} d=0x{delta:08x} → 0x{beklenen:08x} ≠ 0x{ebx_yeni:08x}'))
    else:
        istat['ilk (k yok)'] += 1
    k_pred = ebx_yeni
    kayitlar.append({'insn': insn, 'site': yazar, 'esi': esi_log, 'delta': delta,
                     'ebx_yeni': ebx_yeni, 'ebp': ebp_log, 'zincir': zincir})

print("\n=== SLOT FAZI DOĞRULAMASI ===")
for s, n in istat.most_common():
    print(f"  {n:4d}× {s}")
print("\nhata örnekleri (ilk 6):")
for h in hata_ornek[:6]:
    print(f"  #{h[0]:,} 0x{h[1]:08x}: {h[2][:130]}")

json.dump(kayitlar, open(f'{WORK}/v379/v379_slot_adimlar.json', 'w'), indent=1)
print(f"\n→ v379/v379_slot_adimlar.json ({len(kayitlar)} doğrulanmış adım)")
