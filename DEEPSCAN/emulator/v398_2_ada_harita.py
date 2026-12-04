#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V398-2: VMP394 TABLO-SONRASI 14,6 MB BÖLGE ADA HARİTASI.

V397-3'ün bıraktığı yer: 0x7178fc adası (ilk kanıtlanmış motor→tablo-sonrası kenar)
+ 14,6 MB'lık bilinmeyen bölge (ent 7,2-7,97). V398 önerisi: sistematik
sağlık-filtreli harita + kod adaları envanteri + şifreli baytkod bölgeleri +
tüketim talimatının adalarda aranması.

Yöntem (Y192 — pencere-sağlık katografisi):
  A) 14,6 MB bölgeyi 512-bayt pencerelerle (256 ilerleme) tara: mnemonik-sağlık
     + talimat-yoğunluğu + entropi → pencere sınıfı (KOD/ŞİFRELİ/GEÇİŞ)
  B) bitişik KOD pencereleri → ADA envanteri (boyut dağılımı, en büyükler)
  C) ada-içi giriş noktaları: prolog taraması (push rbp/rbx/rsi/rdi + sub rsp)
  D) 0x7178fc'ten sağlık-filtreli BFS — zincirin uzanışı
  E) TÜKETİM TALİMATI avı (adaların TÜMÜNDE):
     - aile yaz-kayıt tüketicisi: mov r,[r]; mov r16,[r+4]; add r,6
     - +6 ilerleme · word[r+4] okuma · imul-6
  F) tablo RVA'larının bölüm-üyeliği + ADA talimat-sınırlarına düşüşü
     (V397-3 yalnız .text'e bakmıştı — adalar yeni hedef)
"""
import json
import math
import struct
from collections import Counter, defaultdict

import capstone
import numpy as np

WORK = '/home/z/my-project/work'
QWO_YOL = f'{WORK}/binaries/cozulen/VMP394_ORJ_dst2549000.bin'
TEXT_YOL = f'{WORK}/binaries/cozulen/VMP394_ORJ_dst1000.bin'
TABLO0, TABLO1 = 0x3f424, 0x239fc2
BOLGE_LO, BOLGE_HI = 0x239fc2, 0x10f0e00
TEXT_RVA0 = 0x1000
QWO_RVA0 = 0x2549000

qwo = open(QWO_YOL, 'rb').read()
text = open(TEXT_YOL, 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)

SAGLIKLI = {'mov', 'movzx', 'movsx', 'lea', 'call', 'jmp', 'ret', 'push', 'pop',
            'add', 'sub', 'xor', 'and', 'or', 'test', 'cmp', 'nop', 'int3',
            'inc', 'dec', 'shl', 'shr', 'sar', 'rol', 'ror', 'not', 'neg',
            'xchg', 'cdq', 'movsxd', 'imul', 'idiv', 'leave', 'movabs'}

RAP, SONUC = [], []


def R(s):
    print(s, flush=True)
    RAP.append(s)


def ent(b):
    if not b:
        return 0.0
    c = np.bincount(np.frombuffer(b, dtype=np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


def pencere_olc(ofs, boyut=512):
    """Pencere ölçümü (Y192 kalibrasyonlu):
    MUTASYON-KODU: 200+ insn/KB, sağlık %80+, ent ≤ 7,2 (motor ölçümüyle aynı)
    ŞİFRELİ AKIŞ: <80 insn/KB, ent ≥ 7,55 (0x800000 kontrolüyle aynı)
    """
    b = qwo[ofs:ofs + boyut]
    iyi = top = bayt = call_say = 0
    uzun = []
    for i in md.disasm(b, ofs):
        top += 1
        bayt += i.size
        uzun.append(i.size)
        if i.mnemonic in SAGLIKLI:
            iyi += 1
        if i.mnemonic == 'call':
            call_say += 1
        if bayt >= boyut:
            break
    sag = iyi / max(1, top)
    ort_uz = sum(uzun) / max(1, len(uzun))
    return sag, top, ort_uz, ent(b), call_say


# ============================== A) PENCERE TARAMASI ==========================
R('A) PENCERE-SAĞLIK KATOGRAFİSİ (512-bayt pencere, 256 ilerleme):')
PENC = 512
ADIM = 256
pencereler = []
ofs = BOLGE_LO
while ofs < BOLGE_HI - PENC:
    sag, top, ort_uz, e, cs = pencere_olc(ofs)
    # KALİBRE sınıflar (motor=gerçek kod: 122-218 insn/KB, ent 6,6-6,9;
    # 0xa217c2 mutasyon kodu: 220-234 insn/KB, ent 6,85-7,13;
    # şifreli kontrol: 1-24 insn/KB, ent 7,69-7,79)
    if sag >= 0.70 and top >= 80 and ort_uz >= 3.0 and e <= 7.35:
        tur = 'KOD'
    elif e >= 7.55 and top < 60:
        tur = 'SIFRELI'
    else:
        tur = 'GECIS'
    pencereler.append((ofs, tur, sag, top, ort_uz, e, cs))
    ofs += ADIM
dag = Counter(t for _, t, *_ in pencereler)
top_p = len(pencereler)
kod_call = [cs for _, t, _, _, _, _, cs in pencereler if t == 'KOD']
R(f'   KOD pencerelerinde çağrı yoğunluğu: ort {sum(kod_call) / max(1, len(kod_call)):.1f} '
  f'call/pencere (veri olsaydı ~0 olurdu)')
R(f'   {top_p:,} pencere · KOD {dag["KOD"]:,} (%{100 * dag["KOD"] / top_p:.2f}) · '
  f'ŞİFRELİ {dag["SIFRELI"]:,} (%{100 * dag["SIFRELI"] / top_p:.2f}) · '
  f'GEÇİŞ {dag["GECIS"]:,} (%{100 * dag["GECIS"] / top_p:.2f})')
R(f'   kaplama: KOD ≈ {dag["KOD"] * ADIM / 1e6:.2f} MB · '
  f'ŞİFRELİ ≈ {dag["SIFRELI"] * ADIM / 1e6:.2f} MB · GEÇİŞ ≈ {dag["GECIS"] * ADIM / 1e6:.2f} MB')

# ============================== B) ADA ENVANTERİ =============================
R('B) ADA ENVANTERİ (bitişik KOD pencereleri, ≤1 pencere boşlukla birleşme):')
adalar = []
cur = None
bos = 0
for ofs, tur, *_ in pencereler:
    if tur == 'KOD':
        if cur is None:
            cur = [ofs, ofs + PENC]
            bos = 0
        else:
            cur[1] = ofs + PENC
            bos = 0
    elif cur is not None:
        bos += 1
        if bos > 2:  # ≤2 pencere (512B) boşluğa izin
            adalar.append(tuple(cur))
            cur = None
if cur:
    adalar.append(tuple(cur))
# küçük adaları ele (>=64 bayt), sırala
adalar = sorted([(lo, hi) for lo, hi in adalar if hi - lo >= 64], key=lambda a: -(a[1] - a[0]))
toplam_kod = sum(hi - lo for lo, hi in adalar)
R(f'   {len(adalar)} ada · toplam {toplam_kod:,} bayt kod '
  f'(%{100 * toplam_kod / (BOLGE_HI - BOLGE_LO):.2f} bölge kaplaması)')
R('   en büyük 12 ada:')
for lo, hi in adalar[:12]:
    R(f'      0x{lo:07x}-0x{hi:07x} ({(hi - lo):,} bayt)')
boy_dag = Counter()
for lo, hi in adalar:
    b = hi - lo
    boy_dag['<1KB' if b < 1024 else '1-4KB' if b < 4096 else '4-16KB' if b < 16384
            else '16-64KB' if b < 65536 else '>=64KB'] += 1
R(f'   boyut dağılımı: {dict(boy_dag)}')

# ============================== C) PROLOG TARAMASI ===========================
R('C) ADA-İÇİ GİRİŞ NOKTALARI (prolog taraması):')
PROLOG = [b'\x55\x48\x89\xe5',            # push rbp; mov rbp,rsp
          b'\x53\x56\x57',                 # push rbx;push rsi;push rdi
          b'\x51\x55\x56\x57',             # push rcx;push rbp;push rsi;push rdi (0x7178fc ailesi)
          b'\x48\x83\xec',                 # sub rsp, imm8
          b'\x48\x81\xec',                 # sub rsp, imm32
          b'\x41\x57', b'\x41\x56', b'\x41\x55', b'\x41\x54']  # push r1x
giris_say = 0
ada_giris = {}
for lo, hi in adalar:
    parca = qwo[lo:hi]
    for p in PROLOG:
        i = parca.find(p)
        while i >= 0:
            # sağlık doğrulaması: oradan 8 talimat çöz
            try:
                insler = list(md.disasm(qwo[lo + i:lo + i + 64], lo + i))[:8]
                if len(insler) >= 6 and sum(1 for x in insler if x.mnemonic in SAGLIKLI) >= 6:
                    giris_say += 1
                    ada_giris.setdefault((lo, hi), []).append(lo + i)
            except Exception:
                pass
            i = parca.find(p, i + 1)
R(f'   doğrulanmış giriş noktası: {giris_say} · giriş içeren ada: {len(ada_giris)}/{len(adalar)}')

# ============================== D) 0x7178fc BFS ==============================
R('D) 0x7178fc ADA-ZİNCİRİ BFS (sağlık-filtreli):')


def coz_bfs(giris, maks=20000):
    ziyaret = {}
    yigin = [giris]
    kenar = []
    while yigin and len(ziyaret) < maks:
        adr = yigin.pop()
        tur = 0
        while len(ziyaret) < maks and tur < 3000:
            if adr in ziyaret or adr < BOLGE_LO or adr >= BOLGE_HI:
                break
            try:
                ins = next(md.disasm(qwo[adr:adr + 16], adr))
            except StopIteration:
                break
            ziyaret[adr] = (ins.mnemonic, ins.op_str)
            tur += 1
            m, ops = ins.mnemonic, ins.op_str
            if m in ('ret', 'retf', 'hlt', 'int3', 'ud2'):
                break
            if m in ('call', 'jmp') and ops.startswith('0x'):
                t = int(ops, 16)
                if BOLGE_LO <= t < BOLGE_HI and t not in ziyaret:
                    sag3, top3, ou3, _, _ = pencere_olc(t, 256)
                    if sag3 >= 0.65 and top3 >= 8:  # gevşetilmiş (ada içi mutasyon)
                        yigin.append(t)
                        kenar.append((adr, t, m))
                if m == 'jmp' and BOLGE_LO <= t < BOLGE_HI:
                    adr = t
                    continue
                break
            if m.startswith('j') and ops.startswith('0x'):
                t = int(ops, 16)
                if BOLGE_LO <= t < BOLGE_HI and t not in ziyaret:
                    yigin.append(t)
                    kenar.append((adr, t, m))
            adr += ins.size
    return ziyaret, kenar


z786, kenar786 = coz_bfs(0x7178fc)
R(f'   çözümlenen talimat: {len(z786):,} · çağrı/zıplama kenarı: {len(kenar786)}')
dis_adr = sorted(z786)
if dis_adr:
    R(f'   adres aralığı: 0x{dis_adr[0]:07x}-0x{dis_adr[-1]:07x}')
mn786 = Counter(v[0] for v in z786.values())
R(f'   mnemonik (ilk 10): {mn786.most_common(10)}')
# zincir kaç adaya uzanıyor?
zincir_adalar = sum(1 for lo, hi in adalar
                    if any(lo <= a < hi for a in z786))
R(f'   BFS\'nin dokunduğu ada sayısı: {zincir_adalar}/{len(adalar)}')

# ============================== E) TÜKETİM TALİMATI AVI =====================
R('E) TÜKETİM TALİMATI AVI (tüm adalarda — aile yaz-kayıt tüketicisi):')
adaylar = defaultdict(list)
for lo, hi in adalar:
    adr = lo
    son = {}
    while adr < hi - 16:
        try:
            ins = next(md.disasm(qwo[adr:adr + 16], adr))
        except StopIteration:
            adr += 1
            continue
        m, ops = ins.mnemonic, ins.op_str
        if m == 'add' and (ops.endswith(', 6') or ops.endswith(',6')):
            # +6 ilerleme: önceki mov r,[r] / mov r16,[r+4] ile komşuluk
            once = [son.get(adr - k, ('', '')) for k in range(1, 13)]
            once_s = ' | '.join(f'{a} {b}' for a, b in once if a)
            if '[r' in once_s.replace('qword', '').replace('dword', '') or 'mov' in once_s:
                adaylar['add6_mov_komsu'].append((adr, f'{m} {ops}', once_s[:90]))
        if m in ('movzx', 'mov') and ', word ptr [' in ops and '+ 4]' in ops:
            adaylar['word_r4'].append((adr, f'{m} {ops}', ''))
        if m == 'imul' and ('6' in ops.split(',')[-1] or '6' == ops.split(',')[-1].strip()):
            adaylar['imul6'].append((adr, f'{m} {ops}', ''))
        son[adr] = (m, ops)
        adr += max(1, ins.size)
for k, v in adaylar.items():
    R(f'   {k}: {len(v)} aday · ilk 3: {[(hex(a), s) for a, s, _ in v[:3]]}')
# aile tüketicisi BÜTÜN kalıbı (mov r,[r]; mov r16,[r+4]; add r,6 — 16 bayt içinde)
kalip = 0
kalip_yer = []
for lo, hi in adalar:
    adr = lo
    while adr < hi - 24:
        try:
            i1 = next(md.disasm(qwo[adr:adr + 16], adr))
            i2 = next(md.disasm(qwo[adr + i1.size:adr + i1.size + 16], adr + i1.size))
            i3 = next(md.disasm(qwo[adr + i1.size + i2.size:adr + i1.size + i2.size + 16],
                                adr + i1.size + i2.size))
        except StopIteration:
            adr += 1
            continue
        b1 = i1.mnemonic == 'mov' and i1.op_str.count('[') == 1 and \
            i1.op_str.split(',')[0].strip() in ('rax', 'rbx', 'rcx', 'rdx', 'rsi', 'rdi', 'rbp')
        b2 = (i2.mnemonic in ('mov', 'movzx')) and 'word ptr' in i2.op_str and '+ 4]' in i2.op_str
        b3 = i3.mnemonic == 'add' and i3.op_str.split(',')[0].strip() == \
            i1.op_str.split(',')[0].strip() and i3.op_str.endswith('6')
        if b1 and b2 and b3:
            kalip += 1
            kalip_yer.append(hex(adr))
        adr += max(1, i1.size if i1.size else 1)
R(f'   BÜTÜN-KALIP (mov r,[r]; mov r16,[r+4]; add r,6): {kalip} '
  f'{"· " + str(kalip_yer[:5]) if kalip_yer else "— YOK"}')

# ============================== F) TABLO RVA ÜYELİĞİ =========================
R('F) TABLO RVA BÖLÜM-ÜYELİĞİ + ADA SINIRLARINA DÜŞÜŞ:')
tablo_rva = set()
for i in range(TABLO0, TABLO1 - 6, 6):
    rva = struct.unpack('<I', qwo[i:i + 4])[0]
    if rva:
        tablo_rva.add(rva)
TEXT1 = TEXT_RVA0 + len(text)
QWO1 = QWO_RVA0 + len(qwo)
uye = Counter()
for r in tablo_rva:
    if TEXT_RVA0 <= r < TEXT1:
        uye['.text'] += 1
    elif QWO_RVA0 <= r < QWO1:
        uye['.qWo'] += 1
    else:
        uye['diğer'] += 1
R(f'   {len(tablo_rva):,} tekil RVA: {dict(uye)}')
# .qWo'ya düşenler tablo-sonrası mı? ada talimat-sınırlarına düşüyor mu?
qwo_rva = [r for r in tablo_rva if QWO_RVA0 <= r < QWO1]
sonrasi = [r - QWO_RVA0 for r in qwo_rva if r - QWO_RVA0 >= TABLO1]
R(f'   .qWo içindekiler: {len(qwo_rva)} · tablo-sonrası bölgede: {len(sonrasi)}')
# ada talimat-sınırları (tüm adaların çözümlenen adresleri)
ada_sinir = set()
for lo, hi in adalar[:400]:
    adr = lo
    while adr < hi:
        try:
            ins = next(md.disasm(qwo[adr:adr + 16], adr))
        except StopIteration:
            break
        ada_sinir.add(adr)
        adr += max(1, ins.size)
isabet_ada = sum(1 for o in sonrasi if o in ada_sinir)
R(f'   tablo-sonrası düşenlerin ADA talimat-sınırına isabeti: {isabet_ada}/{len(sonrasi)}'
  if sonrasi else '   tablo-sonrasına düşen RVA yok')

# ============================== ÇIKTI ========================================
SONUC = {
    'bolge': {'lo': hex(BOLGE_LO), 'hi': hex(BOLGE_HI), 'boyut': BOLGE_HI - BOLGE_LO},
    'pencere_sinif': dict(dag),
    'kod_kaplama_bayt': toplam_kod,
    'ada_sayisi': len(adalar),
    'adalar': [(hex(lo), hex(hi), hi - lo) for lo, hi in adalar[:50]],
    'boy_dagilimi': dict(boy_dag),
    'giris_nokta_sayisi': giris_say,
    'giris_iceren_ada': len(ada_giris),
    'bfs_7178fc': {
        'talimat': len(z786),
        'kenar': len(kenar786),
        'dokundugu_ada': zincir_adalar,
        'mnemonik': dict(mn786.most_common(12)),
    },
    'tuketim_adaylari': {k: len(v) for k, v in adaylar.items()},
    'tuketim_butun_kalip': kalip,
    'tablo_rva_uyelik': dict(uye),
    'tablo_rva_ada_isabeti': isabet_ada if sonrasi else 0,
    'rapor': RAP,
}
json.dump(SONUC, open(f'{WORK}/v380/v398_vmp394_ada_harita.json', 'w'),
          ensure_ascii=False, indent=1)
R('')
R('→ work/v380/v398_vmp394_ada_harita.json')
