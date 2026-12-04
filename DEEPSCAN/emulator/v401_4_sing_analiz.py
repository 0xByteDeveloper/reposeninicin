#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-4: SING DEĞER-AKIŞI ANALİZİ (v401b verisi).
A) EIPS 0x10b79f4d (süpürme-çıkış mağazası) → SING'in TÜM segment CRC'leri
   (eax=CRC, edi=hücre) + yazmaç anlık görüntüleri → anahtar süpürme-evrimi
   (MOB'daki sabit-EBX deseninin SING izdüşümü)
B) statik doğrulama: SING segment CRC'leri ↔ PAKETLİ dosya baytları (birebir?)
C) keylog [131M,141.32M] → süpürme-sonu anahtar kaderi + zehir k_sing
D) cmp-günlüğü [139.7M,141.31M] → VERDICT CMP AVI:
   aile formülü R = ~rol1((w ^ k) − C), C=0x4b994f98 (MOB aile-sabiti):
   her cmp kaydı × yazmaç çifti (R, k) → w = (ror1(~R) + C) ^ k → w statik
   imaj dword'u mu? → hit = verdict sitesi + w + k_sing + S (cmp-imm)
   → k_design_sing = w ^ (ror1(~S) + C) → Δk_sing ↔ Δk_MOB (0x8a231d78)!
