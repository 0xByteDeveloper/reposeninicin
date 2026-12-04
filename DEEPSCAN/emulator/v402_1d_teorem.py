#!/usr/bin/env python3
"""V402-1d: TEOREM — anahtar+imleç ikilisini birlikte koruyan tek-slot yaması VAR MI?

Yapı (kanıtlanmış):
  - Yürüyüş-handler 0x106b6767 gövdesi: bayt adımı ([esi-1], bl karışımı — dispatch YOK)
    + dword adımı ([esi-4]): e = rol2(slot ⊕ EBX)+1 → EBX ⊕= e; EBP += e; dispatch
  - Doğum (son adım): EBX_6=0xf3abe4f8, slot=0x33bfb47d, e=0x00514218
    → EBX_7=0xf3faa6e0 (zehir), hedef=0x106b6767+e=0x10bca97f (verdict zinciri)
Deneyler:
  (1) [0x10615b6b] bayt-slotu 256 değerle numaralandır → tasarım anahtarına
      ulaşılabilir mi? hedef ne olur?
  (2) Doğum denklemi EBX ⊕ (rol2(slot⊕EBX)+1) = tasarım — TÜM çözümler (O(1)
      bit-dilim tersinirlik, 4 durum) → herbirinin hedefi geçerli mi?
  (3) Handler evreni: v399b ringindeki TÜM dispatch inişleri (jmp ebp / push ebp;ret
      sonrası ilk talimat) → geçerli hedef kümesi
  (4) Hüküm
"""
import json, re

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x & M32

def rol8(x, n):
    n &= 7
    return ((x << n) | (x >> (8 - n))) & 0xFF if n else x & 0xFF

def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x & M32

def bayt_cl(b, bl):
    cl = (b ^ bl) & 0xFF
    cl = rol8(cl, 1)
    cl = (cl + 1) & 0xFF
    cl = (~cl) & 0xFF
    cl = (cl - 1) & 0xFF
    cl = rol8(cl, 1)
    return cl

R = []
def P(s):
    print(s, flush=True)
    R.append(s)

# ---- sabitler (v402_soniter_tablo + EIPS kanıtı) ----
BAYT_SLOT = 0x10615b6b
BAYT_ORIJ = 0x27
BL_ONCE = 0xd4                     # record 62: ebx_once=0xf3abe4d4
EBX_BAYT_ONCE = 0xf3abe4d4
DWORD_SLOT = 0x10615b67
DWORD_ORIJ = 0x33bfb47d
EBX_6 = 0xf3abe4f8                 # bayt adımı sonrası (record 63 ebx_once)
E_7 = 0x00514218
BASE = 0x106b6767
ZEHIR = 0xf3faa6e0
TASARIM = 0x79d9bb98
DK = ZEHIR ^ TASARIM               # 0x8a231d78
DOGAL_HEDEF = 0x10bca97f

P("== SABİTLER ==")
P(f"bayt slot [0x{BAYT_SLOT:x}] = 0x{BAYT_ORIJ:02x}, bl önce 0x{BL_ONCE:02x}")
P(f"dword slot [0x{DWORD_SLOT:x}] = 0x{DWORD_ORIJ:08x}, EBX_6=0x{EBX_6:08x}")
P(f"e_7=0x{E_7:08x}, BASE=0x{BASE:08x}, doğal hedef 0x{DOGAL_HEDEF:08x}")
P(f"zehir=0x{ZEHIR:08x}, tasarım=0x{TASARIM:08x}, Δk=0x{DK:08x}")

