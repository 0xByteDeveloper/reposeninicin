#!/usr/bin/env python3
"""V379 Görev 1e: BİRLEŞİK ZİNCİR + DEĞERLENDİRİCİ + TAM DOĞRULAMA.
Hedef: walk fazının 287 yazar adımının HER BİRİNDE:
  delta_i = eval(zincir_i, D_i=[esi], k_i)         [D statik imajdan]
  k_{i+1} == k_i ^ delta_i                          [keylog EBX]
  EBP: VIP sitelerde EBP_{i+1} == EBP_i + delta_i   [keylog EBP farkları]
Başarı = tam statik devirt motorunun walk fazında kanıtı.
Yöntem: Y99 (birleşik iz-zinciri değerlendirmesi)."""
import re, json, struct
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
BASE = 0x10000000

# ---------- PE okuyucu ----------
img = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
e = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e+6:e+8])[0]; opts = struct.unpack('<H', img[e+20:e+22])[0]
so = e + 24 + opts; bol = []
for i in range(nsec):
    s = img[so+40*i:so+40*i+40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24]); bol.append((va, vs, ra, rs))
def dword(adres):
    rva = adres - BASE
    for va, vs, ra, rs in bol:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if d + 4 <= rs:
                return struct.unpack('<I', img[ra+d:ra+d+4])[0]
    return None

# ---------- ring ----------
def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
RIDX = {n: i for i, (n, a, t) in enumerate(ring)}   # insn → index (benzersiz)

# ---------- keylog ----------
kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
# [insn, yazar_eip, yeni_EBX, ESI, EBP]
WALK_LO, WALK_HI = 128_055_000, 128_067_000
walk_kl = [r for r in kl if WALK_LO <= r[0] <= WALK_HI and (r[1] & 0xF0000000) == 0x10000000]
print(f"keylog walk kayıtları: {len(walk_kl)}")

# ---------- birleşik dilimleme ----------
REGS = {'eax','ebx','ecx','edx','esi','edi','ebp','esp'}
def parcala(t):
    mm = re.match(r'(\w+)\s+(.*)', t)
    if not mm: return None, None
    return mm.group(1), mm.group(2).replace(' ', '')

def birlesik_dilim(yazar_idx, reg):
    """Yazardan geriye: [esi_gün] + mov reg,[esi] + tüm reg-yazarları (karışım dahil)
    → yürütme sırasında birleşik zincir. Yalnız temiz modelleri döndür."""
    zincir = []
    j = yazar_idx - 1
    hedef = reg
    for _ in range(100):
        if j < 0: return None
        n, a, t = ring[j]
        mn, ops = parcala(t)
        if mn is None: j -= 1; continue
        par = ops.split(',') if ops else []
        if par and par[0] == hedef:
            zincir.append(t)
            if mn == 'mov' and len(par) >= 2 and par[1].startswith('dwordptr['):
                # esi güncellemesi (2-6 talimat geriye)
                for jj in range(j-1, max(j-8, 0), -1):
                    t2 = ring[jj][2]
                    if re.match(r'(sub|add|lea)\s+esi\b', t2) or re.match(r'(dec|inc)\s+esi\b', t2):
                        zincir.append(t2)
                        break
                zincir.reverse()
                return zincir
            if mn == 'mov' and len(par) >= 2 and par[1] in REGS:
                zincir.reverse()
                return zincir       # reg kopyası — yükleme değil ama kabul (değerlendirici halleder)
            if mn not in ('rol','ror','shl','shr','sar','bswap','not','neg','inc','dec',
                          'add','sub','xor','and','or','lea','movzx','movsx','rcl','rcr',
                          'btc','bts','btr','bt','xchg','imul','cmp','test'):
                return None          # bilinmeyen yazar — model dışı
            # reg,reg: kaynağı takip et
            if mn in ('add','sub','xor','and','or') and len(par) == 2 and par[1] in REGS and par[1] != hedef:
                hedef = par[1]
            elif mn == 'xchg' and len(par) == 2:
                hedef = par[1] if par[1] in REGS else hedef
        j -= 1
    return None

