#!/usr/bin/env python3
"""V382-1c: TAM GERİ ÜRETİM — kör pencere İLK BÖLÜMÜ.
C(-105) (karakter 1 çevrimi, kl[2119] #123,263,220) başlangıçlı SÜREKLİ koşu:
  - Bellek: C(0)-başı belleği 105 çevrim GERİ sarılır (sayaç=1, ptr=0x2f711e,
    aux=0x2f7f00, junk=0x93 deneme, buffer pozisyon≥1 sıfır — pozisyon 0 GERÇEK
    değer korunur: C(0) belleği snapshot'tan gerçek karakterle dolu)
  - IV: kl[2119] (EBX=0x822cdc11 ESI=0x106a3fcf EBP=0x2f710c) + sabit desen
    (ECX=0xB8 EAX=0 EDX=0 EDI=0x10b86628 ESP=0x2f705c EIP0=0x1056f606)
  - Doğal yol: [0x10615f1e]=0x5dbd48fd tohumu → ölüm 0x50bc3f64
Doğrulama: kl[2120:] 157,819 kayıt (insn# dahil) + yazmalar (olay_yazma,
#126,649,817+) + yığın okumaları (olay_okuma, tüm erken bölge) + akış okumaları.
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
oo = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
J105 = 2119                      # C(-105)-başı-2 kaydı (yazar 0x1056f604, EBX=0x822cdc11)
assert kl[J105][1] == 0x1056f604 and kl[J105][2] == 0x822cdc11

# ---- referans: C(0)-başı belleği (redo kurulumu + kısa koşu) ----
kM2 = kl[M - 2]
insn0_ref = kM2[0] + 1
ins0r = next(md.disasm(img_read(kM2[1], 16), kM2[1]))
EIP0r = ins0r.address + ins0r.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0_ref][-1]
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


t_ref = time.time()
cpu = CPU()
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b
for w in yo:
    if sInsn < w[0] < insn0_ref:
        adr, sz, val = int(w[1], 16), w[2], int(w[3], 16)
        for j in range(sz):
            cpu.mem[adr + j] = (val >> (8 * j)) & 0xFF
cpu.mem_write(0x105cd070, 4, 0x77802b40)
cpu.mem_write(0x105cd09c, 4, 0x77a029f0)
cpu.mem_write(0x105cd0a0, 4, 0x77a02a60)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = kM2[4], kM2[2], kM2[3]
cpu.R['edi'], cpu.R['esp'] = 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = 0, 0, 0xB8
cpu.tsc_tohum = {128059696: 0x1e8834c7}
cpu.eip = EIP0r
cpu._kl_last = kM2[2]
hedef_ref = kl[M - 1:]
insn_say = insn0_ref
ki = 0
C0_BELLEK = None
while insn_say < insn0_ref + 2000:
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    ham = img_read(cpu.eip, 16)
    if ham is None:
        break
    insn = next(md.disasm(ham, cpu.eip))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None and ki < len(hedef_ref):
            hg = hedef_ref[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                print(f'REF FARK kayıt {ki+1} kl #{hg[0]:,}'); sys.exit(1)
            ki += 1
            if hg[0] == kl[M][0]:
                C0_BELLEK = dict(cpu.mem)
                break
        else:
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    devam = calistir(cpu, insn)
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
assert C0_BELLEK is not None
print(f'REF koşu tamam ({time.time()-t_ref:.0f} sn) — C(0)-başı bellek {len(C0_BELLEK)} bayt')

# ---- GERİ SARMA k=105 (C(-105) = karakter 1 çevrimi) ----
K = 105
JUNK = 0x93


def dword_yaz(mem, addr, val):
    for i in range(4):
        mem[addr + i] = (val >> (8 * i)) & 0xFF


geri = dict(C0_BELLEK)
dword_yaz(geri, 0x2f708c, 0x6a - K)              # sayaç = 1
dword_yaz(geri, 0x2f70ec, 0x6a - K)
dword_yaz(geri, 0x2f706c, 0x2f71f0 - 2 * K)      # tampon ptr = 0x2f711e
dword_yaz(geri, 0x2f7088, 0x2f71f0 - 2 * K)
dword_yaz(geri, 0x2f70fc, 0x2f71f0 - 2 * K)
dword_yaz(geri, 0x2f7068, 0x2f7f69 - K)          # aux ptr = 0x2f7f00
dword_yaz(geri, 0x2f7070, 0x2f7f69 - K)
dword_yaz(geri, 0x2f7074, JUNK)
dword_yaz(geri, 0x2f70f8, JUNK)
# buffer: pozisyon < 106-K=1 korunur (karakter 0 GERÇEK), ≥1 sıfırlanır
for p in range(106 - K, 130):
    a = 0x2f711c + 2 * p
    geri[a] = 0
    geri[a + 1] = 0
print(f'geri sarma k={K}: sayaç=1, ptr=0x2f711e, aux=0x2f7f00, junk={JUNK:#x}, buffer poz≥1 sıfır')
print(f"  buffer pozisyon 0 (gerçek): {int.from_bytes(bytes(geri.get(0x2f711c+i, 0) for i in range(4)), 'little'):#x}")

# ---- ANA KOŞU: C(-105)'ten ölüme ----
k2 = kl[J105]
insn0 = k2[0] + 1
EIP0 = 0x1056f606                                  # kl[2119] yazarı 0x1056f604 (2B) + boyut
print(f"ANA KOŞU başlangıç: #{insn0:,} (kl[J105] #{k2[0]:,}) IV: EBX={k2[2]:#x} ESI={k2[3]:#x} EBP={k2[4]:#x}")

cpu = CPU()
cpu.mem.update(geri)
cpu.mem_write(0x105cd070, 4, 0x77802b40)           # GMFNW thunk
cpu.mem_write(0x105cd09c, 4, 0x77a029f0)           # GPWS thunk
cpu.mem_write(0x105cd0a0, 4, 0x77a02a60)           # GWOI thunk
cpu.mem_write(0x10615f1e, 4, 0x5dbd48fd)           # doğal yol (v378a ölümü)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k2[4], k2[2], k2[3]
cpu.R['edi'], cpu.R['esp'] = 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = 0, 0, 0xB8
cpu.tsc_tohum = {128059696: 0x1e8834c7}
cpu.eip = EIP0
cpu._kl_last = k2[2]

GERCEK_MR = CPU.mem_read
GERCEK_MW = CPU.mem_write
yigin_okuma = []      # (insn+1, addr, value) — yığın dword
akis_okuma = []       # üç akış bölgesi
karakterler = []


def mr_hook(self, addr, n, eip):
    v = GERCEK_MR(self, addr, n, eip)
    a = addr & M32
    if n == 4 and 0x2f6000 <= a < 0x2f8000:
        yigin_okuma.append((self.insn + 1, a, v))
    elif (0x10b86600 <= a < 0x10b86800 or 0x10607b00 <= a < 0x10607d00
          or 0x10ba4c60 <= a < 0x10ba4e80):
        akis_okuma.append((self.insn + 1, a, n, v))
    return v


def mw_hook(self, addr, n, v):
    if self.eip == 0x10789d5a and n == 2:
        karakterler.append((self.insn + 1, addr, v))
    GERCEK_MW(self, addr, n, v)


CPU.mem_read = mr_hook
CPU.mem_write = mw_hook
yazma_iz = []
_orig_mw = CPU.mem_write


def mw_hook2(self, addr, n, v):
    a = addr & M32
    if 0x2f6000 <= a < 0x2f8000:
        yazma_iz.append((self.insn + 1, self.eip, a, n, v))
    _orig_mw(self, addr, n, v)


CPU.mem_write = mw_hook2

hedef = kl[J105 + 1:]         # 157,819 kayıt (#123,263,242 → #128,058,017)
print(f'hedef: {len(hedef):,} kayıt (#{hedef[0][0]:,} → #{hedef[-1][0]:,})')
GERCEK_OLUM = 0x50bc3f64
asamalar = {1096 * 3: '3 çevrim', M - 1 - (J105 + 1): 'REDO ÇAKIŞMA noktası (kl[M-1])',
            len(hedef): 'TÜM KAYITLAR — ölüm penceresi'}
insn_say = insn0
ki = 0
hata = None
olum = None
t0 = time.time()
MAKS = insn0 + 5_200_000
log_temizleme_sonrasi = insn0
SON_KAYIT_INSN = hedef[-1][0]
BITIS_GECIKME = 120          # hedef bitince +120 talimat (ölüm üretimi)
kayitlar_bitti = False

while insn_say < MAKS:
    if kayitlar_bitti and insn_say >= SON_KAYIT_INSN + BITIS_GECIKME:
        break
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    ham = img_read(cpu.eip, 16)
    if ham is None:
        if cpu.eip == GERCEK_OLUM:
            olum = (insn_say + 1, cpu.eip)
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,}'
        break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x} @ #{insn_say:,}'; break
    ebx_simdi = cpu.R['ebx']
    if not kayitlar_bitti and ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None and ki < len(hedef):
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                hata = (f'FARK kayıt {ki+1}/{len(hedef)}: kl #{hg[0]:,} '
                        f'EBX={hg[2]:#x}/{ebx_simdi:#x} ESI={hg[3]:#x}/{cpu.R["esi"]:#x} '
                        f'EBP={hg[4]:#x}/{cpu.R["ebp"]:#x} @#{cpu._kl_prev[0]:,}')
                break
            ki += 1
            if ki in asamalar:
                print(f'  >>> {asamalar[ki]} — {ki:,} kayıt ✓ (#{insn_say:,}, {time.time()-t0:.0f} sn)')
            if ki >= len(hedef):
                kayitlar_bitti = True
                print(f'  >>> TÜM KAYITLAR eşitti — ölüm penceresi (+{BITIS_GECIKME} talimat)')
        else:
            ki += 1
            if ki >= len(hedef):
                kayitlar_bitti = True
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,} (eip {cpu.eip:#x})'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    # okuma-log şişkinliği kontrolü (500k insn'de bir motor içi log'u boşalt)
    if insn_say - log_temizleme_sonrasi > 500_000:
        cpu.okuma_log = []
        log_temizleme_sonrasi = insn_say

dt = time.time() - t0
print(f'\n{"="*70}')
print(f'ANA SONUÇ: {ki:,}/{len(hedef):,} kayıt birebir ({100*ki/len(hedef):.1f}%) — '
      f'insn #{insn_say:,}, {dt:.0f} sn')
print(f'  hata: {hata}')
print(f'  ölüm: {"ÜRETİLDİ " + hex(olum[1]) + " @#" + f"{olum[0]:,}" if olum else "—"}'
      f' (gerçek: 0x50bc3f64 @#128,058,031)')

# ---- yazma doğrulaması (log kapsamı: insn >= LOG_BAS) ----
LOG_BAS = yo[0][0]
gercek_y = {}
for w in yo:
    if insn0 <= w[0] < insn_say:
        gercek_y.setdefault(w[0], []).append((int(w[1], 16), w[2], int(w[3], 16)))
motor_y = {}
for (i, e, a, n, v) in yazma_iz:
    if LOG_BAS <= i < insn_say:      # yalnız log kapsamındaki insn'ler
        motor_y.setdefault(i, []).append((a, n, v))
es_y = 0
fark_y = 0
ilk_fark_y = None
for i in sorted(set(gercek_y) | set(motor_y)):
    if sorted(gercek_y.get(i, [])) == sorted(motor_y.get(i, [])):
        es_y += 1
    else:
        fark_y += 1
        if ilk_fark_y is None:
            ilk_fark_y = (i, gercek_y.get(i), motor_y.get(i))
print(f'\nYAZMA: {es_y:,} insn birebir, {fark_y} fark (log kapsam insn: {len(gercek_y):,})')
if ilk_fark_y:
    print(f'  İLK FARK #{ilk_fark_y[0]:,}: gerçek {ilk_fark_y[1]} motor {ilk_fark_y[2]}')

# ---- yığın okuma doğrulaması ----
gercek_o = {}
for r in oo:
    if insn0 <= r[0] < insn_say:
        gercek_o.setdefault(r[0], []).append((int(r[1], 16), int(r[2], 16)))
motor_o = {}
for (i, a, v) in yigin_okuma:
    if insn0 <= i < insn_say:
        motor_o.setdefault(i, []).append((a, v))
es_o = 0
fark_o = 0
ilk_fark_o = None
for i in sorted(set(gercek_o) | set(motor_o)):
    if sorted(gercek_o.get(i, [])) == sorted(motor_o.get(i, [])):
        es_o += 1
    else:
        fark_o += 1
        if ilk_fark_o is None:
            ilk_fark_o = (i, gercek_o.get(i), motor_o.get(i))
print(f'YIĞIN OKUMA: {es_o:,} insn birebir, {fark_o} fark (gerçek insn: {len(gercek_o):,})')
if ilk_fark_o:
    print(f'  İLK FARK #{ilk_fark_o[0]:,}: gerçek {ilk_fark_o[1]} motor {ilk_fark_o[2]}')
# okuma farklarının dağılımı
_farkl = []
for i in sorted(set(gercek_o) | set(motor_o)):
    if sorted(gercek_o.get(i, [])) != sorted(motor_o.get(i, [])):
        _farkl.append(i)
if _farkl:
    print(f'  fark insn\'leri ({len(_farkl)}): {[f"#{i:,}" for i in _farkl[:12]]}')

# ---- akış okumaları (enc pozisyon dizisi) ----
enc_sira = [a for (_, a, n, v) in akis_okuma if 0x10ba4c60 <= a < 0x10ba4e80]
print(f'AKIŞ: enc okuma {len(enc_sira)}; ilk {len(set(enc_sira))} benzersiz; '
      f'min={min(enc_sira):#x} max={max(enc_sira):#x}')

mesaj = ''.join(chr(v) if 32 <= v < 127 else f'\\x{v:02x}' for (_, _, v) in karakterler)
print(f'\nMOTOR MESAJI ({len(karakterler)} karakter @0x10789d5a):')
print(f'  {mesaj!r}')

json.dump({'kayit': ki, 'toplam': len(hedef), 'hata': hata, 'olum': olum,
           'yazma_eslesen': es_y, 'yazma_fark': fark_y,
           'okuma_eslesen': es_o, 'okuma_fark': fark_o,
           'ilk_yazma_fark': ilk_fark_y, 'ilk_okuma_fark': ilk_fark_o,
           'enc_min': min(enc_sira) if enc_sira else None,
           'mesaj': mesaj, 'sure_sn': round(dt, 1)},
          open(f'{OUTD}/v382_1c_tamgeri.json', 'w'), indent=1)
print(f'\n→ {OUTD}/v382_1c_tamgeri.json')
