#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-2b: DEV BÖLGE b84 İÇ YAPI — İZ-TABANLI TAM DOĞRULAMA.
v425u1 iz parçaları (paa…pag, #40.5M-#97.6M) akıtılır:
  A) Y361 SEMANTİĞİ 1:1: her DONGU_A (0x10721d6d) satırında ECX zinciri
     doğrulanır: ECX' = (ECX>>8) ^ MASTER[(b^ECX)&0xff] — izdeki GERÇEK
     ECX ile bayt-bayt karşılaştırma (b84 ikinci yarısı + b85-b113 TAM).
  B) 16-talimat döngü yapısı: örnek pencerede EIP histogramı + imajdan
     tam döngü disassembly (capstone).
  C) COMMIT ÜRETİM MEKANİZMASI: b84 commit (#91.935.893) sonrası
     geçiş segmenti (#91.935.894-#91.975.387): EIP histogramı, ECX akışı,
     yazma günlüğünde commit değerinin yazıldığı adres (cur→nxt slotu).
  D) Yürüyüş-başı ECX init değerleri: sabit mi, zincirli mi (önceki
     commit'ten mi geliyor)?
  E) ffbc (0x105df782) geçiş içindeki yeri.
Çıktı: v426_2b_b84_derin.json + konsol özeti
"""
import gzip
import json
import struct
import time
from collections import Counter

import capstone

W = '/home/z/my-project/work/v393'
PARCA = '/home/z/my-project/work/v425_parcalar'
D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
COMMIT_EIP = 0x106141e9
FFBC_EIP = 0x105df782
t0 = time.time()

# ---- imaj eşlemesi (v425_1b oku() ile aynı) ----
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


# ---- MASTER CRC32 + T tablosu (Y361: T[i] = MASTER[i] ^ K) ----
MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)
K = 0x23824eda
T_img = list(struct.unpack('<256I', oku(0x1075d7e0, 1024)))
t_eslesme = sum(1 for i in range(256) if T_img[i] == (MASTER[i] ^ K))
print(f"A0) T tablosu (0x1075d7e0): {t_eslesme}/256 == MASTER^K "
      f"{'✓ Y361 DOĞRULANDI' if t_eslesme == 256 else '✗ FARK'}")

# ---- 16-talimat döngü disassembly ----
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
dongu_kod = []
va = DONGU_A
for _ in range(40):
    kod = oku(va, 16)
    insn = next(md.disasm(kod, va))
    dongu_kod.append((va, f'{insn.mnemonic} {insn.op_str}'.strip()))
    va += insn.size
    if insn.mnemonic.startswith('j') and '0x10721d6d' in insn.op_str:
        break
print('B0) DÖNGÜ KODU (0x10721d6d çevrimi):')
for a, s in dongu_kod[:18]:
    print(f'    {a:#x}: {s}')

# ---- akış değişkenleri ----
sonuc = {'T_tablo': f'{t_eslesme}/256', 'dongu_kod': [[hex(a), s] for a, s in dongu_kod]}
eslesme, uyusmazlik = 0, 0
ilk_uyusmazlik = None
prev = None                     # (insn, eax, ecx, edx)
bolge_baslari = []              # (insn, eax(taban), ecx(init), edx(boyut))
gecis_satirlar = []             # b84 commit → sonraki yürüyüş-başı
gecis_mod = False
COMMIT_B84 = 91_935_893
SONRAKI_YURUYUS = 91_975_387
ornek_pencere = None            # ilk 160K satır EIP histogramı
ornek_say = 0
satir = 0
son_eip = None
ffbc_gorsel = 0

import glob
import subprocess
parcalar = sorted(glob.glob(f'{PARCA}/v425u1_tamiz.pa?'))
print(f"iz parçaları: {[p.split('/')[-1] for p in parcalar]} (tek gzip akışı)")

# parçalar TEK gzip akışının bayt-dilimleri → cat | gunzip boru ile akıt
proc = subprocess.Popen(
    ['bash', '-c', 'cat ' + ' '.join(f'"{p}"' for p in parcalar)
     + ' | gunzip'],
    stdout=subprocess.PIPE, text=True, bufsize=1 << 20)
f = proc.stdout
aktif = True
while aktif:
    for line in f:
        alan = line.split()
        if len(alan) < 2 or not alan[0].isdigit():
            continue
        satir += 1
        insn = int(alan[0])
        eip = int(alan[1], 16)
        # ---- B) örnek pencere EIP histogramı ----
        if satir <= 160_000:
            ornek_say += 1
            if ornek_pencere is None:
                ornek_pencere = Counter()
            ornek_pencere[eip] += 1
        # ---- C) geçiş segmenti ----
        if COMMIT_B84 < insn <= SONRAKI_YURUYUS:
            if len(alan) >= 6:
                gecis_satirlar.append((insn, eip, int(alan[2], 16),
                                       int(alan[4], 16)))
            if son_eip == FFBC_EIP:
                ffbc_gorsel = insn - 1
        # ---- A) DONGU_A zincir doğrulaması ----
        if eip == DONGU_A and len(alan) >= 6:
            eax, ecx, edx = (int(alan[2], 16), int(alan[4], 16),
                             int(alan[5], 16))
            if prev is not None and eax == prev[1] + 1 and edx == prev[3] - 1:
                b_ = oku(prev[1], 1)[0]
                beklenen = ((prev[2] >> 8) ^ MASTER[(b_ ^ prev[2]) & 0xff]) & M32
                if ecx == beklenen:
                    eslesme += 1
                else:
                    uyusmazlik += 1
                    if ilk_uyusmazlik is None:
                        ilk_uyusmazlik = {'insn': insn, 'eax': hex(eax),
                                          'ecx_iz': hex(ecx),
                                          'ecx_beklenen': hex(beklenen),
                                          'bayt': b_}
            else:
                bolge_baslari.append((insn, eax, ecx, edx))
            prev = (insn, eax, ecx, edx)
        son_eip = eip
        if insn > 97_600_000:
            aktif = False
            break
    else:
        break
proc.terminate()

print(f"\nA) Y361 1:1 ZİNCİR: {eslesme:,} adım eşleşti · {uyusmazlik} uyumsuz"
      f"{' ✓ TAM' if uyusmazlik == 0 else ' ✗ ' + str(ilk_uyusmazlik)}")
print(f"   iz: {satir:,} satır · bölge-başı: {len(bolge_baslari)}")
sonuc['y361_zincir'] = {'eslesme': eslesme, 'uyusmazlik': uyusmazlik,
                        'ilk_uyusmazlik': ilk_uyusmazlik,
                        'iz_satir': satir}

# ---- B) özet: 16-EIP yapısı ----
if ornek_pencere:
    ep = ornek_pencere.most_common(20)
    print(f"B) örnek pencere ({ornek_say:,} satır): {len(ep)} benzersiz EIP "
          f"(ilk 8: {[(hex(a), c) for a, c in ep[:8]]})")
    sonuc['dongu_16_eip'] = {'pencere_satir': ornek_say,
                             'benzersiz': len(ornek_pencere),
                             'en_cok': [(hex(a), c) for a, c in ep[:18]]}

# ---- D) bölge-başı init değerleri ----
initler = Counter(ecx for _, _, ecx, _ in bolge_baslari)
print(f"D) bölge-başı ECX init dağılımı: "
      f"{[(hex(v), c) for v, c in initler.most_common(5)]}")
sonuc['bolge_basi'] = {
    'sayi': len(bolge_baslari),
    'ecx_init_dagilimi': {hex(v): c for v, c in initler.most_common(6)},
    'liste': [{'insn': i, 'taban': hex(a), 'ecx_init': hex(c), 'boyut': s}
              for i, a, c, s in bolge_baslari]}

# ---- C) geçiş segmenti analizi ----
if gecis_satirlar:
    g_eip = Counter(e for _, e, _, _ in gecis_satirlar)
    print(f"C) GEÇİŞ SEGMENTİ: {len(gecis_satirlar):,} satır "
          f"(#{gecis_satirlar[0][0]:,}-#{gecis_satirlar[-1][0]:,}) · "
          f"{len(g_eip)} benzersiz EIP")
    print(f"   en çok 10 EIP: {[(hex(a), c) for a, c in g_eip.most_common(10)]}")
    print(f"   ffbc (#91.936.004) geçiş içinde: {ffbc_gorsel == 91_936_004}")
    # ECX akışı: commit değerinden sonraki bölge initine
    ecx_ilk = gecis_satirlar[0][3]
    ecx_son = gecis_satirlar[-1][3]
    sonuc['gecis'] = {
        'satir': len(gecis_satirlar), 'benzersiz_eip': len(g_eip),
        'en_cok_eip': [(hex(a), c) for a, c in g_eip.most_common(12)],
        'ffbc_icinde': ffbc_gorsel == 91_936_004,
        'ecx_giris': hex(ecx_ilk), 'ecx_cikis': hex(ecx_son)}
    # geçişteki EIP'lerin imaj talimatları (ilk 8)
    gkod = []
    for a, _ in g_eip.most_common(8):
        try:
            i1 = next(md.disasm(oku(a, 16), a))
            gkod.append([hex(a), f'{i1.mnemonic} {i1.op_str}'.strip()])
        except StopIteration:
            gkod.append([hex(a), None])
    sonuc['gecis']['kod'] = gkod
    print('   geçiş kodu (en sık 8):')
    for a, s in gkod:
        print(f'    {a}: {s}')

# ---- commit hedefi: yazma günlüğünde b84 crc değeri ----
B84_CRC = 949931272
yy = json.load(open(f'{W}/v425u1_son_yazma.json'))
adaylar = [e for e in yy if COMMIT_B84 - 50 <= e[0] <= COMMIT_B84 + 300
           and int(e[3], 16) == B84_CRC]
print(f"\nCOMMIT YAZISI: b84 crc ({B84_CRC:#x}) commit sonrası "
      f"{len(adaylar)} yazmada geçiyor:")
for e in adaylar[:6]:
    print(f'    #{e[0]:,} [{e[1]}] ← {e[3]} (yazan {e[4]})')
sonuc['commit_yazisi'] = [{'insn': e[0], 'adres': e[1], 'deger': e[3],
                           'yazan': e[4]} for e in adaylar[:6]]

json.dump(sonuc, open(f'{W}/v426_2b_b84_derin.json', 'w'), indent=1)
print(f'\n→ v426_2b_b84_derin.json ({time.time()-t0:.0f} sn)')
