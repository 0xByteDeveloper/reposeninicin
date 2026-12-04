#!/usr/bin/env python3
"""V402-1/2: SLOT-YÜRÜYÜŞÜ TAM TRANSFER CEBİRİ + ÖN-ÇÖZME ZİNCİRİ REKONSTRÜKSİYONU.

Veri kaynakları (v401e koşusu — MOB, deterministik):
  - EIPS 0x106abd42 ateşlemeleri: (insn, EAX=e_i, EBX_adım-öncesi, ESI=slot, EBP)
  - img2 halkası (filtresiz, eip'li): zincir bölgesi okumaları (bayt + dword)
  - keylog [127.9M,128.2M]: EBX değişimleri (yazan EIP ile)
  - imgfull_500000.bin: imaj değeri (imaj hiç değişmiyor — v401a kanıtı)

Formüller (v399b ring + v401 keylog'dan):
  BAYT adımı:  cl = rol1(dec(not(inc(rol1(b ⊕ bl)))))   →  bl ^= cl
             (talimatlar: xor cl,bl; rol cl,1; inc cl; not cl; dec cl; rol cl,1; xor bl,cl)
  DWORD adımı: e = not(dec(not(rol2(v ⊕ EBX)))) = rol2(v ⊕ EBX) + 1
             → EBX ^= e;  EBP += e;  push ebp; ret  (dispatch)
Çıktı: work/v380/v402_zincir_tablo.json + doğrulama raporu
"""
import json, struct

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
BAS = 0x10000000

def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x & M32

def bayt_adimi(b, bl):
    """cl = rol1(dec(not(inc(rol1(b ⊕ bl))))); return (cl, yeni_bl)"""
    cl = (b ^ bl) & 0xFF
    cl = rol(cl, 1) & 0xFF
    cl = (cl + 1) & 0xFF
    cl = (~cl) & 0xFF
    cl = (cl - 1) & 0xFF
    cl = rol(cl, 1) & 0xFF
    return cl, (bl ^ cl) & 0xFF

def dword_adimi(v, ebx):
    """e = rol2(v ⊕ EBX) + 1; return (e, yeni_EBX)"""
    e = (rol((v ^ ebx) & M32, 2) + 1) & M32
    return e, (ebx ^ e) & M32

R = []
def P(s):
    print(s, flush=True)
    R.append(s)

# ---- veri yükle ----
eips = json.load(open(f'{WORK}/v378/v401e_eips_log.json'))
img2 = json.load(open(f'{WORK}/v378/v401e_img2_okuma.json'))
kl   = json.load(open(f'{WORK}/v378/v401e_keylog.json'))
img  = open(f'{WORK}/v378/v401a_imgfull_500000.bin', 'rb').read()

def memval(addr, size):
    o = addr - BAS
    return int.from_bytes(img[o:o+size], 'little')

# ---- 1) EIPS: anahtar-zinciri ateşlemeleri (#35-41) ----
ates = [r for r in eips if r[1] == 0x106abd42]
P(f"== EIPS 0x106abd42 ateşlemeleri: {len(ates)} (kümeler: 120.5M×2, 120.8M×8, 121.3M×7, "
  f"121.9M×7, 122.9M×4, 123.0M×4(TEKRAR), 123.2M×2, 128.05M×7 ==")
anahtar_ates = [r for r in ates if r[0] >= 128050000]
P(f"anahtar-zinciri ateşlemeleri (#128.05M+): {len(anahtar_ates)}")
for i, r in enumerate(anahtar_ates):
    v = memval(r[6], 4)
    e_hesap, ebx_sonra = dword_adimi(v, r[3])
    ok_e = '✓' if e_hesap == r[2] else '✗✗✗'
    P(f"  A{i+1}: #{r[0]:,} [0x{r[6]:08x}]={v:08x} EBX={r[3]:08x} "
      f"e(EAX)={r[2]:08x} hesap={e_hesap:08x} {ok_e} → EBX'={ebx_sonra:08x}")

# ---- 2) keylog: penceredeki EBX değişimleri ----
W_LO, W_HI = 128050000, 128070000
klw = [r for r in kl if W_LO <= r[0] <= W_HI]
P(f"\n== keylog penceresi [{W_LO:,},{W_HI:,}]: {len(klw)} EBX değişimi ==")
# keylog kaydı: (insn, yazan_EIP, yeni_EBX, ESI, EBP)
from collections import Counter
yazan = Counter(hex(r[1]) for r in klw)
P("yazan EIP'ler (ilk 12): " + ", ".join(f"{k}×{v}" for k, v in yazan.most_common(12)))

# ---- 3) img2: zincir bölgesi okumaları ----
BOLGE_LO, BOLGE_HI = 0x10615b00, 0x10616000
img2w = [r for r in img2 if W_LO <= r[0] <= W_HI and BOLGE_LO <= int(r[1], 16) < BOLGE_HI]
P(f"\n== img2 zincir-bölgesi okumaları: {len(img2w)} ==")

