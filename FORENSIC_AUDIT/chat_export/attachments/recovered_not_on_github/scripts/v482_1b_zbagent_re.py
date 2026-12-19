#!/usr/bin/env python3
"""V482-1b: zbagent RE — ImajBase duzeltmesi + string havuzu soymasi.

Duzeltmeler:
 - xref eslesmesi VA = ImageBase + RVA ile yapilir (objdump mutlak adres).
 - /pc_cmd civari string havuzu ham olarak soyulur (+-800B) —
   konu eki + JSON zarf format ayni havuzda yatiyor olabilir.
 - 'cmd'/'token' iceren TUM stringler listelenir (serilestirici formatlari).
Cikti: scripts/v482_1b_re_rapor.txt
"""
import subprocess, re, json
import pefile

EXE = '/home/z/my-project/zbx4/zbagent.exe'
ASM = '/tmp/zb.asm'
RAPOR = '/home/z/my-project/scripts/v482_1b_re_rapor.txt'

pe = pefile.PE(EXE)
IMG = pe.OPTIONAL_HEADER.ImageBase
print(f'ImageBase: {hex(IMG)}')
bolumler = [(s.PointerToRawData, s.SizeOfRawData, s.VirtualAddress,
             s.Misc_VirtualSize, s.Name.decode().rstrip(chr(0))) for s in pe.sections]

def rva_to_ofset(rva):
    for pr, sr, va, vs, ad in bolumler:
        if va <= rva < va + vs:
            return pr + (rva - va)
    return None

ham = open(EXE, 'rb').read()

def havuz(rva, geri=800, ileri=800):
    """rva civarini dosyadan soyp, okunabilir satirlar halinde dondurur."""
    off = rva_to_ofset(rva)
    if off is None:
        return []
    alt, ust = max(0, off - geri), min(len(ham), off + ileri)
    parca = ham[alt:ust]
    satirlar = []
    for m in re.finditer(rb'[\x20-\x7e]{4,}', parca):
        satirlar.append((hex(IMG + alt - (alt - alt) + (m.start() + alt - off)), m.group().decode('ascii', 'replace')))
    # adres etiketleri basit tut: sadece string
    return [m.group().decode('ascii', 'replace') for m in re.finditer(rb'[\x20-\x7e]{4,}', parca)]

# ---- xref (ImajBase duzeltmesi) ----
if True:
    import os
    if not os.path.exists(ASM) or os.path.getsize(ASM) < 1000:
        with open(ASM, 'w') as f:
            subprocess.run(['objdump', '-d', '-M', 'intel', '--no-show-raw-insn',
                            EXE], stdout=f, stderr=subprocess.DEVNULL)
satirlar = open(ASM, errors='replace').read().splitlines()
HEX = re.compile(r'#\s*((?:0x)?[0-9a-f]{6,12})\b')
xref_harita = {}
for i, s in enumerate(satirlar):
    for m in HEX.finditer(s):
        try:
            v = int(m.group(1), 16)
        except ValueError:
            continue
        xref_harita.setdefault(v, []).append(i)

cik = subprocess.run(['strings', '-n', '4', '-t', 'x', EXE], capture_output=True, text=True).stdout
str_ofset = {}
for satir in cik.splitlines():
    m = re.match(r'\s*([0-9a-f]+)\s(.+)$', satir)
    if m:
        str_ofset[int(m.group(1), 16)] = m.group(2)

def rva_of_string(s):
    for off, y in str_ofset.items():
        if y == s or (s in y and len(y) < len(s) + 30):
            for pr, sr, va, vs, ad in bolumler:
                if pr <= off < pr + sr:
                    return va + (off - pr)
    return None

rapor = []
rapor.append(f'ImageBase={hex(IMG)}  disasm={len(satirlar)} satir')

# 1) hedef stringler icin GERCEK xref
for s in ['/pc_cmd', '/pc_evt', '/presence', 'ZBX4.', 'args']:
    rva = rva_of_string(s)
    if rva is None:
        rapor.append(f'\n"{s}": rva bulunamadi')
        continue
    mutlak = IMG + rva
    xs = xref_harita.get(mutlak, [])
    rapor.append(f'\n########## "{s}" RVA={hex(rva)} mutlak={hex(mutlak)} xref={len(xs)}')
    for xn in xs[:3]:
        rapor.append(f'  ---- xref @ satir {xn} ----')
        for lin in satirlar[max(0, xn - 6):xn + 6]:
            rapor.append('     ' + lin[:160])
        # cevredeki rip-hedefleri string'e coz
        cevre = set()
        for lin in satirlar[max(0, xn - 25):xn + 25]:
            for m2 in HEX.finditer(lin):
                try:
                    v2 = int(m2.group(1), 16)
                except ValueError:
                    continue
                o2 = None
                rva2 = v2 - IMG
                for pr, sr, va, vs, ad in bolumler:
                    if va <= rva2 < va + vs:
                        o2 = pr + (rva2 - va)
                        break
                if o2 is not None:
                    # o2 ofsetindeki C stringi
                    end = ham.find(b'\x00', o2)
                    bs = ham[o2:end]
                    if 3 <= len(bs) <= 90 and all(32 <= b < 127 for b in bs):
                        cevre.add(bs.decode())
        if cevre:
            rapor.append('  [cevre stringleri]: ' + ' | '.join(sorted(cevre)[:30]))

# 2) 'cmd' ve 'token' iceren stringler (serilestirici formatlari)
rapor.append('\n=== cmd/token iceren stringler ===')
for off, y in str_ofset.items():
    if ('cmd' in y or 'token' in y or '"ts"' in y or '"id"' in y) and len(y) < 160:
        rapor.append(f'  @{hex(off)}: {y!r}')

# 3) /pc_cmd civari string havuzu
for s in ['/pc_cmd', 'args']:
    rva = rva_of_string(s)
    if rva:
        rapor.append(f'\n=== "{s}" havuz cevresi ===')
        for sat in havuz(rva)[:60]:
            rapor.append('   | ' + sat[:130])

metin = '\n'.join(rapor)
open(RAPOR, 'w', encoding='utf-8').write(metin)
print(metin[:7000])
print(f'\n[kayit] {RAPOR}')
