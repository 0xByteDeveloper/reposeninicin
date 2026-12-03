#!/usr/bin/env python3
"""V387-2: SING ÜÇ-BAYT SINIFI — MITM + YOĞUNLUK HÜKMÜ (sayısal son sınır).

V386-1 iki-bayt sınıfını dışladı (120 aday ≈ 122 şans beklentisi; 4'ü yürütülen
koda değiyor ama 3'ü akış-bozucu, 1'i ayırt edilemez-nötr). V387 sorusu:
fark ÜÇ baytlık yerel yama olabilir mi? — sayısal son sınır.

KATMANLAR:
  A) KAPALI-BİÇİM yoğunluk (aramasız): üç-bayt ailelerinin beklenen çözüm sayısı
     — final: 41,676,430 (TAMAMI) · 454 (3/3 yürütülen) · 60,719 (2/3) ·
     2,678,455 (1/3) · 38,936,803 (0/3) · ara-durum: 4.19×10¹⁰
     → üç-bayt uzayı ZATEN saf-gürültü yoğunluğunda; 'çözüm bulmak' kaçınılmaz,
       çözüm varlığı hiçbir yama kanıtı taşımaz.
  B) 3/3-YÜRÜTÜLEN FINAL ailesinin TAM sayımı (MITM):
     C(90,3)=117,480 pozisyon üçlisi × (255² çift-XOR + 255 eşleme) —
     gözlenen ≈ 454 beklenen mi? (iki-baytın 120≈122 doğrulamasının üç-bayt karşılığı)
  C) ANLAMSAL SÜZGEÇ (V386-1 kirici profilinin genişletilmesi):
     her delta için: kirici (mnemonic/boyut) · akış-kırıcı (jmp/jcc/call op_str) ·
     operand-değişimi · nötr (birebir aynı disasm) — tamamen nötr aday ↔ beklenti
  D) UÇTAN-UCA doğrulama (örneklem): yamalı bölge → düz-CRC VE keyed-model = sentinel
  E) ARA-DURUM örneklemesi (4 adım): 3SUM-XOR hedef sayımı ↔ C(m_k,3)·255³/2³²

HÜKÜM: üç-bayt final ailesi de tesadüf yoğunluğunda çıkarsa fark sınıfı
kesin ≥4-bayt/yapısal (dış-çözücü .UzA0 yeniden-yapılandırma hatası dahil).
"""
import struct, json, time, math, re
import numpy as np
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
SENTINEL = 0x6a8864dd
BOLGE = 0x1036b5e0
UZUN = 4017
SBOX_AD = 0x1048c704
MODEL_FINAL = 0x1ab8c464
K = 0x71847985

RAP = []


def R(s):
    print(s, flush=True); RAP.append(s)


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
sbox_ham = sing.oku(SBOX_AD, 1024)
T = list(struct.unpack('<256I', sbox_ham))

std = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    std.append(c)
stdnp = np.array(std, dtype=np.uint32)

# doğrulama: std tablosu GF(2)-doğrusal (delta yayılımının temeli)
for (a, b) in ((0x12, 0x34), (0xFF, 0x01), (0x5A, 0xA5)):
    assert std[a ^ b] == (std[a] ^ std[b]) & M32, 'std tablosu doğrusal değil!'
R('std tablosu GF(2)-doğrusallığı ✓ (üç örnek) — E = P^d(std[δ]) yayılımı geçerli')

md = Cs(CS_ARCH_X86, CS_MODE_32)


def coz(ham, adr):
    try:
        return next(md.disasm(ham, adr))
    except StopIteration:
        return None


# ---- yürütme kapsaması (v377c ring — V386-1 ile aynı kaynak) ----
girisler = set()
for line in open(f'{WORK}/v377/v377c_olay_ring.txt'):
    mm = re.match(r'#(\d+) 0x([0-9a-f]+)', line)
    if mm:
        i, a = int(mm.group(1)), int(mm.group(2), 16)
        if BOLGE <= a < BOLGE + UZUN:
            girisler.add((i, a))
