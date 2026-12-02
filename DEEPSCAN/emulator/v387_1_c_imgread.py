#!/usr/bin/env python3
"""V387-1: MOTOR C-KOŞUSU — İMAJ-BÖLGESİ VERİ-OKUMA İZİ (img_read modelinin motor tarafı).

V386-2 c-koşusuyla BİREBİR aynı yürütme (aynı IV, aynı tohum, aynı kancalar) —
eklenen yalnız GÖZLEM: imaj bölgesi [0x10000000, 0x1C100000) veri-okumalarının
(insn, addr, boyut, değer, eip) kaydı → v387_1_c_imgread.json.

Amaç (V387 Öneri 1): harness yalnız YIĞIN penceresinde (0x2f6000-0x2f8000)
kayıt-düzeyi okuma tutuyordu; imaj bölgesi için sayfa-düzeyi sayaçlar vardı.
Bu koşu motorun img_read modelinin KAYIT-DÜZEYİ canlı karşıtını üretir
(v378m canlı koşusuyla karşılaştırma: v387_3_img_dogrula.py).

Tutarlılık notları:
  - Talimat-FETCH'ler img_read_kur'dan geçer (mem_read DEĞİL) → kayda girmez;
    canlı tarafta UC_HOOK_MEM_READ fetch'te tetiklenmez → simetrik.
  - Motor mem_read'i her veri-okuma için (addr, n) çağırır; unicorn aynı erişimi
    tek READ kancası olarak verir → (insn, addr, boyut) birebir hizalanır.
  - insn numarası: motor self.insn+1 (V386-2 yigin_okuma ile aynı kural) ↔
    canlı h.insn.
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
KANAL = 'c'
IMG_LO, IMG_HI = 0x10000000, 0x10000000 + 0xC100000   # motor img_read bölgesi ile aynı

# ---- veriler (V385-1 c / V386-2 ile aynı) ----
DUMP = open(f'{WORK}/v378/v378i_imgdump_123200025.bin', 'rb').read()
DUMP_BASE = 0x10000000 + 0x154000
ORIJ_IMG = img_read

kla = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
kld = json.load(open(f'{WORK}/v378/v378d_keylog.json'))
oca = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))
occ = json.load(open(f'{WORK}/v378/v378c_olay_okuma.json'))
ycc = json.load(open(f'{WORK}/v378/v378c_olay_yazma.json'))
ycd = json.load(open(f'{WORK}/v378/v378d_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])
assert kld == json.load(open(f'{WORK}/v378/v378e_keylog.json'))
assert kla[159938][0] == 128058017 and kld[280][0] == 128058017

FORK = 128058031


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


HEDEF = kla[1:159938] + kld[280:]
YLOG, YSON = [(ycc, 'v378c yazma'), (ycd, 'v378d yazma — ÇİFT KANIT')], ycc[-1][0]
OKUMA_SON = occ[-1][0]
RING_DOSYA, RING_HDR_REG = 'v378c_olay_ring.txt', 'an'
EIPS = [json.load(open(f'{WORK}/v378/v378c_eips_log.json'))[0]]
RING_HDR_REG = 'an'
EIP_KAYNAK_UST = None
API_BEKLE = [(127477356, 'GetModuleFileNameW', 29),
             (128029203, 'GetProcessWindowStation', 1),
             (128042714, 'GetUserObjectInformationW', 1),
             (128097876, 'LoadLibraryA', 0x77a00000),
             (128141566, 'MessageBoxW', 1),
             (128145478, 'FreeLibrary', 1)]

GERCEK_OKUMA = {}
for r in oca:
    GERCEK_OKUMA.setdefault((r[0], int(r[1], 16)), int(r[2], 16))
for r in occ:
    if r[0] >= FORK:
        GERCEK_OKUMA[(r[0], int(r[1], 16))] = int(r[2], 16)
TOHUM_NOT = f"c-log geçişi: {sum(1 for r in occ if r[0]>=FORK)} girdi"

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

USER32_IMG, _ = build_fake_module(0x77a00000, 'user32.dll', [(a,) for a in U32_EXPORTS])
YOL = "C:\\game\\metin2-mobware-v3.dll"
API_KAYIT = []
API_OKUMA_ISARET = []


def api_emule(cpu, eip):
    import struct as _s
    esp = cpu.R['esp']
    ret = cpu.mem_read(esp, 4, eip)
    API_OKUMA_ISARET.append((cpu.insn + 1, esp, ret, 'ret-adresi'))
    if eip == 0x77802b40:      # GetModuleFileNameW
        lpFn = cpu.mem_read(esp + 8, 4, eip)
        API_OKUMA_ISARET.append((cpu.insn + 1, esp + 8, lpFn, 'arg2 lpFilename'))
        for i, by in enumerate(YOL.encode('utf-16-le') + b'\x00\x00'):
            cpu.mem[(lpFn + i) & M32] = by
        cpu.R['eax'] = len(YOL); cpu.R['esp'] = (esp + 4 + 12) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetModuleFileNameW', len(YOL)))
    elif eip == 0x77a029f0:    # GetProcessWindowStation
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetProcessWindowStation', 1))
    elif eip == 0x77a02a60:    # GetUserObjectInformationW
        nI = cpu.mem_read(esp + 8, 4, eip); pv = cpu.mem_read(esp + 12, 4, eip)
        API_OKUMA_ISARET.append((cpu.insn + 1, esp + 8, nI, 'arg2 nIndex'))
        API_OKUMA_ISARET.append((cpu.insn + 1, esp + 12, pv, 'arg3 pvInfo'))
        if nI == 1:
            for i, by in enumerate(_s.pack('<III', 0, 0, 1)):
                cpu.mem[(pv + i) & M32] = by
        cpu.R['eax'] = 1; cpu.R['esp'] = (esp + 4 + 20) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetUserObjectInformationW', 1))
    elif eip in (0x6f6732, 0x77802e30):   # LoadLibraryA
        ad = cpu.mem_read(esp + 4, 4, eip)
        API_OKUMA_ISARET.append((cpu.insn + 1, esp + 4, ad, 'arg1 lpFileName'))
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


# ---- CPU başlatma: kurulum IV'leri (V385-1 c ile aynı) ----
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
                 128108213: 0x1e8b2adb,  128114383: 0x1e8b8b46,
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
REP_KAYIT = []
IMG_LOG = []               # V387-1: (insn+1, addr, boyut, değer, eip) — imaj bölgesi


def mn_op(eip):
    try:
        i2 = next(md.disasm(img_read_kur(eip, 16), eip))
        return i2.mnemonic, i2.op_str
    except Exception:
        return '?', '?'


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
        mn, op = mn_op(eip)
        TOHUM_MISS.append({'insn': self.insn + 1, 'addr': a, 'deger': v2,
                           'eip': eip, 'mn': mn, 'op': op})
        yigin_okuma.append((self.insn + 1, a, v2))
        return v2
    return GERCEK_MR(self, addr, n, eip)


def mr_img(self, addr, n, eip):
    """V387-1: mr_tohumlu sarmalayıcı — imaj bölgesi okumayı kayda alır.

    İmaj okumaları mr_tohumlu'nun yığın-tohum dalına hiç girmez (n==4 + yığın
    koşulu) → GERCEK_MR üzerinden DUMP/statik imajdan servis edilir; değer ve
    boyut burada kaydedilir. Fetch'ler buraya DÜŞMEZ (img_read_kur ayrı yol).
    """
    a = addr & M32
    if IMG_LO <= a < IMG_HI:
        v = mr_tohumlu(self, addr, n, eip)
        IMG_LOG.append((self.insn + 1, a, n, v, eip))
        return v
    return mr_tohumlu(self, addr, n, eip)


def mw_hook(self, addr, n, v):
    a = addr & M32
    if 0x2f6000 <= a < 0x2f8000:
        yazma_iz.append((self.insn + 1, self.eip, a, n, v))
    if self.eip == 0x10789d5a and n == 2:
        karakterler.append((self.insn + 1, addr, v))
    GERCEK_MW(self, addr, n, v)


CPU.mem_read = mr_img
CPU.mem_write = mw_hook

# ---- ana döngü (V386-2 ile birebir aynı) ----
R(f'V387-1 MOTOR C-KOŞUSU + İMAJ-OKUMA İZİ: #{insn0:,} → kanal sonu')
R(f'  hedef {len(HEDEF):,} kl kaydı · tohum {len(GERCEK_OKUMA):,} girdi · {TOHUM_NOT}')
beklenen_son = ('EŞLENMEMİŞ 0xf000010', 128178817)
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
EIPS_BUL = {}
RING_HDR_BUL = {}
img_milyon_isaret = []

while insn_say < MAKS:
    if insn_say >= 127_900_000:
        IZ[insn_say] = cpu.eip
    if RING_HDR_REG == 'an' and insn_say == RING_SON:
        RING_HDR_BUL = {r: cpu.R[r] for r in
                        ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')} | \
                       {'eip': cpu.eip}
    for e in EIPS:
        if e[0] == insn_say:
            EIPS_BUL[e[0]] = [cpu.eip] + [cpu.R[r] for r in
                                          ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')]
    if insn_say == 128_145_470:
        cpu.mem_write(0x105cd088, 4, 0x778029b0)
        FREELIB_TOHUM_OK = True
    if (0x77000000 <= cpu.eip < 0x78000000) or cpu.eip == 0x6f6732:
        insn_say += 1; cpu.insn = insn_say
        try:
            cpu.eip = api_emule(cpu, cpu.eip) & M32
        except ValueError as ex:
            hata = f'API {ex}'; break
        continue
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
        REP_KAYIT.append({'insn': insn_say, 'mn': f'{mn} {insn.op_str}',
                          'ecx': cpu.R['ecx'], 'esi': cpu.R['esi'], 'edi': cpu.R['edi'],
                          'df': cpu.df})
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
        R(f'  ... #{insn_say:,} ({time.time()-t0:.0f} sn, kl {ki:,}, '
          f'img-okuma {len(IMG_LOG):,})')

dt = time.time() - t0
R('')
R('=' * 74)
R(f'SONUÇ: kl {ki:,}/{len(HEDEF):,} birebir — insn #{insn_say:,}, {dt:.0f} sn')
R(f'  hata: {hata}' + ('  ✓ BEKLENDİ' if hata and hata.startswith(beklenen_son[0])
                       and insn_say == beklenen_son[1] else ''))
R(f'  tohum: direkt={TOHUM_HIT[0]} insn+1={TOHUM_HIT[1]} miss={len(TOHUM_MISS):,}')
R(f'  İMAJ-OKUMA İZİ: {len(IMG_LOG):,} kayıt')

# ---- V387-1 dökümü ----
ilk_img = IMG_LOG[0][0] if IMG_LOG else None
with open(f'{OUTD}/v387_1_c_imgread.json', 'w') as f:
    json.dump([(i, hex(a), n, hex(v & 0xFFFFFFFF), hex(e))
               for (i, a, n, v, e) in IMG_LOG], f)
R(f'İMAJ-OKUMA: {len(IMG_LOG):,} kayıt (ilk #{ilk_img:,} → son #{IMG_LOG[-1][0]:,}) '
  f'→ v387_1_c_imgread.json')

# boyut dağılımı (canlı hizalama ön-kontrolü)
from collections import Counter as _C
boyut_dag = _C(n for (_, _, n, _, _) in IMG_LOG)
bolum_dag = _C()
for (_, a, _, _, _) in IMG_LOG:
    rva = a - 0x10000000
    if rva < 0x10b000: bolum_dag['.text'] += 1
    elif rva < 0x133000: bolum_dag['.rdata'] += 1
    elif rva < 0x154000: bolum_dag['.data'] += 1
    elif rva < 0x550000: bolum_dag['.retard0'] += 1
    elif rva < 0xc01000: bolum_dag['.retard1'] += 1
    else: bolum_dag['DIŞ'] += 1
R(f'  boyut dağılımı: {dict(boyut_dag)}')
R(f'  bölüm dağılımı: {dict(bolum_dag)}')

# ---- öz-doğrulama (V386-2 ile aynı ölçütler) ----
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
    for i in sorted(set(gercek_y) | set(motor_y)):
        if i > YSON:
            continue
        if sorted(gercek_y.get(i, [])) == sorted(motor_y.get(i, [])):
            es_y += 1
        else:
            fark_y += 1
    R(f'YAZMA ({etiket}): {es_y:,} insn birebir, {fark_y} fark')
    return es_y, fark_y


YZ_SONUC = [yz_dogrula(yl, et) for (yl, et) in YLOG]

gercek_o = {}
for r in occ:
    if r[0] >= FORK:
        gercek_o.setdefault(r[0], []).append((int(r[1], 16), int(r[2], 16)))
motor_o = {}
for (i, a, v) in yigin_okuma:
    if FORK <= i <= OKUMA_SON:
        motor_o.setdefault(i, []).append((a, v))
es_o = fark_o = 0
api_insn_set = {i for (i, _, _) in API_KAYIT}
for i in sorted(set(gercek_o) | set(motor_o)):
    if i > OKUMA_SON:
        continue
    gm, mm = sorted(gercek_o.get(i, [])), sorted(motor_o.get(i, []))
    if gm == mm:
        es_o += 1
    elif i in api_insn_set and all(x in mm for x in gm):
        es_o += 1
    else:
        fark_o += 1
R(f'OKUMA (c-logu, #{FORK:,}+): {es_o} insn birebir, {fark_o} fark')

ring_hdr_sonuc = None
if ring_hdr is not None and RING_HDR_BUL:
    adlar = ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP', 'EIP']
    es_h = sum(1 for ad in adlar if ring_hdr[ad] == RING_HDR_BUL[ad.lower()])
    ring_hdr_sonuc = (es_h, 9)
    R(f'RING-BAŞLIK REGS (kanal sonu, insn-anında): {es_h}/9')

ring_es = ring_fark = 0
LLA_ESDEGER = (0x77802e30, 0x6f6732)
for i in sorted(RING):
    if i not in IZ:
        continue
    if IZ[i] == RING[i] or (RING[i], IZ[i]) == LLA_ESDEGER:
        ring_es += 1
    else:
        ring_fark += 1
R(f'EIP RINGİ: {ring_es:,}/{len(RING):,} insn birebir'
  + (f', {ring_fark} FARK!' if ring_fark else ''))

api_es = sum(1 for (i, isim, ret) in API_BEKLE
             if any(a == i and n == isim and r == ret for (a, n, r) in API_KAYIT))
R(f'API: {api_es}/{len(API_BEKLE)} çağrı birebir')

MESAJ = "File corrupted! This program has been manipulated and maybe\nit's infected by a Virus or cracked. This file won't work anymore."
mesaj_dec = ''.join(chr(v) for (_, _, v) in karakterler)
R(f'mesaj: {"✓ TAM" if mesaj_dec == MESAJ else "✗ FARKLI"} ({len(karakterler)} karakter)')
R(f'MAGIC_RET: {"✓ ULAŞILDI" if cpu.eip == 0xf000010 else f"✗ {cpu.eip:#x}"}')

# V386-2 temel değerleriyle sert eşitlik kontrolü (aynı yürütme kanıtı)
v386_2 = json.load(open(f'{OUTD}/v386_2_c_okuma.json'))
R(f'V386-2 ile eşitlik: kl {ki}={v386_2["kl_birebir"]} · son_eip '
  f'{cpu.eip:#x} · miss {len(TOHUM_MISS)}={v386_2["tohum_miss"]} · '
  f'{"✓ AYNI YÜRÜTME" if (ki == v386_2["kl_birebir"] and cpu.eip == 0xf000010
                           and len(TOHUM_MISS) == v386_2["tohum_miss"]) else "✗ FARK!"}')

json.dump({'kl_birebir': ki, 'kl_toplam': len(HEDEF), 'hata': hata,
           'son_insn': insn_say, 'son_eip': cpu.eip, 'sure_sn': round(dt, 1),
           'tohum_miss': len(TOHUM_MISS),
           'img_okuma_sayisi': len(IMG_LOG),
           'img_okuma_ilk_insn': ilk_img,
           'img_okuma_son_insn': IMG_LOG[-1][0] if IMG_LOG else None,
           'img_boyut_dagilimi': {str(k): v for k, v in boyut_dag.items()},
           'img_bolum_dagilimi': dict(bolum_dag),
           'yazma': [{'etiket': et, 'es': a, 'fark': b}
                     for ((a, b), (_, et)) in zip(YZ_SONUC, YLOG)],
           'okuma_es': es_o, 'okuma_fark': fark_o,
           'ring_es': ring_es, 'ring_toplam': len(RING), 'ring_fark': ring_fark,
           'api_es': api_es, 'mesaj_tam': mesaj_dec == MESAJ,
           'ring_hdr': ring_hdr_sonuc,
           'rapor': RAP},
          open(f'{OUTD}/v387_1_c_imgread_ozet.json', 'w'), indent=1)
R(f'→ {OUTD}/v387_1_c_imgread_ozet.json')
