#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-2b: EAX_kolu KAPALI FORMU — zincirin kalan iki halkası:
  H1) pickup bağlamı: 0x10bb1713 (jmp 0x10bbb5fa) satırında ECX zaten
      EAX_kolu — jmp ECX değiştirmez → ÜRETEN komut daha önce. Pickup
      civarındaki (kol_insn-8 .. kol_insn) satırların eip/komut dökümü.
      (V431-2d dersi: capstone lineer çözümü junk olabilir — izdeki eip
      dizisi ve yazmaç geçişleri asıl kanıt.)
  H2) fetch kaynakları: [EBP]_eski ← 0x2f7a90 okuması · [EBP+4]_eski ←
      0x2f7a68 okuması. BU adreslere kim, ne yazıyor? (yazma dökümü +
      geriye doğru son yazıcılar) → kapalı formun kökü.
Çıktı: v433_2b_eax_kapali.json
"""
import gzip
import json
import struct
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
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
bantlar = d2a['bantlar']
YAZ = {'v432u1': json.load(open(f'{W}/v432u1_olay_yazma.json')),
       'v431u1': json.load(open(f'{W}/v431u1_olay_yazma.json'))}


def iz_satirlar(yol, bas, son):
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
                out.append((n, int(p[1], 16), *[int(x, 16) for x in p[2:10]]))
    return out


SONUC = {}

# ---- H1: pickup bağlamı ----
print('=== H1: pickup bağlamı (kol_insn-8 .. kol_insn) ===')
ornekler = []
for k in bantlar[:4] + bantlar[-2:]:
    kol_insn = k['kol_insn']
    et = k['etiket']
    yol = f'{W}/v432u1_tamiz.txt.gz' if et == 'v432u1' else f'{W}/v431u1_tamiz.txt.gz'
    satir = iz_satirlar(yol, kol_insn - 9, kol_insn)
    print(f"@{k['yuruyus']:,} ({et}) · EAX_kolu={k['eax_kolu']}:")
    ctx = []
    for (n, eip, eax, ebx, ecx, edx, esi, edi, esp, ebp) in satir:
        satir_txt = (f"  #{n:,} {eip:08x}: {coz(eip):38s} "
                     f"EAX={eax:08x} ECX={ecx:08x} EDX={edx:08x}")
        print(satir_txt)
        ctx.append({'insn': n, 'eip': hex(eip), 'komut': coz(eip),
                    'eax': hex(eax), 'ecx': hex(ecx), 'edx': hex(edx)})
    ornekler.append({'yuruyus': k['yuruyus'], 'baglam': ctx})
SONUC['pickup_baglami'] = ornekler

# ---- H2: 0x2f7a90 / 0x2f7a68 yazıcıları ----
print('\n=== H2: fetch kaynak adreslerinin yazıcıları ===')
KAYNAK = ('0x2f7a90', '0x2f7a68')
h2 = []
for k in bantlar:
    sk = k.get('slot_kaynak') or {}
    fetchler = []
    for ad, s in sk.items():
        fc = s.get('fetch_okuma')
        if fc:
            fetchler.append((fc['insn'], fc['adres'], ad))
    if not fetchler:
        continue
    et = k['etiket']
    yaz = YAZ[et]
    kayit = {'yuruyus': k['yuruyus'], 'etiket': et, 'kaynaklar': []}
    for okuma_insn, adres, slot_ad in fetchler:
        # okuma anından önceki SON yazma bu adrese
        aday = None
        for r in yaz:
            if r[0] >= okuma_insn:
                break
            if r[1] == adres and r[2] == 4:
                aday = r
        kayit['kaynaklar'].append({
            'slot': slot_ad, 'adres': adres, 'okuma_insn': okuma_insn,
            'yazici': aday and {'insn': aday[0], 'deger': aday[3],
                                'eip': aday[4], 'komut': coz(int(aday[4], 16))}})
        if aday:
            print(f"@{k['yuruyus']:,} {slot_ad}←{adres}: okuma @{okuma_insn:,} · "
                  f"yazıcı {aday[4]} {coz(int(aday[4], 16))} @{aday[0]:,} "
                  f"değer {aday[3]}")
        else:
            print(f"@{k['yuruyus']:,} {slot_ad}←{adres}: okuma @{okuma_insn:,} · "
                  f"yazıcı İZ-DIŞI (daha eski)")
    h2.append(kayit)
SONUC['kaynak_yazicilari'] = h2

# ---- dağılım ----
from collections import Counter
c = Counter()
for kayit in h2:
    for kk in kayit['kaynaklar']:
        if kk['yazici']:
            c[kk['yazici']['eip']] += 1
SONUC['yazici_dagilimi'] = dict(c)
print('\nyazıcı eip dağılımı:', dict(c))
json.dump(SONUC, open(f'{W}/v433_2b_eax_kapali.json', 'w'), indent=1)
print(f'→ v433_2b_eax_kapali.json ({time.time()-t0:.0f} sn)')
