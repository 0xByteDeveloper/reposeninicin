#!/usr/bin/env python3
"""V381R — V381 YENİDEN YAPIM (redo): kör pencere %100 + hash2 + el-sıkışma 5/5 hedefi.

Yeniden yapım gerekçesi: ilk deneme kayıt 41,707'de (#128,029,181) yarım kaldı.
Bu tur (1) her IV/bulguyu veriden yeniden türetip sağlar, (2) ilk denemenin
kayma noktasını (RCR sayı maskesi) düzeltir, (3) eksik kalan son 1,033 kaydı
(GPWS/GWOI fazı) üretmeyi dener, (4) hash2'yi motorun KENDİ üretimiyle
(EDX=0x28381adf) el-sıkışma kontratını 5/5 yapmayı hedefler.

Yeni motor düzeltmesi (v380_motor.py):
  RCR/RCL sayı maskesi &0xFF → &0x1F (unicorn 16/16 ölçüm; `rcr bx,0x79`).

Koşu modları:
  --yamali   (varsayılan) REGPATCH @#128,066,700 → verdict → el-sıkışma 0x042bb869
  --dogal    yamasız → doğal fail-yolu öngörüsü (V380: 0x6f6732)
"""
import sys, json, time, struct, importlib.util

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

MOD = sys.argv[1] if len(sys.argv) > 1 else '--yamali'
YAMALI = MOD != '--dogal'

RAP = []
def R(s):
    print(s, flush=True); RAP.append(s)


# ================= A1: IV — veriden yeniden türetme + kanıt baskıları =================
R("=" * 78)
R("A1) IV YENİDEN TÜRETME — sabit-faz çevrimi (kanıt: keylog/olay_okuma/olay_yazma)")
R("=" * 78)

# (1) çevrim sınırları: I→S geçişleri (ESI imaj↔yığın) — v381_1a yöntemi
def tip(esi):
    return 'S' if 0x2f6000 <= esi < 0x2f8000 else 'I'
W0, W1 = yo[0][0], yo[-1][0]
alt = [k for k in kl if W0 <= k[0] <= W1]
gecti = []
for i in range(1, len(alt)):
    if tip(alt[i - 1][3]) == 'I' and tip(alt[i][3]) == 'S':
        gecti.append(i)
cevrim_basi = [i - 27 for i in gecti]
R(f"  I→S geçişleri: {len(gecti)} çevrim; başlangıçlar: "
  f"{[f'#{alt[j][0]:,}' for j in cevrim_basi[:4]]} (mesafe ~33,488 insn)")

# (2) seçilen çevrim: kl[M-2] üzerinden IV (yazar-sonrası EIP)
M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
k2 = kl[M - 2]
insn0 = k2[0] + 1
ham0 = img_read(k2[1], 16)
ins0 = next(md.disasm(ham0, k2[1]))
EIP0 = ins0.address + ins0.size
R(f"  kl[M-2] #{k2[0]:,}: yazar {k2[1]:#x} = `{ins0.mnemonic} {ins0.op_str}` ({ins0.size} bayt)")
R(f"  EBX={k2[2]:#x} ESI={k2[3]:#x} EBP={k2[4]:#x} (yığında! — sabit fazda dispatch hedefi EBP değil)")
R(f"  EIP0={EIP0:#x} (yazar+boyut) ; insn0=#{insn0:,}")

# (3) EIP0'daki ilk talimatın okuması — olay_okuma kanıtı
ilk_okuma = next((r for r in oo if insn0 <= r[0] <= insn0 + 30), None)
if ilk_okuma:
    R(f"  ilk okuma (olay_okuma): #{ilk_okuma[0]:,} [{int(ilk_okuma[1],16):#x}]={int(ilk_okuma[2],16):#x} eip={int(ilk_okuma[3],16):#x}")
