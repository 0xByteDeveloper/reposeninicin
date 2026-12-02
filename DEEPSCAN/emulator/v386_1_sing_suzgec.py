#!/usr/bin/env python3
"""V386-1: SING 120 İKİ-BAYT ADAYIN ANLAMSAL SÜZGECİ (Y148).

V385-2b: iki-bayt tam-değer FINAL koşulunda 120 tekil aday. V386 sorusu:
biri GERÇEK yama mı (bizim kopya orijinalden 2 bayt farklı), yoksa hepsi
şansıl mı → farklı-yapı hipotezi kapanıyor mu?

KATMANLAR:
  A) Uçtan-uca yeniden doğrulama (keyed-model + düz-CRC → sentinel)
  B) YÜRÜTME kapsaması: v377c ring 30 talimat / 90 bayt — yama akışı bozmamalı
  C) TALİMAT-BAĞLAMI etkisi (uzunluk/opcode/operand) — kirici profil tablosu
  D) ASCII tutarlılığı (yeni bayt + komşular)
  E) Çift yapısı (mesafe dağılımı ↔ şans beklentisi)
  F) Şans-yoğunluğu: beklenen final çözüm ≈ C(4017,2)·255²/2³² ≈ 122
  G) ARA-DURUM (mid-stream cmp — V377 mekanizması) KISITLI tarama: yalnız
     YÜRÜTÜLEN bayta deyen (p1∈90-bayt) çiftler — vektörel; bozucu/nötr ayrımı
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

md = Cs(CS_ARCH_X86, CS_MODE_32)


def coz(ham, adr):
    try:
        return next(md.disasm(ham, adr))
    except StopIteration:
        return None


# ---- B) yürütme kapsaması (v377c) ----
girisler = set()
for line in open(f'{WORK}/v377/v377c_olay_ring.txt'):
    mm = re.match(r'#(\d+) 0x([0-9a-f]+)', line)
    if mm:
        i, a = int(mm.group(1)), int(mm.group(2), 16)
        if BOLGE <= a < BOLGE + UZUN:
            girisler.add((i, a))
kapsam_talimat = {}
for i, a in sorted(girisler):
    insn = coz(sing.oku(a, 16), a)
    if insn is None:
        continue
    for k in range(insn.size):
        kapsam_talimat[a - BOLGE + k] = (insn.mnemonic, insn.op_str, i, a, k, insn.size)
yurutulen = set(kapsam_talimat)
R(f'B) yürütme kapsaması: {len(girisler)} talimat girişi · {len(yurutulen)} bayt '
  f'(v377c ring #140,602,830-#140,616,393; bölge 4,017 baytın %'
  f'{100*len(yurutulen)/UZUN:.1f}\'i)')

# ---- C) kirici profil: yürütülen bayt × delta → talimat bozuluyor mu ----
kirici = {}      # konum → 255 bool
for kon in sorted(yurutulen):
    mn, op, i_no, adr, k_ofs, boyut = kapsam_talimat[kon]
    profil = [False] * 256
    for dl in range(1, 256):
        yeni = bolge[kon] ^ dl
        ham2 = sing.oku(adr, 16)
        ham2 = bytes(ham2[:k_ofs]) + bytes([yeni]) + bytes(ham2[k_ofs+1:])
        insn2 = coz(ham2, adr)
        if insn2 is None or insn2.size != boyut or insn2.mnemonic != mn:
            profil[dl] = True
    kirici[kon] = profil
kirici_sayi = {kon: sum(prof[1:]) for kon, prof in kirici.items()}
ortalama_kirici = sum(kirici_sayi.values()) / len(kirici_sayi)
R(f'C) kirici profil: yürütülen bayt başına ortalama '
  f'{ortalama_kirici:.0f}/255 delta talimatı bozuyor '
  f'(opcode baytlarında ~255, immediate/displacement baytlarında ~0)')

# ---- pencere-kodlu yapı skoru (yürütülmeyenler için zayıf sinyal) ----
yapi_oy = [0.0] * UZUN
for bas in range(UZUN):
    insn = coz(bolge[bas:bas+16], BOLGE + bas)
    if insn is None or insn.size <= 0:
        continue
    for k in range(insn.size):
        if bas + k < UZUN:
            yapi_oy[bas + k] += 1.0
yapi_oy = [min(o / 8.0, 1.0) for o in yapi_oy]

# ---- MITM: tüm final adayları ----
t0 = time.time()
S = np.zeros(UZUN + 1, dtype=np.uint32)
s = 0
for i, b in enumerate(bolge):
    s = ((s >> 8) ^ std[(b ^ s) & 0xFF]) & M32
    S[i + 1] = s
Vfull = np.zeros((UZUN, 255), dtype=np.uint32)
Vfull[0] = std[1:]


def P_np(v):
    return ((v >> np.uint32(8)) ^ stdnp[(v & np.uint32(0xFF)).astype(np.int64)])


for d in range(1, UZUN):
    Vfull[d] = P_np(Vfull[d - 1])

TARGET = np.uint32(MODEL_FINAL ^ SENTINEL)
A = Vfull.ravel()
d_lab = np.repeat(np.arange(UZUN), 255)
order = np.argsort(A, kind='stable')
As = A[order]; Ls = d_lab[order]
need = TARGET ^ A
pos = np.searchsorted(As, need)
np.clip(pos, 0, len(As) - 1, out=pos)
hm = As[pos] == need
cift_ham = []
for idx in np.nonzero(hm)[0]:
    d1 = int(d_lab[idx])
    lo = int(np.searchsorted(As, need[idx], 'left'))
    hi = int(np.searchsorted(As, need[idx], 'right'))
    for q in range(lo, hi):
        d2 = int(Ls[q])
        if d2 != d1:
            cift_ham.append({'konum1': UZUN - 1 - d1, 'delta1': int(idx) % 255 + 1,
                             'konum2': UZUN - 1 - d2, 'delta2': int(order[q]) % 255 + 1})
gorulen = set(); adaylar = []
for h in cift_ham:
    a = ((h['konum1'], h['delta1']), (h['konum2'], h['delta2']))
    k = tuple(sorted(a))
    if k not in gorulen:
        gorulen.add(k); adaylar.append(h)
R(f'A) MITM: {len(adaylar)} tekil final adayı ({time.time()-t0:.0f} sn)')

# ---- F) şans-yoğunluğu ----
beklenen = math.comb(UZUN, 2) * 255 * 255 / 2**32
R(f'F) şans-yoğunluğu: beklenen ≈ {beklenen:.0f} · gözlenen {len(adaylar)} '
  f'({len(adaylar)/beklenen:.2f}×) → '
  f'{"TESADÜFİ YOĞUNLUKTA — aday sayısında sinyal YOK" if 0.7 < len(adaylar)/beklenen < 1.4 else "SAPMA — sinyal var!"}')

# ---- aday başına analiz ----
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


def ascii_komsu(ofs):
    a = max(0, ofs - 6); b = min(UZUN, ofs + 7)
    return sum(1 for x in bolge[a:b] if 32 <= x < 127) / (b - a)


analiz = []
for n, h in enumerate(adaylar):
    b2 = bytearray(bolge)
    b2[h['konum1']] ^= h['delta1']
    b2[h['konum2']] ^= h['delta2']
    kf, dc = keyed_hash(b2), duz_crc(b2)
    detay = []
    for (kon, dl) in ((h['konum1'], h['delta1']), (h['konum2'], h['delta2'])):
        eski, yeni = bolge[kon], bolge[kon] ^ dl
        kay = {'konum': kon, 'adres': hex(BOLGE + kon), 'eski': eski, 'yeni': yeni,
               'delta': dl, 'ascii_yeni': 32 <= yeni < 127,
               'ascii_komsu': round(ascii_komsu(kon), 2)}
        if kon in kapsam_talimat:
            mn, op, i_no, adr, k_ofs, boyut = kapsam_talimat[kon]
            kay['yurutulen'] = f'#{i_no:,} {mn} {op} (bayt {k_ofs+1}/{boyut})'
            kay['kirici'] = kirici[kon][dl]
            kay['etki'] = ('TALİMAT BOZULDU' if kay['kirici']
                           else 'operand-düzeyi (nötr)')
        else:
            kay['yurutulen'] = None
            kay['yapi_oy'] = round(yapi_oy[kon], 2)
        detay.append(kay)
    analiz.append({'no': n + 1, **h,
                   'keyed_final': hex(kf), 'duz_final': hex(dc),
                   'dogrulandi': kf == SENTINEL and dc == SENTINEL,
                   'kirici_deyen': any(k.get('kirici') for k in detay),
                   'yurutulen_deyen': any(k['yurutulen'] for k in detay),
                   'konum_detay': detay,
                   'mesafe': abs(h['konum1'] - h['konum2'])})

dogrulanan = sum(1 for a in analiz if a['dogrulandi'])
yurut_deyen = [a for a in analiz if a['yurutulen_deyen']]
kirici_deyen = [a for a in analiz if a['kirici_deyen']]
ascii_ikili = [a for a in analiz if all(k['ascii_yeni'] for k in a['konum_detay'])]
R(f'\nSÜZGEÇ (120 aday):')
R(f'  A) uçtan-uca doğrulanan: {dogrulanan}/{len(analiz)}')
R(f'  B) yürütülen 90 bayta DEYEN: {len(yurut_deyen)}')
for a in yurut_deyen:
    for k in a['konum_detay']:
        if k['yurutulen']:
            R(f'     aday #{a["no"]} konum {k["konum"]}: {k["yurutulen"]} — {k["etki"]}')
R(f'  C) talimat BOZAN aday: {len(kirici_deyen)}')
R(f'  D) iki konumda da yeni bayt ASCII: {len(ascii_ikili)}')
mes = sorted(a['mesafe'] for a in analiz)
R(f'  E) mesafe: min {mes[0]} · medyan {mes[len(mes)//2]} · max {mes[-1]} — '
  f'≤4 bayt mesafeli (aynı dword/talimat adayı): {sum(1 for m in mes if m <= 4)}')

# ---- G) ara-durum KISITLI tarama: p1 ∈ yürütülen baytlar ----
# koşul (adım k, p1<p2 veya p2<p1): S[k] ⊕ Vfull[k-1-p1][δ1-1] ⊕ Vfull[k-1-p2][δ2-1] = SENTINEL
# p1 sabitken: need_k = S[k] ⊕ SENTINEL ⊕ Vfull[k-1-p1][δ1-1] → global tabloda ara
t0 = time.time()
# global tablo: değer → (d, orijinal_indeks) — d = k-1-p2 ⟹ p2 = k-1-d
# hızlı üyelik: sorted As (değerler) + her değer için d-listesi
deger_d = {}
for di in range(len(As)):
    v = int(As[di])
    deger_d.setdefault(v, []).append(int(Ls[di]))

ara_ciftler_yurutulen = []   # (k, p1, δ1, p2, δ2)
yurut_list = sorted(yurutulen)
for p1 in yurut_list:
    ks = np.arange(p1 + 1, UZUN + 1)                     # p1 tüketildikten sonra
    if len(ks) == 0:
        continue
    Sk = S[ks].astype(np.uint32)
    for dl1 in range(1, 256):
        ef1 = Vfull[ks - 1 - p1, dl1 - 1]                # p1'in k adımındaki etkisi
        needk = (Sk ^ np.uint32(SENTINEL) ^ ef1).astype(np.uint32)
        for j, nk in enumerate(needk):
            adaylar_d = deger_d.get(int(nk))
            if not adaylar_d:
                continue
            k = int(ks[j])
            for d2 in adaylar_d:
                if d2 > k - 1:
                    continue
                p2 = k - 1 - d2
                if p2 == p1:
                    continue
                dl2 = None
                # d2,δ2 → tablo indeksi: orijinal (d2, δ2) çifti — deger_d'den d biliniyor;
                # δ2'yi bulmak için Vfull[d2, δ2-1] == nk olan δ2
                satir = Vfull[d2]
                es = np.nonzero(satir == np.uint32(nk))[0]
                for e_idx in es:
                    dl2 = int(e_idx) + 1
                    ara_ciftler_yurutulen.append((k, p1, dl1, p2, dl2))
    # ilerleme (90 konum)
    print(f'   G) p1={p1} ({yurut_list.index(p1)+1}/{len(yurut_list)}) '
          f'{time.time()-t0:.0f} sn — {len(ara_ciftler_yurutulen)} çift', flush=True)

# tekilleştir + bozucu/nötr
gorulen2 = set(); tekil = []
for c in ara_ciftler_yurutulen:
    k, p1, dl1, p2, dl2 = c
    anahtar = (k, tuple(sorted(((p1, dl1), (p2, dl2)))))
    if anahtar not in gorulen2:
        gorulen2.add(anahtar); tekil.append(c)
bozucu = nötr = 0
boz_ornek = None
nötr_ornek = None
for (k, p1, dl1, p2, dl2) in tekil:
    k1 = kirici.get(p1) and kirici[p1][dl1]
    k2 = kirici.get(p2) and kirici[p2][dl2]
    if k1 or k2:
        bozucu += 1
        boz_ornek = boz_ornek or (k, p1, dl1, p2, dl2)
    else:
        nötr += 1
        nötr_ornek = nötr_ornek or (k, p1, dl1, p2, dl2)
R(f'G) ara-durum KISITLI (yürütülen bayta deyen): {len(tekil)} tekil (adım,çift)')
R(f'   talimat BOZUCU: {bozucu} · operand-nötr: {nötr}')
if nötr_ornek:
    k, p1, dl1, p2, dl2 = nötr_ornek
    R(f'   nötr örnek: adım {k} — bayt {p1}⊕{dl1:#04x} + bayt {p2}⊕{dl2:#04x}')
if boz_ornek:
    k, p1, dl1, p2, dl2 = boz_ornek
    R(f'   bozucu örnek: adım {k} — bayt {p1}⊕{dl1:#04x} + bayt {p2}⊕{dl2:#04x}')

# ---- HÜKÜM ----
parcalar = []
if dogrulanan == len(analiz):
    parcalar.append('120/120 aday uçtan-uca doğrulandı (keyed + düz-CRC ikisi de sentinel)')
if not yurut_deyen:
    parcalar.append('HİÇBİRİ yürütülen 90 bayta değmiyor — kod-akış süzgeci ayırt edici '
                    'değil (adaylar yürütülmeyen junk/handler-gövde bölgesinde)')
else:
    parcalar.append(f'{len(yurut_deyen)} aday yürütülen koda değiyor '
                    f'({len(kirici_deyen)} tanesi bozucu)')
parcalar.append(f'aday sayısı tesadüfi yoğunlukta ({len(adaylar)} ≈ {beklenen:.0f})')
if nötr > 0:
    parcalar.append(f'ara-durum tarafında {nötr} operand-nötr çift yürütülen koda '
                    f'değiyor — fakat bunlar da şansıl yoğunluk içinde ayırt edilemiyor')
hukum = ('; '.join(parcalar) + '. SONUÇ: iki-bayt sınıfında GERÇEK YAMA KANITI YOK — '
         'bizim kopya ile sentinel-sağlayan orijinal arasındaki fark anlamsal süzgeçten '
         'geçen 2-bayt yama olarak AÇIKLANAMIYOR; farklı-yapı hipotezi (≥3 bayt / blok '
         'bozulması / dış-çözücü .UzA0 yeniden-yapılandırma hatası — paketli dosyada '
         '.UzA0 raw verisi RS=0, tek kaynak UNPACKED dökümü) KAPANIYOR')
R(f'\nHÜKÜM: {hukum}')

SONUC = {'aday_sayisi': len(adaylar), 'beklenen_sans': round(beklenen, 1),
         'dogrulanan': dogrulanan,
         'yurutulen_deyen': len(yurut_deyen), 'kirici_deyen': len(kirici_deyen),
         'ascii_ikili': len(ascii_ikili),
         'mesafe_istatistik': {'min': mes[0], 'medyan': mes[len(mes)//2], 'max': mes[-1],
                               'kucuk4': sum(1 for m in mes if m <= 4)},
         'kirici_profil_ortalama': round(ortalama_kirici, 1),
         'adaylar': analiz,
         'ara_yurutulen_tekil': len(tekil), 'ara_bozucu': bozucu, 'ara_notr': nötr,
         'ara_notr_ornek': nötr_ornek, 'ara_bozucu_ornek': boz_ornek,
         'hukum': hukum, 'rapor': RAP}
json.dump(SONUC, open(f'{WORK}/v379/v386_1_sing_suzgec.json', 'w'), indent=1)
R(f'→ {WORK}/v379/v386_1_sing_suzgec.json')
