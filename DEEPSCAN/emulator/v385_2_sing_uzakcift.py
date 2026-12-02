#!/usr/bin/env python3
"""V385-2: SING UZAK-ÇİFT ÇATLAK TARAMASI — CEBİRSEL MITM (V384'ün ~5×10¹¹'i → ~10⁸).

V385 KEŞFİ: SBOX tablosu T GF(2)-AFİN — T[x] = K ⊕ std[x] ∀x ∈ [0,256)
  (K=0x71847985 = T[0]; doğrusal kısmandaki taban vektörleri STANDART CRC-32
  tablosunununki: 0x77073096, 0xee0e612c, ... 0xedb88320). 'Keyed-CRC'
  güncellemesi  s' = (s>>8) ⊕ T[(b⊕s)&0xFF] ⊕ K  bu yüzden
  s' = (s>>8) ⊕ std[(b⊕s)&0xFF]  — ANAHTAR TAM İPTAL: hesap DÜZ CRC-32
  (reflected 0xEDB88320, init 0, xorout 0). (V379'un 'keyed' modeli yapısal
  olarak doğruydu; anahtar gözlemdirde no-op.)

Sonuç: durum akışı girdi bitlerine GF(2)-LİNEER ⟹
  - tek-bit flip etkisi: E(p,j) = P^(k-p-1)(std[1<<j])  (adım k'da)
  - iki flip üst üste biner: bileşik etki = e1 ⊕ e2 (kesin, yaklaşık değil)
  - P(δ) = (δ>>8) ⊕ std[δ & 0xFF]  (sıfır-bayt CRC güncellemesinin haritası)
MITM: her hedef adım k (1..4,017) için A_k = {P^d(std[1<<j]) : d<k, j<8}
  kümesinde x ⊕ y = s_k ⊕ SENTINEL ve d_x ≠ d_y aranır.
  Brute: 5.16×10⁸ çift × ~1,000 adım ≈ 5×10¹¹ işlem → MITM: Σ 8k ≈ 64.5M arama.
Kapsam: uzak-çift İKİ-BİT uzayı TAM (aynı-bayt çiftleri V384-A'da, tek-bayt
  ve tam-değer-tek V379'da zaten 0 hit ile dışlandı).
Doğrulama: (1) T afinlik tüm tabloda; (2) model-final == düz-CRC-final;
  (3) üstüste-binme örnekleri brute simülasyonla birebir; (4) temel akım
  sentinel kontrolü.
"""
import struct, json, time, random
import numpy as np

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
K = 0x71847985
SENTINEL = 0x6a8864dd
BOLGE = 0x1036b5e0
UZUN = 4017
SBOX_AD = 0x1048c704
MODEL_FINAL = 0x1ab8c464


class PE:
    def __init__(self, yol):
        self.img = open(yol, 'rb').read()
        e = struct.unpack('<I', self.img[0x3C:0x40])[0]
        nsec = struct.unpack('<H', self.img[e+6:e+8])[0]
        opts = struct.unpack('<H', self.img[e+20:e+22])[0]
        so = e + 24 + opts
        self.bol = []
        for i in range(nsec):
            s = self.img[so+40*i:so+40*i+40]
            vs, va, rs, ra = struct.unpack('<IIII', s[8:24])
            self.bol.append((va, vs, ra, rs))

    def oku(self, adres, n):
        rva = adres - 0x10000000
        for va, vs, ra, rs in self.bol:
            if va <= rva < va + max(vs, rs):
                d = rva - va
                if d + n <= rs:
                    return self.img[ra+d:ra+d+n]
        return None


sing = PE(f'{WORK}/binaries/Singularity_final.UNPACKED.dll')
bolge = sing.oku(BOLGE, UZUN)
T = list(struct.unpack('<256I', sing.oku(SBOX_AD, 1024)))

# ---- standart CRC-32 tablosu (reflected 0xEDB88320) ----
std = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    std.append(c)
stdnp = np.array(std, dtype=np.uint32)

RAP = []


