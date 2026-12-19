#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-2e: A/B ÜRETİCİ BORU PARMAK İZİ — V431'in çözdüğü dword borusu
(fetch [EDI] → xor EBX → add imm → rol1/inc/not/ror1 → tohum → EBX^=tohum)
ile A-üreticisi (0x10561fd2 mov [ebp],ecx) ve B-üreticisi (0x1055ec98
mov [ebp+4],eax) arasındaki yapısal özdeşlik testi.

Yöntem: her A/B üretim olayı çevresinde [prod-600, prod] iz penceresini
çıkar; V431 borusunun bilinen eip'lerinin hangileri hangi sırada geçiyor;
ECX (A) / EAX (B) soy-zincirini yazmaç geçişlerinden kur; üretim
aritmetiğini komut-seviyesinde dök.
Çıktı: v433_2e_boru_parizi.json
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


# V431 boru parmak izleri (GAP-4 çözümünden)
V431_BORU = {
    0x105ed510: 'fetch mov ecx,[edi]',
    0x105ed518: 'xor ecx,ebx (ROLLING KEY)',
    0x1073c2da: 'add ecx,imm',
    0x1073c2e2: 'rol 1',
    0x1055c361: 'inc',
    0x1055c362: 'not',
    0x1055c364: 'ror 1',
    0x105d63b7: 'xor ebx,ecx (EBX^=tohum)',
    0x105d63bc: 'add esi,ecx (ESI+=tohum)',
    0x10b42f37: 'jmp esi',
    0x10b6bda5: 'fetch2 mov ecx,[edi]',
}

d2d = json.load(open(f'{W}/v433_2d_ab_soyaci.json'))
# üretim olayları (soyacından): A-üretim ve B-üretim (ÜRETİM terminali)
olaylar = []
for kayit in d2d:
    for adim in kayit['soy']:
        if adim['tip'] == 'ÜRETİM':
            olaylar.append({'yuruyus': kayit['yuruyus'], 'slot': kayit['slot'],
                            'deger': kayit['deger'],
                            'prod_insn': adim['insn'],
                            'prod_eip': adim['hedef']})
# tekilleştir (A: 0x10561fd2 · B: 0x1055ec98)
A_olay = [o for o in olaylar if o['prod_eip'] == '0x10561fd2']
B_olay = [o for o in olaylar if o['prod_eip'] == '0x1055ec98']
print(f'A-üretim olayı: {len(A_olay)} · B-üretim olayı: {len(B_olay)}')


def pencere(prod_insn, genislik=600):
    out = []
    with gzip.open(f'{W}/v432u1_tamiz.txt.gz', 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > prod_insn:
                break
            if n >= prod_insn - genislik:
                out.append((n, int(p[1], 16), *[int(x, 16) for x in p[2:10]]))
    return out


SONUC = {'A_uretim': [], 'B_uretim': []}
for tip, olaylar_l, reg_idx in (('A', A_olay, 3), ('B', B_olay, 2)):
    # reg_idx: A için ECX (p[4]→pencere indeksi 3+2=... pencere tuple: n,eip,eax,ebx,ecx,edx,esi,edi,esp,ebp
    # eax=2, ebx=3, ecx=4, edx=5
    reg_i = 4 if tip == 'A' else 2
    for o in olaylar_l[:3]:
        satir = pencere(o['prod_insn'])
        hedef = int(o['deger'], 16)
        # yazmaç soy-zinciri: hedefin geçmişteki ilk görünümüne doğru
        gecisler = []
        for i in range(len(satir) - 1, 0, -1):
            if satir[i][reg_i] == hedef and satir[i - 1][reg_i] != hedef:
                # bu satır hedefi ilk GÖSTERİYOR (pre-state) → üreten = satir[i-1].eip
                gecisler.append({'insn': satir[i][0], 'eip': hex(satir[i - 1][1]),
                                 'komut': coz(satir[i - 1][1]),
                                 'onceki': hex(satir[i - 1][reg_i])})
                if len(gecisler) >= 1:
                    break
        # parmak izi: pencerede V431 borusu eip'leri var mı
        parmak = [(hex(e), V431_BORU[e]) for (n, e, *_) in satir if e in V431_BORU]
        kayit = {'yuruyus': o['yuruyus'], 'deger': o['deger'],
                 'prod_insn': o['prod_insn'], 'gecis': gecisler,
                 'v431_boru_izleri': parmak[:12]}
        SONUC[f'{tip}_uretim'].append(kayit)
        print(f"\n{tip}-üretim @{o['prod_insn']:,} ({o['deger']}) [yürüyüş @{o['yuruyus']:,}]:")
        for g in gecisler:
            print(f"  geçiş: {g['komut']} @ {g['eip']} (önc. {g['onceki']})")
        print(f"  V431 boru izleri ({len(parmak)}): "
              + '; '.join(f'{e} {ad}' for e, ad in parmak[:8]))

json.dump(SONUC, open(f'{W}/v433_2e_boru_parizi.json', 'w'), indent=1)
print(f'\n→ v433_2e_boru_parizi.json ({time.time()-t0:.0f} sn)')
