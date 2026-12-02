#!/usr/bin/env python3
"""V385-1: ÜÇ KANAL TEK-KOŞU — a/b/c'nin TAMAMI kurulum IV'sinden (#123,200,026)
kesintisiz üretilir. V384-1g'nin motoru kanal-parametreli hale getirildi.

KANAL MEKANİĞİ (V385 bulgusu — V384'ün 'kol seçimi IV'e bağlı' yorumu düzeltildi):
  Seçici TEK bir okuma: #128,058,030 `ret` [0x2f7058] → EIP.
    a-logu: 0x50bc3f64 (ölüm)  ·  b/c-logu: 0x10bc3f64 (devam)
  Motorun ZATEN b/c kolunda olduğu V384-1g yazma kanıtıyla sabit (push ebp
  [0x2f7058]=0x10bc3f64, c-loguyla 0 fark) — 1g'nin ölümü a-log tohumundan
  geldi. Kol seçici HÜCRE biti [0x10615f1e] (statik 0x...fc):
    0xfc → EDX=0x00614e3a → EBX_fork=0x2660c008, EBP=0x105af12a+0x00614e3a
           =0x10bc3f64 (b/c kolu)
    0xfd → EDX=0x40614e3a → EBX_fork=0x6660c008, EBP=0x105af12a+0x40614e3a
           =0x50bc3f64 (a ölüm kolu)   [cebir: iki kol tam bit-0x40000000 farkı]
  Gerçek koşular: v378a MEMPATCH [0x10615f1e] 0xfc→0xfd @#128,057,000 (enjektör
  logu satır 62) · v378b REGPATCH EBX^=0x8a231d78 @#128,066,700 · v378c yamasız.

KANALLAR:
  a          : koşu-içi MEMPATCH @#128,057,000 → kl 159,938/159,938 (fork kaydı
               DAHİL — V384'te 159,937 idi) + ÖLÜM 0x50bc3f64 + a-ring 120k +
               TAM YAZMAÇ DURUMU (a-ring başlığı: EAX/EBX/ESI a-kol değerleri)
  atohumsuz  : a'nın fork ret-okuma tohumsuzu hâli — ölüm MEKANİZMADAN çıkar
               (hücre biti → EBP → push/ret zinciri), tohum zorlaması yok
  b          : REGPATCH @#128,066,700 + b-log tohum geçişi → kl 159,936+299,
               b-yazma 60k, b-ring 120k, EIPS 3/3, çöküş 0x042bb869 kontrat 9/9
  c          : yamasız + c-log tohum geçişi → kl 159,936+1,629(d-kanıt), yazma
               ÇİFT KANIT (c+d), c-ring 120k, API 6, mesaj 126, MAGIC_RET
               #128,178,817 — V383-2'nin rollback'i artık TEK KOŞUDA
"""
import sys, json, time, re, importlib.util

sys.path.insert(0, '/home/z/my-project/scripts')
spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
from v367b_fake_modules import build_fake_module, U32_EXPORTS

WORK = '/home/z/my-project/work'
OUTD = f'{WORK}/v380'

KANAL = sys.argv[1] if len(sys.argv) > 1 else 'a'
assert KANAL in ('a', 'atohumsuz', 'b', 'c'), KANAL

# ---- veriler ----
DUMP = open(f'{WORK}/v378/v378i_imgdump_123200025.bin', 'rb').read()
DUMP_BASE = 0x10000000 + 0x154000
ORIJ_IMG = img_read