def R(s):
    print(s, flush=True); RAP.append(s)


# ---- 1) T afinlik kanıtı: T[x] == K ^ std[x] ∀x ----
afin = all(T[x] == (K ^ std[x]) for x in range(256))
R(f"1) T afinlik: T[x] = K ⊕ std[x] ∀x — {'✓ KANITLANDI' if afin else '✗ BOZUK'}"
  f" (T[0]={T[0]:#x}=K, taban L[7]={T[128]^T[0]:#x}=0xedb88320)")

# ---- 2) model-final == düz CRC-32 (init 0, xorout 0) ----
s_model = 0
for b in bolge:
    s_model = ((s_model >> 8) ^ T[(b ^ s_model) & 0xFF] ^ K) & M32
s_duz = 0
for b in bolge:
    s_duz = ((s_duz >> 8) ^ std[(b ^ s_duz) & 0xFF]) & M32
R(f"2) final: keyed-model {s_model:#010x} · düz-CRC {s_duz:#010x} · "
  f"beklenen {MODEL_FINAL:#010x} — "
  f"{'✓ ANAHTAR İPTAL + MODEL DOĞRULANDI' if s_model == s_duz == MODEL_FINAL else '✗'}")

# ---- 3) temel durumlar + sentinel kontrolü ----
S = np.zeros(UZUN + 1, dtype=np.uint32)      # S[k] = k bayt sonrası durum (S[0]=0)
s = 0
for i, b in enumerate(bolge):
    s = ((s >> 8) ^ std[(b ^ s) & 0xFF]) & M32
    S[i + 1] = s
temel_hit = [k for k in range(1, UZUN + 1) if S[k] == SENTINEL]
R(f"3) temel akım: final {S[UZUN]:#010x} · ara durumlarda sentinel: "
  f"{temel_hit if temel_hit else 'YOK'}")

# ---- 4) üstüste-binme sağlaması (brute vs cebir) ----
def brute_iki_flip(p1, j1, p2, j2):
    """İki bit'i çevirip TÜM durumları döndür (brute — V384 semantiği)."""
    b2 = bytearray(bolge)
    b2[p1] ^= 1 << j1
    b2[p2] ^= 1 << j2
    st = 0
    out = []
    for bb in b2:
        st = ((st >> 8) ^ std[(bb ^ st) & 0xFF]) & M32
        out.append(st)
    return out


# P haritası (numpy): P(δ) = (δ>>8) ^ std[δ & 0xFF]
def P_np(v):
    return ((v >> np.uint32(8)) ^ stdnp[(v & np.uint32(0xFF)).astype(np.int64)])


V = np.zeros((UZUN, 8), dtype=np.uint32)     # V[d][j] = P^d(std[1<<j])
V[0] = [std[1 << j] for j in range(8)]
for d in range(1, UZUN):
    V[d] = P_np(V[d - 1])

random.seed(385)
saglam = 0
for _ in range(60):
    p1 = random.randrange(UZUN); p2 = random.randrange(UZUN)
    if p1 == p2:
        continue
    j1, j2 = random.randrange(8), random.randrange(8)
    bru = brute_iki_flip(p1, j1, p2, j2)
    lo, hi = min(p1, p2), max(p1, p2)
    for k in range(hi + 1, UZUN + 1):
        e = int(V[k - p1 - 1][j1]) ^ int(V[k - p2 - 1][j2])
        if (int(S[k]) ^ e) != bru[k - 1]:
            break
    else:
        saglam += 1
R(f"4) üstüste-binme sağlaması: {saglam}/60 rastgele uzak-çift brute-ile-birebir "
  f"{'✓ CEBİR DOĞRULANDI' if saglam >= 58 else '✗ SORUN'}")

