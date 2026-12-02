#!/usr/bin/env python3
"""V381R — V381 yeniden yapım: İKİLİ KOŞU (v378a doğal-ölüm + v378b yamalı-el-sıkışma).

KEŞİF (bu tur): kör pencere sonu İKİ KOŞUDA İKİ ŞEKİLDE biter —
  [0x10615f1e] kuyruk-delta hücresi koşuya-özel (TSC-junk türevi):
    v378a: 0x5dbd48fd → EDX=0x40614e3a → dispatch 0x50bc3f64 → FETCH-UNMAPPED ÖLÜM (@#128,058,031)
    v378b: 0x5dbd48fc → EDX=0x00614e3a → dispatch 0x10bc3f64 → devam → REGPATCH → el-sıkışma
  Motor HER İKİSİNİ de üretir:
    --dogal  : hücre tohumu +1 → 42,739/42,739 v378a kaydı + ölüm adresi birebir (kanıt: v378a_ozet crash)
    --yamali : hücre STATİK → 42,738 v378a kaydı + v378b'ye geçiş → v378b kayıtları → REGPATCH @#128,066,700
               → el-sıkışma 0x042bb869 → KONTRAT 5/5 (EDX=0x28381adf hedefi) + hash2-bölge okuma sayacı
"""
import sys, json, time, struct, importlib.util

spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'
OUTD = f'{WORK}/v380'

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
klb = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

MOD = sys.argv[1] if len(sys.argv) > 1 else '--yamali'
DOGAL = MOD == '--dogal'

RAP = []
def R(s):
    print(s, flush=True); RAP.append(s)


# ================= ortak IV (A1 kanıtları v381r_1 çıktısında) =================
M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
k2 = kl[M - 2]
insn0 = k2[0] + 1
ins0 = next(md.disasm(img_read(k2[1], 16), k2[1]))
EIP0 = ins0.address + ins0.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin', 'rb').read()[sOfs:sOfs + sSz]

YOL = "C:\\game\\metin2-mobware-v3.dll"
GERCEK_MR = CPU.mem_read
edi_akis, hash2_okuma, karakterler = [], [], []


def mr_hook(self, addr, n, eip):
    v = GERCEK_MR(self, addr, n, eip)
    a = addr & M32
    if 0x10ba4c60 <= a < 0x10ba4e80:
        edi_akis.append((self.insn, a, n, v, self.R['ebx'], self.R['edi']))
    elif 0x10719ff1 <= a < 0x1071a700:
        hash2_okuma.append((self.insn, a, v))
    return v


CPU.mem_read = mr_hook

GERCEK_MW = CPU.mem_write


def mw_hook(self, addr, n, v):
    if self.eip == 0x10789d5a and n == 2:
        karakterler.append((self.insn + 1, addr, v))
    GERCEK_MW(self, addr, n, v)


CPU.mem_write = mw_hook

API_KAYIT = []


