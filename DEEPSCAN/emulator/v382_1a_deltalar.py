#!/usr/bin/env python3
"""V382-1a: ÇEVRİM-SINIRI BELLEK YAKALAMA + DELTA ANALİZİ.
İnsn0'dan (doğrulanmış redo kurulumu) 4.5 çevrim koş; her çevrim başında
(kl kaydı #126,779,526 + 33,488×k) cpu.mem anlık görüntüsü al.
Ardışık çevrim bellekleri FARKLA → çevrim-başına delta hücreleri
(tampon karakterleri / sayaçlar / akış göstergeleri).
Ayrıca: çevrim yazma-setleri yapısal karşılaştırma + akış konum adımları
([edi] 0x10b866xx / key 0x10607b0f / enc 0x10ba4cxx).
"""
import sys, json, time, importlib.util

spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'
OUTD = f'{WORK}/v380'

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
k2 = kl[M - 2]
insn0 = k2[0] + 1
ins0 = next(md.disasm(img_read(k2[1], 16), k2[1]))
EIP0 = ins0.address + ins0.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]
YOL = "C:\\game\\metin2-mobware-v3.dll"


def api_emule(cpu, eip):
    import struct as _s
    esp = cpu.R['esp']
    ret = cpu.mem_read(esp, 4, eip)
    if eip == 0x77802b40:
        lpFn = cpu.mem_read(esp + 8, 4, eip)
        for i, by in enumerate(YOL.encode('utf-16-le') + b'\x00\x00'):
            cpu.mem[(lpFn + i) & M32] = by
        cpu.R['eax'] = len(YOL); cpu.R['esp'] = (esp + 4 + 12) & M32
    elif eip == 0x77a029f0:
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4) & M32
    elif eip == 0x77a02a60:
        nI = cpu.mem_read(esp + 8, 4, eip); pv = cpu.mem_read(esp + 12, 4, eip)
        if nI == 1:
            for i, by in enumerate(_s.pack('<III', 0, 0, 1)):
                cpu.mem[(pv + i) & M32] = by
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4 + 20) & M32
    else:
        raise ValueError(f'thunk {eip:#x}')
    return ret


cpu = CPU()
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b
for w in yo:
    if sInsn < w[0] < insn0:
        adr, sz, val = int(w[1], 16), w[2], int(w[3], 16)
        for j in range(sz):
            cpu.mem[adr + j] = (val >> (8 * j)) & 0xFF
cpu.mem_write(0x105cd070, 4, 0x77802b40)
cpu.mem_write(0x105cd09c, 4, 0x77a029f0)
cpu.mem_write(0x105cd0a0, 4, 0x77a02a60)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k2[4], k2[2], k2[3]
cpu.R['edi'], cpu.R['esp'] = 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = 0, 0, 0xB8
cpu.tsc_tohum = {128059696: 0x1e8834c7}
cpu.eip = EIP0
cpu._kl_last = k2[2]

# ---- okuma yakalayıcı: akış bölgeleri ----
GERCEK_MR = CPU.mem_read
akis_okuma = []   # (insn, addr, n, value) — üç akış bölgesi


def mr_hook(self, addr, n, eip):
    v = GERCEK_MR(self, addr, n, eip)
    a = addr & M32
    if (0x10b86600 <= a < 0x10b86800 or 0x10607b00 <= a < 0x10607d00
            or 0x10ba4c60 <= a < 0x10ba4e80):
        akis_okuma.append((self.insn + 1, a, n, v))
    return v


CPU.mem_read = mr_hook

# ---- yazma yakalayıcı: yığın ----
GERCEK_MW = CPU.mem_write
yazma_iz = []


def mw_hook(self, addr, n, v):
    a = addr & M32
    if 0x2f6000 <= a < 0x2f8000:
        yazma_iz.append((self.insn + 1, self.eip, a, n, v))
    GERCEK_MW(self, addr, n, v)