# ---- 4) birleşik adım tablosu (anahtar-zinciri) ----
# EIPS ateşlemeleri dword adımları işaretler; keylog byte adımlarını (0x106b67a4) ve
# diğer yazıcıları gösterir. Birleşik zaman çizelgesi kur:
zaman = []
for r in anahtar_ates:
    zaman.append({'insn': r[0], 'tip': 'DWORD-EIPS', 'eax': r[2], 'ebx_once': r[3],
                  'slot': r[6], 'ebp': r[8], 'edi': r[7], 'ecx': r[4], 'edx': r[5]})
for r in klw:
    zaman.append({'insn': r[0], 'tip': 'KEYLOG', 'yazan': r[1], 'ebx': r[2],
                  'esi': r[3], 'ebp': r[4]})
zaman.sort(key=lambda x: x['insn'])

# keylog'dan byte-adımı yazıcıları eşleştir (yazan EIP 0x106b67a4 = xor bl,cl)
BYTE_YAZICI = 0x106b67a4
DWORD_YAZICI = 0x106abd42
P("\n== BİRLEŞİK ADIM TABLOSU (anahtar-zinciri #128.056M → doğum) ==")
adimlar = []
son_ebx = None
for z in zaman:
    if z['tip'] == 'DWORD-EIPS':
        adimlar.append(z)
    elif z['tip'] == 'KEYLOG':
        if z['yazan'] == BYTE_YAZICI:
            adimlar.append({'insn': z['insn'], 'tip': 'BAYT', 'yazan': z['yazan'],
                            'ebx': z['ebx'], 'esi': z['esi']})
        elif z['yazan'] == DWORD_YAZICI:
            adimlar.append({'insn': z['insn'], 'tip': 'DWORD-KL', 'ebx': z['ebx']})
        else:
            adimlar.append({'insn': z['insn'], 'tip': 'DİĞER', 'yazan': z['yazan'],
                            'ebx': z['ebx']})

# img2 okumaları ile byte/dword adımlarını eşleştir (yakın insn + adres)
img2_idx = {(r[0], int(r[1], 16)): r for r in img2w}
P(f"adım sayıları: DWORD-EIPS={sum(1 for a in adimlar if a['tip']=='DWORD-EIPS')} "
  f"BAYT={sum(1 for a in adimlar if a['tip']=='BAYT')} "
  f"DWORD-KL={sum(1 for a in adimlar if a['tip']=='DWORD-KL')} "
  f"DİĞER={sum(1 for a in adimlar if a['tip']=='DİĞER')}")

# ---- 5) tam doğrulama: her adımı formülle yeniden üret ----
P("\n== FORMÜL DOĞRULAMASI ==")
# Simülasyon: EBX'i keylog'un ilk değerinden başlat, her adımı uygula, karşılaştır
ilk_kl = [r for r in klw if r[0] < anahtar_ates[0][0]]
ebx_sim = ilk_kl[0][2] if ilk_kl else None
P(f"sim başlangıcı: #{ilk_kl[0][0]:,} EBX={ilk_kl[0][2]:08x} (yazan 0x{ilk_kl[0][1]:08x})"
  if ilk_kl else "sim başlangıcı yok")

dogrulama = []
for a in adimlar:
    if a['tip'] == 'BAYT':
        # bayt değeri: img2'de yakın insn'li sz=1 okuma (esi-1 adresli)
        pass
    dogrulama.append(a)

# ---- 6) dword adımlarının dispatch hedefleri ----
P("\n== DISPATCH HEDEFLERİ (EBP + e → push ebp; ret) ==")
for i, r in enumerate(anahtar_ates):
    hedef = (r[8] + r[2]) & M32
    P(f"  A{i+1}: #{r[0]:,} EBP={r[8]:08x} + e={r[2]:08x} → hedef 0x{hedef:08x}")

# ---- 7) img2'deki tüm dword okumaları (EIPS penceresi dışındakiler dahil) ----
P("\n== img2 zincir-bölgesi DWORD okumaları (hangi EIP'li okuyucular) ==")
okuyucu = Counter()
for r in img2w:
    if r[2] == 4:
        okuyucu[r[4]] += 1
P("dword okuyucu EIP'ler: " + ", ".join(f"{k}×{v}" for k, v in okuyucu.most_common(10)))

# ---- 8) kaydet ----
cikti = {
    'anahtar_ateslemeleri': [
        {'insn': r[0], 'slot': hex(r[6]), 'slot_deger': hex(memval(r[6], 4)),
         'ebx_once': hex(r[3]), 'e': hex(r[2]), 'ebp': hex(r[8]),
         'hedef': hex((r[8] + r[2]) & M32)}
        for r in anahtar_ates],
    'keylog_pencere': len(klw),
    'img2_zincir_bolge': len(img2w),
    'adim_sayilari': {t: sum(1 for a in adimlar if a['tip'] == t)
                      for t in set(a['tip'] for a in adimlar)},
}
json.dump(cikti, open(f'{WORK}/v380/v402_zincir_tablo.json', 'w'), indent=1)
P(f"\n→ work/v380/v402_zincir_tablo.json yazıldı")
open(f'{WORK}/v380/v402_zincir_rapor.txt', 'w').write("\n".join(R))
P(f"→ work/v380/v402_zincir_rapor.txt yazıldı")