def api_emule(cpu, eip):
    esp = cpu.R['esp']
    ret = cpu.mem_read(esp, 4, eip)
    if eip == 0x77802b40:      # GetModuleFileNameW — harness: args[1]'e yol, dönüş len
        lpFn = cpu.mem_read(esp + 8, 4, eip)
        for i, by in enumerate(YOL.encode('utf-16-le') + b'\x00\x00'):
            cpu.mem[(lpFn + i) & M32] = by
        cpu.R['eax'] = len(YOL)
        cpu.R['esp'] = (esp + 4 + 12) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetModuleFileNameW', len(YOL)))
    elif eip == 0x77a029f0:    # GetProcessWindowStation — else-dalı retv(1)
        cpu.R['eax'] = 1
        cpu.R['esp'] = (esp + 4) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetProcessWindowStation', 1))
    elif eip == 0x77a02a60:    # GetUserObjectInformationW nIndex=1 → (0,0,1) 12B, retv(1)
        nI = cpu.mem_read(esp + 8, 4, eip)
        pv = cpu.mem_read(esp + 12, 4, eip)
        if nI == 1:
            for i, by in enumerate(struct.pack('<III', 0, 0, 1)):
                cpu.mem[(pv + i) & M32] = by
        cpu.R['eax'] = 1
        cpu.R['esp'] = (esp + 4 + 20) & M32
        API_KAYIT.append((cpu.insn + 1, 'GetUserObjectInformationW', 1))
    else:
        raise ValueError(f'bilinmeyen thunk {eip:#x} @ #{cpu.insn:,}')
    return ret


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
    cpu.mem_write(0x105cd070, 4, 0x77802b40)   # GMFNW thunk (gerçek @#120.55M)
    cpu.mem_write(0x105cd09c, 4, 0x77a029f0)   # GPWS thunk (statik 0x778434)
    cpu.mem_write(0x105cd0a0, 4, 0x77a02a60)   # GWOI thunk
    if DOGAL:
        # v378a kuyruk-delta hücresi (koşuya-özel +1; kanıt: kayıt 42,739 EBX=0x6660c008)
        cpu.mem_write(0x10615f1e, 4, 0x5dbd48fd)
    cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'] = k2[4], k2[2], k2[3]
    cpu.R['edi'], cpu.R['esp'] = 0x10b86628, 0x2f705c
    cpu.R['eax'], cpu.R['edx'], cpu.R['ecx'] = 0, 0, 0xB8
    # TSC-tohum: gerçek v378b koşusunun rdtsc anlık görüntüsü (#128,059,696 → EAX
    # 0x1e8834c7 — [0x2f7104]'e yazıldığı v378b yaz-logunda kanıtlı). Bu değer
    # (ptr,len) seçimini besliyor; motor host-TSC üretemez → gerçek anlık görüntü enjekte.
    cpu.tsc_tohum = {128059696: 0x1e8834c7}
    cpu.eip = EIP0
    cpu._kl_last = k2[2]
    return cpu


# ================= hedefler =================
hedef_a = kl[M - 1:]                              # v378a: 42,739 kayıt
i0b = next(i for i, k in enumerate(klb) if k[0] == 128058017)
hedef_b = klb[i0b:]                               # v378b devamı: #128,058,017'den

REGPATCH = (128066700, 'ebx', 0x8a231d78)
EL_SIKISMA = 0x042bb869
GERCEK_OLUM = 0x50bc3f64                          # v378a_ozet: FETCH-UNMAPPED (kanıt)

cpu = kurulum()
insn_say = insn0
ki = 0                       # v378a kayıt sayacı
kb = 0                       # v378b kayıt sayacı (geçiş sonrası)
gecis = False                # v378b'ye geçildi mi
hata = None
kontrat = None
olum = None
t0 = time.time()
MAKS = insn0 + 1_350_000

R("=" * 78)
R(f"KOŞU: {'DOĞAL (v378a — ölüm üretimi)' if DOGAL else 'YAMALI (v378b — el-sıkışma üretimi)'}")
R("=" * 78)

