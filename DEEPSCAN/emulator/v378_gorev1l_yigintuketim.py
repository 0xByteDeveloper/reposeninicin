#!/usr/bin/env python3
"""V378 Görev 1l: API dönüş değerlerinin yığıt üzerinden tüketimi.
(1) API çağrılarından hemen sonraki yığın YAZMALARI → EAX'ın depolandığı slotlar
(2) bu slotların sonraki OKUMALARI → VM değerleri tüketti mi?
(3) okuyan EIP'ler VM handler mı (0x10550000-0x10c00000)?"""
import json
from collections import Counter

WORK = '/home/z/my-project/work'

oy = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
oo = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))
print(f"yazma: {len(oy):,}  okuma: {len(oo):,}")

API_ANLAR = [(128029202, 'GetProcessWindowStation'), (128042713, 'GetUserObjectInformationW')]

VM_LO, VM_HI = 0x10550000, 0x10c10000

for api_insn, ad in API_ANLAR:
    print(f"\n===== {ad} (#{api_insn:,}) =====")
    # 1) çağrıdan sonraki 300 talimatta yazılan yığın slotları (EAX deposu adayı)
    sonraki_yazma = [r for r in oy if api_insn <= r[0] <= api_insn + 300]
    print(f"çağrı-sonrası 300 talimatta {len(sonraki_yazma)} yığın yazması:")
    slot_aday = {}
    for r in sonraki_yazma[:14]:
        insn, adr_s, boy, deger_s, eip_s = r
        adr = int(adr_s, 16); deger = int(deger_s, 16); eip = int(eip_s, 16)
        print(f"  #{insn:,} [0x{adr:05x}] = 0x{deger:08x} (yazar 0x{eip:08x} {'VM' if VM_LO<=eip<VM_HI else 'shim/CRT'})")
        if deger in (0x2f7a58, 0x2f7a60, 0x2f7a70) or (0x2f6000 <= deger < 0x2f8000):
            slot_aday[adr] = deger
    # 2) bu slotların çağrı-sonrası okumaları
    if slot_aday:
        print(f"EAX-aday slotları: {[hex(a) for a in slot_aday]}")
        for slot in slot_aday:
            okumalar = [r for r in oo if int(r[1], 16) == slot and r[0] > api_insn]
            vm_okuma = [r for r in okumalar if VM_LO <= int(r[3], 16) < VM_HI]
            print(f"  [0x{slot:05x}]: {len(okumalar)} okuma ({len(vm_okuma)} VM-okuyuculu)")
            for r in okumalar[:5]:
                eip = int(r[3], 16)
                print(f"    #{r[0]:,} = 0x{int(r[2],16):08x} (okuyucu 0x{eip:08x} {'VM' if VM_LO<=eip<VM_HI else 'shim'})")

# Genel: API çağrıları ile walk arasındaki VM-yığın okumalarının hedef slot dağılımı
print("\n=== #128,042,713-#128,056,249 ARASI VM YIĞIN OKUMALARI (en sık slotlar) ===")
aralik = [r for r in oo if 128042713 <= r[0] <= 128056249 and VM_LO <= int(r[3], 16) < VM_HI]
slot_sayac = Counter(int(r[1], 16) for r in aralik)
print(f"toplam {len(aralik):,} VM yığın okuması")
for s, n in slot_sayac.most_common(12):
    print(f"  [0x{s:05x}]: {n} okuma")
