#!/usr/bin/env python3
"""V402-1e: İTERASYON-7 DİSPATCH İNİŞLERİ — ring gerçekleri vs EBP+operand modeli.
Her dispatch (jmp ebp / push ebp;ret) iniş adresi ringden çıkarılır; önceki xor'un
(EBP+operand) hesabıyla eşleşir. Bağlaşım kanıtının adım-adım doğrulaması.
"""
import json, re

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

iz = []
for line in open(f'{WORK}/v378/v399b_olay_ring.txt'):
    m = re.match(r'^#(\d+) 0x([0-9a-f]+): (.*)$', line.strip())
    if m:
        iz.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))

LO, HI = 128064782, 128066660
pencere = [(n, a, t) for n, a, t in iz if LO <= n <= HI]

# dispatch noktaları ve inişler
# jmp ebp → iniş = sonraki talimat; push ebp+ret → iniş = ret'ten SONRAKI talimat
dispatch = []
for k in range(len(pencere) - 2):
    n, a, t = pencere[k]
    ts = t.strip()
    if ts == 'jmp ebp':
        dispatch.append((n, a, ts, pencere[k + 1][0], pencere[k + 1][1]))
    elif ts == 'push ebp' and pencere[k + 1][2].strip() == 'ret':
        dispatch.append((n, a, 'push ebp;ret', pencere[k + 2][0], pencere[k + 2][1]))
print(f"pencerede {len(dispatch)} dispatch:")
for n, a, ts, ln, la in dispatch:
    print(f"  #{n:,} 0x{a:08x} {ts:10s} → iniş 0x{la:08x} (@#{ln:,})")

# xor tablosuyla eşleştir: her inişten önceki son 'add ebp,' talimatını bul
tablo = json.load(open(f'{WORK}/v380/v402_soniter_tablo.json'))
print("\n== EŞLEŞTİRME: xor (EBP+operand) vs gerçek iniş ==")
iz_idx = {n: (a, t) for n, a, t in pencere}
uyum, uyumsuz = 0, 0
for n, a, ts, ln, la in dispatch:
    # geriye doğru 12 talimat: son xor ebx / add ebp çifti
    k = [i for i, (nn, _, _) in enumerate(pencere) if nn == n][0]
    ebn_op, ebn_ebp = None, None
    # geriye doğru: 'add ebp, REG' bul → sonra AYNI REG'li xor'u bul → operand/EBP
    for j in range(k - 1, max(0, k - 20), -1):
        nn, aa, tt = pencere[j]
        m2 = re.match(r'^add ebp, (eax|ecx|edx|ebx|esi|edi)$', tt.strip())
        if m2 and ebn_op is None:
            reg = m2.group(1)
            # aynı REG ile yazan xor'u geriye doğru ara
            for j2 in range(j - 1, max(0, j - 10), -1):
                if re.match(rf'^xor ebx, {reg}$', pencere[j2][2].strip()):
                    xn = pencere[j2][0]
                    aday = [x for x in tablo if x['insn'] == xn]
                    if aday:
                        ebn_op = int(aday[0]['operand'], 16)
                        ebn_ebp = int(aday[0]['ebp'], 16)
                    break
            break
    if ebn_op is not None:
        hesap = (ebn_ebp + ebn_op) & M32
        ok = hesap == la
        uyum += ok
        uyumsuz += (not ok)
        print(f"  iniş 0x{la:08x}: EBP(0x{ebn_ebp:08x})+op(0x{ebn_op:08x})=0x{hesap:08x} "
              f"{'✓' if ok else '✗ (EBP bayat — ara-junk değiştirmiş olabilir)'}")
print(f"\nuyum: {uyum}/{uyum+uyumsuz}")
json.dump([{'insn': n, 'yer': hex(a), 'tip': ts, 'inis': hex(la)} for n, a, ts, ln, la in dispatch],
          open(f'{WORK}/v380/v402_iter7_dispatch.json', 'w'), indent=1)