# ---- 5) MITM taraması ----
t0 = time.time()
hits = []
SENu = np.uint32(SENTINEL)
toplam_arama = 0
for k in range(1, UZUN + 1):
    A = V[:k].ravel()                        # 8k vektör
    labels = np.repeat(np.arange(k), 8)      # d etiketi
    order = np.argsort(A, kind='stable')
    As = A[order]; Ls = labels[order]
    t = np.uint32(int(S[k]) ^ SENTINEL)
    need = t ^ A
    pos = np.searchsorted(As, need)
    np.clip(pos, 0, len(As) - 1, out=pos)
    hm = As[pos] == need
    toplam_arama += len(A)
    if not hm.any():
        continue
    for idx in np.nonzero(hm)[0]:
        dx = int(labels[idx])
        y = int(need[idx])
        lo = int(np.searchsorted(As, y, 'left'))
        hi = int(np.searchsorted(As, y, 'right'))
        for q in range(lo, hi):
            dy = int(Ls[q])
            if dy != dx:
                jy = int(order[q]) % 8     # sıralı konum q DEĞİL — orijinal indeks order[q]
                jx = int(idx) % 8
                hits.append({'adim': k, 'flip1': {'konum': k - dx - 1, 'bit': jx},
                             'flip2': {'konum': k - dy - 1, 'bit': jy},
                             'durum': hex(int(S[k])), 'hedef_adim': k})
dt = time.time() - t0
# yinelenen (çift,k) kayıtlarını ayıkla (x,y simetrisi)
gorulen = set()
tekil = []
for h in hits:
    anahtar = (h['adim'], tuple(sorted([(h['flip1']['konum'], h['flip1']['bit']),
                                        (h['flip2']['konum'], h['flip2']['bit'])])))
    if anahtar not in gorulen:
        gorulen.add(anahtar)
        tekil.append(h)

R(f"5) MITK tarama: {toplam_arama:,} vektör-arama, {dt:.0f} sn — "
  f"{len(tekil)} TEKİL HIT")
for h in tekil[:20]:
    R(f"  adım #{h['adim']:,}: bayt {h['flip1']['konum']} (0x{BOLGE+h['flip1']['konum']:x})"
      f" bit {h['flip1']['bit']} + bayt {h['flip2']['konum']}"
      f" (0x{BOLGE+h['flip2']['konum']:x}) bit {h['flip2']['bit']}"
      f" → durum {h['durum']} == sentinel ✓")
if not tekil:
    R("  UZAK-ÇİFT İKİ-BİT UZAYI TAMAMEN DIŞLANDI — çatlak ≥2-bayt sınıfında")

# ---- 6) final-durum özel durumu (farklı-yapı hipotezinin ana testi) ----
hedef_final = MODEL_FINAL ^ SENTINEL
final_hit = any(h['adim'] == UZUN for h in tekil)
R(f"6) final-durum koşulu: E1⊕E2 = {hedef_final:#010x} "
  f"(final {MODEL_FINAL:#x} ⊕ sentinel {SENTINEL:#x}) — "
  + ('bulundu (yukarıda adım 4,017)' if final_hit else "adım 4,017'de hit YOK"))

SONUC = {'T_afin': afin, 'anahtar_iptal': s_model == s_duz == MODEL_FINAL,
         'temel_final': hex(int(S[UZUN])), 'temel_sentinel_hit': temel_hit,
         'ustuste_binme_saglama': f'{saglam}/60',
         'arama_sayisi': toplam_arama, 'sure_sn': round(dt, 1),
         'tekil_hit': len(tekil), 'final_hit': final_hit,
         'hitler': tekil[:100],
         'hukum': (('final koşulunda (adım 4,017) iki-bit çözüm BULUNDU — çatlak İKİ-BİT sınıfında'
                    if final_hit else
                    'final koşulu 0 hit — İKİ-BİT çatlak TAMAMEN DIŞLANDI; '
                    f'{len(tekil)} ara-durum isabeti şansıl yoğunluk '
                    '(sentinel kullanım noktası final karşılaştırması) — çatlak ≥2-bayt sınıfında')),
         'rapor': RAP}
json.dump(SONUC, open(f'{WORK}/v379/v385_sing_uzakcift.json', 'w'), indent=1)
R(f'\n→ {WORK}/v379/v385_sing_uzakcift.json')
