#!/usr/bin/env python3
"""V383-2: v378c post-handshake TAM ÜRETİM — #128,178,817'ye (koşu sonu).
V382-2'deki farklar (kök neden çözümleri):
  1. LoadLibraryA → SAHTE USER32 İMAJI belleğe yazılır (build_fake_module —
     harness'in kendi üretimi; stub doğrulama: GPWS=0x77a029f0 ✓ GWOI=0x77a02a60 ✓
     GMFNW=0x77802b40 ✓). V382'de imaj YOKTU → `cmp word [0x77a00000], 'MZ'`
     başarısız → HATA yolu (sub eax,eax) → sapma #128,122,032.
  2. MessageBoxW thunk = 0x77a02bc0 (V382: 0x778029b0 YANLIŞ — stub_map kanıtı),
     FreeLibrary = 0x778029b0 (V382: 0x778029a0 YANLIŞ).
  3. TSC-tohum tablosu TAM (v378d rdtsc-değer kanca kayıtları — koşular arası
     deterministik: #128,107,971'de v378c ile birebir aynı değer kanıtlandı).
Doğrulama: kl 157,818 + v378c VE v378d yazma logları (çift kanıt) + EIPS + API-6.
"""
import sys, json, time, importlib.util

sys.path.insert(0, '/home/z/my-project/scripts')
spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
from v367b_fake_modules import build_fake_module, U32_EXPORTS

WORK = '/home/z/my-project/work'
OUTD = f'{WORK}/v380'

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
yc = json.load(open(f'{WORK}/v378/v378c_olay_yazma.json'))
yd = json.load(open(f'{WORK}/v378/v378d_olay_yazma.json'))   # v378d çift kanıt
oc = json.load(open(f'{WORK}/v378/v378c_olay_okuma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
J105 = 2119

# ---- C(0)-başı belleği (referans, redo kurulumu) ----
kM2 = kl[M - 2]
insn0_ref = kM2[0] + 1
ins0r = next(md.disasm(img_read(kM2[1], 16), kM2[1]))
EIP0r = ins0r.address + ins0r.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0_ref][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]

RAP = []
def R(s):
    print(s, flush=True); RAP.append(s)


# ---- user32 sahte imajı (harness üretimiyle birebir) ----
USER32_IMG, _ = build_fake_module(0x77a00000, 'user32.dll', [(a,) for a in U32_EXPORTS])

YOL = "C:\\game\\metin2-mobware-v3.dll"
API_KAYIT = []


def api_emule(cpu, eip):
    import struct as _s
    esp = cpu.R['esp']
    ret = cpu.mem_read(esp, 4, eip)
    if eip == 0x77802b40:      # GetModuleFileNameW
        lpFn = cpu.mem_read(esp + 8, 4, eip)
        for i, by in enumerate(YOL.encode('utf-16-le') + b'\x00\x00'):
            cpu.mem[(lpFn + i) & M32] = by
        cpu.R['eax'] = len(YOL); cpu.R['esp'] = (esp + 4 + 12) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetModuleFileNameW', len(YOL)))
    elif eip == 0x77a029f0:    # GetProcessWindowStation
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetProcessWindowStation', 1))
    elif eip == 0x77a02a60:    # GetUserObjectInformationW
        nI = cpu.mem_read(esp + 8, 4, eip); pv = cpu.mem_read(esp + 12, 4, eip)
        if nI == 1:
            for i, by in enumerate(_s.pack('<III', 0, 0, 1)):
                cpu.mem[(pv + i) & M32] = by
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4 + 20) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetUserObjectInformationW', 1))
    elif eip == 0x6f6732:      # LoadLibraryA — [0x105cd08c] statik junk (harness thunk)
        # V383: SAHTE USER32 İMAJINI yaz — MZ/PE + export tablosu (VMP yürüyüşü için)
        for i, by in enumerate(USER32_IMG):
            cpu.mem[(0x77a00000 + i) & M32] = by
        cpu.R['eax'] = 0x77a00000; cpu.R['esp'] = (esp + 4 + 4) & M32
        API_KAYIT.append((cpu.insn + 1, 'LoadLibraryA', 0x77a00000))
    elif eip == 0x77a02bc0:    # MessageBoxW (user32 sahte stub — V383 düzeltimi)
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4 + 16) & M32
        API_KAYIT.append((cpu.insn + 1, 'MessageBoxW', 1))
    elif eip == 0x778029b0:    # FreeLibrary (kernel32 sahte stub — V383 düzeltimi)
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4 + 4) & M32
        API_KAYIT.append((cpu.insn + 1, 'FreeLibrary', 1))
    else:
        raise ValueError(f'thunk {eip:#x} @ #{cpu.insn:,}')
    return ret