CPU.mem_write = mw_hook

# ---- koşu ----
hedef = kl[M - 1:]
CEV = 33488
SINIRLAR = [126779526 + CEV * k for k in range(6)]   # C(0)..C(5) başlangıçları
duraklar = {}    # k -> dict(addr->byte)  (eşleşen kayıt insn eşiği geçince)
esp_iz = []      # (insn, esp) — çevrim başlarında
kayit_esik = 0
insn_say = insn0
ki = 0
hata = None
t0 = time.time()
MAKS = insn0 + 210_000

while insn_say < MAKS and ki < len(hedef):
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    ham = img_read(cpu.eip, 16)
    if ham is None:
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,}'; break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x}'; break
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None and ki < len(hedef):
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                hata = f'FARK kayıt {ki+1} kl #{hg[0]:,}'; break
            ki += 1
            # çevrim sınırı geçildi mi? (eşleşen kayıt insn eşiği aştı)
            while kayit_esik < len(SINIRLAR) and hg[0] >= SINIRLAR[kayit_esik]:
                duraklar[kayit_esik] = dict(cpu.mem)
                esp_iz.append((hg[0], cpu.R['esp'], cpu.R['edi'], cpu.R['ecx'], cpu.R['eax'], cpu.R['edx']))
                kayit_esik += 1
        else:
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,}'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

dt = time.time() - t0
print(f'KOŞU: {ki}/{len(hedef)} kayıt, {len(duraklar)} çevrim sınırı yakalandı, '
      f'insn #{insn_say:,}, {dt:.0f} sn; hata: {hata}')

# ---- 1) bellek farkları ----
print('\n=== ÇEVRİM-SINIRI BELLEK FARKLARI ===')
farklar = {}
for k in range(len(duraklar) - 1):
    A, B = duraklar[k], duraklar[k + 1]
    ortak = set(A) | set(B)
    dfark = {a: (A.get(a, 0), B.get(a, 0)) for a in ortak if A.get(a, 0) != B.get(a, 0)}
    farklar[k] = dfark
    print(f'  C({k}) → C({k+1}): {len(dfark)} bayt fark')

# farkların adres gruplandırılması (dword bazlı)
print('\n=== DELTA HÜCRELERİ (dword gruplu, ilk farklar) ===')
delta_tablo = {}
for k, dfark in farklar.items():
    for a, (va, vb) in dfark.items():
        delta_tablo.setdefault(a, []).append((k, va, vb))

# dword düzeyinde birleştir: her değişen byte'ın dword'u
dword_fark = {}
for k, dfark in farklar.items():
    hucre = set()
    for a in dfark:
        hucre.add(a & ~3)
    for h in hucre:
        eski = int.from_bytes(bytes(duraklar[k].get(h + i, 0) for i in range(4)), 'little')
        yeni = int.from_bytes(bytes(duraklar[k + 1].get(h + i, 0) for i in range(4)), 'little')
        dword_fark.setdefault(h, []).append((k, eski, yeni))

print(f'dword-düzeyi delta hücre sayısı: {len(dword_fark)}')
for h in sorted(dword_fark):
    kayit = dword_fark[h]
    adimlar = [(y - x) & M32 for (_, x, y) in kayit]
    ayni_adim = len(set(adimlar)) == 1
    print(f'  [{h:#x}] ' + ' | '.join(f'C({k}):{x:#x}→{y:#x}' for (k, x, y) in kayit[:4])
          + ('' if len(kayit) <= 4 else f' ...({len(kayit)} geçiş)')
          + ('  [SABİT ADIM %+d]' % adimlar[0] if ayni_adim and adimlar[0] < 0x80000000
             else ('  [SABİT ADIM -%d]' % ((-adimlar[0]) & M32) if ayni_adim else '  [DEĞİŞKEN]')))