# ---------- mini x86 değerlendirici ----------
def rol(x, n): n &= 31; return ((x << n) | (x >> (32-n))) & M32 if n else x
def ror(x, n): n &= 31; return ((x >> n) | (x << (32-n))) & M32 if n else x
def bswap(x): return struct.unpack('<I', struct.pack('>I', x))[0]

def degerlendir(zincir, esi, ebx):
    """Zinciri değerlendir: delta'yı (yazar öncesi reg değeri) döndür.
    Destek: mov reg,[esi]; xor/add/sub reg,reg|imm; rol/ror reg,imm; not/neg/inc/dec;
    bswap; lea reg,[reg±K]; mov reg,reg; btc/bts/btr reg,ebp(=0)."""
    R = {'eax': 0, 'ebx': ebx, 'ecx': 0, 'edx': 0, 'esi': esi, 'edi': 0, 'ebp': 0, 'esp': 0}
    delta_reg = None
    for t in zincir:
        mn, ops = parcala(t)
        if mn is None or ops is None: return None, None
        par = ops.split(',') if ops else []
        try:
            if mn == 'mov' and len(par) == 2 and par[1].startswith('dwordptr['):
                m2 = re.match(r'dwordptr\[(\w+)\]$', par[1])
                if not m2: return None, None
                R[par[0]] = dword(R[m2.group(1)])
                delta_reg = par[0]
            elif mn == 'mov' and len(par) == 2 and par[1] in REGS:
                R[par[0]] = R[par[1]]; delta_reg = par[0]
            elif mn in ('xor','add','sub','and','or') and len(par) == 2:
                d, s = par
                sv = R[s] if s in REGS else (int(s, 16) if s.startswith('0x') else int(s))
                if mn == 'xor': R[d] ^= sv
                elif mn == 'add': R[d] = (R[d] + sv) & M32
                elif mn == 'sub': R[d] = (R[d] - sv) & M32
                elif mn == 'and': R[d] &= sv
                elif mn == 'or': R[d] |= sv
                if d != 'ebx': delta_reg = d
            elif mn in ('rol','ror','shl','shr','sar','rcl','rcr') and len(par) == 2:
                d, s = par
                if s not in ('0','1','2','3','4','5','6','7','8') and not s.startswith('0x'):
                    return None, None    # cl-rotasyon — statik dışı
                n = int(s, 16) if s.startswith('0x') else int(s)
                if mn == 'rol': R[d] = rol(R[d], n)
                elif mn == 'ror': R[d] = ror(R[d], n)
                elif mn in ('shl','rcl'): R[d] = (R[d] << n) & M32
                elif mn in ('shr','sar','rcr'): R[d] = R[d] >> n
                delta_reg = d
            elif mn == 'bswap' and len(par) == 1:
                R[par[0]] = bswap(R[par[0]]); delta_reg = par[0]
            elif mn == 'not': R[par[0]] = (~R[par[0]]) & M32; delta_reg = par[0]
            elif mn == 'neg': R[par[0]] = (-R[par[0]]) & M32; delta_reg = par[0]
            elif mn == 'inc': R[par[0]] = (R[par[0]] + 1) & M32; delta_reg = par[0]
            elif mn == 'dec': R[par[0]] = (R[par[0]] - 1) & M32; delta_reg = par[0]
            elif mn == 'lea' and len(par) == 2:
                m2 = re.match(r'\[(\w+)([+-])(0x[0-9a-f]+|\d+)\]$', par[1])
                if not m2: return None, None
                base, isrt, disp = m2.group(1), m2.group(2), m2.group(3)
                dv = int(disp, 16) if disp.startswith('0x') else int(disp)
                R[par[0]] = (R[base] + (dv if isrt == '+' else -dv)) & M32
                delta_reg = par[0]
            elif mn in ('btc','bts','btr') and len(par) == 2:
                d, s = par
                bit = (R[s] if s in REGS else (int(s, 16) if s.startswith('0x') else int(s))) & 31
                if mn == 'btc': R[d] ^= (1 << bit)
                elif mn == 'bts': R[d] |= (1 << bit)
                else: R[d] &= ~(1 << bit) & M32
                delta_reg = d
            elif mn == 'imul' and len(par) == 2:
                d, s = par
                sv = R[s] if s in REGS else (int(s, 16) if s.startswith('0x') else int(s))
                R[d] = (R[d] * sv) & M32; delta_reg = d
            elif mn in ('movzx','movsx'):
                return None, None    # kısmi yükleme — walk dışı
            elif mn in ('cmp','test'):
                continue
            else:
                return None, None
        except (KeyError, ValueError):
            return None, None
    if delta_reg is None: return None, None
    return R[delta_reg], R['esi']

