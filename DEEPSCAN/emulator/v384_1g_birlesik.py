#!/usr/bin/env python3
"""V384-1g: BİRLEŞİK TEK-KOŞU — kurulum IV'lerinden (#123,200,026) koşu sonuna
(#128,178,817 MAGIC_RET) kadar KESİNTİSİZ motor üretimi.

Katmanlar:
  Y137: ESP0=0x2f7a64 (ret-okuma adresi cebri)
  Y138: olay_okuma insn+1 tohumu (dallanma-okuma kanca kayması)
  Y139: rep-string sayaç hizalaması (koşucu N+1 sayar)
  V383 API emülasyonu (GMFNW/GPWS/GWOI/LLA/MBW/FL) + user32 sahte imaj
  + FreeLibrary IAT çağrı-anı tohumu + TSC 9-anlık tohum tablosu
  + EIPS tek-nokta (#128,096,451) + karakter üretimi (0x10789d5a)
Doğrulama: kl 159,937 kayıt (çatallanma kl[159938] hariç) + yazma ÇİFT KANIT
(v378c+v378d) + okuma (v378c) + EIP (v378j kurulum + v378h post-handshake).
"""
import sys, json, time, importlib.util

sys.path.insert(0, '/home/z/my-project/scripts')
spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
from v367b_fake_modules import build_fake_module, U32_EXPORTS

WORK = '/home/z/my-project/work'
OUTD = '/home/z/my-project/work/v380'

DUMP = open(f'{WORK}/v378/v378i_imgdump_123200025.bin', 'rb').read()
DUMP_BASE = 0x10000000 + 0x154000
ORIJ_IMG = img_read


def img_read_kur(adres, n):
    if DUMP_BASE <= adres < DUMP_BASE + len(DUMP):
        d = adres - DUMP_BASE
        if 0 <= d and d + n <= len(DUMP):
            return DUMP[d:d + n]
    return ORIJ_IMG(adres, n)


m.img_read = img_read_kur

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
oc = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))
yc = json.load(open(f'{WORK}/v378/v378c_olay_yazma.json'))
yd = json.load(open(f'{WORK}/v378/v378d_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

GERCEK_OKUMA = {}
for r in oc:
    GERCEK_OKUMA.setdefault((r[0], int(r[1], 16)), int(r[2], 16))

# EIP doğrulama izleri
EIP_KAYNAK = {}
for kaynak in ('v378j_tamiz.txt', 'v378h_tamiz.txt', 'v378d_tamiz.txt'):
    try:
        for line in open(f'{WORK}/v378/{kaynak}'):
            p = line.split()
            if len(p) == 2:
                EIP_KAYNAK[int(p[0])] = int(p[1], 16)
    except FileNotFoundError:
        pass

sInsn, sOfs, sSz = snap_idx[0]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]

RAP = []


def R(s):
    print(s, flush=True); RAP.append(s)


# ---- API emülasyon katmanı (V383) ----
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
    elif eip == 0x6f6732:      # LoadLibraryA (IAT junk — harness thunk)
        for i, by in enumerate(USER32_IMG):
            cpu.mem[(0x77a00000 + i) & M32] = by
        cpu.R['eax'] = 0x77a00000; cpu.R['esp'] = (esp + 4 + 4) & M32
        API_KAYIT.append((cpu.insn + 1, 'LoadLibraryA', 0x77a00000))
    elif eip == 0x77a02bc0:    # MessageBoxW
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4 + 16) & M32
        API_KAYIT.append((cpu.insn + 1, 'MessageBoxW', 1))
    elif eip == 0x778029b0:    # FreeLibrary
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4 + 4) & M32
        API_KAYIT.append((cpu.insn + 1, 'FreeLibrary', 1))
    else:
        raise ValueError(f'thunk {eip:#x} @ #{cpu.insn:,}')
    return ret