# ---- referans koşu (C(0) belleği) ----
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
                R(f'REF FARK {ki+1}'); sys.exit(1)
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
assert C0_BELLEK

# ---- rollback k=105 (C(-105)) ----
K = 105


def dw(mem, addr, val):
    for i in range(4):
        mem[addr + i] = (val >> (8 * i)) & 0xFF


geri = dict(C0_BELLEK)
dw(geri, 0x2f708c, 0x6a - K)
dw(geri, 0x2f70ec, 0x6a - K)
dw(geri, 0x2f706c, 0x2f71f0 - 2 * K)
dw(geri, 0x2f7088, 0x2f71f0 - 2 * K)
dw(geri, 0x2f70fc, 0x2f71f0 - 2 * K)
dw(geri, 0x2f7068, 0x2f7f69 - K)
dw(geri, 0x2f7070, 0x2f7f69 - K)
dw(geri, 0x2f7074, 0x93)
dw(geri, 0x2f70f8, 0x93)
for p in range(106 - K, 130):
    a = 0x2f711c + 2 * p
    geri[a] = 0
    geri[a + 1] = 0

# ---- v378c KOŞUSU: REGPATCH'SİZ, #128,178,817'ye ----
k2 = kl[J105]
insn0 = k2[0] + 1
cpu = CPU()
cpu.mem.update(geri)
cpu.mem_write(0x105cd070, 4, 0x77802b40)
cpu.mem_write(0x105cd09c, 4, 0x77a029f0)
cpu.mem_write(0x105cd0a0, 4, 0x77a02a60)
# V383: FreeLibrary IAT tohumu — [0x105cd088] statik junk (0xbde632); çağrı anında
# harness thunk (0x778029b0 — kernel32 sahte stub, stub_map kanıtı) yazar.
# Eksikse `call eax` @#128,145,475 junk'a düşer (FreeLibrary'den 2 insn önce).
cpu.mem_write(0x105cd088, 4, 0x778029b0)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k2[4], k2[2], k2[3]
cpu.R['edi'], cpu.R['esp'] = 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = 0, 0, 0xB8
# V383: TAM TSC-tohum tablosu (v378d rdtsc-değer kancası — koşular arası
# deterministik kanıtlı; kuyruk + post-handshake tüm anlık görüntüler)
cpu.tsc_tohum = {128059696: 0x1e8834c7,
                 128099478: 0x1e8aa260, 128102753: 0x1e8ad58b,
                 128105108: 0x1e8afa5a,  128107971: 0x1e8b2716,
                 128108213: 0x1e8b2adb,  128114383: 0x1e8b8b46,
                 128121922: 0x1e8c0112,  128169575: 0x1e8ee9a3}
cpu.eip = 0x1056f606
cpu._kl_last = k2[2]

GERCEK_MR = CPU.mem_read
GERCEK_MW = CPU.mem_write
yigin_okuma, yazma_iz, karakterler, RDTSC_LOG, IZ = [], [], [], [], []


def mr_hook(self, addr, n, eip):
    v = GERCEK_MR(self, addr, n, eip)
    a = addr & M32
    if n == 4 and 0x2f6000 <= a < 0x2f8000:
        yigin_okuma.append((self.insn + 1, a, v))
    return v


def mw_hook(self, addr, n, v):
    a = addr & M32
    if 0x2f6000 <= a < 0x2f8000:
        yazma_iz.append((self.insn + 1, self.eip, a, n, v))
    if self.eip == 0x10789d5a and n == 2:
        karakterler.append((self.insn + 1, addr, v))
    GERCEK_MW(self, addr, n, v)