# ---------- doğrulama döngüsü ----------
site_zincir = {}   # yazar_eip → birleşik zincir
basarili, basarisiz, model_disi = 0, 0, 0
hatalar = []
k_pred = None      # başlangıç: keylog'dan alınacak (ilk kayıt öncesi bilinmiyor — ilk kayıt k_1)
kl_eslesen = 0
sonuc_satirlar = []

for si, rec in enumerate(walk_kl):
    insn, yazar, ebx_yeni, esi, ebp_log = rec
    if insn not in RIDX: continue
    idx = RIDX[insn]
    m = re.match(r'xor\s+ebx,\s*(\w+)$', ring[idx][2])
    if not m: 
        model_disi += 1; continue
    reg = m.group(1)
    if yazar not in site_zincir:
        site_zincir[yazar] = birlesik_dilim(idx, reg)
    zincir = site_zincir[yazar]
    if zincir is None:
        model_disi += 1; hatalar.append((insn, yazar, 'model-dışı')); continue
    # D ve delta: keylog'daki ESI = yazar sonrası ESI (sub/lea sonrası) — değerlendirici esi'yi kullanır
    delta, esi_yeni = degerlendir(zincir, esi, None if k_pred is None else k_pred)
    if delta is None:
        model_disi += 1; hatalar.append((insn, yazar, 'değerlendirilemedi')); continue
    if k_pred is not None:
        # k güncellemesi doğrulaması
        if (k_pred ^ delta) & M32 == ebx_yeni:
            basarili += 1
        else:
            basarisiz += 1
            hatalar.append((insn, yazar, f'k-uyumsuz: k=0x{k_pred:08x} delta=0x{delta:08x} beklenen 0x{ebx_yeni:08x}'))
    # zincir içi ebx'i izlemek için k'yı ilerlet — bir sonraki adım için
    k_pred = ebx_yeni

print(f"\n=== WALK DOĞRULAMASI ({len(walk_kl)} kayıt) ===")
print(f"  k-zinciri tutan adım: {basarili}")
print(f"  k-uyumsuz adım:       {basarisiz}")
print(f"  model-dışı/atlanan:   {model_disi}")
print(f"\nilk 8 hata:")
for h in hatalar[:8]:
    print(f"  #{h[0]:,} site 0x{h[1]:08x}: {h[2]}")

# EBP zinciri ayrı kontrol (VIP siteler)
print("\n=== EBP (VIP) ZİNCİRİ ===")
vip_ok, vip_sabit, vip_hata = 0, 0, 0
for si in range(1, len(walk_kl)):
    insn0, yazar0, ebx0, esi0, ebp0 = walk_kl[si-1]
    insn1, yazar1, ebx1, esi1, ebp1 = walk_kl[si]
    yazar1_idx = RIDX.get(insn1)
    if yazar1_idx is None: continue
    # yazar1'in vip ilerletmesi var mı (sonraki 8 talimat)
    vip_var = any(re.match(r'add\s+(ebp),\s*\w+$', ring[j][2]) for j in range(yazar1_idx, min(yazar1_idx+8, len(ring))))
    if vip_var:
        if ebp1 != ebp0:
            vip_hata += 1  # EBP zaten değişmiş olamaz (log yazar-öncesi)
        # delta'yı hesaplayıp EBP+delta'yı sonrakiyle karşılaştır — adım adım
    else:
        if ebp1 == ebp0: vip_sabit += 1
        else: vip_hata += 1
print(f"VIP-siz sitelerde EBP sabit: {vip_sabit}, tutarsız: {vip_hata}")

json.dump({'site_zincir': {hex(k): v for k, v in site_zincir.items()},
           'istatistik': {'basarili': basarili, 'basarisiz': basarisiz, 'model_disi': model_disi}},
          open(f'{WORK}/v379/v379_walk_dogrulama.json', 'w'), indent=1)
print(f"\n→ v379/v379_walk_dogrulama.json")