# ---- (1) bayt-slot 256 numaralandırma ----
P("\n== (1) BAYT SLOT [0x10615b6b] — 256 DEĞER ==")
bulunan_tasarim = []
hedef_kumesi = {}
for b in range(256):
    cl = bayt_cl(b, BL_ONCE)
    yeni_bl = (BL_ONCE ^ cl) & 0xFF
    ebx6 = (EBX_BAYT_ONCE & ~0xFF) | yeni_bl
    e7 = (rol((DWORD_ORIJ ^ ebx6) & M32, 2) + 1) & M32
    ebx7 = (ebx6 ^ e7) & M32
    hedef = (BASE + e7) & M32
    hedef_kumesi[b] = (ebx6, e7, ebx7, hedef)
    if ebx7 == TASARIM:
        bulunan_tasarim.append((b, ebx6, e7, hedef))
dogal_b = BAYT_ORIJ
P(f"doğal b=0x{dogal_b:02x}: ebx6={hedef_kumesi[dogal_b][0]:08x} e7={hedef_kumesi[dogal_b][1]:08x} "
  f"ebx7={hedef_kumesi[dogal_b][2]:08x} hedef={hedef_kumesi[dogal_b][3]:08x} (kanıt ✓)")
tekil_e7 = sorted(set(v[1] for v in hedef_kumesi.values()))
P(f"256 yama → {len(tekil_e7)} tekil e7 değeri")
P(f"TASARIM anahtara ulaşan yama sayısı: {len(bulunan_tasarim)}")
for b, ebx6, e7, hedef in bulunan_tasarim:
    P(f"  ★ b'=0x{b:02x}: EBX_6'=0x{ebx6:08x} e_7'=0x{e7:08x} → EBX_7'=TASARIM ✓ "
      f"hedef=0x{hedef:08x} ({'GEÇERLİ?' if 0x10000000 <= hedef < 0x10c03000 else 'EŞLENMEMİŞ'})")
# hedef 0x10bca97f'e ulaşan yama var mı?
hedef_dogal = [b for b, v in hedef_kumesi.items() if v[3] == DOGAL_HEDEF]
P(f"doğal hedef 0x{DOGAL_HEDEF:08x}'i KORUYAN yamalar: {len(hedef_dogal)} → {[hex(b) for b in hedef_dogal]}")
# eşlenen (imaj içi) hedeflere ulaşan yamalar
eslenen = [(b, v[3]) for b, v in hedef_kumesi.items() if 0x10000000 <= v[3] < 0x10c03000]
P(f"imaj-içi hedefe düşen yamalar: {len(eslenen)}/256")

# ---- (2) doğum denklemi: TÜM çözümler (O(1) bit-dilim) ----
P("\n== (2) DOĞUM DENKLEMİ — EBX ⊕ (rol2(slot⊕EBX)+1) = TASARIM ==")
P(f"slot sabit 0x{DWORD_ORIJ:08x} (yalnız EBX_6 serbest — bayt yamaları üst 3 baytı korur)")

def dogum_coz(s, y):
    """x ⊕ (rol2(s⊕x)+1) = y denkleminin TÜM x çözümleri (bit-dilim, 4 durum)."""
    cozumler = []
    sy = s ^ y
    for u30 in (0, 1):
        for u31 in (0, 1):
            u = [0] * 32
            u[30], u[31] = u30, u31
            # i=0: y0⊕s0⊕u0 = u30 ⊕ 1 (carry_0=1) → u0
            u[0] = (sy & 1) ^ u30 ^ 1
            # i=1: carry_1 = u30; y1⊕s1⊕u1 = u31 ⊕ u30
            u[1] = ((sy >> 1) & 1) ^ u31 ^ u30
            # carry zinciri: carry_2 = r_1 & carry_1 = u31 & u30
            carry = u31 & u30
            ok = True
            for i in range(2, 32):
                r_i = u[(i - 2) % 32]
                # e_i = r_i ⊕ carry_i; denklem: sy_i ⊕ u_i = r_i ⊕ carry_i
                u_i = ((sy >> i) & 1) ^ r_i ^ carry
                if i >= 30:
                    # u30/u31 önceden atandı — tutarlılık kontrolü
                    if u_i != u[i]:
                        ok = False
                        break
                else:
                    u[i] = u_i
                # carry_{i+1} = r_i & carry_i
                carry = r_i & carry
            if ok:
                x = 0
                for i in range(32):
                    x |= u[i] << i
                cozumler.append(s ^ x)   # u = s⊕x → x = s⊕u
    return cozumler

