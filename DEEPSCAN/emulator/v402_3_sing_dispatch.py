#!/usr/bin/env python3
"""V402-3: SING VERDICT AVI — REGRING (tam yazmaçlı talimat izi) analizi.

v402b koşusu: REGRING [141.10M, 141.315M] 215,899 kayıt (8 yazmaçla) +
NtRaiseHardError @#141,307,785 + geri-sayım 5..0 @#141,307,749-774 (0x1070ddb4).
Hedef: verdict dispatch'i bulmak (cmp-DIŞI desen) + zehir-k_sing.

Yöntem:
  (1) dispatch çekirdeği tara: 'add ebp, REG' + jmp ebp / push ebp;ret çiftleri
      → operandı yazmaçlardan OKU (REGRING'de yazmaçlar var!)
  (2) geri-sayım öncesi son dispatch'ler → fail-yolu girişi
  (3) fail-yoluna yönlendiren dispatch = SING verdict dispatch
  (4) o andaki EBX = zehir-k_sing adayı; [ESI] okuması = w-slot
"""
import json, re

WORK = '/home/z/my-project/work/v379'
M32 = 0xFFFFFFFF

R = []
def P(s):
    print(s, flush=True)
    R.append(s)

rr = json.load(open(f'{WORK}/v402b_regring.json'))
# kayıt: [insn, '0xaddr', 'mnemonic op_str', [EAX,EBX,ECX,EDX,ESI,EDI,EBP,ESP]]
P(f"REGRING: {len(rr)} kayıt [#{rr[0][0]:,}..#{rr[-1][0]:,}]")

eips = json.load(open(f'{WORK}/v402b_eips_log.json'))
P(f"EIPS 0x1070ddb4 ateşlemeleri:")
for r in eips:
    P(f"  #{r[0]:,} EAX={r[2]:08x} EBX={r[3]:08x} ECX={r[4]:08x} EDX={r[5]:08x} "
      f"ESI={r[6]:08x} EDI={r[7]:08x} EBP={r[8]:08x}")

# ---- (1) dispatch çekirdekleri ----
P("\n== DİSPATCH ÇEKİRDEKLERİ (add ebp,REG + jmp/push-ret) ==")
dispatch = []
for k in range(len(rr) - 2):
    n, a, t = rr[k][0], int(rr[k][1], 16), rr[k][2]
    ts = t.strip()
    m = re.match(r'^add ebp, (eax|ebx|ecx|edx|esi|edi)$', ts)
    if m:
        # sonraki 3 talimat içinde dispatch var mı
        for j in (k + 1, k + 2, k + 3):
            if j >= len(rr):
                break
            tj = rr[j][2].strip()
            if tj == 'jmp ebp' or tj == 'push ebp' or tj == 'ret':
                # iniş: dispatch'ten sonraki talimat
                if tj == 'jmp ebp':
                    inis = int(rr[j + 1][1], 16) if j + 1 < len(rr) else 0
                elif tj == 'push ebp' and rr[j + 1][2].strip() == 'ret':
                    inis = int(rr[j + 2][1], 16) if j + 2 < len(rr) else 0
                else:
                    continue
                reg_i = {'eax': 0, 'ebx': 1, 'ecx': 2, 'edx': 3, 'esi': 4, 'edi': 5}[m.group(1)]
                dispatch.append({'insn': n, 'add_yer': a, 'reg': m.group(1),
                                 'operand': rr[k][3][reg_i], 'regs': rr[k][3],
                                 'inis': inis, 'j_insn': rr[j][0]})
                break
P(f"dispatch sayısı: {len(dispatch)}")
for d in dispatch[-40:]:
    P(f"  #{d['insn']:,} add ebp,{d['reg']:3s} op=0x{d['operand']:08x} "
      f"EBX=0x{d['regs'][1]:08x} ESI=0x{d['regs'][4]:08x} EBP=0x{d['regs'][6]:08x} "
      f"→ iniş 0x{d['inis']:08x}")

json.dump(dispatch, open('/home/z/my-project/work/v380/v402_sing_dispatch.json', 'w'), indent=1)
open('/home/z/my-project/work/v380/v402_sing_dispatch_rapor.txt', 'w').write("\n".join(R))
P("\n→ work/v380/v402_sing_dispatch.json")
