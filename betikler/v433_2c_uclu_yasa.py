#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-2c: ÜÇLÜ KOL YASASI + A/B KAYNAK ZİNCİRİ (kapalı formun kökü).

KEŞİF (2a+2b): her bantta, bire aynı komut dizisi:
    0x10bb16ff not ecx        ; ECX = ~A   (A=[EBP]_eski, 0x2f7a90 fetch'i)
    0x10bb1701 test bx,0x7979 ; (junk)
    0x10bb1706 clc            ; (junk)
    0x10bb1707 cmp esi,0x49c16312 ; (junk)
    0x10bb170d not eax        ; EAX = ~B   (B=[EBP+4]_eski, 0x2f7a68 fetch'i)
    0x10bb170f cmp ebp, esp   ; (junk)
    0x10bb1711 and ecx, eax   ; ECX = ~A & ~B
    0x10bb1713 jmp 0x10bbb5fa
    0x10bbb5fa mov [ebp+4],ecx ; 1. imza: ECX_kolu
  VE paralel kol (2a'daki pickup): EAX_kolu = A & B (not'suz AND).
  De-Morgan türevi: RVA = ~ECX_kolu ^ EAX_kolu = (A|B) ^ (A&B) = A ^ B.

ÜÇLÜ YASA (sayısal doğrulama, 14 bant):
    EAX_kolu =  A & B
    ECX_kolu = ~A & ~B
    RVA      =  A ^ B        → TABAN = 0x10000000 | RVA

KALAN HALKA: A ve B'yi yazan 0x1074b1a1 / 0x10b86f44 (mov [esp+eax],edx)
komutlarının EDX kaynakları → kapalı formun kökü.
Çıktı: v433_2c_uclu_yasa.json
"""
import gzip
import json
import struct
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


md = Cs(CS_ARCH_X86, CS_MODE_32)


def coz(a):
    o = va2off(a)
    if o is None:
        return '(imge dışı)'
    i = next(md.disasm(D[o:o + 16], a), None)
    return f'{i.mnemonic} {i.op_str}' if i else '(çözülemedi)'


d2a = json.load(open(f'{W}/v433_2a_eax_zinciri.json'))
d2b = json.load(open(f'{W}/v433_2b_eax_kapali.json'))
d2c = json.load(open(f'{W}/v432_2c_uretici_yasalar.json'))

# A/B = KOL-AND okumasındaki [EBP]_eski / [EBP+4]_eski (2d'den geliyor,
# 2a 'kol_and_baglam' içinde taşındı)
bantlar = []
for k in d2a['bantlar']:
    ka = k.get('kol_and_baglam')
    if not ka:
        continue
    bantlar.append({
        'etiket': k['etiket'], 'yuruyus': k['yuruyus'],
        'kol_insn': k['kol_insn'],
        'A': int(ka['ebp_eski'], 16), 'B': int(ka['ebp4_eski'], 16),
        'eax_kolu': int(k['eax_kolu'], 16),
        'ecx_kolu': None, 'rva': None, 'taban': None,
        'mov_satiri': ka['mov_satiri'], 'kol_yazma': ka['kol_yazma'],
    })
# 2c'den ecx_kolu / rva / taban
kaynak = {b['yuruyus']: b for b in d2c['v432u1_bantlari']}
for b in d2c['v431u1_gap4']:
    kaynak[b['yuruyus']] = b
for b in bantlar:
    q = kaynak.get(b['yuruyus'])
    if q:
        b['ecx_kolu'] = int(q['ecx_kolu'], 16)
        b['rva'] = int(q['rva_yazma'], 16)
        b['taban'] = int(q['taban'], 16)
print(f'{len(bantlar)} bant — üçlü yasa doğrulaması:')

# ---- 1) ÜÇLÜ YASA ----
sonuclar = []
for b in bantlar:
    A, B = b['A'], b['B']
    v_and = A & B
    v_nand = (~A & M32) & (~B & M32)
    v_xor = A ^ B
    r = {
        'yuruyus': b['yuruyus'], 'A': hex(A), 'B': hex(B),
        'eax_kolu_ongoru': hex(v_and), 'eax_kolu_gercek': hex(b['eax_kolu']),
        'eax_uyum': v_and == b['eax_kolu'],
        'ecx_kolu_ongoru': hex(v_nand),
        'ecx_kolu_gercek': hex(b['ecx_kolu']) if b['ecx_kolu'] is not None else None,
        'ecx_uyum': b['ecx_kolu'] is not None and v_nand == b['ecx_kolu'],
        'rva_ongoru': hex(v_xor),
        'rva_gercek': hex(b['rva']) if b['rva'] is not None else None,
        'rva_uyum': b['rva'] is not None and v_xor == b['rva'],
        'taban_uyum': b['taban'] is not None and (0x10000000 | v_xor) == b['taban'],
    }
    sonuclar.append(r)
    print(f"@{b['yuruyus']:,}: AND {'✓' if r['eax_uyum'] else '✗'} · "
          f"NAND-AND {'✓' if r['ecx_uyum'] else '✗'} · "
          f"XOR {'✓' if r['rva_uyum'] else '✗'} · "
          f"TABAN {'✓' if r['taban_uyum'] else '✗'}"
          + (f"  [A={r['A']} B={r['B']} → RVA {r['rva_ongoru']}]"))
top = len(sonuclar)
and_tam = sum(r['eax_uyum'] for r in sonuclar)
nand_tam = sum(r['ecx_uyum'] for r in sonuclar)
xor_tam = sum(r['rva_uyum'] for r in sonuclar)
taban_tam = sum(r['taban_uyum'] for r in sonuclar)
print(f"ÜÇLÜ YASA: AND {and_tam}/{top} · NAND-AND {nand_tam}/{top} · "
      f"XOR {xor_tam}/{top} · TABAN {taban_tam}/{top}")

# ---- 2) A/B yazarlarının EDX geri-izlemesi ----
print('\n=== A/B EDX kaynak zinciri ===')


def iz_pencere(et, bas, son):
    yol = f'{W}/v432u1_tamiz.txt.gz' if et == 'v432u1' else f'{W}/v431u1_tamiz.txt.gz'
    out = []
    with gzip.open(yol, 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > son:
                break
            if n >= bas:
                out.append((n, int(p[1], 16), int(p[2], 16),
                            int(p[4], 16), int(p[5], 16)))
    return out


kaynak_yaz = {r['yuruyus']: r for r in d2b['kaynak_yazicilari']}
edx_sonuclar = []
for b in bantlar:
    ky = kaynak_yaz.get(b['yuruyus'])
    if not ky:
        continue
    kayit = {'yuruyus': b['yuruyus'], 'kollar': []}
    for kk in ky['kaynaklar']:
        yz = kk['yazici']
        if not yz:
            continue
        yaz_insn = yz['insn']
        hedef = int(yz['deger'], 16)
        satir = iz_pencere(b['etiket'], yaz_insn - 30_000, yaz_insn + 3)
        # yazma satırı: eip == yazıcı, insn == yaz_insn (PRE-state: EDX zaten hedef)
        yaz_satiri = next((s for s in satir if s[0] == yaz_insn), None)
        # EDX-pickup: hedefin ilk GÖRÜNDÜĞÜ satır (pre-state gösterimi: komut
        # yürütülmeden ÖNCE yazmaç değeri — geçiş satırı = hedefi gösteren
        # ilk satır; üreten komut bir önceki eip)
        pickup_idx = None
        for i in range(len(satir) - 1, 0, -1):
            if satir[i][4] == hedef and satir[i - 1][4] != hedef:
                pickup_idx = i
                break
        kol_bilgi = {
            'slot': kk['slot'], 'adres': kk['adres'],
            'deger': yz['deger'], 'yazici_eip': yz['eip'],
            'yazici_komut': yz['komut'], 'yaz_insn': yaz_insn,
        }
        if pickup_idx is not None:
            n, eip, eax_v, ecx_v, edx_v = satir[pickup_idx]
            onceki = satir[pickup_idx - 1]
            kol_bilgi['pickup'] = {
                'gosteren_satir': n, 'gosteren_eip': hex(eip),
                'gosteren_komut': coz(eip),
                'uren_komut_eip': hex(onceki[1]),
                'uren_komut': coz(onceki[1]),
                'uren_insn': onceki[0],
                'onceki_edx': hex(onceki[4]),
                'uretim_penceresi': yaz_insn - onceki[0],
            }
        kayit['kollar'].append(kol_bilgi)
        pk = kol_bilgi.get('pickup')
        if pk:
            print(f"@{b['yuruyus']:,} {kk['slot']}({kol_bilgi['deger']}): "
                  f"yazıcı {yz['eip']} {yz['komut']} @{yaz_insn:,} · "
                  f"EDX'i üreten {pk['uren_komut_eip']} {pk['uren_komut']} "
                  f"@{pk['uren_insn']:,} (önc. EDX {pk['onceki_edx']}, "
                  f"pencere {pk['uretim_penceresi']} insn)")
    edx_sonuclar.append(kayit)

from collections import Counter
c_uren = Counter()
for kayit in edx_sonuclar:
    for kk in kayit['kollar']:
        if kk.get('pickup'):
            c_uren[kk['pickup']['uren_komut_eip']] += 1
print('\nEDX üretici eip dağılımı:', dict(c_uren))

json.dump({
    'uclu_yasa': {
        'formuller': ['EAX_kolu = A & B', 'ECX_kolu = ~A & ~B',
                      'RVA = A ^ B', 'TABAN = 0x10000000 | RVA'],
        'A_kaynak': '0x2f7a90 fetch → 0x1074f28d mov [ebp],edx',
        'B_kaynak': '0x2f7a68 fetch → 0x105d6303 mov [ebp],edx',
        'komut_zinciri': 'not ecx (0x10bb16ff) / not eax (0x10bb170d) / '
                         'and ecx,eax (0x10bb1711) / jmp (0x10bb1713) / '
                         'mov [ebp+4],ecx (0x10bbb5fa)',
        'dogrulama': {'AND': f'{and_tam}/{top}', 'NAND-AND': f'{nand_tam}/{top}',
                      'XOR': f'{xor_tam}/{top}', 'TABAN': f'{taban_tam}/{top}'},
        'bantlar': sonuclar},
    'edx_kaynaklari': edx_sonuclar,
    'edx_uretici_dagilimi': dict(c_uren),
}, open(f'{W}/v433_2c_uclu_yasa.json', 'w'), indent=1)
print(f'→ v433_2c_uclu_yasa.json ({time.time()-t0:.0f} sn)')
