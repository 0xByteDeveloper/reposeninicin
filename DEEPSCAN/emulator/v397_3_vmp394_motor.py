#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V397-3 (v3): VMP394 MOTOR DEOBFUSKASYONU — odaklı final analiz.

v2'nin dersleri: ada-BFS şifreli veriye taştı (24.057 'işlev' çöplüğü).
v3 yalnız CANLI girişlerden çözümler + istatistiksel doğrulama:

  A) .qWo düzeltilmiş yerleşim haritası (v2 bulgularının sentezi)
  B) CANLI kod çözümlemesi: sarmalayıcı motor hedefleri (31) + 0x17300
     mini-thunk → 0x7178fc ada zinciri — MNEMONİK SAĞLIK ölçümüyle
     (gerçek kod vs şifreli-veri yanlış-çözümleme ayrımı)
  C) bağlam-yapısı: sarmalayıcı rcx kurulum ofsetleri (+0x28..+0x500) —
     motor kütüphanesinin bağlam alan haritası (vektör/wchar sınıfı)
  D) tablo-RVA iniş analizi: 1.522 tekil RVA talimat-başına DÜŞMÜYOR (0/1522)
     + 4KB-sayfa+744..864 pencere @512KB aralık = SENTETİK grid adresleri
  E) tablo tüketim desenleri canlı kodda + hüküm

Çıktı: work/v380/v397_vmp394_motor.json
"""
import json
import re
import struct
from collections import Counter, defaultdict

import capstone
import numpy as np

WORK = '/home/z/my-project/work'
QWO_YOL = f'{WORK}/binaries/cozulen/VMP394_ORJ_dst2549000.bin'
TEXT_YOL = f'{WORK}/binaries/cozulen/VMP394_ORJ_dst1000.bin'
TABLO0, TABLO1 = 0x3f424, 0x239fc2
MOTOR_SINIR = 0x2c775

qwo = open(QWO_YOL, 'rb').read()
text = open(TEXT_YOL, 'rb').read()
TEXT1 = 0x1000 + len(text)

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)

# ============================== A) YERLEŞİM HARİTASI ==========================
R('A) .qWo DÜZELTİLMİŞ YERLEŞİM (17.763.840 bayt):')
yerlesim = [
    ('motor kütüphanesi', 0x0, 0x29c81, 'mini-thunk + C++ destek (vektör/wchar: [obj+0]=ptr [obj+8]=kap · 0x1fbc8=ayrıcı · 0x25970=kopyalayıcı)'),
    ('sarmalayıcı bölgesi', 0x29c81, 0x2c775, '120 adet: push rbp; sub rsp,0x20; mov rbp,rdx; rcx←[rbp+off]; call motor'),
    ('bağlam verisi (sis)', 0x2c775, 0x3f424, 'rip-göreli başlatılan global durum — 121 tekil hedef; ent 5,4-6,4'),
    ('GÖSTERİCİ TABLOSU', TABLO0, TABLO1, '345.925 giriş × 6-bayt {u32 RVA, u16}'),
    ('tablo-sonrası bölge', TABLO1, len(qwo), '14.636.934 bayt, ent 7,2-7,97 — sanallaştırılmış baytkod/şifreli akış'),
]
for ad, lo, hi, nota in yerlesim:
    R(f'   {ad:24s} 0x{lo:07x}-0x{hi:07x} ({hi - lo:,} bayt) — {nota}')
SONUC['yerlesim'] = [{'ad': a, 'lo': hex(l), 'hi': hex(h), 'not': n}
                     for a, l, h, n in yerlesim]

# ============================== B) CANLI KOD ÇÖZÜMLEMESİ ======================
R('B) CANLI KOD ÇÖZÜMLEMESİ (sağlık-ölçümlü):')
# girişler: sarmalayıcı hedefleri + 0x7178fc
girisler = []
o = qwo.find(b'\x48\x8b\xea', 0)
while o != -1 and o < MOTOR_SINIR:
    insn = list(md.disasm(qwo[o:o + 40], o))
    call = next((i for i in insn if i.mnemonic == 'call' and i.op_str.startswith('0x')), None)
    if call and int(call.op_str, 16) < MOTOR_SINIR:
        girisler.append(int(call.op_str, 16))
    o = qwo.find(b'\x48\x8b\xea', o + 1)
girisler = sorted(set(girisler)) + [0x7178fc]
R(f'   canlı giriş: {len(girisler)} ({len(girisler) - 1} motor + 0x7178fc adası)')

SAGLIKLI = {'mov', 'movzx', 'movsx', 'lea', 'call', 'jmp', 'ret', 'push', 'pop',
            'add', 'sub', 'xor', 'and', 'or', 'test', 'cmp', 'nop', 'int3',
            'inc', 'dec', 'shl', 'shr', 'sar', 'rol', 'ror', 'not', 'neg',
            'xchg', 'cdq', 'movsxd', 'imul', 'idiv', 'leave', 'movabs'}


def saglik_bolge(lo, hi, oran=0.75):
    """çözümlenen talimatların %oran'ı sağlıklı mnemonik mi?"""
    iyi = top = 0
    for i in md.disasm(qwo[lo:hi], lo):
        top += 1
        if i.mnemonic in SAGLIKLI:
            iyi += 1
    return iyi / max(1, top), top


