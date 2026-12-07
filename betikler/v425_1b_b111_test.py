#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V425-1b: b111 ÖNGÖRÜ TESTİ + SATIR/h.insn BOŞLUK ÇÖZÜMLEYİCİ.
v425u1 koşusu (bütçe 97.6M, iz #40.5M'den) bittiğinde çalışır.

Kanıt katmanları:
  A. ÇAPALAR: v425u1 TAM yazma/okuma/rdtsc/keylog günlükleri ↔ v424u1
     önekleri birebir (yazma 210.031 / okuma 201.772 / rdtsc 30 /
     keylog ≤97.1M kesiti).
  B. İZ TARAMA #40.5M-#97.6M: commit (cur 0x106141e9 → nxt ECX), ffbc
     (0x105df782), yürüyüş-başı (0x10721d6d, ≥1.000 sessizlik).
  C. BOŞLUK ÇÖZÜMLEME: ardışık satır h.insn deltaları — ilk sıçrama
     (başlangıç noktası), sıçrama boyutu dağılımı, sürüklenme eğrisi
     (satır-indeksi ↔ h.insn — gizli talimat dağılımının birinci-tür izi).
  D. b101-b110: iz commitleri ↔ v424_1b tablosu (10/10 sıfır-fark çapa).
  E. b111 TESTİ: yürüyüş-başı @#96.621.769 (taban 0x10ba5fbf, 44.553)
     sonrası ilk commit ↔ öngörü @#97.338.939 / crc 0x87dc6c02 — sıfır
     fark beklenir (b29/b66/b101 geleneği).
  F. b112 KEŞFİ: b111 commit'i sonrası yürüyüş-başı → taban/boyut →
     statik crc → V426 öngörüsü (yürüyüş-hızı yasası).
"""
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v425u1_tamiz.txt'
TRACE_FROM = 40_500_000
M32 = 0xFFFFFFFF

COMMIT_CRC_EIP = 0x106141e9
COMMIT_FFBC_EIP = 0x105df782
DONGU_A = 0x10721d6d

t0 = time.time()
SONUC = {}

# ---- A) çapalar ----
try:
    y25 = json.load(open(f'{W}/v425u1_son_yazma.json'))
    y24 = json.load(open(f'{W}/v424u1_son_yazma.json'))
    o25 = json.load(open(f'{W}/v425u1_son_okuma.json'))
    o24 = json.load(open(f'{W}/v424u1_son_okuma.json'))
    r25 = json.load(open(f'{W}/v425u1_rdtsc.json'))
    r24 = json.load(open(f'{W}/v424u1_rdtsc.json'))
    k25 = json.load(open(f'{W}/v425u1_keylog.json'))
    k24 = json.load(open(f'{W}/v424u1_keylog.json'))
    k24_kesit = [e for e in k24 if e[0] <= 97_100_000]
    SONUC['capalar'] = {
        'yazma': {'yeni': len(y25), 'onceki': len(y24),
                  'birebir': y24 == y25[:len(y24)]},
        'okuma': {'yeni': len(o25), 'onceki': len(o24),
                  'birebir': o24 == o25[:len(o24)]},
        'rdtsc': {'yeni': len(r25), 'onceki': len(r24),
                  'birebir': r24 == r25[:len(r24)]},
        'keylog': {'yeni': len(k25), 'onceki_kesit': len(k24_kesit),
                   'birebir': k24_kesit == k25[:len(k24_kesit)]}}
    print('A) çapalar:', json.dumps({k: v['birebir'] for k, v in SONUC['capalar'].items()}))
except FileNotFoundError as e:
    print('A) çapa dosyası eksik:', e)
    SONUC['capalar'] = {'hata': str(e)}

# ---- B+C) tek geçiş: tarama + boşluk çözümleme ----
commitler, ffbc, yuruyus = [], [], []
son_dongu_a = None
son_eip = None
satir = 0
ilk_sicrama = None          # (satir, h.insn, delta, onceki_eip, yeni_eip)
delta_dagilimi = Counter()
suruklenme = []             # (satir, h.insn) örnekleri — her 200k satırda
gizli_toplam = 0
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 2:
            continue
        satir += 1
        insn = int(p[0])
        eip = int(p[1], 16)
        # --- boşluk çözümleme: önceki satırın h.insn ile delta ---
        if satir > 1:
            delta = insn - onceki_insn
            if delta != 1:
                if delta > 1:
                    delta_dagilimi[delta] += 1
                    gizli_toplam += delta - 1
                    if ilk_sicrama is None:
                        ilk_sicrama = {'satir': satir, 'insn': insn,
                                       'delta': delta,
                                       'onceki_insn': onceki_insn,
                                       'onceki_eip': hex(onceki_eip),
                                       'eip': hex(eip),
                                       'onceki_eax': hex(onceki_regs[0]) if onceki_regs else None}
                elif delta < 1:
                    delta_dagilimi[delta] += 1
        onceki_insn = insn
        onceki_eip = eip
        onceki_regs = p[2:6] if len(p) >= 6 else None
        if satir % 200_000 == 0:
            suruklenme.append((satir, insn))
        # --- olay taraması (v424_1b ile aynı) ---
        if len(p) == 10:
            if son_eip == COMMIT_CRC_EIP:
                commitler.append((insn - 1, int(p[4], 16)))
            elif son_eip == COMMIT_FFBC_EIP:
                ffbc.append(insn - 1)
            if eip == DONGU_A:
                if son_dongu_a is None or (insn - 1) - son_dongu_a > 1_000:
                    yuruyus.append((insn, int(p[2], 16), int(p[5], 16)))
                son_dongu_a = insn - 1
        son_eip = eip
SONUC['iz'] = {'satir': satir, 'commit': len(commitler), 'ffbc': len(ffbc),
               'yuruyus_basi': len(yuruyus),
               'commit_listesi': commitler, 'ffbc_listesi': ffbc,
               'yuruyus_listesi': yuruyus}
print(f"B) tarama: {satir:,} satır · {len(commitler)} commit · {len(ffbc)} ffbc · "
      f"{len(yuruyus)} yürüyüş-başı")

SONUC['bosluk'] = {
    'ilk_satirdan_bu_yana_gizli': gizli_toplam,
    'ilk_sicrama': ilk_sicrama,
    'delta_dagilimi_ilk20': dict(sorted(delta_dagilimi.items(),
                                        key=lambda kv: -kv[1])[:20]),
    'benzersiz_delta': len(delta_dagilimi),
    'suruklenme_egrisi': suruklenme}
if ilk_sicrama:
    print(f"C) boşluk: ilk sıçrama satır {ilk_sicrama['satir']:,} @#"
          f"{ilk_sicrama['insn']:,} (delta {ilk_sicrama['delta']}, "
          f"önceki EIP {ilk_sicrama['onceki_eip']}) · pencere-içi gizli "
          f"{gizli_toplam:,} · benzersiz delta {len(delta_dagilimi)}")
else:
    print(f"C) boşluk: SIRÇA YOK — iz #40.5M'den itibaren 1:1! "
          f"(delta≠1 sayısı: {sum(delta_dagilimi.values())})")

# ---- D) b101-b110 çapaları ----
t424 = json.load(open(f'{W}/v424_1b_zemin_testi.json'))
beklenen = [(c[0], c[1]) for c in t424['iz']['commit_listesi'][-10:]]  # b101-b110
iz_kesit = []
for c in commitler:
    if beklenen[0][0] - 5_000_000 < c[0] <= beklenen[-1][0] + 100:
        iz_kesit.append(c)
# hizalama: b101-b110 = izde beklenen[0]'dan başlayan 10 commit
eslesen = 0
for i, bek in enumerate(beklenen):
    if i < len(iz_kesit) and iz_kesit[i] == bek:
        eslesen += 1
SONUC['b101_b110_capa'] = {'beklenen': 10, 'izden_eslesen': eslesen,
                           'tam_birebir': iz_kesit[:10] == beklenen}
print(f"D) b101-b110 çapası: {eslesen}/10 "
      f"{'TÜMÜ EŞLEŞTİ' if iz_kesit[:10] == beklenen else 'FARK: ' + str(iz_kesit[:3])}")

# ---- E) b111 TESTİ ----
ongoru = json.load(open(f'{W}/v424_1d_b111_ongoru.json'))['b111']
b111_bas = ongoru['yuruyus_basi_insn']
ong_insn = ongoru['ongoru_commit_insn']
ong_crc = int(ongoru['ongoru_crc'], 16)
# b111 yürüyüş-başı izde: (insn ≈ b111_bas, taban, boyut)
y111 = [y for y in yuruyus if abs(y[0] - b111_bas) < 200_000 and
        y[2] == ongoru['boyut']]
# b111 commit: b111_bas sonrası İLK commit
adaylar = [c for c in commitler if c[0] > b111_bas]
if adaylar:
    gercek_insn, gercek_crc = adaylar[0]
    fark_insn = gercek_insn - ong_insn
    fark_crc = (gercek_crc - ong_crc) & M32
    oran = (gercek_insn - (y111[0][0] if y111 else b111_bas)) / ongoru['boyut']
    SONUC['b111_testi'] = {
        'ongoru': {'insn': ong_insn, 'crc': hex(ong_crc)},
        'gercek': {'insn': gercek_insn, 'crc': hex(gercek_crc)},
        'fark_insn': fark_insn, 'fark_crc': fark_crc,
        'sifir_fark': fark_insn == 0 and fark_crc == 0,
        'yuruyus_basi_iz': y111[0] if y111 else None,
        'gercek_yuruyus_orani': round(oran, 4),
        'hüküm': 'TAM İSABET (b29/b66/b101 geleneği sürüyor)' if
                 (fark_insn == 0 and fark_crc == 0) else
                 f'fark: insn {fark_insn:+d} · crc {fark_crc:#x}'}
    print(f"E) b111 TESTİ: öngörü @#{ong_insn:,} crc {ong_crc:#010x} ↔ gerçek "
          f"@#{gercek_insn:,} crc {gercek_crc:#010x} → "
          f"{'SIFIR FARK ✓' if SONUC['b111_testi']['sifir_fark'] else 'FARK: ' + str(fark_insn) + ' / ' + hex(fark_crc)}"
          f" · yürüyüş oranı {oran:.3f}")
else:
    print("E) b111 commiti bulunamadi - butce/iz sorunu")
    SONUC['b111_testi'] = {'hata': 'commit yok'}

# ---- F) b112 keşfi ----
if adaylar:
    b111_commit_insn = adaylar[0][0]
    y112 = [y for y in yuruyus if y[0] > b111_commit_insn]
    if y112:
        _, taban, boyut = y112[0]
        D = open('/home/z/my-project/work/binaries/'
                 'metin2-mobware-v3.UNPACKED.dll', 'rb').read()
        pe = struct.unpack_from('<I', D, 0x3c)[0]
        nsec = struct.unpack_from('<H', D, pe + 6)[0]
        opt = struct.unpack_from('<H', D, pe + 20)[0]
        BOL = []
        for i in range(nsec):
            o = pe + 24 + opt + i * 40
            vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
            BOL.append((va, vsz, rsz, rp))
        ILK = min(b[0] for b in BOL)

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

        MASTER = []
        for i in range(256):
            c = i
            for _ in range(8):
                c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
            MASTER.append(c)

        def crc_aile(data):
            s = 0
            for b in data:
                s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
            return (s ^ 0xFFFFFFFF) & M32

        statik = crc_aile(oku(taban, boyut))
        # yürüyüş hızı: son 4 bölge (b108-b111) gerçek oranları
        son4 = []
        cl_tam = [(c[0], c[1]) for c in commitler]
        for k in range(max(1, len(cl_tam) - 4), len(cl_tam)):
            onceki = cl_tam[k - 1][0]
            ci = cl_tam[k][0]
            ys = [y for y in yuruyus if onceki < y[0] <= ci]
            if ys:
                son4.append((ci - ys[0][0]) / ys[0][2])
        oran = sum(son4) / len(son4) if son4 else 16.1
        SONUC['b112_keşfi'] = {
            'yuruyus_basi_insn': y112[0][0], 'taban': hex(taban),
            'boyut': boyut, 'statik_crc': hex(statik),
            'ongoru_commit_insn': int(y112[0][0] + oran * boyut),
            'yuruyus_orani_taban': round(oran, 4),
            'not': 'V426 testi — öz-checksum yasası (b1-b111) uygulanırsa'}
        print(f"F) b112 KEŞFİ: yürüyüş-başı @#{y112[0][0]:,} taban {hex(taban)} "
              f"boyut {boyut:,} · statik crc {statik:#010x} · "
              f"commit öngörüsü @#{int(y112[0][0] + oran * boyut):,}")
    else:
        print('F) b112 yürüyüş-başı pencerede yok (bütçe erken bitti)')
        SONUC['b112_keşfi'] = {'not': 'yürüyüş-başı yok'}

# öz-checksum yasası uzantısı
SONUC['oz_checksum_yasasi'] = {
    'b1_b110': '110/110 (V424, Y354)',
    'b111': SONUC.get('b111_testi', {}).get('sifir_fark'),
    'b112_ongorusu': SONUC.get('b112_keşfi', {}).get('statik_crc')}

json.dump(SONUC, open(f'{W}/v425_1b_b111_test.json', 'w'), indent=1)
print(f'→ v425_1b_b111_test.json ({time.time()-t0:.0f} sn)')