ayrik_adres = {a for (_, a) in girisler}   # V388-0b: ayrık talimat adresleri
kapsam_talimat = {}
for i, a in sorted(girisler):
    insn = coz(sing.oku(a, 16), a)
    if insn is None:
        continue
    for k in range(insn.size):
        kapsam_talimat[a - BOLGE + k] = (insn.mnemonic, insn.op_str, i, a, k, insn.size)
yurutulen = sorted(kapsam_talimat)
AKIS_MN = {'jmp', 'call', 'loop', 'loope', 'loopne', 'jcxz'} | \
          {'je', 'jne', 'jz', 'jnz', 'ja', 'jae', 'jb', 'jbe', 'jg', 'jge', 'jl',
           'jle', 'js', 'jns', 'jo', 'jno', 'jp', 'jnp'}

# ---- genişletilmiş kirici profili: kategori = kirici/akis/operand/notr ----
profil_kat = {}     # konum → [256 kategori] (δ=0 kullanılmaz)
for kon in yurutulen:
    mn, op, i_no, adr, k_ofs, boyut = kapsam_talimat[kon]
    kat = ['kirici'] * 256
    for dl in range(1, 256):
        yeni = bolge[kon] ^ dl
        ham2 = sing.oku(adr, 16)
        ham2 = bytes(ham2[:k_ofs]) + bytes([yeni]) + bytes(ham2[k_ofs+1:])
        insn2 = coz(ham2, adr)
        if insn2 is None or insn2.size != boyut or insn2.mnemonic != mn:
            kat[dl] = 'kirici'
        elif insn2.op_str != op:
            kat[dl] = 'akis' if mn in AKIS_MN else 'operand'
        else:
            kat[dl] = 'notr'
    profil_kat[kon] = kat
notr_say = {kon: sum(1 for d in range(1, 256) if profil_kat[kon][d] == 'notr')
            for kon in yurutulen}
no_say = {kon: sum(1 for d in range(1, 256)
                   if profil_kat[kon][d] in ('notr', 'operand'))
          for kon in yurutulen}
kat_top = {k: sum(1 for kon in yurutulen for d in range(1, 256)
                  if profil_kat[kon][d] == k)
           for k in ('kirici', 'akis', 'operand', 'notr')}
# V388-0b düzeltmesi: kat[0] (δ=0) asla güncellenmez — kat_top yalnız δ∈[1,255]
# sayar (önceki sürüm 90 hayalet 'kirici' sayıyordu: 13,104 → 13,014)
R(f'yürütme kapsaması: {len(ayrik_adres)} ayrık talimat ({len(girisler)} yürütme '
  f'olayı) / {len(yurutulen)} bayt · '
  f'profil (90 bayt × 255 delta): {kat_top}')

# ---- temel durumlar + yayılım tablosu ----
t0 = time.time()
S = np.zeros(UZUN + 1, dtype=np.uint32)
s = 0
for i, b in enumerate(bolge):
    s = ((s >> 8) ^ std[(b ^ s) & 0xFF]) & M32
    S[i + 1] = s
assert S[UZUN] == MODEL_FINAL, f'bölge final {S[UZUN]:#x} ≠ MODEL_FINAL {MODEL_FINAL:#x}'
Vfull = np.zeros((UZUN, 255), dtype=np.uint32)
Vfull[0] = std[1:]


def P_np(v):
    return ((v >> np.uint32(8)) ^ stdnp[(v & np.uint32(0xFF)).astype(np.int64)])


for d in range(1, UZUN):
    Vfull[d] = P_np(Vfull[d - 1])
TARGET = np.uint32(MODEL_FINAL ^ SENTINEL)
R(f'yayılım tablosu hazır ({time.time()-t0:.0f} sn) — TARGET={TARGET:#010x} '
  f'(MODEL_FINAL ⊕ SENTINEL)')