"""
import json, struct
import numpy as np

W379 = '/home/z/my-project/work/v379'
SP = open('/home/z/my-project/work/binaries/Singularity_final.dll', 'rb').read()
BASE = 0x10000000
M = 0xFFFFFFFF

def secs(f):
    pe = struct.unpack_from('<I', f, 0x3C)[0]
    nsec = struct.unpack_from('<H', f, pe + 6)[0]
    opt = struct.unpack_from('<H', f, pe + 20)[0]
    st0 = pe + 24 + opt
    out = []
    for k in range(nsec):
        nm = f[st0+40*k:st0+40*k+8].decode(errors='replace').rstrip('\x00')
        vsz, va, rsz, ra = struct.unpack_from('<IIII', f, st0 + 40*k + 8)
        out.append((nm, va, vsz, rsz, ra))
    return out

SS = secs(SP)
def va2bolum(va):
    rva = va - BASE
    for nm, sva, vsz, rsz, ra in SS:
        if sva <= rva < sva + max(vsz, rsz):
            return (nm, sva, rsz, ra)
    return None

def baytlar(va, n):
    """imaj baytları (paketli dosya — emülatörün eşlediği)"""
    rva = va - BASE
    if 0 <= rva < 0x400:
        return SP[rva:rva+n]
    b = va2bolum(va)
    if b is None:
        return None
    nm, sva, rsz, ra = b
    o = rva - sva
    if o + n <= rsz:
        return SP[ra+o:ra+o+n]
    # sanal kuyruk: sıfır doldur
    var = SP[ra+o:ra+rsz] if o < rsz else b''
    return var + b'\x00' * (n - len(var))

TAB = [0]*256
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    TAB[i] = c

def crc32_bas(n, data):
    s = 0
    for b in data:
        s = (s >> 8) ^ TAB[(b ^ s) & 0xFF]
    return (~s) & 0xFFFFFFFF

# ---------- A) EIPS segment mağazaları ----------
eips = json.load(open(f'{W379}/v401b_eips_log.json'))
magaza = [r for r in eips if r[1] == 0x10b79f4d]
print(f"A) EIPS kaydı: {len(eips)} · mağaza (0x10b79f4d): {len(magaza)}")
print(f"   ilk 3: {[(r[0], hex(r[2]), hex(r[7])) for r in magaza[:3]]}")

# ---------- B) statik doğrulama ----------
print(f"\nB) statik doğrulama (paketli dosya baytları):")
es, fz = 0, 0
seg_list = []
for i, r in enumerate(magaza):
    insn, _, eax, ebx, ecx, edx, esi, edi, ebp, esp = r
    crc_m = eax  # SING: durum EAX
    # segment aralığı: önceki mağaza EAX'inden bu kayıttaki... — SING'de eax=CRC
    seg_list.append((insn, crc_m, ebx, edi))
# segment başlangıçları: img-ring'den mi? Şimdilik CRC doğrulaması için
# img-ring koşusu analizine bırak; burada anahtar-evrimi:
ebx_set = set(r[3] for r in magaza)
print(f"   mağazalarda EBX tekil değer: {len(ebx_set)} → {'SABIT 0x%x' % list(ebx_set)[0] if len(ebx_set)==1 else 'DEĞİŞİYOR'}")
edi_set = set(r[7] for r in magaza)
print(f"   hücre (EDI): {len(edi_set)} tekil → {[hex(x) for x in list(edi_set)[:4]]}")

# ---------- C) keylog: anahtar kaderi ----------
kl = json.load(open(f'{W379}/v401b_keylog.json'))
print(f"\nC) keylog kaydı: {len(kl):,} · aralık #{kl[0][0]:,} — #{kl[-1][0]:,}")
# süpürme sonu (#131.9M) civarı EBX
penc = [r for r in kl if 131_900_000 <= r[0] <= 132_100_000]
if penc:
    print(f"   süpürme-sonu EBX örnekleri: {[hex(r[2]) for r in penc[:6]]}")
# son 30
print("   son 12 EBX değişimi:")
for r in kl[-12:]:
    print(f"     #{r[0]:,} yazıcı=0x{r[1]:08x} EBX=0x{r[2]:08x}")

# ---------- D) verdict cmp avı ----------
print(f"\nD) VERDICT CMP AVI (aile formülü testi):")
cmp_log = json.load(open(f'{W379}/v401b_cmp_log.json'))
print(f"   cmp kaydı: {len(cmp_log):,}")
# statik dword seti (.UzA2 + PE başlık + reloc + rsrc — hizasız TÜM pencereler)
uz = [s for s in SS if s[0] == '.UzA2'][0]
nm, sva, vsz, rsz, ra = uz
blob = SP[ra:ra+rsz]
arr = np.frombuffer(blob, dtype=np.uint8)
# hizasız dword değerleri: kayan pencere → tüm konumlardan LE dword
n = len(arr) - 3
degerler = (arr[0:n].astype(np.uint64) | arr[1:n+1].astype(np.uint64) << 8 |
            arr[2:n+2].astype(np.uint64) << 16 | arr[3:n+3].astype(np.uint64) << 24)
statik_set = np.unique(degerler)
print(f"   statik .UzA2 dword havuzu: {len(statik_set):,} tekil değer")
statik_arama = set(int(x) for x in statik_set[::max(1, len(statik_set)//4000000)])  # hız için seyrek değil — tam:
statik_arama = set(int(x) for x in statik_set)

def ror1(x): return ((x >> 1) | (x << 31)) & M
def rol1(x): return ((x << 1) | (x >> 31)) & M

C_MOB = 0x4b994f98
REG_AD = {2: 'eax', 3: 'ebx', 4: 'ecx', 5: 'edx', 6: 'esi', 7: 'edi', 8: 'ebp', 9: 'esp'}
hitler = []
REG_AD = {2: 'EAX', 3: 'EBX', 4: 'ECX', 5: 'EDX', 6: 'ESI', 7: 'EDI', 8: 'EBP', 9: 'ESP'}
for kay in cmp_log:
    insn, addr, op, regs = kay[0], kay[1], kay[2], kay[3]
    # cmp reg, imm32 → op_str çözümle
    parca = op.split()
    if parca[0] not in ('cmp', 'test') or ',' not in op:
        continue
    sol, sag = [x.strip() for x in ' '.join(parca[1:]).split(',', 1)]
    if not sag.startswith('0x'):
        continue
    try:
        S = int(sag, 16)
    except ValueError:
        continue
    if S < 0x10000:  # küçük sabitler — çöp obfuscation
        continue
    regidx = {'eax': 2, 'ebx': 3, 'ecx': 4, 'edx': 5, 'esi': 6, 'edi': 7, 'ebp': 8, 'esp': 9}.get(sol.lower())
    if regidx is None:
        continue
    R = regs[REG_AD[regidx]]
    # her yazmaç k adayı için w = (ror1(~R) + C) ^ k
    for ki in (2, 3, 4, 5, 6, 7, 8, 9):
        k = regs[REG_AD[ki]]
        if k == R or k == 0:
            continue
        w = (ror1(~R & M) + C_MOB) & M
        w = (w ^ k) & M
        if w in statik_arama:
            k_design = (w ^ (ror1(~S & M) + C_MOB)) & M
            hitler.append((insn, addr, op, sol.lower(), R, REG_AD[ki].lower(), k,
                           hex(w), hex(S), hex(k_design), hex(k ^ k_design)))
print(f"   aile-formülü hit sayısı: {len(hitler)}")
for h in hitler[:20]:
    print(f"     #{h[0]:,} 0x{h[1]} {h[2]}: R({h[3]})=0x{h[4]:08x} k({h[5]})=0x{h[6]:08x} "
          f"w=0x{int(h[7],16):08x} S=0x{int(h[8],16):08x} → k_design=0x{int(h[9],16):08x} Δk_sing=0x{int(h[10],16):08x}")

json.dump({'magaza_sing': [(r[0], hex(r[2]), hex(r[3]), hex(r[7])) for r in magaza],
           'hitler': hitler}, open('/home/z/my-project/work/v380/v401_sing_deger_akisi.json', 'w'))
print("\n→ v401_sing_deger_akisi.json")
