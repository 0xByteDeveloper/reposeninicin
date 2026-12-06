#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-2a: PF-bsf PIN TARAMASI (MOB izi) — motor #11 adayı (V420 önerisi madde 2).

Y321 (V419): SING izinde tek pin — bsf dx,di (di=0x6da8) sonrası setp dh
izde dh=1 (PF=1); motor/unicorn PF=0 (V418-#9). Adaylar 1 pinle ayrışamıyor:
  H2a: kaynak-16-bit paritesi (0x6da8: 8 bit=çift→PF=1 ✓)
  H2b: kaynak-32-bit paritesi (EDI tam)
  H4 : PF=1 her zaman
Bu tarama: v415t1 MOB izinde (1M talimat) bsf/bsr → PF-okuyucu zincirlerini
bulup hipotez bataryasını her pinde sınar.

YÖNTEM:
  1) İz: (insn, eip) dizileri + satır ofsetleri (pin pencereleri için yeniden okuma).
  2) Tekil EIP'ler statik MOB imajından capstone ile çözülür (bilinen tek
     kod-fark 0x10be804f — pinyin yakınındakiler işaretlenir).
  3) bsf/bsr bul; ileriye doğru İLK bayrak-yazan/pf-okuyan talimata dek yürü:
     - PF-okuyucu (setp/setnp/jp/jnp/jpe/jpo/cmovp/cmovnp/lahf/pushf(d)):
         → pin: gözlenen PF izden çıkarılır
     - bayrak-yazan (PF'yi tanımlar/tanımsız bırakır): ölü — PF bsf'den gelmez
     - bayrak-dokunmayan (mov/lea/push/jmp/...): geç
  4) Hipotez bataryası: sonuç-8/16/32 paritesi · kaynak-8/16/32 paritesi ·
     sabit-1 · sabit-0.
  5) BONUS: kaynak=0 bsf'lerde hedef-yazmaç davranışı (Intel 'tanımsız',
     AMD 'değişmez') — motor #11 için yan kanıt.