kla = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
klb = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
kld = json.load(open(f'{WORK}/v378/v378d_keylog.json'))
kle = json.load(open(f'{WORK}/v378/v378e_keylog.json'))
assert kld == kle, 'd/e keylog farklı — d c-kanalı değil!'
oca = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))
ocb = json.load(open(f'{WORK}/v378/v378b_olay_okuma.json'))
occ = json.load(open(f'{WORK}/v378/v378c_olay_okuma.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
ycb = json.load(open(f'{WORK}/v378/v378b_olay_yazma.json'))
ycc = json.load(open(f'{WORK}/v378/v378c_olay_yazma.json'))
ycd = json.load(open(f'{WORK}/v378/v378d_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])
ozet_b = json.load(open(f'{WORK}/v378/v378b_ozet.json'))
assert kla[159938][0] == 128058017 and klb[280][0] == 128058017 and kld[280][0] == 128058017
assert kla[159937][0] == 128057973 and klb[279][0] == 128057973

FORK = 128058031          # seçici okumanın log-insn numarası (motor insn+1)


def img_read_kur(adres, n):
    if DUMP_BASE <= adres < DUMP_BASE + len(DUMP):
        d = adres - DUMP_BASE
        if 0 <= d and d + n <= len(DUMP):
            return DUMP[d:d + n]
    return ORIJ_IMG(adres, n)


m.img_read = img_read_kur

RAP = []


def R(s):
    print(s, flush=True); RAP.append(s)


# ---- kanal yapılandırması ----
MEMPATCH_INSN, MEMPATCH_ADRES, MEMPATCH_DEGER = 128057000, 0x10615f1e, 0x5dbd48fd
REGPATCH = (128066700, 0x105824ee, 0xf3faa6e0, 0x8a231d78)   # insn, eip, ön-EBX, xor

if KANAL in ('a', 'atohumsuz'):
    HEDEF = kla[1:]                                        # 159,938 (fork DAHİL)
    YLOG, YSON = [(yo, 'v378a yazma')], yo[-1][0]
    OKUMA_SON = oca[-1][0]
    RING_DOSYA, RING_HDR_REG = 'v378a_olay_ring.txt', 'sonraki'  # regs son insn SONRASI
    EIPS = []
    API_BEKLE = [(127477356, 'GetModuleFileNameW', 29),
                 (128029203, 'GetProcessWindowStation', 1),
                 (128042714, 'GetUserObjectInformationW', 1)]
    EIP_KAYNAK_UST = 128058031
elif KANAL == 'b':
    HEDEF = kla[1:159938] + klb[280:]                      # 159,937 + 299
    YLOG, YSON = [(ycb, 'v378b yazma')], ycb[-1][0]
    OKUMA_SON = ocb[-1][0]
    RING_DOSYA, RING_HDR_REG = 'v378b_olay_ring.txt', 'sonraki'
    EIPS = json.load(open(f'{WORK}/v378/v378b_eips_log.json'))
    API_BEKLE = API_BEKLE_B = [(127477356, 'GetModuleFileNameW', 29),
                               (128029203, 'GetProcessWindowStation', 1),
                               (128042714, 'GetUserObjectInformationW', 1)]
    EIP_KAYNAK_UST = 128066700
else:                                                      # c
    HEDEF = kla[1:159938] + kld[280:]                      # 159,937 + 1,629
    YLOG, YSON = [(ycc, 'v378c yazma'), (ycd, 'v378d yazma — ÇİFT KANIT')], ycc[-1][0]
    OKUMA_SON = occ[-1][0]
    RING_DOSYA, RING_HDR_REG = 'v378c_olay_ring.txt', 'an'   # regs son insn ANINDA (MBW)
    EIPS = [json.load(open(f'{WORK}/v378/v378c_eips_log.json'))[0]]
    API_BEKLE = [(127477356, 'GetModuleFileNameW', 29),
                 (128029203, 'GetProcessWindowStation', 1),
                 (128042714, 'GetUserObjectInformationW', 1),
                 (128097876, 'LoadLibraryA', 0x77a00000),
                 (128141566, 'MessageBoxW', 1),
                 (128145478, 'FreeLibrary', 1)]
    EIP_KAYNAK_UST = None

# ---- okuma-tohum tablosu: kanal geçişi ----
GERCEK_OKUMA = {}
for r in oca:
    GERCEK_OKUMA.setdefault((r[0], int(r[1], 16)), int(r[2], 16))
TOHUM_NOT = []
if KANAL == 'atohumsuz':
    GERCEK_OKUMA.pop((FORK, 0x2f7058), None)
    TOHUM_NOT.append('fork ret-okuması tohumsuz bırakıldı')
elif KANAL == 'b':
    for r in ocb:
        if r[0] >= FORK:
            GERCEK_OKUMA[(r[0], int(r[1], 16))] = int(r[2], 16)
    TOHUM_NOT.append(f"b-log geçişi: {sum(1 for r in ocb if r[0]>=FORK)} girdi")
elif KANAL == 'c':
    for r in occ:
        if r[0] >= FORK:
            GERCEK_OKUMA[(r[0], int(r[1], 16))] = int(r[2], 16)
    TOHUM_NOT.append(f"c-log geçişi: {sum(1 for r in occ if r[0]>=FORK)} girdi")

# ---- EIP doğrulama izleri (tamiz) ----
EIP_KAYNAK = {}
for kaynak in ('v378j_tamiz.txt', 'v378h_tamiz.txt', 'v378d_tamiz.txt'):
    try:
        for line in open(f'{WORK}/v378/{kaynak}'):
            p = line.split()
            if len(p) == 2:
                i = int(p[0])
                if EIP_KAYNAK_UST is None or i < EIP_KAYNAK_UST:
                    EIP_KAYNAK[i] = int(p[1], 16)
    except FileNotFoundError:
        pass

# ---- olay ring (EIP izi) ----
RING = {}
ring_hdr = None
for line in open(f'{WORK}/v378/{RING_DOSYA}'):
    if line.startswith('# regs:'):
        ring_hdr = eval(line[len('# regs: '):])
        continue
    mm = re.match(r'#(\d+) 0x([0-9a-f]+)', line)
    if mm:
        RING[int(mm.group(1))] = int(mm.group(2), 16)
RING_ILK, RING_SON = min(RING), max(RING)

sInsn, sOfs, sSz = snap_idx[0]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]

# ---- API emülasyonu (V383 katmanı) ----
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
    elif eip in (0x6f6732, 0x77802e30):   # LoadLibraryA (gerçek kernel32 thunk'u
        for i, by in enumerate(USER32_IMG):   # 0x77802e30 — c-ring satır #128,097,874;
            cpu.mem[(0x77a00000 + i) & M32] = by   # 0x6f6732 = V383 harness-junk eşdeğeri)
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


# ---- CPU başlatma: kurulum IV'leri (V384-1g ile aynı) ----
cpu = CPU()
for i, b in enumerate(snap):
    if b:
        cpu.mem[0x2f6000 + i] = b
k0 = kla[0]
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
yigin_okuma, yazma_iz, karakterler, RDTSC_LOG = [], [], [], []
IZ = {}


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
R(f'V385-1 TEK-KOŞU [{KANAL}]: #{insn0:,} (kurulum IV) → kanal sonu')
R(f'  hedef {len(HEDEF):,} kl kaydı · tohum {len(GERCEK_OKUMA):,} girdi · ' +
  (' · '.join(TOHUM_NOT) if TOHUM_NOT else 'a-log tohumu (tam)'))
beklenen_son = {'a': ('EŞLENMEMİŞ 0x50bc3f64', 128058031),
                'atohumsuz': ('EŞLENMEMİŞ 0x50bc3f64', 128058031),
                'b': ('EŞLENMEMİŞ 0x042bb869', 128096464),
                'c': ('EŞLENMEMİŞ 0xf000010', 128178817)}[KANAL]
MEMPATCH_KAYIT = {}
REGPATCH_KAYIT = {}
EIPS_BUL = {}
RING_HDR_BUL = {}
MAKS = 128_178_900
REP_CEKIRDEK = ('movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd',
                'lodsb', 'lodsw', 'lodsd')
insn_say = insn0
ki = 0
hata = None
kayitlar_bitti = False
FREELIB_TOHUM_OK = False
t0 = time.time()
SON_TALIMAT = None

while insn_say < MAKS:
    if insn_say >= 127_900_000:
        IZ[insn_say] = cpu.eip
    # ring-başlığı yakalama (kanal-sonu regs kanıtı)
    if ring_hdr is not None:
        if RING_HDR_REG == 'an' and insn_say == RING_SON:
            RING_HDR_BUL = {r: cpu.R[r] for r in
                            ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')} | \
                           {'eip': cpu.eip}
        elif RING_HDR_REG == 'sonraki' and insn_say == RING_SON + 1:
            RING_HDR_BUL = {r: cpu.R[r] for r in
                            ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')} | \
                           {'eip': cpu.eip}
    # EIPS anlık görüntüleri
    for e in EIPS:
        if e[0] == insn_say:
            EIPS_BUL[e[0]] = [cpu.eip] + [cpu.R[r] for r in
                                          ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')]
    # MEMPATCH (a kanalı — gerçek enjektörün @#128,057,000 eylemi: sayaç N'e
    # ulaştığında = N. talimat ÇALIŞTIKTAN SONRA; kanıt: REGPATCH kaydı ESI post-mov)
    if KANAL in ('a', 'atohumsuz') and insn_say == MEMPATCH_INSN + 1:
        on = cpu.mem_read(MEMPATCH_ADRES, 4, cpu.eip)
        cpu.mem_write(MEMPATCH_ADRES, 4, MEMPATCH_DEGER)
        MEMPATCH_KAYIT = {'insn': MEMPATCH_INSN, 'on_deger': on,
                          'son_deger': MEMPATCH_DEGER, 'eip_sonrasi': cpu.eip}
        R(f'  >>> MEMPATCH #{MEMPATCH_INSN:,} sonrası: [{MEMPATCH_ADRES:#x}] '
          f'{on:#x} → {MEMPATCH_DEGER:#x} (sonraki eip {cpu.eip:#x})'
          + (' ✓ (statik 0xfc beklendi)' if on == 0x5dbd48fc else ' ✗ BEKLENMEDİK'))
    # REGPATCH (b kanalı — gerçek enjektörün @#128,066,700 eylemi: mov esi'
    # ÇALIŞTIKTAN SONRA — kl kaydı #128,066,700 ESI=0x3fb7b52 post-mov kanıtı)
    if KANAL == 'b' and insn_say == REGPATCH[0] + 1:
        REGPATCH_KAYIT = {'insn': REGPATCH[0], 'eip': REGPATCH[1], 'on_ebx': cpu.R['ebx'],
                          'xor': REGPATCH[3], 'son_ebx': (cpu.R['ebx'] ^ REGPATCH[3]) & M32}
        cpu.R['ebx'] = REGPATCH_KAYIT['son_ebx']
        ok = (REGPATCH_KAYIT['on_ebx'] == REGPATCH[2])
        R(f'  >>> REGPATCH #{REGPATCH[0]:,} ({REGPATCH[1]:#x} mov esi) sonrası: EBX '
          f'{REGPATCH_KAYIT["on_ebx"]:#x} → {REGPATCH_KAYIT["son_ebx"]:#x}'
          + (' ✓ (log: 0xf3faa6e0→0x79d9bb98)' if ok else ' ✗ BEKLENMEDİK'))
    # FreeLibrary IAT tohumu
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
    # EIP doğrulama (tamiz kapsamı)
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
        hg = HEDEF[ki]
        if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
            hata = (f'FARK kayıt {ki+1}/{len(HEDEF):,}: kl #{hg[0]:,} '
                    f'EBX={hg[2]:#x}/{ebx_simdi:#x} ESI={hg[3]:#x}/{cpu.R["esi"]:#x} '
                    f'EBP={hg[4]:#x}/{cpu.R["ebp"]:#x} @#{insn_say:,}')
            break
        ki += 1
        if ki >= len(HEDEF):
            kayitlar_bitti = True
            R(f'  >>> kl hedefi TAMAM: {ki:,}/{len(HEDEF):,} kayıt ✓ @#{insn_say:,}')
        cpu._kl_last = ebx_simdi
    if mn == 'rdtsc':
        RDTSC_LOG.append(insn_say)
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
R('=' * 74)
R(f'[{KANAL}] SONUÇ: kl {ki:,}/{len(HEDEF):,} birebir — insn #{insn_say:,}, {dt:.0f} sn')
R(f'  hata: {hata}' + ('  ✓ BEKLENDİ' if hata and hata.startswith(beklenen_son[0])
                       and insn_say == beklenen_son[1] else ''))
R(f'  tohum: direkt={TOHUM_HIT[0]} insn+1={TOHUM_HIT[1]} miss={len(TOHUM_MISS)}')

# ---- yazma doğrulama ----
def yz_dogrula(ylog, etiket):
    LOG_BAS = ylog[0][0]
    gercek_y = {}
    for w in ylog:
        gercek_y.setdefault(w[0], []).append((int(w[1], 16), w[2], int(w[3], 16)))
    motor_y = {}
    for (i, e, a, n, v) in yazma_iz:
        if LOG_BAS <= i <= YSON:
            motor_y.setdefault(i, []).append((a, n, v))
    es_y = fark_y = 0
    ilk_fark = None
    for i in sorted(set(gercek_y) | set(motor_y)):
        if i > YSON:
            continue
        if sorted(gercek_y.get(i, [])) == sorted(motor_y.get(i, [])):
            es_y += 1
        else:
            fark_y += 1
            if ilk_fark is None:
                ilk_fark = (i, gercek_y.get(i), motor_y.get(i))
    motor_log_disi = sum(1 for (i, e, a, n, v) in yazma_iz if i > YSON)
    R(f'YAZMA ({etiket}): {es_y:,} insn birebir, {fark_y} fark '
      f'(log {len(gercek_y):,} insn, pencere #{LOG_BAS:,}-#{YSON:,})'
      + (f' · ring-dışı motor üretimi: {motor_log_disi}' if motor_log_disi else ''))
    if ilk_fark:
        R(f'  İLK FARK #{ilk_fark[0]:,}: gerçek {ilk_fark[1]} motor {ilk_fark[2]}')
    return es_y, fark_y, motor_log_disi


YZ_SONUC = [yz_dogrula(yl, et) for (yl, et) in YLOG]

# ---- motor yazma izi dökümü (v378k koşu-sonu dökümüyle karşılaştırma için) ----
with open(f'{OUTD}/v385_1_{KANAL}_yazma_tam.json', 'w') as f:
    json.dump([(i, hex(a), n, hex(v), hex(e)) for (i, e, a, n, v) in yazma_iz
               if i >= 124_000_000], f)
R(f'motor yazma izi (#{124_000_000:,}+): {sum(1 for w in yazma_iz if w[0] >= 124_000_000):,} kayıt '
  f'→ {OUTD}/v385_1_{KANAL}_yazma_tam.json')

# ---- okuma doğrulama (kanal-sonrası, log kapsamı) ----
kanal_oc = {'a': oca, 'atohumsuz': oca, 'b': ocb, 'c': occ}[KANAL]
gercek_o = {}
for r in kanal_oc:
    if r[0] >= FORK:
        gercek_o.setdefault(r[0], []).append((int(r[1], 16), int(r[2], 16)))
motor_o = {}
for (i, a, v) in yigin_okuma:
    if FORK <= i <= OKUMA_SON:
        motor_o.setdefault(i, []).append((a, v))
es_o = fark_o = 0
o_farklar = []
api_insn_set = {i for (i, _, _) in API_KAYIT}   # API-anı iç okumalar (loglanmamış)
for i in sorted(set(gercek_o) | set(motor_o)):
    if i > OKUMA_SON:
        continue
    gm, mm = sorted(gercek_o.get(i, [])), sorted(motor_o.get(i, []))
    if gm == mm:
        es_o += 1
    elif i in api_insn_set and all(x in mm for x in gm):
        es_o += 1        # API-anı: gerçek ⊆ motor (motorun emülasyon-içi okumaları
    else:                # gerçek ortamda kancasız — V384'ün 6 miss sınıfı)
        fark_o += 1
        o_farklar.append((i, gercek_o.get(i), motor_o.get(i)))
R(f'OKUMA (kanal-logu, #{FORK:,}+): {es_o} insn birebir, {fark_o} fark')
for (i, g_, m_) in o_farklar[:5]:
    R(f'  fark #{i:,}: gerçek {g_} motor {m_}')

# ---- ring EIP doğrulama ----
LLA_ESDEGER = (0x77802e30, 0x6f6732)   # gerçek kernel32 thunk'u ≡ motor harness thunk'u
ring_es = ring_fark = 0
ring_esdeger = []
ring_farklar = []
for i in sorted(RING):
    if i not in IZ:
        continue
    if IZ[i] == RING[i]:
        ring_es += 1
    elif (RING[i], IZ[i]) == LLA_ESDEGER:
        ring_es += 1
        ring_esdeger.append(i)
    else:
        ring_fark += 1
        ring_farklar.append((i, RING[i], IZ[i]))
R(f'EIP RINGİ ({RING_DOSYA}): {ring_es:,}/{len(RING):,} insn birebir'
  + (f' (+{len(ring_esdeger)} API-thunk eşdeğeri: gerçek 0x77802e30 ≡ motor 0x6f6732)'
     if ring_esdeger else '')
  + (f', {ring_fark} FARK' if ring_fark else ''))
for (i, g_, m_) in ring_farklar[:5]:
    R(f'  fark #{i:,}: gerçek {g_:#x} motor {m_:#x}')

# ---- EIPS doğrulama ----
eips_sonuc = []
for e in EIPS:
    bul = EIPS_BUL.get(e[0])
    if bul is None:
        eips_sonuc.append((e[0], 'ULAŞILAMADI'))
        continue
    gercek = e[1:]                     # EIP,EAX,EBX,ECX,EDX,ESI,EDI,EBP,ESP
    adlar = ['EIP', 'EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP']
    es = sum(1 for j in range(9) if bul[j] == gercek[j])
    eips_sonuc.append((e[0], f'{es}/9'))
    if es < 9:
        for j in range(9):
            if bul[j] != gercek[j]:
                R(f'  EIPS #{e[0]:,} {adlar[j]}: gerçek {gercek[j]:#x} motor {bul[j]:#x} ✗')
if EIPS:
    R(f'EIPS tek-nokta: ' + ', '.join(f'#{i}: {s}' for (i, s) in eips_sonuc))

# ---- ring başlık regs (kanal-sonu yazmaç durumu) ----
ring_hdr_sonuc = None
if ring_hdr is not None and RING_HDR_BUL:
    adlar = ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP', 'EIP']
    es = 0
    detay = []
    for j, ad in enumerate(adlar):
        g_ = ring_hdr[ad]
        m_ = RING_HDR_BUL[ad.lower()]
        ok = g_ == m_
        es += ok
        detay.append(f'{ad} {g_:#x}{"✓" if ok else f"✗({m_:#x})"}')
    ring_hdr_sonuc = (es, 9)
    R(f'RING-BAŞLIK REGS (kanal sonu, {"insn-anında" if RING_HDR_REG=="an" else "son-insn-sonrası"}): '
      f'{es}/9 — ' + ' '.join(detay))

# ---- API doğrulama ----
api_sonuc = []
for (i, isim, ret) in API_BEKLE:
    bul = next(((a, r) for (a, n, r) in API_KAYIT if a == i and n == isim), None)
    api_sonuc.append((i, isim, ret, bul[1] if bul else None))
api_es = sum(1 for (_, _, r, b) in api_sonuc if b == r)
R(f'API: {api_es}/{len(API_BEKLE)} çağrı birebir (insn+isim+dönüş)')
for (i, isim, ret, bul) in api_sonuc:
    R(f'  #{i:,} {isim} → {ret:#x}' + (' ✓' if bul == ret else f' ✗ motor {bul}'))

# ---- mesaj ----
mesaj_repr = ''.join(chr(v) if 32 <= v < 127 else f'\\x{v:02x}' for (_, _, v) in karakterler)
MESAJ = "File corrupted! This program has been manipulated and maybe\nit's infected by a Virus or cracked. This file won't work anymore."
mesaj_dec = ''.join(chr(v) for (_, _, v) in karakterler)
R(f'motor dizesi: {mesaj_repr!r} ({len(karakterler)} karakter)')
R(f'mesaj doğrulaması: {"✓ TAM" if mesaj_dec == MESAJ else "✗ FARKLI"} '
  f'({len(karakterler)} karakter)')

# ---- kanal-sonu yazmaçlar ----
R(f'son yazmaçlar: ' + ' '.join(f'{r.upper()}={cpu.R[r]:#x}' for r in
                                ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp')))
R(f'son EIP: {cpu.eip:#x} · son talimat: {SON_TALIMAT}')
R(f'MAGIC_RET (0xf000010): {"✓ ULAŞILDI" if cpu.eip == 0xf000010 else "—"}')
R(f'rdtsc toplam: {len(RDTSC_LOG)} · FreeLibrary IAT tohumu: {"✓" if FREELIB_TOHUM_OK else "—"}')

json.dump({'kanal': KANAL, 'kl_birebir': ki, 'kl_toplam': len(HEDEF),
           'hata': hata, 'beklenen_son': list(beklenen_son),
           'son_insn': insn_say, 'son_eip': cpu.eip, 'sure_sn': round(dt, 1),
           'tohum_direkt': TOHUM_HIT[0], 'tohum_arti1': TOHUM_HIT[1],
           'tohum_miss': len(TOHUM_MISS),
           'mempatch': MEMPATCH_KAYIT, 'regpatch': REGPATCH_KAYIT,
           'yazma': [{'etiket': et, 'es': a, 'fark': b, 'log_disi': c}
                     for ((a, b, c), (_, et)) in zip(YZ_SONUC, YLOG)],
           'okuma_es': es_o, 'okuma_fark': fark_o,
           'ring_es': ring_es, 'ring_toplam': len(RING), 'ring_fark': ring_fark,
           'ring_esdeger': ring_esdeger,
           'eips': eips_sonuc, 'ring_hdr': ring_hdr_sonuc,
           'api': API_KAYIT, 'api_es': api_es,
           'mesaj_uzunluk': len(karakterler), 'mesaj_tam': mesaj_dec == MESAJ,
           'son_regs': {r: cpu.R[r] for r in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp')},
           'rapor': RAP},
          open(f'{OUTD}/v385_1_{KANAL}.json', 'w'), indent=1)
R(f'\n→ {OUTD}/v385_1_{KANAL}.json')
