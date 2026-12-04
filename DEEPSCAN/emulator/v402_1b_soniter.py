#!/usr/bin/env python3
"""V402-1b: SON İTERASYONUN TAM İZİ — EBX yazıcılarının sınıflandırması.

v399b ring (#128,021,565+ disasm'li) içinde A6→A7 arası (#128,064,781→#128,066,659):
  - tüm talimatlar, EBX yazan talimatlar (yazmaç-hedef analizi)
  - keylog EBX yörüngesi ile çapraz doğrulama
  - bayt-adımı enjeksiyonları (img2 okumalarıyla eşleşme)
Amaç: anahtar evrimi F(EBX, slot-baytları) tam fonksiyonu çıkarılabilir mi?
"""
import json, re

WORK = '/home/z/my-project/work'

# ring parse
iz = []
for line in open(f'{WORK}/v378/v399b_olay_ring.txt'):
    m = re.match(r'^#(\d+) 0x([0-9a-f]+): (.*)$', line.strip())
    if m:
        iz.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))
print(f"ring: {len(iz)} talimat [{iz[0][0]:,}..{iz[-1][0]:,}]")

# pencere: A6 xor (#128,064,781) sonrası dispatch → A7 dispatch (#128,066,659)
LO, HI = 128064782, 128066660
pencere = [t for t in iz if LO <= t[0] <= HI]
print(f"pencere [{LO:,},{HI:,}]: {len(pencere)} talimat")

# EBX yazan talimatları bul (hedef analiz)
REG32 = {'eax','ebx','ecx','edx','esi','edi','ebp','esp'}
REG16 = {'ax','bx','cx','dx','si','di','bp','sp'}
REG8  = {'al','ah','bl','bh','cl','ch','dl','dh'}

def hedefler(mnem, ops):
    """talimatın yazdığı yazmaçlar (ebx ilgilendir)"""
    y = set()
    if mnem in ('mov','movzx','movsx','lea','xor','and','or','add','sub','adc','sbb',
                'rol','ror','shl','shr','sar','rcl','rcr','not','neg','inc','dec',
                'bswap','imul','xadd','cmov','sete','setne','setg','setl','seta','setb',
                'lahf','sahf','pop'):
        # ilk operand (pop hariç)
        if mnem == 'pop':
            return set()
        ilk = ops.split(',')[0].strip()
        for r in REG8 | REG16 | REG32:
            if ilk == r:
                y.add(r)
    return y

ebx_yazan = []
for insn, eip, txt in pencere:
    parts = txt.split(None, 1)
    if len(parts) < 2:
        continue
    mnem, ops = parts[0], parts[1]
    h = hedefler(mnem, ops)
    if h & ({'ebx','bl','bh','bx'}):
        ebx_yazan.append((insn, eip, mnem, ops, sorted(h)))

print(f"\nEBX/bx/bl/bh YAZAN talimat sayısı: {len(ebx_yazan)}")
from collections import Counter
c = Counter(f"{m} {o}" for _, _, m, o, _ in ebx_yazan)
print("\n--- benzersiz EBX-yazan talimatlar (sıklik) ---")
for k, v in c.most_common(60):
    print(f"  {v:3d}× {k}")

# keylog ile çapraz: penceredeki EBX değişimleri
kl = json.load(open(f'{WORK}/v378/v401e_keylog.json'))
klw = [r for r in kl if LO <= r[0] <= HI]
print(f"\nkeylog pencerede {len(klw)} EBX değişimi")
# yazıcı EIP'leri EBX-yazan talimatlarla eşleşiyor mu?
yazan_eip = Counter(hex(r[1]) for r in klw)
print("keylog yazan EIP'ler:", ", ".join(f"{k}×{v}" for k, v in yazan_eip.most_common(15)))

# EBX-yazan talimatların EIP'leri
y_eip = Counter(hex(e) for _, e, _, _, _ in ebx_yazan)
print("iz-de EBX-yazan EIP'ler:", ", ".join(f"{k}×{v}" for k, v in y_eip.most_common(15)))

# img2: penceredeki imaj okumaları (bayt adımları dahil)
img2 = json.load(open(f'{WORK}/v378/v401e_img2_okuma.json'))
img2w = [r for r in img2 if LO <= r[0] <= HI and 0x10615b00 <= int(r[1], 16) < 0x10616000]
print(f"\nimg2 zincir-bölgesi okumaları pencerede: {len(img2w)}")
for r in img2w:
    print(f"  #{r[0]:,} [{r[1]}] sz={r[2]} okuyucu {r[4]}")

# tam iz dökümü (son 260 talimat: dispatch sonrası + doğum)
print("\n--- SON 260 TALİMAT (A7 doğumu + dispatch) ---")
for insn, eip, txt in pencere[-260:]:
    print(f"#{insn} 0x{eip:08x}: {txt}")