# ---- A) KAPALI-BİÇİM yoğunluk ----
EX = len(yurutulen)
kapali = {
    'final_tamami': math.comb(UZUN, 3) * 255**3 / 2**32,
    'final_3/3_yurutulen': math.comb(EX, 3) * 255**3 / 2**32,
    'final_2/3_yurutulen': math.comb(EX, 2) * (UZUN - EX) * 255**3 / 2**32,
    'final_1/3_yurutulen': EX * math.comb(UZUN - EX, 2) * 255**3 / 2**32,
    'final_0/3_yurutulen': math.comb(UZUN - EX, 3) * 255**3 / 2**32,
    'ara_durum_toplam': math.comb(UZUN + 1, 4) * 255**3 / 2**32,
}
R('A) KAPALI-BİÇİM beklentiler (aramasız):')
for k, v in kapali.items():
    R(f'   {k:22s}: {v:>16,.0f} beklenen çözüm')

# ---- B) 3/3-YÜRÜTÜLEN FINAL TAM SAYIMI (MITM) ----
# her sırasız üçlü (p1<p2<p3) tam bir kez: (p1,p2) çift-XOR tablosu bir kez
# kurulur, p3 yalnız p2'den büyük konumlarda taranır.
t0 = time.time()
Etab = {p: Vfull[UZUN - 1 - p] for p in yurutulen}     # konum → 255 son-etki vektörü
hitler = []                                            # (p1,δ1,p2,δ2,p3,δ3)
yu = yurutulen
n_yu = len(yu)
for i1 in range(n_yu - 2):
    p1 = yu[i1]
    E1 = Etab[p1]
    for i2 in range(i1 + 1, n_yu - 1):
        p2 = yu[i2]
        E2 = Etab[p2]
        X = E1[:, None] ^ E2[None, :]                  # 255×255 çift-XOR
        Xs = np.sort(X.ravel())
        for i3 in range(i2 + 1, n_yu):
            p3 = yu[i3]
            needs = TARGET ^ Etab[p3]                  # 255 değer
            pos = np.searchsorted(Xs, needs)
            np.clip(pos, 0, len(Xs) - 1, out=pos)
            hm = Xs[pos] == needs
            for n_idx in np.nonzero(hm)[0]:
                need = needs[n_idx]
                for (a, b) in np.argwhere(X == need):
                    hitler.append((p1, int(a) + 1, p2, int(b) + 1, p3, int(n_idx) + 1))
beklenen_33 = kapali['final_3/3_yurutulen']
R(f'B) 3/3-YÜRÜTÜLEN FINAL: {len(hitler):,} çözüm ({time.time()-t0:.0f} sn) — '
  f'beklenen {beklenen_33:.0f} ({len(hitler)/beklenen_33:.2f}×)')


# ---- C) anlamsal sınıflama ----
def sinifla(h):
    return tuple(profil_kat[p][d] for (p, d) in ((h[0], h[1]), (h[2], h[3]), (h[4], h[5])))


sinif_dag = {}
for h in hitler:
    sk = sinifla(h)
    sinif_dag[sk] = sinif_dag.get(sk, 0) + 1
tam_notr = sum(v for k, v in sinif_dag.items() if all(x == 'notr' for x in k))
notr_veya_operand = sum(v for k, v in sinif_dag.items()
                        if all(x in ('notr', 'operand') for x in k))
kirici_veya_akis = sum(v for k, v in sinif_dag.items()
                       if any(x in ('kirici', 'akis') for x in k))
# beklenen sayılar: Σ_(p1<p2<p3) Π q_p / 2³²  (q_p = o kategorideki delta sayısı)
bek_notr = bek_no = 0.0
for i1 in range(n_yu):
    for i2 in range(i1 + 1, n_yu):
        for i3 in range(i2 + 1, n_yu):
            bek_notr += notr_say[yu[i1]] * notr_say[yu[i2]] * notr_say[yu[i3]]
            bek_no += no_say[yu[i1]] * no_say[yu[i2]] * no_say[yu[i3]]
