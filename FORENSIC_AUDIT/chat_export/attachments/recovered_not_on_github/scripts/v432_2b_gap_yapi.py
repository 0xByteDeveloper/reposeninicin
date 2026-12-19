#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432-2b: GAP BANTLARI YAPISI — [EBP]/[EBP+4] çiftleri + M arkeolojisi.
1) v431u1 yazma dökümü: GAP-4 bandındaki 0x2f7b54/0x2f7b58 yazmaları.
2) v431u1 izinde GAP-4: M=0x0605aa20 tam-band tarama (ilk görünüm +
   üreten komut bağlamı — önceki 6 satır).
3) v432u1 izinde TÜM GAP bantları: her bandın [EBP]-çift yazmalarını bul,
   kelebek yasasını doğrula: NOT([EBP])^NOT([EBP+4]) == taban & 0xFFFFFF.
Çıktı: v432_2b_gap_yapi.json
"""
import gzip
import json

W = '/home/z/my-project/work/v393'
M = 0x0605aa20
EP = 0x0600962a
SONUC = {}

# ---- GAP bantları (commit_k, yürüyüş_{k+1}) — v432_1 JSON'dan ----
t = json.load(open(f'{W}/v432_1_b123_test.json'))
walks = t['iz']['yuruyusler']
commits = t['iz']['commitler']
# yürüyüş listesindeki her yürüyüş için önceki commit = bandın başı
bantlar = []
ci = 0
for w in walks:
    while ci < len(commits) and commits[ci][0] < w[0]:
        ci += 1
    onceki_commit = commits[ci - 1][0] if ci > 0 else 0
    bantlar.append({'yuruyus': w[0], 'taban': w[1], 'boyut': w[2],
                    'bas': onceki_commit, 'son': w[0]})
print(f"3) {len(bantlar)} GAP bandı:")
for b in bantlar:
    print(f"   GAP → yürüyüş @{b['yuruyus']:,}: band [{b['bas']:,}, {b['son']:,}) "
          f"· taban {b['taban']:#x} · boyut {b['boyut']:,}")

# ---- 1) v431u1 yazma dökümü: GAP-4 [EBP]-çift yazmaları ----
y = json.load(open(f'{W}/v431u1_son_yazma.json'))
G4 = (101_765_521, 101_805_015)
cift = [e for e in y if G4[0] <= e[0] <= G4[1] and e[1] in ('0x2f7b54', '0x2f7b58')]
print(f"\n1) v431u1 GAP-4 [EBP]-çift yazmaları: {len(cift)} adet")
for e in cift:
    print(f"   @{e[0]:,} [{e[1]}]={e[3]} (EIP {e[4]})")
SONUC['gap4_ebp_cift'] = cift

# ---- 2) GAP-4: M tam-band tarama ----
M_ilk = None
M_baglam = []
with gzip.open(f'{W}/v431u1_tamiz.txt.gz', 'rt') as f:
    satirlar = []
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        insn = int(p[0])
        if insn > G4[1]:
            break
        if insn >= G4[0]:
            satirlar.append((insn, int(p[1], 16),
                              (int(p[2], 16), int(p[3], 16), int(p[4], 16),
                               int(p[5], 16), int(p[6], 16), int(p[7], 16))))
        if len(satirlar) > 400_000:
            break
print(f"\n2) GAP-4 satır havuzu: {len(satirlar):,}")
# M ilk görünüm (herhangi yazmaçta)
for i, (insn, eip, regs) in enumerate(satirlar):
    if M in regs:
        M_ilk = i
        break
if M_ilk is not None:
    print(f"   M=0x0605aa20 ilk görünüm: satıra {M_ilk} @{satirlar[M_ilk][0]:,} "
          f"EIP {satirlar[M_ilk][1]:#x}")
    for j in range(max(0, M_ilk - 8), min(len(satirlar), M_ilk + 3)):
        insn, eip, r = satirlar[j]
        isaret = '>>>' if j == M_ilk else '   '
        print(f"   {isaret} @{insn:,} {eip:#010x} EAX={r[0]:#010x} EBX={r[1]:#010x} "
              f"ECX={r[2]:#010x} EDX={r[3]:#010x} ESI={r[4]:#010x} EDI={r[5]:#010x}")
    SONUC['m_ilk_gorunum'] = {'insn': satirlar[M_ilk][0], 'eip': hex(satirlar[M_ilk][1])}
    SONUC['m_baglam'] = [
        {'insn': s[0], 'eip': hex(s[1]),
         'EAX': hex(s[2][0]), 'EBX': hex(s[2][1]), 'ECX': hex(s[2][2]),
         'EDX': hex(s[2][3]), 'ESI': hex(s[2][4]), 'EDI': hex(s[2][5])}
        for s in satirlar[max(0, M_ilk - 8):M_ilk + 3]]
else:
    print('   M=0x0605aa20 GAP-4 izinde YOK (hiçbir yazmaçta görünmedi)')
    SONUC['m_ilk_gorunum'] = None

# ---- 3) v432u1 yazma dökümü: TÜM bantlar [EBP]-çiftleri + kelebek yasası ----
y32 = json.load(open(f'{W}/v432u1_son_yazma.json'))
kayitlar = []
M32 = 0xFFFFFFFF
for b in bantlar:
    if b['bas'] < 101_000_000:  # iz başlangıcından önceki commit — bant kısmi
        continue
    c = [e for e in y32 if b['bas'] <= e[0] <= b['son']
         and e[1] in ('0x2f7b54', '0x2f7b58')]
    ebp = next((e for e in c if e[1] == '0x2f7b54'), None)
    ebp4 = next((e for e in c if e[1] == '0x2f7b58'), None)
    if ebp and ebp4:
        v_ebp, v_ebp4 = int(ebp[3], 16), int(ebp4[3], 16)
        ongoru = ((~v_ebp) & M32) ^ ((~v_ebp4) & M32)
        taban = b['taban']
        fark = ongoru ^ (taban & 0xFFFFFF)
        kayit = {
            'yuruyus': b['yuruyus'], 'taban': hex(taban),
            'ebp_yazma': {'insn': ebp[0], 'deger': ebp[3], 'eip': ebp[4]},
            'ebp4_yazma': {'insn': ebp4[0], 'deger': ebp4[3], 'eip': ebp4[4]},
            'kelebek_ongoru': hex(ongoru), 'taban_alt24': hex(taban & 0xFFFFFF),
            'fark': hex(fark), 'uyum': fark == 0}
    else:
        kayit = {'yuruyus': b['yuruyus'], 'taban': hex(b['taban']),
                 'ebp_yazma': ebp if ebp else 'YOK',
                 'ebp4_yazma': ebp4 if ebp4 else 'YOK'}
    kayitlar.append(kayit)
    if 'uyum' in kayit:
        print(f"   yürüyüş @{b['yuruyus']:,}: [EBP]={kayit['ebp_yazma']['deger']} "
              f"@{kayit['ebp_yazma']['insn']:,} · [EBP+4]={kayit['ebp4_yazma']['deger']} "
              f"@{kayit['ebp4_yazma']['insn']:,} → kelebek {kayit['kelebek_ongoru']} "
              f"↔ taban&FFFFFF {kayit['taban_alt24']} → "
              f"{'✓' if kayit['uyum'] else '✗ fark ' + kayit['fark']}")
    else:
        print(f"   yürüyüş @{b['yuruyus']:,}: [EBP]-çift YOK — {kayit}")
SONUC['bant_ebp_ciftleri'] = kayitlar
json.dump(SONUC, open(f'{W}/v432_2b_gap_yapi.json', 'w'), indent=1)
print('→ v432_2b_gap_yapi.json')
