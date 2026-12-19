#!/usr/bin/env python3
"""V482-1: zbagent.exe RE — pc_cmd işleyicisinin cross-reference analizi.

Yöntem:
 1) strings -t x ile hedef stringlerin dosya ofseti -> pefile ile VA.
 2) objdump -d (intel) disassembly -> /tmp/zb.asm (bir kez).
 3) Hedef VA'lara rip-relative atıf yapan satırlar (objdump '# 0x..' yorumları).
 4) Xref penceresinde (±90 satır) geçen TÜM '# 0x...' adreslerini
    string'e çöz -> işleyicinin beklediği JSON alanları / karşılaştırmalar.
Çıktı: scripts/v482_1_re_rapor.txt
"""
import subprocess, re, os, bisect, json

EXE = '/home/z/my-project/zbx4/zbagent.exe'
ASM = '/tmp/zb.asm'
RAPOR = '/home/z/my-project/scripts/v482_1_re_rapor.txt'

# ---- 1. stringler ----
cik = subprocess.run(['strings', '-t', 'x', EXE], capture_output=True, text=True).stdout
str_ofset = {}   # ofset -> string
for satir in cik.splitlines():
    m = re.match(r'\s*([0-9a-f]+)\s(.+)$', satir)
    if m:
        str_ofset[int(m.group(1), 16)] = m.group(2)

import pefile
pe = pefile.PE(EXE)
bolumler = [(s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress, s.SizeOfRawData,
             s.Name.decode().rstrip(chr(0))) for s in pe.sections]

def ofset_to_va(off):
    for pr, sr, va, vs, ad in bolumler:
        if pr <= off < pr + sr:
            return va + (off - pr)
    return None

def va_to_ofset(v):
    for pr, sr, va, vs, ad in bolumler:
        if va <= v < va + vs:
            return pr + (v - va)
    return None

# VA -> yazi cozumleyici (yazi VE binary veri)
va_yazi = {}
for off, y in str_ofset.items():
    v = ofset_to_va(off)
    if v:
        va_yazi[v] = y

hedefler = {}
for anahtar in ['/pc_cmd', '/pc_evt', '/presence', 'ZBX4.', 'session_id',
                'auth_token', 'encryption_key']:
    for off, y in str_ofset.items():
        if anahtar in y:
            v = ofset_to_va(off)
            if v and anahtar not in hedefler:
                hedefler[anahtar] = (v, off, y[:80])

# ---- 2. disassembly ----
if not os.path.exists(ASM) or os.path.getsize(ASM) < 1000:
    with open(ASM, 'w') as f:
        subprocess.run(['objdump', '-d', '-M', 'intel', '--no-show-raw-insn',
                        EXE], stdout=f, stderr=subprocess.DEVNULL)
satirlar = open(ASM, errors='replace').read().splitlines()
print(f'[disasm] {len(satirlar)} satir')

# '#' yorumlu rip-relative hedef adreslerini topla
HEX = re.compile(r'#\s*((?:0x)?[0-9a-f]{6,12})\b')
xref_harita = {}   # hedef_va_hex(int) -> [satir_no]
for i, s in enumerate(satirlar):
    for m in HEX.finditer(s):
        try:
            v = int(m.group(1), 16)
        except ValueError:
            continue
        xref_harita.setdefault(v, []).append(i)

rapor = []
rapor.append('=== ZBAGENT RE — pc_cmd / pc_evt isleyicileri ===')
rapor.append(f'hedef stringler: {[(k, hex(v[0])) for k, v in hedefler.items()]}')

for anahtar, (va, off, tam) in sorted(hedefler.items()):
    rapor.append(f'\n########## "{anahtar}" VA={hex(va)} string="{tam}"')
    xs = xref_harita.get(va, [])
    rapor.append(f'xref sayisi: {len(xs)} -> satirlar {xs[:12]}')
    for xn in xs[:4]:
        alt, ust = max(0, xn - 12), min(len(satirlar), xn + 12)
        rapor.append(f'\n  ---- xref @{satirlar[xn].split(":")[0]} ----')
        for s in satirlar[alt:ust]:
            rapor.append('   ' + s[:150])
        # pencerede gecen diger string adreslerini coz
        gecen = set()
        for s in satirlar[alt:ust]:
            for m in HEX.finditer(s):
                try:
                    v = int(m.group(1), 16)
                except ValueError:
                    continue
                if v in va_yazi and v != va:
                    gecen.add((hex(v), va_yazi[v][:70]))
        if gecen:
            rapor.append('  [pencere stringleri]: ' + ' | '.join(f'{a}:{b}' for a, b in sorted(gecen)[:25]))

# ---- 3. JSON anahtar taramasi: .rdata icinde citli dizeler ----
rapor.append('\n=== citli kisa stringler (json anahtari adaylari) ===')
adaylar = [y for y in str_ofset.values() if 2 <= len(y) <= 12 and
           re.fullmatch(r'[a-z_]{2,12}', y)]
for a in ['type', 'token', 'cmd', 'args', 'from', 'result', 'ret', 'ts',
          'data', 'error', 'to', 'params', 'id', 'status']:
    es = [y for y in adaylar if y == a]
    if es:
        off = [o for o, y in str_ofset.items() if y == a]
        rapor.append(f'  "{a}" BULUNDU ofset={[hex(o) for o in off[:4]]} VA={[hex(ofset_to_va(o) or 0) for o in off[:4]]}')
    else:
        rapor.append(f'  "{a}" yok')

metin = '\n'.join(rapor)
open(RAPOR, 'w', encoding='utf-8').write(metin)
print(metin[:6000])
print(f'\n[kayit] {RAPOR}')