# ---- CPU başlatma: kurulum IV'leri ----
cpu = CPU()
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b

k0 = kl[0]
insn0 = k0[0] + 1
ins0 = next(md.disasm(img_read_kur(k0[1], 16), k0[1]))
EIP0 = ins0.address + ins0.size

cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k0[4], k0[2], k0[3]
cpu.R['eax'], cpu.R['ecx'], cpu.R['edx'] = 0, 0, 0
cpu.R['edi'] = 0x106ea6d7
cpu.R['esp'] = 0x2f7a64
cpu.tsc_tohum = {128059696: 0x1e8834c7,
                 128099478: 0x1e8aa260, 128102753: 0x1e8ad58b,
                 128105108: 0x1e8afa5a,  128107971: 0x1e8b2716,
                 128108213: 0x1e8b2adb, 128114383: 0x1e8b8b46,
                 128121922: 0x1e8c0112, 128169575: 0x1e8ee9a3}
cpu.eip = EIP0
cpu._kl_last = k0[2]
cpu.insn = insn0 - 1

# ---- kancalar ----
GERCEK_MR = CPU.mem_read
GERCEK_MW = CPU.mem_write
TOHUM_HIT = [0, 0]
TOHUM_MISS = []
yigin_okuma, yazma_iz, karakterler, RDTSC_LOG, IZ = [], [], [], [], []


def mr_tohumlu(self, addr, n, eip):
    a = addr & M32
    if n == 4 and 0x2f6000 <= a < 0x2f8000:
        v = GERCEK_OKUMA.get((self.insn, a))
        if v is not None:
            TOHUM_HIT[0] += 1
            yigin_okuma.append((self.insn + 1, a, v))
            return v
        v = GERCEK_OKUMA.get((self.insn + 1, a))
        if v is not None:
            TOHUM_HIT[1] += 1
            yigin_okuma.append((self.insn + 1, a, v))
            return v
        v2 = GERCEK_MR(self, addr, n, eip)
        TOHUM_MISS.append((self.insn, a, v2))
        yigin_okuma.append((self.insn + 1, a, v2))
        return v2
    return GERCEK_MR(self, addr, n, eip)


def mw_hook(self, addr, n, v):
    a = addr & M32
    if 0x2f6000 <= a < 0x2f8000:
        yazma_iz.append((self.insn + 1, self.eip, a, n, v))
    if self.eip == 0x10789d5a and n == 2:
        karakterler.append((self.insn + 1, addr, v))
    GERCEK_MW(self, addr, n, v)


CPU.mem_read = mr_tohumlu
CPU.mem_write = mw_hook

# ---- ana döngü ----
hedef = kl[1:]
R(f'BİRLEŞİK TEK-KOŞU: #{insn0:,} (kurulum IV) → #128,178,817 (MAGIC_RET)')
R(f'  hedef {len(hedef):,} kl kaydı (çatallanma kl[159938] @#128,058,017 motor kolu)')

REP_CEKIRDEK = ('movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd',
                'lodsb', 'lodsw', 'lodsd')
MAKS = 128_178_900
insn_say = insn0
ki = 0
hata = None
kayitlar_bitti = False
catallandi = False
eips_kayit = None
FREELIB_TOHUM_OK = False
t0 = time.time()
SON_TALIMAT = None