hamE = img_read(EIP0, 24)
insE = next(md.disasm(hamE, EIP0), None)
if insE:
    R(f"  EIP0 talimatı: `{insE.mnemonic} {insE.op_str}` @ {EIP0:#x}")

# (4) tohum: snapshot + ara yazmalar
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]
ara_say = sum(1 for w in yo if sInsn < w[0] < insn0)
R(f"  tohum: snapshot #{sInsn:,} (8KB@0x2f6000, {sum(1 for b in snap if b):,} nonzero) "
  f"+ {ara_say} ara yazma (snapshot→insn0, bayt-kronolojik)")

# (5) EDI: kdf ilk-okuma düzeltmesi — [0x10b86628]=0x9A695BE6 imaj kanıtı
EDI_IV = 0x10b86628
edi_kanit = int.from_bytes(img_read(EDI_IV, 4), 'little')
R(f"  EDI IV={EDI_IV:#x} — imaj kanıtı [{EDI_IV:#x}]={edi_kanit:#x} (ilk denemenin 8-bayt geri düzeltmesi)")
R(f"  ECX IV=0xB8 — [0x2f705c+0xB8]=[0x2f7114] kısıt türetmesi (sağlama: koşu sonucu)")
R(f"  ESP IV=0x2f705c (push/pop hücresi) ; 3 IAT thunk-tohumu: [0x105cd070]=0x77802b40 (GMFNW-1 @#120.55M),")
R("     [0x105cd09c]=0x77a029f0 (GPWS), [0x105cd0a0]=0x77a02a60 (GWOI) — statik imaj junk'u yerine")
R("")


# ================= ortak kurulum =================
def kurulum():
    cpu = CPU()
    for i, b in enumerate(snap):
        if b:
            cpu.mem[0x2f6000 + i] = b
    for w in yo:
        if sInsn < w[0] < insn0:
            adr, sz, val = int(w[1], 16), w[2], int(w[3], 16)
            for k2b in range(sz):
                cpu.mem[adr + k2b] = (val >> (8 * k2b)) & 0xFF
    cpu.mem_write(0x105cd070, 4, 0x77802b40)      # GMFNW thunk-tohumu (statik 0x57d880; gerçek @#120.55M)
    cpu.mem_write(0x105cd09c, 4, 0x77a029f0)      # GPWS  thunk-tohumu (statik 0x778434; gerçek @#128,029,026 kanalı)
    cpu.mem_write(0x105cd0a0, 4, 0x77a02a60)      # GWOI  thunk-tohumu (yaz-log [0x2f70f8]←0x105cd0a0 işaretçi zinciri)
    # Kuyruk-delta hücresi tohumu: statik [0x10615f1e]=0x5dbd48fc ama gerçek koşuda
    # 0x5dbd48fd (insn0 ÖNCESİ görünmez imaj yazması — yazma kancası yalnız yığın).
    # Kanıt: kayıt 42,739 (#128,058,017 `xor ebx,edx`) gerçek EBX=0x6660c008 ⟹ EDX=0x40614e3a
    # ⟹ zincir geri: [0x10615f1e]=0x5dbd48fd (yalnız bit 0 farkı).
    cpu.mem_write(0x10615f1e, 4, 0x5dbd48fd)
    cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k2[4], k2[2], k2[3]
    cpu.R['edi'], cpu.R['esp'] = EDI_IV, 0x2f705c
    cpu.R['eax'], cpu.R['edx'] = 0, 0
    cpu.R['ecx'] = 0xB8
    cpu.eip = EIP0
    cpu._kl_last = k2[2]
    return cpu


# ---- okuma sarmalayıcı: f() kanalı (enc-bölge) + hash2 bölgesi ----
GERCEK_MR = CPU.mem_read
edi_akis = []       # (insn, addr, n, value, ebx, edi, esi) — 0x10ba4c60..0x10ba4e80
hash2_okuma = []    # (insn, addr, value) — 0x10719ff1..0x1071a700 (ptr,len)=(0x10719ff1,1653)