"""
import json
import sys
import time
from array import array

sys.path.insert(0, '/home/z/my-project/scripts')
import capstone
from capstone.x86_const import X86_OP_REG, X86_OP_IMM, X86_OP_MEM

W = '/home/z/my-project/work/v393'
IMG_YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
OVERLAY = {0x10be804f}          # bilinen tek kod-fark (Y311) — 16 bayt yakını işaretlenir
T = time.time()

# ---------- 1) imaj + bölümler ----------
import struct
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
    for va, vs, rs, ra in SEC:   # (va, vs, ra, rs) sırası struct'tan: vs,va,rs,ra
        pass
    for va, vs, ra, rs in SEC:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if 0 <= d and d + n <= rs:
                return img[ra+d:ra+d+n]
    return None


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False

# ---------- 2) iz geçişi-1: (insn, eip) + satır ofsetleri ----------
INSN = array('L')
EIP = array('L')
OFS = array('L')
with open(f'{W}/v415t1_tamiz.txt', 'rb') as f:
    ofs = 0
    for satir in f:
        p = satir.split()
        if len(p) >= 10 and p[0].isdigit():
            INSN.append(int(p[0]))
            EIP.append(int(p[1], 16))
            OFS.append(ofs)
        ofs += len(satir)
N = len(INSN)
print(f'iz: {N:,} talimat · {time.time()-T:.0f} sn', flush=True)
idx = {n_: i for i, n_ in enumerate(INSN)}   # insn → satır indeksi (1..N)


def iz_satir(i):
    """i. kaydın (eip, eax..ebp) satırını ofsetten oku."""
    with open(f'{W}/v415t1_tamiz.txt', 'rb') as f:
        f.seek(OFS[i])
        p = f.readline().split()
    return [int(x, 16) for x in p[1:10]]     # eip, eax, ebx, ecx, edx, esi, edi, esp, ebp


REG_SIRA = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
R8_MAP = {'al': ('eax', 0), 'bl': ('ebx', 0), 'cl': ('ecx', 0), 'dl': ('edx', 0),
          'ah': ('eax', 8), 'bh': ('ebx', 8), 'ch': ('ecx', 8), 'dh': ('edx', 8)}
R16_MAP = {'ax': 'eax', 'bx': 'ebx', 'cx': 'ecx', 'dx': 'edx', 'si': 'esi',
           'di': 'edi', 'sp': 'esp', 'bp': 'ebp'}

# ---------- 3) talimat sınıfları ----------
PF_OKUYUCU = {'setp', 'setnp', 'jp', 'jnp', 'jpe', 'jpo', 'cmovp', 'cmovnp',
              'lahf', 'pushf', 'pushfd'}
# PF'yi yazan ya da tanımsız bırakan (Intel SDM tablo bazlı):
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
    'lodsd', 'xlat', 'loop', 'loope', 'loopne', 'jecxz', 'seta', 'setae',
    'setb', 'setbe', 'setc', 'sete', 'setg', 'setge', 'setl', 'setle',
    'setna', 'setnae', 'setnb', 'setnbe', 'setnc', 'setne', 'setng',
    'setnge', 'setnl', 'setnle', 'setno', 'setns', 'setnz', 'seto', 'sets',
    'ja', 'jae', 'jb', 'jbe', 'jc', 'je', 'jg', 'jge', 'jl', 'jle', 'jna',
    'jnae', 'jnb', 'jnbe', 'jnc', 'jne', 'jng', 'jnge', 'jnl', 'jnle',
    'jno', 'jns', 'jnz', 'jo', 'js', 'jz', 'cmova', 'cmovae', 'cmovb',
    'cmovbe', 'cmovc', 'cmove', 'cmovg', 'cmovge', 'cmovl', 'cmovle',
    'cmovna', 'cmovnae', 'cmovnb', 'cmovnbe', 'cmovnc', 'cmovne', 'cmovng',
    'cmovnge', 'cmovnl', 'cmovnle', 'cmovno', 'cmovns', 'cmovnz', 'cmovo',
    'cmovs', 'cmovz', 'pusha', 'popa', 'pushad', 'popad', 'enter', 'hlt',
    'wait', 'fwait', 'int3', 'int1', 'ud2', 'cpuid',
    # yalnız CF/DF yazanlar + bayrak-dokunmayanlar (V420 düzeltmesi —
    # PF hayatta kalır): clc/stc/cmc CF · cld/std DF · not hiçbirini ·
    # rdtsc hiçbirini · rep movsX/stosX/lodsX hiçbirini yazmaz
    'clc', 'stc', 'cmc', 'cld', 'std', 'not', 'rdtsc',
}
bilinmeyen = set()

# ---------- 4) tekil EIP çözümü ----------
uniq = sorted(set(EIP))
print(f'tekil EIP: {len(uniq):,}', flush=True)
DEC = {}          # eip → (mn, op, size, cls)  cls: 'bsfbsr'/'pfokuyucu'/'yazar'/'guvenli'/'bilinmeyen'
for a in uniq:
    ham = img_read(a, 16)
    if ham is None:
        DEC[a] = (None, None, 0, 'disarida')
        continue
    i_ = next(md.disasm(ham, a), None)
    if i_ is None:
        DEC[a] = (None, None, 0, 'cozulemedi')
        continue
    mn = i_.mnemonic
    if mn.startswith('rep '):          # 'rep movsb' vb. — bayrak YAZMAZ (cmps/scas hariç)
        alt = mn[4:]
        if alt in ('movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd',
                   'lodsb', 'lodsw', 'lodsd'):
            mn = alt                  # GUVENLI sınıfına düşer
    if mn in ('bsf', 'bsr'):
        cls = 'bsfbsr'
    elif mn in PF_OKUYUCU:
        cls = 'pfokuyucu'
    elif mn in BAYRAK_YAZAR:
        cls = 'yazar'
    elif mn in GUVENLI:
        cls = 'guvenli'
    else:
        cls = 'bilinmeyen'
        bilinmeyen.add(mn)
    DEC[a] = (mn, i_.op_str, i_.size, cls)
print(f'çözüm: {time.time()-T:.0f} sn · bilinmeyen mnemonik: {sorted(bilinmeyen)[:12]}',
      flush=True)

# ---------- 5) bsf/bsr örnekleri ----------
bsf_idx = [i for i in range(N) if DEC[EIP[i]][3] == 'bsfbsr']
print(f'bsf/bsr örneği: {len(bsf_idx):,} '
      f'(bsf={sum(1 for i in bsf_idx if DEC[EIP[i]][0]=="bsf")})', flush=True)


def parite(v):
    return 1 if bin(v).count('1') % 2 == 0 else 0


# ---------- 6) zincir taraması + PF çıkarımı ----------
pinler = []
olu = sayac_yazar = sayac_pencere = sayac_dis = 0
for i in bsf_idx:
    n0 = INSN[i]
    eip0 = EIP[i]
    mn0, op0, _, _ = DEC[eip0]
    yakın_overlay = any(abs(eip0 - a) <= 16 for a in OVERLAY)
    # ileriye: ilk PF-okuyucu ya da bayrak-yazan
    j = i + 1
    sonuc = None
    adim = 0
    while j < N and adim < 256:
        cls = DEC[EIP[j]][3]
        if cls == 'pfokuyucu':
            sonuc = ('pin', j)
            break
        if cls in ('yazar', 'bsfbsr', 'bilinmeyen', 'cozulemedi', 'disarida'):
            sonuc = ('olu', cls)
            break
        j += 1
        adim += 1
    if sonuc is None:
        sonuc = ('pencere', None)
    if sonuc[0] != 'pin':
        if sonuc[0] == 'olu':
            sayac_yazar += 1
        elif sonuc[0] == 'pencere':
            sayac_pencere += 1
        else:
            sayac_dis += 1
        olu += 1
        continue
    # --- PIN: gözlenen PF'yi çıkar ---
    j = sonuc[1]
    mn_y, op_y, size_y, _ = DEC[EIP[j]]
    once = iz_satir(j)          # okuyucu ÖNCE durum
    sonra = iz_satir(j + 1) if j + 1 < N else None
    pf_go = None
    yontem = None
    belirsiz = False
    if mn_y in ('setp', 'setnp'):
        hedef8 = op_y.split(',')[0].strip()
        if hedef8 in R8_MAP and sonra is not None:
            r32, kaydir = R8_MAP[hedef8]
            r_i = 1 + REG_SIRA.index(r32)
            eski = (once[r_i] >> kaydir) & 0xFF
            yeni = (sonra[r_i] >> kaydir) & 0xFF
            if yeni == eski:
                belirsiz = True       # bayt değişmedi — kaynak değeri zaten öyleydi
            else:
                deger8 = yeni
                if mn_y == 'setnp':
                    deger8 = 1 - deger8
                pf_go = deger8
            yontem = f'{mn_y} {hedef8}'
        else:
            belirsiz = True
            yontem = f'{mn_y} {op_y} (hedef okunamıyor)'
    elif mn_y in ('jp', 'jnp', 'jpe', 'jpo'):
        # hedef: op_y ya '0x...' (mutlak) ya kısa — capstone 32-bit mutlak verir
        try:
            hedef = int(op_y, 16) if op_y.startswith('0x') else None
        except ValueError:
            hedef = None
        devam = EIP[j] + size_y
        if hedef is not None and sonra is not None:
            alindi = sonra[0] == hedef
            duseyi = sonra[0] == devam
            if alindi and not duseyi:
                pf_go = 1 if mn_y in ('jp', 'jpe') else 0
            elif duseyi and not alindi:
                pf_go = 0 if mn_y in ('jp', 'jpe') else 1
            else:
                belirsiz = True     # hedef == devam ya da tutarsız
        else:
            belirsiz = True
        yontem = f'{mn_y} {op_y}'
    elif mn_y in ('cmovp', 'cmovnp'):
        parca = op_y.split(',')
        if len(parca) == 2 and sonra is not None:
            h32 = parca[0].strip()
            k32 = parca[1].strip()
            # V420 düzeltmesi: 16-bit hedef/kaynak yazmaçları da destekle
            h32_ = R16_MAP.get(h32, h32)
            k32_ = R16_MAP.get(k32, k32)
            if h32_ in REG_SIRA and k32_ in REG_SIRA:
                r_h = 1 + REG_SIRA.index(h32_)
                r_k = 1 + REG_SIRA.index(k32_)
                maske = 0xFFFF if h32 in R16_MAP else 0xFFFFFFFF
                if sonra[r_h] != once[r_h]:
                    alindi = True
                elif (once[r_h] & maske) == (once[r_k] & maske):
                    belirsiz = True   # aynı değer — ayrışmaz
                else:
                    alindi = False
                if not belirsiz:
                    pf_go = (1 if mn_y == 'cmovp' else 0) if alindi else (0 if mn_y == 'cmovp' else 1)
            else:
                belirsiz = True
        else:
            belirsiz = True
        yontem = f'{mn_y} {op_y}'
    elif mn_y == 'lahf':
        if sonra is not None:
            ah = (sonra[2] >> 8) & 0xFF     # eax bits 8-15 (lahf ah'ye yazar)
            pf_go = (ah >> 2) & 1
        else:
            belirsiz = True
        yontem = 'lahf'
    else:      # pushf/pushfd — yığın yazım olayı gerekir (faz 2)
        belirsiz = True
        yontem = f'{mn_y} (yazma-olayı gerekli)'
    # kaynak/hedef değerleri (bsf anında)
    parc0 = op0.split(',')
    src_op = parc0[1].strip() if len(parc0) == 2 else None
    dst_op = parc0[0].strip() if parc0 == parc0 and len(parc0) == 2 else None
    once_b = iz_satir(i)
    sonra_b = iz_satir(i + 1) if i + 1 < N else None
    src16 = src32 = dst_val = None
    kayit_kaynak = None
    if src_op:
        if src_op in R16_MAP:
            r32 = R16_MAP[src_op]
            v = once_b[1 + REG_SIRA.index(r32)]
            src32 = v
            src16 = v & 0xFFFF
            kayit_kaynak = (src_op, r32)
        elif src_op in REG_SIRA:
            src32 = once_b[1 + REG_SIRA.index(src_op)]
            src16 = src32 & 0xFFFF
            kayit_kaynak = (src_op, src_op)
    if dst_op:
        if dst_op in R16_MAP:
            r32 = R16_MAP[dst_op]
            if sonra_b is not None:
                dst_val = sonra_b[1 + REG_SIRA.index(r32)] & 0xFFFF
        elif dst_op in REG_SIRA:
            if sonra_b is not None:
                dst_val = sonra_b[1 + REG_SIRA.index(dst_op)]
    sifir_kaynak = (src32 is not None and (src32 & (0xFFFF if kayit_kaynak and
                                                    kayit_kaynak[0] in R16_MAP else 0xFFFFFFFF)) == 0)
    pinler.append({
        'insn': n0, 'eip': hex(eip0), 'op': f'{mn0} {op0}',
        'okuyucu_insn': INSN[j], 'okuyucu': f'{mn_y} {op_y}',
        'aradaki_guvenli': adim, 'pf_gozlenen': pf_go,
        'yontem': yontem, 'belirsiz': belirsiz,
        'src_op': src_op, 'src16': hex(src16) if src16 is not None else None,
        'src32': hex(src32) if src32 is not None else None,
        'dst_yeni': hex(dst_val) if dst_val is not None else None,
        'sifir_kaynak': bool(sifir_kaynak),
        'overlay_yakin': yakın_overlay,
    })

print(f'zincir: pin={len(pinler)} · ölü(bayrak-yazan)={sayac_yazar} · '
      f'pencere={sayac_pencere} · dış/çözülemedi={sayac_dis}', flush=True)
print(f'{time.time()-T:.0f} sn', flush=True)

# ---------- 7) hipotez bataryası ----------
net = [p for p in pinler if not p['belirsiz'] and p['pf_gozlenen'] is not None]
print(f'\nnet pin: {len(net)}')
HIP = {}
for isim, f_ in [
    ('H1_sonuc8',  lambda s8, s16, s32, r: parite(r & 0xFF) if r is not None else None),
    ('H1_sonuc16', lambda s8, s16, s32, r: parite(r & 0xFFFF) if r is not None else None),
    ('H1_sonuc32', lambda s8, s16, s32, r: parite(r & 0xFFFFFFFF) if r is not None else None),
    ('H2a_kaynak16', lambda s8, s16, s32, r: parite(s16) if s16 is not None else None),
    ('H2b_kaynak32', lambda s8, s16, s32, r: parite(s32) if s32 is not None else None),
    ('H2c_kaynak8', lambda s8, s16, s32, r: parite(s8) if s8 is not None else None),
    ('H4_herzaman1', lambda s8, s16, s32, r: 1),
    ('H0_herzaman0', lambda s8, s16, s32, r: 0),
]:
    uyum = toplam = 0
    for p in net:
        s16 = int(p['src16'], 16) if p['src16'] else None
        s32 = int(p['src32'], 16) if p['src32'] else None
        s8 = (s32 or 0) & 0xFF if s32 is not None else None
        r = int(p['dst_yeni'], 16) if p['dst_yeni'] else None
        b = f_(s8, s16, s32, r)
        if b is None:
            continue
        toplam += 1
        if b == p['pf_gozlenen']:
            uyum += 1
    HIP[isim] = {'uyum': uyum, 'toplam': toplam,
                 'gecti': uyum == toplam and toplam > 0}
    print(f"  {isim:15s}: {uyum}/{toplam} {'✓' if HIP[isim]['gecti'] else '✗'}")

# kaynak=0 davranışları (hedef tanımsız sorunu)
sifirlar = [p for p in pinler if p['sifir_kaynak']]
json.dump({'pinler': pinler, 'hipotezler': HIP,
           'istat': {'bsfbsr_toplam': len(bsf_idx), 'pin': len(pinler),
                     'net_pin': len(net), 'olu_bayrakyazan': sayac_yazar,
                     'pencere_bitti': sayac_pencere, 'dis': sayac_dis,
                     'sifir_kaynak': len(sifirlar)}},
          open(f'{W}/v420_2a_pfbsf_pinler.json', 'w'), indent=1)
print(f'\n→ v420_2a_pfbsf_pinler.json · {time.time()-T:.0f} sn')
for p in net[:12]:
    print(f"  #{p['insn']:,} {p['op']} | {p['okuyucu']} → PF={p['pf_gozlenen']} "
          f"(src16={p['src16']} src32={p['src32']} dst={p['dst_yeni']})")