while insn_say < MAKS:
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    ham = img_read(cpu.eip, 16)
    if ham is None:
        # doğal koşu: ölüm anı — gerçek crash ile karşılaştır
        if cpu.eip == GERCEK_OLUM:
            olum = (insn_say + 1, cpu.eip)
            R(f"  >>> ÖLÜM ÜRETİMİ: dispatch → {cpu.eip:#x} @ #{insn_say+1:,} "
              f"— v378a_ozet crash (FETCH-UNMAPPED {GERCEK_OLUM:#x}) İLE BİREBİR ✓")
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,}'; break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm {cpu.eip:#x} @ #{insn_say:,}'; break
    # ---- keylog kancası + hedef doğrulama ----
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            if not gecis:
                hg = hedef_a[ki]
                if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                    # geçiş kaydı mı? (v378a son kaydı #128,058,017; motor v378b değerini üretmeli)
                    if (not DOGAL and hg[0] == 128058017
                            and (ebx_simdi, cpu.R['esi'], cpu.R['ebp']) == (0x2660c008, 0x10615f1e, 0x105af12a)):
                        R(f"  >>> ÇATALLANMA NOKTASI #{hg[0]:,}: motor EBX={ebx_simdi:#x} (v378b yolu — "
                          f"v378a kaydı {hg[2]:#x}) → hedef v378b'ye geçiyor")
                        gecis = True
                        kb = 1        # klb[i0b] (=0x2660c008) eşleşti say
                    else:
                        hata = (f'FARK kayıt {ki+1}/{len(hedef_a)}: kl #{hg[0]:,} EBX={hg[2]:#x} '
                                f'motor {ebx_simdi:#x} @#{cpu._kl_prev[0]:,}')
                        break
                else:
                    ki += 1
                    if ki == 1097: R(f"  >>> AŞAMA A1: 1 çevrim 1097/1097 ✓ (#{insn_say:,})")
                    if ki == 3290: R(f"  >>> AŞAMA A2: 3 çevrim 3290/3290 ✓ (#{insn_say:,})")
                    if ki == 22864: R(f"  >>> AŞAMA A3: sabit faz 22,864 ✓ (#{insn_say:,})")
                    if ki == 41706: R(f"  >>> AŞAMA: ilk deneme sınırı 41,706 geçildi ✓ (#{insn_say:,})")
                    if ki == len(hedef_a): R(f"  >>> AŞAMA A4: v378a KÖR PENCERE TAMAMI {ki}/{len(hedef_a)} ✓ (#{insn_say:,})")
            else:
                if kb < len(hedef_b):
                    hg = hedef_b[kb]
                    eslesen_tam = (hg[2], hg[3], hg[4]) == (ebx_simdi, cpu.R['esi'], cpu.R['ebp'])
                    # TSC-junk kaydı: REGPATCH kaydı (klb[577] @#128,066,700) — ESI,
                    # yama talimatının çalışmasıyla üretilen TABLO araması sonucudur
                    # ([esi*4+0x10572628]) ve gerçek koşuda HOST-TSC türevlidir
                    # (0x3fb7b52) — motor tsc+=0x10 modeliyle üretemez. EBX+EBP eşleşmeli.
                    junk_ok = (not DOGAL and hg[0] == 128066700
                               and hg[2] == ebx_simdi and hg[4] == cpu.R['ebp'])
                    if not eslesen_tam and not junk_ok:
                        hata = (f'FARK v378b kayıt {kb+1}/{len(hedef_b)}: kl #{hg[0]:,} EBX={hg[2]:#x} '
                                f'motor {ebx_simdi:#x} ESI={cpu.R["esi"]:#x} EBP={cpu.R["ebp"]:#x} @#{cpu._kl_prev[0]:,}')
                        break
                    if not eslesen_tam and junk_ok:
                        R(f"  >>> TSC-JUNK KAYDI #{hg[0]:,}: EBX={ebx_simdi:#x} ✓ EBP={cpu.R['ebp']:#x} ✓ "
                          f"ESI motor={cpu.R['esi']:#x} / gerçek={hg[3]:#x} (host-TSC türevi — eşleşme beklenmez)")
                    kb += 1
                    if kb == 100: R(f"  >>> v378b hedefi: ilk 100 kayıt birebir ✓ (#{insn_say:,})")
                    if kb == 400: R(f"  >>> v378b hedefi: 400 kayıt birebir ✓ (#{insn_say:,})")
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    # REGPATCH — gerçek kanca sırası: fetch-kancasında keylog kontrolünden SONRA uygulanır
    # → değişim SONRAKİ talimatta tespit edilir; yazar = yamanın uygulandığı talimat
    if not DOGAL and insn_say == REGPATCH[0]:
        cpu.R['ebx'] = (cpu.R['ebx'] ^ REGPATCH[2]) & M32
        R(f"  >>> REGPATCH #{insn_say:,} @ {cpu.eip:#x}: EBX ^= {REGPATCH[2]:#x} → {cpu.R['ebx']:#x}")
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,} (eip {cpu.eip:#x})'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    if cpu.eip == EL_SIKISMA:
        kontrat = {r: cpu.R[r] for r in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp')}
        R(f"  >>> EL-SIKIŞMA {EL_SIKISMA:#x} @ #{insn_say:,}")
        break

dt = time.time() - t0
R("")
R("=" * 78)
if DOGAL:
    R(f"SONUÇ (DOĞAL/v378a): {ki}/{len(hedef_a)} kayıt birebir — insn #{insn_say:,}, {dt:.0f} sn")
    R(f"  ölüm: {'ÜRETİLDİ — ' + hex(olum[1]) + ' @#' + f'{olum[0]:,}' if olum else 'üretilmedi'}"
      f" | gerçek: FETCH-UNMAPPED {GERCEK_OLUM:#x} @#128,058,031")
    R(f"  hata: {hata}")
else:
    R(f"SONUÇ (YAMALI/v378b): v378a {ki}/{len(hedef_a)} + v378b {kb}/{len(hedef_b)} kayıt birebir "
      f"— insn #{insn_say:,}, {dt:.0f} sn")
    R(f"  hata: {hata}")
    if kontrat:
        BEKLE = {'eax': 0, 'ebx': 0x8ab6b572, 'ecx': 0xf36f0eea, 'edx': 0x28381adf, 'esi': 0x10615b63}
        R("  EL-SIKIŞMA KONTRATI (beklenen → motor):")
        tut = 0
        for r in ('eax', 'ebx', 'ecx', 'edx', 'esi'):
            ok = kontrat[r] == BEKLE[r]; tut += ok
            R(f"    {r.upper():>4}: {BEKLE[r]:#010x} → {kontrat[r]:#010x} {'✓' if ok else '✗ FARKLI'}")
        R(f"  KONTRAT: {tut}/5 {'— TAMAM!' if tut == 5 else ''}")
        R(f"  hash2 EDX = {kontrat['edx']:#x} (beklenen 0x28381adf "
          f"{'✓ ÜRETİLDİ — GÖREV 2 TAMAM' if kontrat['edx'] == 0x28381adf else '✗'})")
mesaj = ''.join(chr(v) if 32 <= v < 127 else f'\\x{v:02x}' for (_, _, v) in karakterler)
R(f"  motor dizesi: {mesaj!r} ({len(karakterler)} karakter)")
R(f"  hash2-bölge (0x10719ff1+) okuma: {len(hash2_okuma):,} | ilk: "
  f"{(hash2_okuma[0][0], hex(hash2_okuma[0][1])) if hash2_okuma else '—'}")
R(f"  API: {[(f'#{i:,}', n, r) for (i, n, r) in API_KAYIT]}")
R(f"  son yazmaçlar: " + " ".join(f"{r.upper()}={cpu.R[r]:#x}" for r in ('eax','ebx','ecx','edx','esi','edi','esp')))

json.dump({'mod': MOD, 'eslesen_a': ki, 'eslesen_b': kb, 'hata': hata, 'olum': olum,
           'kontrat': kontrat, 'api': API_KAYIT, 'mesaj': mesaj,
           'hash2_okuma_say': len(hash2_okuma),
           'hash2_aralik': ([hash2_okuma[0][0], hash2_okuma[-1][0]] if hash2_okuma else None),
           'son_insn': insn_say, 'sure_sn': round(dt, 1), 'rapor': RAP},
          open(f'{OUTD}/v381r_{"dogal" if DOGAL else "yamali"}_sonuc.json', 'w'), indent=1)
R(f"\n→ {OUTD}/v381r_{'dogal' if DOGAL else 'yamali'}_sonuc.json")