def mr_hook(self, addr, n, eip):
    v = GERCEK_MR(self, addr, n, eip)
    a = addr & M32
    if 0x10ba4c60 <= a < 0x10ba4e80:
        edi_akis.append((self.insn, a, n, v, self.R['ebx'], self.R['edi'], self.R['esi']))
    elif 0x10719ff1 <= a < 0x1071a700:
        hash2_okuma.append((self.insn, a, v))
    return v


CPU.mem_read = mr_hook

# ---- yazma kancası: karakter tamponu (eip 0x10789d5a, WORD) ----
GERCEK_MW = CPU.mem_write
karakterler = []    # (insn+1, addr, v)


def mw_hook(self, addr, n, v):
    if self.eip == 0x10789d5a and n == 2:
        karakterler.append((self.insn + 1, addr, v))
    GERCEK_MW(self, addr, n, v)


CPU.mem_write = mw_hook

# ================= API emülasyon katmanı (harness birebir) =================
YOL = "C:\\game\\metin2-mobware-v3.dll"
API_KAYIT = []      # (insn, isim, args, ret)


def api_emule(cpu, eip):
    esp = cpu.R['esp']
    ret = cpu.mem_read(esp, 4, eip)
    if eip == 0x77802b40:      # GetModuleFileNameW(hMod, lpFilename, nSize) — stdcall 3
        hMod = cpu.mem_read(esp + 4, 4, eip)
        lpFn = cpu.mem_read(esp + 8, 4, eip)
        nSz = cpu.mem_read(esp + 12, 4, eip)
        b = YOL.encode('utf-16-le') + b'\x00\x00'
        for i, by in enumerate(b):          # harness: args[1]'e (lpFilename) yazar
            cpu.mem[(lpFn + i) & M32] = by
        cpu.R['eax'] = len(YOL)             # dönüş 29 (GMFN override yok — v378a)
        cpu.R['esp'] = (esp + 4 + 12) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetModuleFileNameW', [hMod, lpFn, nSz], len(YOL)))
    elif eip == 0x77a029f0:    # GetProcessWindowStation() — 0 arg; else-dalı retv(1)
        cpu.R['eax'] = 1
        cpu.R['esp'] = (esp + 4) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetProcessWindowStation', [], 1))
    elif eip == 0x77a02a60:    # GetUserObjectInformationW(hObj,nIndex,pv,cb,pco) — stdcall 5
        hObj = cpu.mem_read(esp + 4, 4, eip)
        nI = cpu.mem_read(esp + 8, 4, eip)
        pv = cpu.mem_read(esp + 12, 4, eip)
        cb = cpu.mem_read(esp + 16, 4, eip)
        pco = cpu.mem_read(esp + 20, 4, eip)
        if nI == 1:      # UOI_FLAGS → USEROBJECTFLAGS{0,0,WSF_VISIBLE} — V370 düzeltmesi
            for i, by in enumerate(struct.pack('<III', 0, 0, 1)):
                cpu.mem[(pv + i) & M32] = by
        cpu.R['eax'] = 1
        cpu.R['esp'] = (esp + 4 + 20) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetUserObjectInformationW', [hObj, nI, pv, cb, pco], 1))
    else:
        raise ValueError(f'bilinmeyen thunk {eip:#x} @ #{cpu.insn:,}')
    return ret


# ================= koşu =================
hedef = kl[M - 1:]            # 42,739 kayıt (#126,779,482 → #128,058,017)
MAKS = insn0 + 1_350_000      # güvenlik tavanı (el-sıkışma #128,067,484 üstünde)
REGPATCH = (128066700, 'ebx', 0x8a231d78)
EL_SIKISMA = 0x042bb869
DOGAL_HEDEF = 0x6f6732        # V380 öngörüsü (yamasız fail dispatch)