CPU.mem_read = mr_hook
CPU.mem_write = mw_hook

hedef = kl[J105 + 1:-1]
R(f'v378c KOŞUSU: #{insn0:,} → hedef {len(hedef):,} kayıt + post-handshake → #128,178,817')
R('  (REGPATCH YOK — v378c kanalı; user32 imaj tohumu + düzeltilmiş thunk tablosu)')

insn_say = insn0
ki = 0
hata = None
t0 = time.time()
MAKS = 128_178_900
kayitlar_bitti = False
eips_kayit = None
post_api = []
SON_TALIMAT = None

while insn_say < MAKS:
    if insn_say == 128096451:
        eips_kayit = {r: cpu.R[r] for r in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')}
    if (0x77000000 <= cpu.eip < 0x78000000) or cpu.eip in (0x6f6732,):
        insn_say += 1; cpu.insn = insn_say
        try:
            cpu.eip = api_emule(cpu, cpu.eip) & M32
        except ValueError as ex:
            post_api.append((insn_say, cpu.eip))
            hata = f'{ex}'; break
        continue
    ham = img_read(cpu.eip, 16)
    if ham is None:
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,}'; break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x}'; break
    ebx_simdi = cpu.R['ebx']
    if not kayitlar_bitti and ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None and ki < len(hedef):
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                if hg[0] == 128058017 and ebx_simdi == 0x2660c008:
                    R(f'  >>> ÇATALLANMA #{hg[0]:,}: motor EBX={ebx_simdi:#x} '
                      f'(v378b/c kolu) ✓ beklenen')
                    kayitlar_bitti = True
                else:
                    hata = (f'FARK kayıt {ki+1}/{len(hedef)}: kl #{hg[0]:,} '
                            f'EBX={hg[2]:#x}/{ebx_simdi:#x} @#{cpu._kl_prev[0]:,}')
                    break
            else:
                ki += 1
                if ki == len(hedef):
                    kayitlar_bitti = True
                    R(f'  >>> kl hedefi TAMAM: {ki:,}/{len(hedef):,} kayıt ✓ '
                      f'(#${insn_say:,}, {time.time()-t0:.0f} sn)'.replace('$', ''))
        else:
            ki += 1
            if ki >= len(hedef):
                kayitlar_bitti = True
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    if insn.mnemonic == 'rdtsc':
        RDTSC_LOG.append(insn_say)
    if insn_say >= 128_121_900 and len(IZ) < 60000:
        IZ.append((insn_say, cpu.eip, f'{insn.mnemonic} {insn.op_str}',
                   cpu.R['eax'], cpu.R['ebx'], cpu.R['ecx'], cpu.R['edx'], cpu.R['esi'], cpu.R['edi']))
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,} (eip {cpu.eip:#x})'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    SON_TALIMAT = (insn_say - 1, cpu.eip, f'{insn.mnemonic} {insn.op_str}')
    if insn_say % 500_000 == 0:
        cpu.okuma_log = []

dt = time.time() - t0
R('')
R('=' * 70)
R(f'v378c SONUÇ: kayıt {ki:,}/{len(hedef):,} — insn #{insn_say:,}, {dt:.0f} sn')
R(f'  hata: {hata}')
R(f'  SON TALİMAT: #{SON_TALIMAT[0]:,} → {SON_TALIMAT[1]:#x} {SON_TALIMAT[2]}'
  if SON_TALIMAT else '  son talimat yok')

if eips_kayit:
    BEKLE = {'eax': 0x0, 'ebx': 0xf3faa6e0, 'edx': 0x28381adf,
             'esi': 0x10615b63, 'edi': 0x2f7104, 'ebp': 0x10bca97f}
    R('\nEIPS TEK-NOKTA KANITI (#128,096,451 — gerçek → motor):')
    for r, v in BEKLE.items():
        ok = eips_kayit[r] == v
        R(f'  {r.upper():>4}: {v:#010x} → {eips_kayit[r]:#010x} {"✓" if ok else "✗"}')


def yz_dogrula(yc, etiket):
    LOG_BAS = yc[0][0]
    gercek_y = {}
    for w in yc:
        gercek_y.setdefault(w[0], []).append((int(w[1], 16), w[2], int(w[3], 16)))
    motor_y = {}
    for (i, e, a, n, v) in yazma_iz:
        if LOG_BAS <= i < insn_say:
            motor_y.setdefault(i, []).append((a, n, v))
    es_y = fark_y = 0
    ilk_fark = None
    for i in sorted(set(gercek_y) | set(motor_y)):
        if i >= insn_say:
            continue
        if sorted(gercek_y.get(i, [])) == sorted(motor_y.get(i, [])):
            es_y += 1
        else:
            fark_y += 1
            if ilk_fark is None:
                ilk_fark = (i, gercek_y.get(i), motor_y.get(i))
    R(f'\nYAZMA ({etiket}): {es_y:,} insn birebir, {fark_y} fark (log {len(gercek_y):,} insn)')
    if ilk_fark:
        R(f'  İLK FARK #{ilk_fark[0]:,}: gerçek {ilk_fark[1]} motor {ilk_fark[2]}')
    return es_y, fark_y


es_c, fark_c = yz_dogrula(yc, 'v378c logu')
es_d, fark_d = yz_dogrula(yd, 'v378d logu — ÇİFT KANIT')

gercek_o = {}
for r in oc:
    if r[0] >= 128_058_000:
        gercek_o.setdefault(r[0], []).append((int(r[1], 16), int(r[2], 16)))
motor_o = {}
for (i, a, v) in yigin_okuma:
    if i >= 128_058_000 and i < insn_say:
        motor_o.setdefault(i, []).append((a, v))
es_o = fark_o = 0
fark_liste = []
for i in sorted(set(gercek_o) | set(motor_o)):
    if i >= insn_say:
        continue
    if sorted(gercek_o.get(i, [])) == sorted(motor_o.get(i, [])):
        es_o += 1
    else:
        fark_o += 1
        fark_liste.append(i)
R(f'OKUMA (v378c, çatallanma sonrası): {es_o:,} insn birebir, {fark_o} fark')
if fark_liste:
    R(f'  ilk farklar: {[f"#{i:,}" for i in fark_liste[:8]]}')

R(f'\nAPI çağrıları ({len(API_KAYIT)}):')
for (i, isim, ret) in API_KAYIT:
    R(f'  #{i:,} {isim} → {ret:#x}' if isinstance(ret, int) else f'  #{i:,} {isim} → {ret}')
mesaj = ''.join(chr(v) if 32 <= v < 127 else f'\\x{v:02x}' for (_, _, v) in karakterler)
R(f'motor dizesi: {mesaj!r} ({len(karakterler)} karakter)')
R(f'son yazmaçlar: ' + ' '.join(f'{r.upper()}={cpu.R[r]:#x}' for r in ('eax','ebx','ecx','edx','esi','edi','esp')))
R(f'son EIP: {cpu.eip:#x}')
R(f'rdtsc toplam: {len(RDTSC_LOG)} (tohum tablosu 9 anlık görüntü)')

with open(f'{OUTD}/v383_2_iz.txt', 'w') as f:
    for (i2, e2, t2, eax, ebx, ecx, edx, esi, edi) in IZ:
        f.write(f'{i2} {e2:08x}\n')
json.dump({'kayit': ki, 'toplam': len(hedef), 'hata': hata, 'eips': eips_kayit,
           'yazma_es_c': es_c, 'yazma_fark_c': fark_c,
           'yazma_es_d': es_d, 'yazma_fark_d': fark_d,
           'okuma_es': es_o, 'okuma_fark': fark_o,
           'api': API_KAYIT, 'mesaj': mesaj, 'son_eip': cpu.eip,
           'son_insn': insn_say, 'sure_sn': round(dt, 1), 'rapor': RAP,
           'iz': IZ, 'yazma_iz': yazma_iz},
          open(f'{OUTD}/v383_2_posthandshake.json', 'w'), indent=1)
R(f'\n→ {OUTD}/v383_2_posthandshake.json')