# ---- 2) yazma setleri yapısal ----
print('\n=== ÇEVRİM YAZMA-SETLERİ (yapısal) ===')
cev_yaz = {k: [] for k in range(len(duraklar))}
for (i, e, a, n, v) in yazma_iz:
    for k in range(len(duraklar) - 1):
        if SINIRLAR[k] <= i < SINIRLAR[k + 1]:
            cev_yaz[k].append((a, n, v, e))
            break
for k in range(len(cev_yaz) - 1):
    A = set((a, n, v) for (a, n, v, e) in cev_yaz[k])
    B = set((a, n, v) for (a, n, v, e) in cev_yaz[k + 1])
    sadece_A = A - B
    sadece_B = B - A
    print(f'  C({k})→C({k+1}): ortak {len(A & B)}, yalnız C({k}) {len(sadece_A)}, yalnız C({k+1}) {len(sadece_B)}')
    for (a, n, v) in sorted(sadece_A)[:6]:
        print(f'     yalnız C({k}): [{a:#x}] n={n} v={v:#x}')
    for (a, n, v) in sorted(sadece_B)[:6]:
        print(f'     yalnız C({k+1}): [{a:#x}] n={n} v={v:#x}')

# ---- 3) akış konum adımları ----
print('\n=== AKIŞ KONUMLARI (çevrim başına ilk okuma adresleri) ===')
for k in range(len(SINIRLAR) - 1):
    b0, b1 = SINIRLAR[k], SINIRLAR[k + 1]
    edi_r = [a for (i, a, n, v) in akis_okuma if b0 <= i < b1 and 0x10b86600 <= a < 0x10b86800]
    key_r = [a for (i, a, n, v) in akis_okuma if b0 <= i < b1 and 0x10607b00 <= a < 0x10607d00]
    enc_r = [a for (i, a, n, v) in akis_okuma if b0 <= i < b1 and 0x10ba4c60 <= a < 0x10ba4e80]
    print(f'  C({k}) #{b0:,}: [edi] {len(edi_r)} okuma, ilk {hex(edi_r[0]) if edi_r else "—"} son {hex(edi_r[-1]) if edi_r else "—"}'
          f' | key {len(key_r)} ilk {hex(key_r[0]) if key_r else "—"}'
          f' | enc {len(enc_r)} ilk {hex(enc_r[0]) if enc_r else "—"}')

# ---- 4) yazmaçlar çevrim başlarında ----
print('\n=== ÇEVRİM BAŞI YAZMAÇLARI (kayıt anında) ===')
for (ins, esp, edi, ecx, eax, edx) in esp_iz:
    print(f'  #{ins:,}: ESP={esp:#x} EDI={edi:#x} ECX={ecx:#x} EAX={eax:#x} EDX={edx:#x}')

json.dump({
    'kayit': ki, 'hata': hata,
    'sinirlar': SINIRLAR[:len(duraklar)],
    'durak_boyut': {str(k): len(d) for k, d in duraklar.items()},
    'dword_fark': {hex(h): v for h, v in dword_fark.items()},
    'esp_iz': [(i, esp, edi, ecx) for (i, esp, edi, ecx, _, _) in esp_iz],
    'akis_ilk': {str(k): {'edi': [a for (i, a, n, v) in akis_okuma if SINIRLAR[k] <= i < SINIRLAR[k+1] and 0x10b86600 <= a < 0x10b86800][:4],
                          'key': [a for (i, a, n, v) in akis_okuma if SINIRLAR[k] <= i < SINIRLAR[k+1] and 0x10607b00 <= a < 0x10607d00][:4],
                          'enc': [a for (i, a, n, v) in akis_okuma if SINIRLAR[k] <= i < SINIRLAR[k+1] and 0x10ba4c60 <= a < 0x10ba4e80][:4]}
              for k in range(len(duraklar) - 1)},
}, open(f'{OUTD}/v382_1a_deltalar.json', 'w'), indent=1)
print(f'\n→ {OUTD}/v382_1a_deltalar.json')