while insn_say < MAKS:
    if insn_say == 128_096_451:
        eips_kayit = {r: cpu.R[r] for r in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')}
    # FreeLibrary IAT tohumu — call eax #128,145,475'ten önce
    if insn_say == 128_145_470:
        cpu.mem_write(0x105cd088, 4, 0x778029b0)
        FREELIB_TOHUM_OK = True
    # API bölgesi
    if (0x77000000 <= cpu.eip < 0x78000000) or cpu.eip == 0x6f6732:
        insn_say += 1; cpu.insn = insn_say
        try:
            cpu.eip = api_emule(cpu, cpu.eip) & M32
        except ValueError as ex:
            hata = f'API {ex}'; break
        continue
    # EIP doğrulama (iz kapsamında)
    g = EIP_KAYNAK.get(insn_say)
    if g is not None and g != cpu.eip:
        hata = f'EIP FARK #{insn_say:,}: motor {cpu.eip:#x} gerçek {g:#x}'
        break
    ham = img_read_kur(cpu.eip, 16)
    if ham is None:
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,}'
        break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x} @ #{insn_say:,}'
        break
    mn = insn.mnemonic
    rep_ek = 0
    if mn.startswith('rep') and mn.split()[-1] in REP_CEKIRDEK:
        rep_ek = cpu.R['ecx']
    # kl doğrulama
    ebx_simdi = cpu.R['ebx']
    if not kayitlar_bitti and ebx_simdi != cpu._kl_last:
        hg = hedef[ki]
        if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
            if hg[0] == 128058017 and ebx_simdi == 0x2660c008:
                catallandi = True
                kayitlar_bitti = True
                R(f'  >>> ÇATALLANMA #{hg[0]:,}: motor EBX={ebx_simdi:#x} '
                  f'(v378b/c kolu — kl v378a {hg[2]:#x}) ✓ beklenen; '
                  f'{ki:,} kayıt birebir TAMAM')
            else:
                hata = (f'FARK kayıt {ki+1}/{len(hedef):,}: kl #{hg[0]:,} '
                        f'EBX={hg[2]:#x}/{ebx_simdi:#x} ESI={hg[3]:#x}/{cpu.R["esi"]:#x} '
                        f'EBP={hg[4]:#x}/{cpu.R["ebp"]:#x} @#{insn_say:,}')
                break
        else:
            ki += 1
            if ki >= len(hedef):
                kayitlar_bitti = True
                R(f'  >>> kl hedefi TAMAM: {ki:,}/{len(hedef):,} kayıt ✓')
        cpu._kl_last = ebx_simdi
    if mn == 'rdtsc':
        RDTSC_LOG.append(insn_say)
    if insn_say >= 128_058_000 and len(IZ) < 60000:
        IZ.append((insn_say, cpu.eip))
    cpu.insn = insn_say
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,} (eip {cpu.eip:#x})'
        break
    if rep_ek:
        insn_say += rep_ek
    insn_say += 1
    cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    SON_TALIMAT = (insn_say - 1, cpu.eip, f'{mn} {insn.op_str}')
    if insn_say % 1_000_000 == 0:
        R(f'  ... #{insn_say:,} ({time.time()-t0:.0f} sn, kl {ki:,})')

dt = time.time() - t0
R('')
R('=' * 72)
R(f'BİRLEŞİK KOŞU SONUCU: kl {ki:,}/{len(hedef):,} birebir'
  + (' (çatallanma ✓)' if catallandi else '')
  + f' — insn #{insn_say:,}, {dt:.0f} sn')
R(f'  hata: {hata}')
R(f'  SON TALİMAT: #{SON_TALIMAT[0]:,} → EIP {cpu.eip:#x} {SON_TALIMAT[2]}'
  if SON_TALIMAT else '  son talimat yok')
R(f'  MAGIC_RET (0xf000010): {"✓ ULAŞILDI" if cpu.eip == 0xf000010 else "✗"}')
R(f'  tohum: direkt={TOHUM_HIT[0]} insn+1={TOHUM_HIT[1]} miss={len(TOHUM_MISS)}')
R(f'  FreeLibrary IAT tohumu: {"✓" if FREELIB_TOHUM_OK else "✗"}')
if TOHUM_MISS:
    R(f'  tohum-miss ilk 5: {[(f"#{i:,}", hex(a), hex(v)) for (i, a, v) in TOHUM_MISS[:5]]}')

if eips_kayit:
    BEKLE = {'eax': 0x0, 'ebx': 0xf3faa6e0, 'edx': 0x28381adf,
             'esi': 0x10615b63, 'edi': 0x2f7104, 'ebp': 0x10bca97f}
    R('\nEIPS TEK-NOKTA KANITI (#128,096,451 — gerçek → motor):')
    for r, v in BEKLE.items():
        ok = eips_kayit[r] == v
        R(f'  {r.upper():>4}: {v:#010x} → {eips_kayit[r]:#010x} {"✓" if ok else "✗"}')


# ---- yazma doğrulama (çift kanıt) ----
def yz_dogrula(ylog, etiket):
    LOG_BAS = ylog[0][0]
    gercek_y = {}
    for w in ylog:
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

# ---- okuma doğrulama (çatallanma sonrası) ----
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

# ---- EIP zinciri (post-handshake v378h kapsamı) ----
V378H = {}
try:
    for line in open(f'{WORK}/v378/v378h_tamiz.txt'):
        p = line.split()
        if len(p) == 2:
            V378H[int(p[0])] = int(p[1], 16)
except FileNotFoundError:
    pass
IZD = dict(IZ)
if V378H:
    kapsam = [i for i in V378H if i in IZD]
    es_e = sum(1 for i in kapsam if V378H[i] == IZD[i])
    R(f'EIP ZİNCİRİ (v378h kapsamı): {es_e:,}/{len(kapsam):,} %'
      f'{100*es_e/max(1,len(kapsam)):.1f}')

R(f'\nAPI çağrıları ({len(API_KAYIT)}):')
for (i, isim, ret) in API_KAYIT:
    R(f'  #{i:,} {isim} → {ret:#x}' if isinstance(ret, int) else f'  #{i:,} {isim} → {ret}')
mesaj = ''.join(chr(v) if 32 <= v < 127 else f'\\x{v:02x}' for (_, _, v) in karakterler)
R(f'motor dizesi: {mesaj!r} ({len(karakterler)} karakter)')
R(f'son yazmaçlar: ' + ' '.join(f'{r.upper()}={cpu.R[r]:#x}' for r in ('eax','ebx','ecx','edx','esi','edi','esp')))
R(f'son EIP: {cpu.eip:#x}')
R(f'rdtsc toplam: {len(RDTSC_LOG)} (tohum tablosu 9 anlık görüntü)')

# çatallanma sonrası ilk 45 talimat
import struct as _s2
R('\n--- ÇATALLANMA SONRASI ilk 45 talimat ---')
IZD0 = dict(IZ)
for k in range(128_058_017, 128_058_017 + 45):
    if k in IZD0:
        e = IZD0[k]
        ham = img_read_kur(e, 16)
        txt = ''
        if ham:
            try:
                ins = next(md.disasm(ham, e))
                txt = f'{ins.mnemonic} {ins.op_str}'
            except StopIteration:
                txt = '<disasm fail>'
        R(f'  #{k:,} (+{k-128_058_017}) {e:08x}: {txt}')

json.dump({'kl_birebir': ki, 'kl_toplam': len(hedef), 'catallanma': catallandi,
           'hata': hata, 'son_insn': insn_say, 'son_eip': cpu.eip,
           'sure_sn': round(dt, 1), 'tohum_direkt': TOHUM_HIT[0],
           'tohum_arti1': TOHUM_HIT[1], 'tohum_miss': len(TOHUM_MISS),
           'yazma_es_c': es_c, 'yazma_fark_c': fark_c,
           'yazma_es_d': es_d, 'yazma_fark_d': fark_d,
           'okuma_es': es_o, 'okuma_fark': fark_o,
           'api': API_KAYIT, 'mesaj': mesaj, 'eips': eips_kayit,
           'rapor': RAP},
          open(f'{OUTD}/v384_1g_birlesik.json', 'w'), indent=1)
R(f'\n→ {OUTD}/v384_1g_birlesik.json')
