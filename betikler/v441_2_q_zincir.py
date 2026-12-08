#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V441-2: Q KÖKENİ — geniş-pencere köken zinciri + seri genişletme.
V440-2 sonucu: yürüyüş 16-komut şablonu EIP-düzeyinde TEKDÜZE (yalnız son
bayt komit yoluna sapar) → Q bayt-mikroyolu sayacı DEĞİL. b157 penceresinde
~Q değeri (0xffff6016) Q-relay'inden ~12 komut önce eax'te görüldü — köken
daha geride. Bu betik:
  1) b173+ P/Q çıkarımı (seri ~22 örneğe uzar);
  2) Q-relay penceresini −80..+2'ye genişletip ~Q'nun İLK doğuş yerini bulur;
  3) ilk doğuş komutunu çözümler (capstone) — Q'nun üretim formülü.
Çıktı: v441_2_q_zincir.json
"""
import json
import struct
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v441u1_tamiz.txt'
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
md = Cs(CS_ARCH_X86, CS_MODE_32)


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


def coz(a):
    o = va2off(a)
    if o is None:
        return '(imge-dışı)'
    i = next(md.disasm(D[o:o + 15], a), None)
    return f'{i.mnemonic} {i.op_str}' if i else '(çözülemedi)'


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


def rol(x, r):
    r &= 31
    return ((x << r) | (x >> (32 - r))) & M32


TABLO_B120 = 0x1074848f


def chart(blok):
    a, x, y = struct.unpack('<III', oku(TABLO_B120 + 12 * (blok - 120), 12))
    return a, x, y


T1 = json.load(open(f'{W}/v441_1_b173_test.json'))
YAZ = json.load(open(f'{W}/v441u1_olay_yazma.json'))
bantlar = T1['tablo_ekseni']['bantlar']
b_olaylar = [{'insn': b['insn'], 'P': int(b['P'], 16), 'Q': int(b['Q'], 16),
              'B': int(b['B'], 16)} for b in T1['b_formul_ekseni']['olay']]
shld_olay = [(o['insn'], int(o['w'], 16), o['r'])
             for o in T1['iz']['shld_olaylar']]
donguler = T1['donguler']
govdeler = {173 + i: d['boyut'] for i, d in enumerate(donguler)}

# ---- 1) b173+ P/Q ----
kayitlar = []
pencereler = []
for t in bantlar:
    blok = t['blok']
    yur = t['yuruyus']
    if blok < 173:
        continue
    aday_b = [b for b in b_olaylar if yur - 1500 < b['insn'] <= yur - 500]
    if not aday_b:
        continue
    B_sonraki = aday_b[-1]['B']
    _, _, Y_k = chart(blok)
    w_kayit = None
    for n, w, r in shld_olay:
        if n < yur and (Y_k ^ w ^ rol(w, r)) & M32 == B_sonraki:
            w_kayit = {'insn_shld': n, 'w': w, 'r': r}
            break
    if w_kayit is None:
        continue
    w = w_kayit['w']
    yazlar = [r for r in YAZ if r[3] == f'0x{w:08x}'
              and r[0] < w_kayit['insn_shld']]
    if not yazlar:
        yazlar = [r for r in YAZ if r[3] == f'0x{w:08x}']
    if not yazlar:
        continue
    prod_insn = yazlar[0][0]
    pencereler.append((prod_insn - 45, prod_insn + 2))
    # Q-relay: üretimden önceki son 0x10b44d93 yazması
    q_relay = [r for r in YAZ if r[4] == '0x10b44d93' and r[0] < prod_insn]
    if q_relay:
        pencereler.append((q_relay[-1][0] - 85, q_relay[-1][0] + 2))
    kayitlar.append({'blok': blok, 'yuruyus': yur, 'w': w,
                     'govde_k': govdeler.get(blok),
                     'staging_insn': prod_insn,
                     'q_relay_insn': q_relay[-1][0] if q_relay else None,
                     'Q_relay_value': q_relay[-1][3] if q_relay else None})
print(f'1) {len(kayitlar)} bant ({time.time()-t0:.0f} sn)')

pencereler.sort()
sig = []
for lo, hi in pencereler:
    if sig and lo <= sig[-1][1] + 8:
        sig[-1] = (sig[-1][0], max(hi, sig[-1][1]))
    else:
        sig.append((lo, hi))
pencere_satir = {}
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if n < sig[0][0]:
            continue
        if n > sig[-1][1]:
            break
        for lo, hi in sig:
            if lo <= n <= hi:
                pencere_satir[n] = (int(p[1], 16), int(p[2], 16),
                                    int(p[3], 16), int(p[4], 16),
                                    int(p[5], 16))
                break
print(f'2) {len(pencere_satir)} satır ({time.time()-t0:.0f} sn)')

for k in kayitlar:
    prod = k['staging_insn']
    P = Q = None
    for n in range(prod - 12, prod + 1):
        s = pencere_satir.get(n)
        if s is None:
            continue
        eip, eax, ebx, ecx, edx = s
        if eip == 0x105a1088:
            P = ecx
        if eip == 0x105a108a:
            Q = eax
    k['P'], k['Q'] = P, Q
    k['demorgan'] = None not in (P, Q) and k['w'] == (~(P | Q)) & M32
    k['ayrik'] = None not in (P, Q) and (P & Q) == 0
    print(f"  b{k['blok']}: P={P:#010x} Q={Q} gövde={k['govde_k']} "
          f"Q≤gövde={Q is not None and k['govde_k'] is not None and Q <= k['govde_k']} "
          f"{'✓' if k['demorgan'] and k['ayrik'] else '✗'}")

# ---- 3) Q köken zinciri: ilk doğuş ----
print('\n3) Q kökeni — geniş pencere ilk-doğuş analizi:')
koken = []
for k in kayitlar[:4]:
    if k['Q'] is None or not k['q_relay_insn']:
        continue
    relay = k['q_relay_insn']
    Q = k['Q']
    # pencere: relay-85 .. relay — eax/ecx'de Q veya ~Q ilk ne zaman göründü
    satirlar = sorted((n, s) for n, s in pencere_satir.items()
                      if relay - 85 <= n <= relay)
    ilk_Q = ilk_notQ = None
    for n, (eip, eax, ebx, ecx, edx) in satirlar:
        if eax == Q and ilk_Q is None:
            ilk_Q = n
        if eax == (~Q) & M32 and ilk_notQ is None:
            ilk_notQ = n
    koken.append({'blok': k['blok'], 'Q': Q, 'q_relay': relay,
                  'ilk_Q_eax': ilk_Q, 'ilk_notQ_eax': ilk_notQ})
    print(f"  b{k['blok']}: Q={Q} · relay @{relay:,} · ilk-Q(eax) "
          f"@{ilk_Q:,}" if ilk_Q else f"  b{k['blok']}: Q={Q} · relay "
          f"@{relay:,} · ilk-Q(eax) YOK", end='')
    print(f" · ilk-~Q(eax) @{ilk_notQ:,}" if ilk_notQ
          else ' · ilk-~Q(eax) YOK')
    # ilk doğuş çevresindeki komutları çözümle
    hedef = ilk_notQ or ilk_Q
    if hedef:
        print(f"     ilk-doğuş penceresi ({hedef-6:,}..{hedef+1:,}):")
        for n, (eip, eax, ebx, ecx, edx) in satirlar:
            if hedef - 6 <= n <= hedef + 1:
                print(f"       @{n:,} {eip:#010x}: eax={eax:#010x} "
                      f"ecx={ecx:#010x} edx={edx:#010x}  {coz(eip)}")

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'sablon_analizi': 'yürüyüş 16-komut şablonu EIP-düzeyinde TEKDÜZE — '
                      'yalnız son bayt komit yoluna sapar (0x10721d6d → '
                      '0x106141df); Q bayt-mikroyolu sayacı DEĞİL',
    'yeni_bantlar': [{'blok': k['blok'], 'P': hex(k['P']) if k['P'] is not None else None,
                      'Q': k['Q'], 'w': hex(k['w']), 'govde': k['govde_k'],
                      'demorgan': k['demorgan'], 'ayrik': k['ayrik']}
                     for k in kayitlar],
    'q_koken_zinciri': koken,
}
json.dump(SONUC, open(f'{W}/v441_2_q_zincir.json', 'w'), indent=1)
print(f'→ v441_2_q_zincir.json ({time.time()-t0:.0f} sn)')