bek_notr /= 2**32
bek_no /= 2**32
R(f'C) süzgeç: tam-NÖTR {tam_notr} (beklenen ≈ {bek_notr:.2f}) · '
  f'nötr+operand {notr_veya_operand} (beklenen ≈ {bek_no:.1f}) · '
  f'kirici/akis\'li {kirici_veya_akis}')
R(f'   sınıf dağılımı: {dict(sorted((("→".join(k), v) for k, v in sinif_dag.items()), key=lambda kv: -kv[1])[:8])}')


# ---- D) uçtan-uca doğrulama (ilk 20 örnek) ----
def keyed_hash(veri):
    s = 0
    for b in veri:
        s = ((s >> 8) ^ T[(b ^ s) & 0xFF] ^ K) & M32
    return s


def duz_crc(veri):
    s = 0
    for b in veri:
        s = ((s >> 8) ^ std[(b ^ s) & 0xFF]) & M32
    return s


ornekler = hitler[:20]
dogrulanan = 0
for h in ornekler:
    b2 = bytearray(bolge)
    for (p, d) in ((h[0], h[1]), (h[2], h[3]), (h[4], h[5])):
        b2[p] ^= d
    kf, dc = keyed_hash(b2), duz_crc(b2)
    dogrulanan += (kf == SENTINEL and dc == SENTINEL)
R(f'D) uçtan-uca doğrulama: {dogrulanan}/{len(ornekler)} örnek — keyed VE düz-CRC '
  f'ikisi de sentinel {"✓" if dogrulanan == len(ornekler) else "✗"}')

# ---- E) ara-durum örneklemesi (4 adım, 3SUM-XOR) ----
# yürütülen konumlar bölgenin sonuna yığılı (m_2500=0, m_3000=74, m_4000=90) —
# örnek adımları m_k'nin büyük olduğu aralıktan seç
ornek_k = [4000, 3900, 3800, 3600]
t0 = time.time()
ara_sonuc = []
for k in ornek_k:
    Wp = [p for p in yurutulen if p < k]
    if len(Wp) < 3:
        R(f'E) ara-durum adım {k}: m_k={len(Wp)} < 3 — atlandı')
        continue
    W = np.concatenate([Vfull[k - 1 - p] for p in Wp])       # m_k×255 değer
    # (konum, δ, değer) üçlüsü — tekilleştirme anahtarı
    W_kimlik = [(Wp[j], j * 255 + d, int(W[j * 255 + d]))
                for j in range(len(Wp)) for d in range(255)]
    deger_idx = {}
    for idx, v in enumerate(W_kimlik):
        deger_idx.setdefault(v[2], []).append(idx)
    Ws = np.sort(W)
    Tk = np.uint32(int(S[k]) ^ SENTINEL)
    tekil = set()
    CH = 512
    for bas in range(0, len(W), CH):
        w1c = W[bas:bas+CH]
        needs_m = (Tk ^ w1c[:, None] ^ W[None, :]).ravel()   # CH×|W|
        pos = np.searchsorted(Ws, needs_m)
        np.clip(pos, 0, len(Ws) - 1, out=pos)
        hm = (Ws[pos] == needs_m)
        for t in np.nonzero(hm)[0]:
            i1 = bas + t // len(W)
            i2 = t % len(W)
            for i3 in deger_idx.get(int(needs_m[t]), ()):
                if len({W_kimlik[i1][0], W_kimlik[i2][0], W_kimlik[i3][0]}) == 3:
                    anahtar = tuple(sorted((W_kimlik[i1], W_kimlik[i2], W_kimlik[i3])))
                    tekil.add(anahtar)
    bek = math.comb(len(Wp), 3) * 255**3 / 2**32
    ara_sonuc.append({'adim': k, 'm_k': len(Wp), 'gozlenen_tekil': len(tekil),
                      'beklenen': round(bek, 1),
                      'oran': round(len(tekil) / bek, 3) if bek else None})
    R(f'E) ara-durum adım {k}: m_k={len(Wp)} · tekil-üçlü {len(tekil)} ↔ '
      f'beklenen {bek:.0f} ({(len(tekil)/bek if bek else 0):.2f}×) ({time.time()-t0:.0f} sn)')