# 0x7178fc adası sağlığı (tablo-sonrası bölgede!)
sag, top = saglik_bolge(0x7178fc, 0x7178fc + 800)
R(f'   0x7178fc ada sağlığı: %{100 * sag:.0f} ({top} talimat) — '
  f'şifreli-veri taban çizgisiyle karşılaştır:')
for lo in (0x800000, 0x900000, 0xa00000):
    s2, t2 = saglik_bolge(lo, lo + 800)
    R(f'      şifreli-veri kontrol 0x{lo:x}: %{100 * s2:.0f}')


def coz(giris, maks=60000):
    ziyaret = {}
    yigin = [(giris, 0)]
    while yigin and len(ziyaret) < maks:
        adr, der = yigin.pop()
        tur_say = 0
        while len(ziyaret) < maks and tur_say < 20000:
            if adr in ziyaret or adr < 0 or adr >= len(qwo):
                break
            try:
                ins = next(md.disasm(qwo[adr:adr + 16], adr))
            except StopIteration:
                break
            ziyaret[adr] = (ins.mnemonic, ins.op_str, giris)
            tur_say += 1
            m, ops = ins.mnemonic, ins.op_str
            if m in ('ret', 'retf', 'hlt', 'int3', 'ud2'):
                break
            if m in ('call', 'jmp') and ops.startswith('0x'):
                t = int(ops, 16)
                if 0 < t < len(qwo) and t not in ziyaret:
                    # SAĞLIK FİLTRESİ: hedef bölge kod sağlıklı mı? (ada taşması önlemi)
                    s3, _ = saglik_bolge(t, min(t + 120, len(qwo)))
                    if s3 > 0.85:
                        yigin.append((t, der + 1))
                if m == 'jmp':
                    adr = t if 0 < t < len(qwo) else adr
                    if adr in ziyaret:
                        break
                    continue
                break
            if m.startswith('j') and ops.startswith('0x'):
                t = int(ops, 16)
                if 0 < t < len(qwo) and t not in ziyaret:
                    yigin.append((t, der + 1))
                if m == 'jmp':
                    break
            adr += ins.size
    return ziyaret


toplam_z = {}
for g in girisler:
    z = coz(g)
    for a, v in z.items():
        toplam_z.setdefault(a, v)
R(f'   çözümlenen canlı talimat: {len(toplam_z):,}')
ada_z = sum(1 for a in toplam_z if a >= TABLO1)
R(f'   tablo-sonrası adalarda: {ada_z:,}')
mn_dag = Counter(v[0] for v in toplam_z.values())
R(f'   mnemonik dağılım (ilk 12): {mn_dag.most_common(12)}')

# ============================== C) BAĞLAM YAPISI ==============================
R('C) BAĞLAM-YAPISI (sarmalayıcı rcx kurulumları — rbp=bağlam):')
o = qwo.find(b'\x48\x8b\xea', 0)
ctx_ofset = Counter()
ctx_tur = Counter()
while o != -1 and o < MOTOR_SINIR:
    insn = list(md.disasm(qwo[o:o + 40], o))
    rcx = next((i for i in insn if i.op_str.startswith('rcx')
                and i.mnemonic in ('mov', 'lea')), None)
    if rcx:
        m = re.search(r'rbp \+ (0x[0-9a-f]+|\d+)', rcx.op_str)
        if m:
            ctx_ofset[int(m.group(1), 0)] += 1
            ctx_tur[rcx.mnemonic] += 1
    o = qwo.find(b'\x48\x8b\xea', o + 1)
