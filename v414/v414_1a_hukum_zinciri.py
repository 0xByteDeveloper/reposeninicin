#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V414-1a: HÜKÜM ZİNCİRİ TAM REKONSTRÜKSİYONU (Görev 1 — hüküm kaynağı kapanışı).
Kaynak: v414k1_tamiz.txt (#128.05M-#128.14M tam yazmaç izi) + v414k1_keylog.json
(8.378 EBX değişimi) + v414k1_eips_log.json (çapalar).

Hedefler:
  (1) YÜRÜYÜŞ: reset (mov ebx,esi @0x10bb2276 #128,056,235) → ~360 XOR güncellemesi
      → k@verdict = 0xf3faa6e0. D_i akış dword'leri + mutate siteleri + delta'lar.
      Formül doğrulaması: k = 0x10615fe0 ^ XOR(deltas).
  (2) MOTOR_3 + HÜKÜM ZİNCİRİ: #128,096,432 sonuç yazımı → #128,096,441 fetch
      (ECX=w=0xe4af1223, EBX=k) → transform zinciri → cmp → add ebp,ecx → jmp ebp
      iniş adresi (corrupted yolu).
  (3) M3/M2 ADD biriktiricileri + corrupted-path devamı.
  (4) ÇATLAK ATRİBÜSYONU: Δk=0x8a231d78 = gözlenen-xor-toplamı ^ tasarım-xor-toplamı.
      Tekil konum duyarlılıkları: her D_i konumu için mutate boru hattı → aday aile.
"""
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from collections import Counter

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))


def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None


md = Cs(CS_ARCH_X86, CS_MODE_32)
ONBELLEK = {}


def talimat(eip):
    if eip not in ONBELLEK:
        off = va2off(eip)
        if off is None:
            ONBELLEK[eip] = None
        else:
            try:
                ONBELLEK[eip] = next(md.disasm(D[off:off+16], eip))
            except StopIteration:
                ONBELLEK[eip] = None
    return ONBELLEK[eip]


def iz_oku(lo, hi):
    """iz satırlarını [lo, hi) insn aralığında oku → dict insn→(eip,regs)."""
    out = {}
    with open(f'{W}/v414k1_tamiz.txt') as f:
        for line in f:
            p = line.split()
            if len(p) >= 10 and p[0].isdigit():
                n = int(p[0])
                if n < lo:
                    continue
                if n >= hi:
                    break
                out[n] = ([int(x, 16) for x in p[1:10]], line.rstrip())
    return out


RAPOR = {}
print('=' * 70)
print('V414-1a: HÜKÜM ZİNCİRİ TAM REKONSTRÜKSİYONU')
print('=' * 70)

# ---- (1) YÜRÜYÜŞ REKONSTRÜKSİYONU ----
kl = json.load(open(f'{W}/v414k1_keylog.json'))
RESET_INS, RESET_EBX = 128056235, 0x10615fe0
FINAL_EBX = 0xf3faa6e0
i_reset = next(i for i, r in enumerate(kl) if r[0] == RESET_INS)
i_final = next(i for i, r in enumerate(kl) if r[2] == FINAL_EBX)
walk = kl[i_reset:i_final + 1]
print(f'\n(1) YÜRÜYÜŞ: {len(walk)} EBX güncellemesi '
      f'#{walk[0][0]:,}→#{walk[-1][0]:,}')
deltas = []
onceki = RESET_EBX
for r in walk:
    deltas.append((onceki ^ r[2]) & 0xFFFFFFFF)
    onceki = r[2]
xor_toplam = 0
for d in deltas:
    xor_toplam ^= d
k_hesap = (RESET_EBX ^ xor_toplam) & 0xFFFFFFFF
print(f'    reset=0x{RESET_EBX:08x} · {len(deltas)} delta · XOR-toplam=0x{xor_toplam:08x}')
print(f'    k_hesap=0x{k_hesap:08x} · k_gözlenen=0x{FINAL_EBX:08x} · '
      f'EŞLEŞME={k_hesap == FINAL_EBX}')
# güncelleme yazan-EIP envanteri
eip_say = Counter(r[1] for r in walk)
print(f'    yazan-EIP çeşitliliği: {len(eip_say)} site')
print('    en sıcak 10:', [(hex(e), c) for e, c in eip_say.most_common(10)])

# yürüyüşü izde doğrula: EBX değişim talimatlarının semantiği
iz_walk = iz_oku(RESET_INS - 4, walk[-1][0] + 8)
print(f'    iz satırı: {len(iz_walk):,}')
sem_say = Counter()
ornek = {}
for r in walk:
    n = r[0]
    if n - 1 in iz_walk:            # yazan talimat = değişim anından önceki
        eip = iz_walk[n - 1][0][0]
        t = talimat(eip)
        if t:
            anahtar = f'{t.mnemonic} {t.op_str}'.split('[')[0][:36]
            sem_say[anahtar] += 1
            ornek.setdefault(anahtar, (n, eip, t.mnemonic, t.op_str))
print('    yazan-talimat anlamları (top 10):')
for k_, c in sem_say.most_common(10):
    n, eip, m, o = ornek[k_]
    print(f'      {c:4d}× {k_:38s} örnek @#{n:,} 0x{eip:08x}: {m} {o}')

# ---- (2) VERDICT ZİNCİRİ ----
print('\n(2) HÜKÜM ZİNCİRİ (@#128,096,432 sonrası):')
iz_v = iz_oku(128096420, 128096520)
print(f'    iz satırı: {len(iz_v)}')
satirlar = []
for n in sorted(iz_v):
    (regs, raw) = iz_v[n]
    eip = regs[0]
    t = talimat(eip)
    satirlar.append((n, eip, regs, t.mnemonic + ' ' + t.op_str if t else '?'))
    if len(satirlar) <= 45:
        print(f'    #{n:,} 0x{eip:08x}: {t.mnemonic} {t.op_str if t else "?"}'
              f'   EAX=0x{regs[1]:08x} EBX=0x{regs[2]:08x} ECX=0x{regs[3]:08x}'
              f' EDX=0x{regs[4]:08x} ESI=0x{regs[5]:08x} EBP=0x{regs[7]:08x}')

# ---- (3) M3 ADD biriktirici + corrupted iniş ----
print('\n(3) INİŞ: verdict sonrası EBP/iniş hareketleri:')
iz_son = iz_oku(128096441, 128097400)
ebp_onceki = None
inis_bulundu = False
for n in sorted(iz_son):
    regs = iz_son[n][0]
    ebp = regs[7]
    if ebp_onceki is not None and ebp != ebp_onceki:
        t = talimat(iz_son[n - 1][0][0]) if (n - 1) in iz_son else None
        print(f'    #{n:,}: EBP 0x{ebp_onceki:08x} → 0x{ebp:08x}'
              + (f' (@0x{iz_son[n-1][0][0]:08x} {t.mnemonic} {t.op_str})' if t else ''))
    ebp_onceki = ebp
# jmp ebp inişi: add ebp sonrası ilk büyük EIP sıçraması
onceki_eip = None
for n in sorted(iz_son):
    eip = iz_son[n][0][0]
    if onceki_eip is not None and abs(eip - onceki_eip) > 0x1000:
        t = talimat(onceki_eip)
        print(f'    ★ İNİŞ: #{n:,} EIP=0x{eip:08x} '
              f'(önceki 0x{onceki_eip:08x}: {t.mnemonic if t else "?"} '
              f'{t.op_str if t else ""}) — fail yolu = 0x106da258 beklenir')
        RAPOR['inis_fail'] = dict(insn=n, eip=hex(eip))
        inis_bulundu = True
        break
    onceki_eip = eip
if not inis_bulundu:
    print('    (pencerede büyük sıçrama yok — pencereyi büyüt)')

# ---- kaydet ----
RAPOR['yuruyus'] = {
    'reset_insn': RESET_INS, 'reset_ebx': hex(RESET_EBX),
    'guncelleme': len(walk), 'xor_toplam': hex(xor_toplam),
    'k_hesap': hex(k_hesap), 'k_gozlenen': hex(FINAL_EBX),
    'formul_dogrulandi': k_hesap == FINAL_EBX,
    'deltalar': [hex(d) for d in deltas],
    'yazan_eip_sayim': {hex(e): c for e, c in eip_say.most_common(30)},
}
RAPOR['hukum_zinciri'] = [
    dict(insn=n, eip=hex(eip), talimat=(t.mnemonic + ' ' + t.op_str) if t else '?',
         eax=hex(regs[1]), ebx=hex(regs[2]), ecx=hex(regs[3]), edx=hex(regs[4]),
         esi=hex(regs[5]), ebp=hex(regs[7]))
    for (n, eip, regs, _) in satirlar[:60]
]
json.dump(RAPOR, open(f'{W}/v414_1a_hukum_zinciri.json', 'w'), indent=1)
print(f'\n→ v414_1a_hukum_zinciri.json yazıldı')