cpu = kurulum()
insn_say = insn0
ki = 0
hata = None
kontrat = None
t0 = time.time()
asama = {1097: 'A1: 1 çevrim', 3290: 'A2: 3 çevrim',
         22864: 'A3: sabit faz (1. deneme sayımı)', 41706: 'ilk deneme sınırı',
         42739: 'A4: kör pencere TAMAMI'}
asama_yaz = set()


def asama_kontrol(ki):
    if ki in asama and ki not in asama_yaz:
        asama_yaz.add(ki)
        R(f"  >>> AŞAMA: {asama[ki]} — {ki}/{len(hedef)} kayıt birebir (insn #{insn_say:,})")


while insn_say < MAKS:
    # API thunk bölgesi
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say
        try:
            cpu.eip = api_emule(cpu, cpu.eip) & M32
        except ValueError as ex:
            hata = f'{ex} (kayıt {ki+1}/{len(hedef)})'; break
        continue
    # REGPATCH
    if YAMALI and insn_say == REGPATCH[0]:
        cpu.R['ebx'] = (cpu.R['ebx'] ^ REGPATCH[2]) & M32
        R(f"  >>> REGPATCH #{insn_say:,}: EBX ^= {REGPATCH[2]:#x} → {cpu.R['ebx']:#x}")
    # kod
    ham = img_read(cpu.eip, 16)
    if ham is None:
        hata = f'EŞLENMEMİŞ kod {cpu.eip:#x} @ #{insn_say:,} (kayıt {ki+1}/{len(hedef)})'; break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x} @ #{insn_say:,}'; break
    # keylog kancası + hedef doğrulama
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None and ki < len(hedef):
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                hata = (f'FARK kayıt {ki+1}/{len(hedef)}: kl #{hg[0]:,} '
                        f'EBX={hg[2]:#x} ESI={hg[3]:#x} EBP={hg[4]:#x} | motor '
                        f'EBX={ebx_simdi:#x} ESI={cpu.R["esi"]:#x} EBP={cpu.R["ebp"]:#x} '
                        f'@#{cpu._kl_prev[0]:,} yazar {cpu._kl_prev[1]:#x}')
                break
            ki += 1
            asama_kontrol(ki)
        elif cpu._kl_last is not None:
            ki += 1
            asama_kontrol(ki)
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,} (kayıt {ki+1}/{len(hedef)}, eip {cpu.eip:#x})'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    # el-sıkışma / doğal hedef
    if cpu.eip == EL_SIKISMA:
        kontrat = {r: cpu.R[r] for r in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp')}
        R(f"  >>> EL-SIKIŞMA {EL_SIKISMA:#x} @ #{insn_say:,} ({'yamalı' if YAMALI else 'doğal'} koşu)")
        break
    if not YAMALI and cpu.eip == DOGAL_HEDEF:
        R(f"  >>> DOĞAL FAIL-YOLU {DOGAL_HEDEF:#x} @ #{insn_say:,} — V380 öngörüsü DOĞRULANDI")
        break

dt = time.time() - t0
R("")
R("=" * 78)
R(f"SONUÇ ({'yamalı' if YAMALI else 'doğal'}): {ki}/{len(hedef)} kayıt birebir "
  f"({100*ki/len(hedef):.1f}%) — insn #{insn_say:,}, {dt:.0f} sn, {len(API_KAYIT)} API")
R(f"  hata: {hata}")
if kontrat:
    BEKLE = {'eax': 0, 'ebx': 0x8ab6b572, 'ecx': 0xf36f0eea, 'edx': 0x28381adf, 'esi': 0x10615b63}
    R("  EL-SIKIŞMA KONTRATI (beklenen → motor):")
    tut = 0
    for r in ('eax', 'ebx', 'ecx', 'edx', 'esi'):
        ok = kontrat[r] == BEKLE[r]
        tut += ok
        R(f"    {r.upper():>4}: {BEKLE[r]:#010x} → {kontrat[r]:#010x} {'✓' if ok else '✗ FARKLI'}")
    R(f"  KONTRAT: {tut}/5 {'— TAMAM' if tut == 5 else '— EKSİK'}")
    if 'edx' in kontrat:
        R(f"    hash2 EDX = {kontrat['edx']:#x} (beklenen 0x28381adf "
          f"{'✓ ÜRETİLDİ' if kontrat['edx'] == 0x28381adf else '✗'})")

# ---- karakterler (f() kanalı) ----
mesaj = ''.join(chr(v) if 32 <= v < 127 else f'\\x{v:02x}' for (_, _, v) in karakterler)
R(f"  motor dizesi ({len(karakterler)} karakter @0x10789d5a): {mesaj!r}")
R(f"  enc-bölge okuma: {len(edi_akis):,} | hash2-bölge okuma: {len(hash2_okuma):,} "
  f"(beklenen ~1653 — (ptr,len)=(0x10719ff1,1653))")
if API_KAYIT:
    R("  API çağrıları:")
    for (i, isim, args, ret) in API_KAYIT:
        R(f"    #{i:,} {isim}({', '.join(f'{a:#x}' for a in args)}) → {ret}")
R(f"  son yazmaçlar: " + " ".join(f"{r.upper()}={cpu.R[r]:#x}" for r in ('eax','ebx','ecx','edx','esi','edi','esp')))
R(f"  son EIP: {cpu.eip:#x}")

# ================= f() sağlaması =================
R("")
R("=" * 78)
R("f() SAĞLAMASI — char = rol1([edi] ^ bl) (ilk deneme bulgusu)")
R("=" * 78)
kanit = []
for (c_insn, c_addr, c_val) in karakterler:
    once = [e for e in edi_akis if e[0] < c_insn]
    if not once:
        continue
    (ri, ra, rn, rv, rebx, redi, resi) = once[-1]
    bl = rebx & 0xFF
    bayt = rv & 0xFF
    rol1 = ((bayt << 1) | (bayt >> 7)) & 0xFF
    formul = rol1 ^ bl
    ok = formul == c_val
    kanit.append((c_insn, c_addr, c_val, ri, ra, rv, rebx, ok))
    R(f"  char {c_val:#06x} {chr(c_val)!r:>8} ← son enc-okuma #{ri:,} [{ra:#x}]={rv:#x} "
      f"(n={rn}, ebx={rebx:#x}, edi={redi:#x}) | rol1({bayt:#x}^{bl:#x})={formul:#x} "
      f"{'✓' if ok else '✗'}")
R(f"  kanıt: {sum(1 for k in kanit if k[-1])}/{len(kanit)} tuttu")

# ================= kaydet =================
json.dump({
    'mod': MOD, 'yamali': YAMALI, 'eslesen': ki, 'toplam': len(hedef), 'hata': hata,
    'son_insn': insn_say, 'sure_sn': round(dt, 1),
    'api': API_KAYIT, 'karakterler': karakterler, 'mesaj': mesaj,
    'f_kanit': [(a, b, c, d, e, f, g, h) for (a, b, c, d, e, f, g, h) in kanit],
    'hash2_okuma_say': len(hash2_okuma),
    'hash2_ilk': hash2_okuma[:5], 'hash2_son': hash2_okuma[-5:],
    'edi_akis_say': len(edi_akis), 'edi_akis_ilk': edi_akis[:5],
    'kontrat': kontrat,
    'son_yazmaclar': {r: cpu.R[r] for r in ('eax','ebx','ecx','edx','esi','edi','esp')},
    'son_eip': cpu.eip,
    'rapor': RAP,
}, open(f'{OUTD}/v381r_{"yamali" if YAMALI else "dogal"}_sonuc.json', 'w'), indent=1)
R(f"\n→ {OUTD}/v381r_{'yamali' if YAMALI else 'dogal'}_sonuc.json")