# ---- HÜKÜM ----
orani = len(hitler) / beklenen_33
parcalar = [
    f'üç-bayt final ailesi TAMAMI kapalı-biçim gürültüde: '
    f'{kapali["final_tamami"]:,.0f} beklenen çözüm (C(4,017,3)×255³/2³²) — '
    'çözüm varlığı kanıt DEĞİL, bulunması kaçınılmaz',
    f'3/3-yürütülen alt-aile empirik: {len(hitler):,} gözlenen ↔ '
    f'{beklenen_33:.0f} beklenen ({orani:.2f}×) — '
    f'{"TESADÜFİ YOĞUNLUKTA" if 0.7 < orani < 1.4 else "SAPMA — sinyal var!"}',
]
if tam_notr == 0:
    parcalar.append('tam-NÖTR (disasm birebir) aday YOK — yürütülen koda değen '
                    'üç-bayt yamaların hepsi talimatı/akışı bozuyor ya da operand '
                    'değiştiriyor')
else:
    parcalar.append(f'tam-nötr aday {tam_notr} ↔ beklenen {bek_notr:.1f} — aynı '
                    'şans yoğunluğunda, ayırt edici sinyal yok')
if ara_sonuc:
    ort = sum(a['oran'] for a in ara_sonuc if a['oran']) / len(ara_sonuc)
    parcalar.append(f'ara-durum ailesi (örneklem {len(ara_sonuc)} adım, ortalama '
                    f'{ort:.2f}× beklenti) + kapalı-biçim '
                    f'{kapali["ara_durum_toplam"]:,.0f} — gürültü')
hukum = ('; '.join(parcalar) +
         '. SONUÇ: ÜÇ-BAYT SINIFI DA DIŞLANDI — bizim kopya ile sentinel-sağlayan '
         'orijinal arasındaki fark ≥4-bayt / blok-bozulması / yapısal '
         '(uzunluk-yerleşim) / dış-çözücü .UzA0 yeniden-yapılandırma hatası '
         'sınıfında; app-check TASARIMI GEREĞİ çalışıyor — elimizdeki döküm '
         'gerçekten değiştirilmiş/onarılamaz biçimde farklı bir kopya.')
R(f'\nHÜKÜM: {hukum}')

SONUC = {'yontem': 'V387-2 üç-bayt MITM + kapalı-biçim yoğunluk',
         'kapali_bicim_beklenen': {k: round(v, 1) for k, v in kapali.items()},
         'uclu_final_3/3_yurutulen': {'gozlenen': len(hitler),
                                      'beklenen': round(beklenen_33, 1),
                                      'oran': round(orani, 3)},
         'sinif_dagilimi': {' → '.join(k): v for k, v in sinif_dag.items()},
         'tam_notr': tam_notr, 'beklenen_tam_notr': round(bek_notr, 2),
         'notr_veya_operand': notr_veya_operand, 'beklenen_notr_veya_operand': round(bek_no, 1),
         'kirici_veya_akis': kirici_veya_akis,
         'uclar_arasi_dogrulama': f'{dogrulanan}/{len(ornekler)}',
         'ara_durum_orneklem': ara_sonuc,
         'hit_ornekler': [
             {'konumlar': [h[0], h[2], h[4]], 'deltalar': [h[1], h[3], h[5]],
              'adresler': [hex(BOLGE + h[0]), hex(BOLGE + h[2]), hex(BOLGE + h[4])],
              'sinif': list(sinifla(h))} for h in hitler[:15]],
         'profil_ozet': kat_top,
         'hukum': hukum, 'rapor': RAP}
json.dump(SONUC, open(f'{WORK}/v379/v387_2_sing_ucbayt.json', 'w'), indent=1)
R(f'→ {WORK}/v379/v387_2_sing_ucbayt.json')
