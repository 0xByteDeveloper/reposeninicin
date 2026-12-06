#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V416-3a: MAKİNE BÖLGE-FAZI PARAM ÜRETİM ZİNCİRİ (geriye-dilim).

Kaynak: v415t1_tamiz.txt (mikro koşu tam iz 1M) + v415t1 olay halkaları.

Bilinen: bölge-1 paramları yürütme fazında #551k-556k'da iki-yuvalı yığın
makinesi ([ebp]/[ebp+4]; ops: and/not/add @0x1059f3f3/0x106db46f/0x105da885)
tarafından üretilir. boyut=0x4559=~(0xa08f1a82)&~(0x5f70a024) (el ile doğrulandı).

Amaç: her paramın girdi değerlerinin İZDEKİ ilk görünümünü bul → üretim
talimatı + girdi → zincir tablo-kaynağına veya init değerine in.
Çıktı: v416_3a_param_zinciri.json
"""
import json

W = '/home/z/my-project/work/v393'

# iz yükle (tam 1M)
iz = {}
with open(f'{W}/v415t1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            iz[n] = [int(x, 16) for x in p[1:10]]
print(f'iz: {len(iz):,} satır')
KOL = ['eip', 'eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp']

# okuma olayları (yığın/imaj fark etmeksizin değer kaynağı olarak)
oku = {}
for r in json.load(open(f'{W}/v415t1_olay_okuma.json')):
    oku.setdefault(int(r[2], 16), []).append((r[0], int(r[1], 16), int(r[3], 16)))
print('okuma olayı indeksli değer:', len(oku))


def ilk_gorunum(deger, lo=0, hi=None, esik=None):
    """Değerin izdeki (lo,hi) aralığında hangi yazmaçta ilk göründüğü."""
    hi = hi or len(iz)
    for n in sorted(iz):
        if n < lo:
            continue
        if n >= hi:
            break
        r = iz[n]
        for i in range(1, 9):
            if r[i] == deger:
                onceki = iz.get(n - 1)
                # yazan talimat = n-1 (iz satırı n, talimat öncesi durum)
                return dict(insn=n, kol=KOL[i], eip=hex(r[0]),
                            yazar_eip=hex(onceki[0]) if onceki else None,
                            yazar_insn=n - 1 if onceki else None)
    return None


# ---- bölge-1 param üretim girdileri (izden el ile çıkarıldı) ----
hedef = {
    'boyut_0x4559': {
        'param': 0x4559, 'uretim': '#551,260 @0x1059f405 and ecx,eax',
        'girdiler': [0xa08f1a82, 0x5f70a024],
        'uretim_insn': 551260,
    },
    'crc_0xba42e463': {
        'param': 0xba42e463, 'uretim': '#552,959 @0x106db47f (mov [ebp+4],ecx)',
        'girdiler': [],  # aşağıda izden çıkarılacak
        'uretim_insn': 552959,
    },
    'bas_0x105d9984': {
        'param': 0x105d9984, 'uretim': '#556,432 @0x105da89a (mov [ebp+4],ecx)',
        'girdiler': [], 'uretim_insn': 556432,
    },
}

# crc ve bas üretim sitelerindeki girdiler (and/add öncesi yazmaçlar)
for ad in ('crc_0xba42e463', 'bas_0x105d9984'):
    u = hedef[ad]['uretim_insn']
    # üretim talimatı: satır u'daki eip'in ÖNCEKİSİ (u-1 yazar) — and/add
    # ecx,eax / add ecx,edx → girdiler: satır u-1'deki ecx ve eax/edx
    r0 = iz[u - 1]  # yazar talimat öncesi durum (girdiler burada)
    r1 = iz[u]      # yazar sonrası
    hedef[ad]['girdiler'] = [r0[3], r0[1] if ad.startswith('crc') else r0[4]]
    print(f"{ad}: yazar 0x{r1[0]:08x} · girdiler: "
          f"ecx=0x{r0[3]:08x} {'eax' if ad.startswith('crc') else 'edx'}"
          f"=0x{r0[1] if ad.startswith('crc') else r0[4]:08x} → sonuç 0x{r1[3]:08x}")

# ---- her girdinin geriye ilk görünümü ----
sonuc = {}
for ad, h in hedef.items():
    sonuc[ad] = {'param': hex(h['param']), 'uretim': h['uretim'],
                 'girdi_zinciri': []}
    for g in h['girdiler']:
        k = ilk_gorunum(g, lo=0, hi=h['uretim_insn'])
        # okuma olayında da ara (yazmaçta hiç görünmeden bellekten gelmiş olabilir)
        k_oku = oku.get(g, [])
        sonuc[ad]['girdi_zinciri'].append({
            'deger': hex(g),
            'izde_ilk': k,
            'oku_olay_say': len(k_oku),
            'oku_ilk': (k_oku[0][0], hex(k_oku[0][1]), hex(k_oku[0][2]))
            if k_oku else None,
        })
        print(f"{ad} girdi 0x{g:08x}: izde_ilk={k} · okuma olayı {len(k_oku)}")

json.dump(sonuc, open(f'{W}/v416_3a_param_zinciri.json', 'w'), indent=1)
print('→ v416_3a_param_zinciri.json')