R(f'   ofset dağılımı: {sorted(ctx_ofset.items())}')
R(f'   kurulum türü: {dict(ctx_tur)} — lea=&bağlam[yuva] · mov=bağlam[yuva]''dan gösterici')
R('   YORUM: +0x28/+0x30/+0x38/+0x40/+0x48/+0x50 = vektör nesneleri {ptr,kap};')
R('         +0x58/+0x88/+0x98/+0xa8/+0xb0/+0x1b8/+0x4e0/+0x500 = derin bağlam —'
  ' VM kayıt-blok göstericileri')

# ============================== D) TABLO RVA İNİŞİ ============================
R('D) TABLO RVA İNİŞ ANALİZİ (1.522 tekil .text RVA):')
alan = qwo[TABLO0:TABLO1]
g_adet = len(alan) // 6
rva = np.zeros(g_adet, dtype=np.int64)
for i in range(g_adet):
    rva[i] = int.from_bytes(alan[i * 6:i * 6 + 4], 'little')
tekil = sorted(set(int(x) for x in rva.tolist() if 0x1000 <= x < TEXT1))
md64 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
sinir = set()
tarandi = 0
for bb in range(0, min(len(text), 0x2000000), 0x100000):
    for i in md64.disasm(text[bb:bb + 0x100000], 0x1000 + bb):
        sinir.add(i.address)
        tarandi += 1
        if tarandi > 2_000_000:
            break
    if tarandi > 2_000_000:
        break
isabet = sum(1 for r in tekil if r in sinir)
R(f'   .text çözümleme {tarandi:,} talimat · tablo-RVA talimat-başı isabeti: '
  f'{isabet}/{len(tekil)} (%{100 * isabet / len(tekil):.1f})')
blok_dag = Counter(((r - 0x1000) >> 19) for r in tekil)
R(f'   512KB blok dağılımı: {dict(sorted(blok_dag.items()))}')
penc = Counter(((r - 0x1000) % 0x1000) for r in tekil)
R(f'   4KB-sayfa-içi ofset bandı: min {min(penc)} maks {max(penc)} · '
  f'[%{min(penc) / 40.96:.0f}-%{max(penc) / 40.96:.0f}] — 121-bayt pencere '
  f'(V395-3 ''blok+744..864'' = sayfa-göreli teyit)')

# ============================== E) TÜKETİM DESENLERİ ==========================
R('E) TÜKETİM DESENLERİ (canlı kodda):')
aday = defaultdict(list)
for adr in sorted(toplam_z):
    m, ops, g = toplam_z[adr]
    if m == 'imul' and re.search(r', 6$', ops):
        aday['imul6'].append((adr, g, m + ' ' + ops))
    if m in ('add', 'lea'):
        if re.match(r'^(?:add \w+, 6|lea \w+, \[\w+ \+ 6\])$', m + ' ' + ops):
            aday['+6'].append((adr, g, m + ' ' + ops))
    if re.search(r'(?<![a-z])word ptr \[\w+ \+ 4\]', m + ' ' + ops):
        aday['word[r+4]'].append((adr, g, m + ' ' + ops))
    b = qwo[adr:adr + 16]
    if re.search(rb'\x66\x8b[\x40-\x47\x80-\x87].\x04', b[:8]):
        aday['bayt-mov-r16-[r+4]'].append((adr, g, m + ' ' + ops))
for k in aday:
    R(f'   {k}: {len(aday[k])}')
    for a, g, t in aday[k][:8]:
        R(f'      @0x{a:x} (giriş 0x{g:x}): {t[:56]}')

SONUC['canli_talimat'] = len(toplam_z)
SONUC['ada_talimat'] = ada_z
SONUC['mnemonik'] = dict(mn_dag.most_common(20))
SONUC['ctx_ofset'] = {hex(k): v for k, v in sorted(ctx_ofset.items())}
SONUC['tablo_inis'] = {'tekil': len(tekil), 'isabet': isabet,
                       'blok_dag': {str(k): v for k, v in blok_dag.items()}}
SONUC['adaylar'] = {k: [(hex(a), hex(g), t) for a, g, t in v[:40]]
                    for k, v in aday.items()}
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v397_vmp394_motor.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v397_vmp394_motor.json')
