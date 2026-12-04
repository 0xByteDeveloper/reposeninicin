#!/usr/bin/env python3
"""V402-1c: SON İTERASYONUN 64 XOR'UNUN TAM TABLOSU + OPERAND KAYNAK SINIFLANDIRMASI.

keylog (her EBX değişimi: yeni_EBX, ESI, EBP) + ring (talimat izi) + img2 (okumalar)
+ imgfull (imaj değerleri) birleştirilir. Her xor için:
  - operand = EBX_eski ⊕ EBX_yeni (keylog ardışık kayıtlardan)
  - dispatch hedefi = EBP + operand (add ebp,REG; jmp ebp epilogu)
  - kaynak sınıfı: DWORD-adımı (e=rol2(v⊕EBX)+1, imaj dword'u) / BAYT-adımı /
    SABİT (imajdan gelmiyor) — imajda ara + img2 okumasıyla eşleştir
Çıktı: work/v380/v402_soniter_tablo.json
"""
import json, re

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
BAS = 0x10000000

def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x & M32

def bayt_cl(b, bl):
    cl = (b ^ bl) & 0xFF
    cl = rol(cl, 1) & 0xFF
    cl = (cl + 1) & 0xFF
    cl = (~cl) & 0xFF
    cl = (cl - 1) & 0xFF
    cl = rol(cl, 1) & 0xFF
    return cl

# veriler
iz = []
for line in open(f'{WORK}/v378/v399b_olay_ring.txt'):
    m = re.match(r'^#(\d+) 0x([0-9a-f]+): (.*)$', line.strip())
    if m:
        iz.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))
iz_dict = {t[0]: (t[1], t[2]) for t in iz}

kl = json.load(open(f'{WORK}/v378/v401e_keylog.json'))
img2 = json.load(open(f'{WORK}/v378/v401e_img2_okuma.json'))
img = open(f'{WORK}/v378/v401a_imgfull_500000.bin', 'rb').read()

def memval(addr, size):
    o = addr - BAS
    return int.from_bytes(img[o:o+size], 'little')

# değer-sözlüğü: 4-bayt değer → ilk ofset (tek geçiş)
print("imaj değer-sözlüğü kuruluyor...", flush=True)
IMG_DICT = {}
for off in range(0, len(img) - 4):
    v = int.from_bytes(img[off:off+4], 'little')
    if v not in IMG_DICT:
        IMG_DICT[v] = off
print(f"  {len(IMG_DICT):,} tekil dword", flush=True)

# son iterasyon penceresi (A6 xor #128,064,781 sonrası → A7 dispatch #128,066,658)
LO, HI = 128064782, 128066659
klw = sorted([r for r in kl if LO - 5 <= r[0] <= HI], key=lambda r: r[0])
# başlangıç EBX'i: A6 sonrası (keylog'ta A6 yazını içeren kayıt)
a6 = [r for r in kl if abs(r[0] - 128064782) <= 3]
print(f"A6 çevresi keylog: {[(r[0], hex(r[2])) for r in a6]}")

# EBX yörüngesi: keylog kayıtları pencerede — her kayıt (insn, yazan, yeni_EBX, ESI, EBP)
print(f"pencere keylog kaydı: {len(klw)}")
onceki_ebx = None
tablo = []
for i, r in enumerate(klw):
    insn, yazan, yeni_ebx, esi, ebp = r
    if onceki_ebx is None:
        onceki_ebx = yeni_ebx
        continue
    operand = (onceki_ebx ^ yeni_ebx) & M32
    eip, txt = iz_dict.get(insn - 1, (0, '?'))  # yazan talimat = insn-1'de
    hedef = (ebp + operand) & M32  # EBP keylog anındaki (yazan talimat sonrası)
    # EBP keylog kaydındaki değer = yazan talimat SONRASI (add ebp henüz olmadan?
    # keylog 'kl_prev' mantığı: değişim SONRAKİ talimatta görünür → kayıttaki
    # EBP = xor talimatı anındaki EBP (add ebp öncesi) → hedef = EBP + operand ✓
    tablo.append({'i': len(tablo), 'insn': insn, 'yazan': hex(yazan), 'talimat': txt,
                  'ebx_once': hex(onceki_ebx), 'operand': hex(operand),
                  'ebx_sonra': hex(yeni_ebx), 'esi': hex(esi), 'ebp': hex(ebp),
                  'hedef': hex(hedef)})
    onceki_ebx = yeni_ebx

print(f"xor tablosu: {len(tablo)} kayıt\n")

# ---- sınıflandırma ----
print("== SINIFLANDIRMA ==")
for t in tablo:
    op = int(t['operand'], 16)
    ebx_once = int(t['ebx_once'], 16)
    sinif = '?'
    kaynak = ''
    # (a) DWORD adımı: e = rol2(v ⊕ EBX)+1 — img2'de yakın okuma var mı?
    adaylar = [r for r in img2 if abs(r[0] - t['insn']) <= 40 and r[2] == 4]
    for r in adaylar:
        v = memval(int(r[1], 16), 4)
        e = (rol((v ^ ebx_once) & M32, 2) + 1) & M32
        if e == op:
            sinif = 'DWORD'
            kaynak = f"[{r[1]}]={v:08x}"
            break
    if sinif == '?':
        # (b) BAYT adımı: bl ^= cl(b, bl) — operand'ın üst 3 baytı 0 olmalı
        if op >> 8 == 0:
            adaylar_b = [r for r in img2 if abs(r[0] - t['insn']) <= 40 and r[2] == 1]
            for r in adaylar_b:
                b = memval(int(r[1], 16), 1)
                bl = ebx_once & 0xFF
                cl = bayt_cl(b, bl)
                if (bl ^ cl) == (int(t['ebx_sonra'], 16) & 0xFF):
                    sinif = 'BAYT'
                    kaynak = f"[{r[1]}]=0x{b:02x}"
                    break
    if sinif == '?':
        # (c) SABİT / başka: operand'ı doğrudan imajda ara (değer-sözlüğü ile O(1))
        if op in IMG_DICT:
            sinif = 'SABİT-İMAJ'
            kaynak = f"img@0x{BAS+IMG_DICT[op]:08x}"
        else:
            sinif = 'HESAP'
    t['sinif'] = sinif
    t['kaynak'] = kaynak
    print(f"  {t['i']:2d}. #{t['insn']:,} {t['yazan']} {t['talimat'][:28]:28s} "
          f"op={t['operand']} {sinif:10s} {kaynak} hedef={t['hedef']}")

# sınıf sayımları
from collections import Counter
c = Counter(t['sinif'] for t in tablo)
print("\nSINIF SAYIMI:", dict(c))
json.dump(tablo, open(f'{WORK}/v380/v402_soniter_tablo.json', 'w'), indent=1)
print("→ work/v380/v402_soniter_tablo.json")