cozumler = dogum_coz(DWORD_ORIJ, TASARIM)
P(f"çözüm sayısı: {len(cozumler)}")
GECERLI_LO, GECERLI_HI = 0x10000000, 0x10c03000
for x in cozumler:
    e = (rol((DWORD_ORIJ ^ x) & M32, 2) + 1) & M32
    assert (x ^ e) == TASARIM, "tersinirlik HATA"
    hedef = (BASE + e) & M32
    P(f"  EBX_6'=0x{x:08x} → e_7'=0x{e:08x} hedef=0x{hedef:08x} "
      f"({'imaj-içi' if GECERLI_LO <= hedef < GECERLI_HI else 'EŞLENMEMİŞ'}) "
      f"{'← doğal EBX_6 (zehir yolu)' if x == EBX_6 else ''} "
      f"{'← bl yamasıyla ulaşılabilir!' if (x & ~0xFF) == (EBX_6 & ~0xFF) and x != EBX_6 else ''}")

# ---- (3) handler evreni: ringdeki tüm dispatch inişleri ----
P("\n== (3) HANDLER EVRENİ (v399b ring — dispatch inişleri) ==")
iz = []
for line in open(f'{WORK}/v378/v399b_olay_ring.txt'):
    m = re.match(r'^#(\d+) 0x([0-9a-f]+): (.*)$', line.strip())
    if m:
        iz.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))
inisler = set()
for k in range(len(iz) - 1):
    txt = iz[k][2].strip()
    if txt == 'jmp ebp' or (txt == 'push ebp' and iz[k + 1][2].strip() == 'ret'):
        inisler.add(iz[k + 1][1])
P(f"ring [#128,021,565-#128,141,564] içinde {len(inisler)} tekil dispatch iniş adresi")
P(f"aralık: 0x{min(inisler):08x} - 0x{max(inisler):08x}")
# doğal iterasyon-7 hedefleri evrende mi?
iter7_hedefler = [0x10be18b5, 0x10727773, 0x10550f1f, 0x105dcfe4, 0x105554c5,
                  0x1058883d, 0x1056361f, 0x10b7500e, 0x105811a0, 0x10759f58, 0x10bca97f]
hepsi = all(h in inisler for h in iter7_hedefler)
P(f"iterasyon-7 doğal hedefleri evrende mi: {hepsi}")

# çözümlerin hedefleri evrende mi?
P("\n== (4) HÜKÜM ==")
for x in cozumler:
    e = (rol((DWORD_ORIJ ^ x) & M32, 2) + 1) & M32
    hedef = (BASE + e) & M32
    P(f"EBX_6'=0x{x:08x} hedef 0x{hedef:08x}: evren-üyesi={hedef in inisler}, "
      f"eşlenmiş={GECERLI_LO <= hedef < GECERLI_HI}")
json.dump({
    'bayt_yama_256': {hex(b): {'ebx6': hex(v[0]), 'e7': hex(v[1]), 'ebx7': hex(v[2]),
                               'hedef': hex(v[3])} for b, v in hedef_kumesi.items()},
    'tasarima_ulasan_bayt_yamalari': [[hex(b), hex(e6), hex(e7), hex(h)]
                                      for b, e6, e7, h in bulunan_tasarim],
    'dogum_denklemi_cozumleri': [hex(x) for x in cozumler],
    'handler_evreni_sayi': len(inisler),
    'handler_evreni': [hex(a) for a in sorted(inisler)],
}, open(f'{WORK}/v380/v402_teorem.json', 'w'), indent=1)
open(f'{WORK}/v380/v402_teorem_rapor.txt', 'w').write("\n".join(R))
P("\n→ work/v380/v402_teorem.json + v402_teorem_rapor.txt")
