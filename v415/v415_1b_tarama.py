#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-1b: Δk BAYT-ATFÜZYON TARAMALARI (tam-bilgili).

Uzay: son rekey (adım 329) SONRASI fetch'lerin kapsadığı baytlar (~100).
  (1) TEK-BAYT: her (p, b') → Δk; Δk==0x8a231d78 hit'leri.
  (2) AYNI-FETCH 2-BAYT: numpy vektör derleyiciyle lane-çiftleri (kesin).
  (3) ÇAPRAZ-FETCH 2-BAYT: ε-MITM (lineerleştirilmiş) + sağkalan kesin doğrulama
      + ε-oranı örneklemesi.
Doğrulama: derleyici ↔ skalar motor bitwise çapraz-kanıt.
"""
import json
import sys
import numpy as np
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
from v415_1a_boru_motoru import (borulari_kur, RESET_EBX, IMG, va2off,
                                 W, REG32_SET, LANE)

K_ORIG = 0xf3faa6e0
K_TASARIM = 0x79d9bb98
DK_HEDEF = K_ORIG ^ K_TASARIM   # 0x8a231d78
REKEY_SON = 329

borular = borulari_kur()
N = len(borular)

# ---------- orijinal EBX yörüngesi ----------
EBX_ORIG = [RESET_EBX]
for a in borular:
    _, yeni, _, _, _ = a.replay(EBX_ORIG[-1])
    EBX_ORIG.append(yeni)
assert EBX_ORIG[-1] == K_ORIG

# ---------- post-rekey fetch tablosu ----------
fetchler = []   # (adım, EA, boyut, hedef)
for j in range(REKEY_SON, N):
    a = borular[j]
    if a.fetch:
        fetchler.append((j, a.fetch['ea'], a.fetch['boyut'], a.fetch['hedef']))
print(f'post-rekey fetch: {len(fetchler)}')

# bayt → kapsayan adımlar
kapama = {}
for (j, ea, boyut, hedef) in fetchler:
    for i in range(boyut):
        kapama.setdefault(ea + i, []).append(j)
baytlar = sorted(kapama)
print(f'atfüzyon uzayı: {len(baytlar)} bayt [{hex(baytlar[0])}, {hex(baytlar[-1])}]')

ORIG_BYTE = {}
for p in baytlar:
    ORIG_BYTE[p] = IMG[va2off(p)]

# ---------- skalar yürüyüş-replay (adım aralığı) ----------
def yuruyus_replay(yama, bas_adim=REKEY_SON):
    ebx = EBX_ORIG[bas_adim]
    for j in range(bas_adim, N):
        _, yeni, _, _, _ = borular[j].replay(ebx, yama=yama)
        ebx = yeni
    return ebx

def dk(yama, bas=REKEY_SON):
    return yuruyus_replay(yama, bas) ^ K_ORIG

# =============== (1) TEK-BAYT TARAMASI ===============
tek_tablo = {}      # (p, b') → Δk
tek_hit = []
etkili_bayt = set()
for p in baytlar:
    giris = min(kapama[p])
    for b in range(256):
        if b == ORIG_BYTE[p]:
            continue
        d = dk({p: b}, giris)
        tek_tablo[(p, b)] = d
        if d != 0:
            etkili_bayt.add(p)
        if d == DK_HEDEF:
            tek_hit.append({'poz': hex(p), 'bayt': hex(b),
                            'orig': hex(ORIG_BYTE[p])})
print(f'\n(1) TEK-BAYT: {len(tek_tablo):,} aday · etkili bayt: {len(etkili_bayt)}')
print(f'    Δk==hedef ({hex(DK_HEDEF)}) hit: {len(tek_hit)}')
for h in tek_hit:
    print('    ★', h)

# =============== (2) NUMPY DERLEYİCİ ===============
U32 = np.uint32
M32PY = 0xFFFFFFFF


def bayt_dizi(ea, boyut):
    return np.frombuffer(IMG[va2off(ea):va2off(ea) + 4], dtype=np.uint8).copy()


class VAdim:
    """Bir adımın vektörleştirilmiş replay'i — skalar motorla bitwise doğrulanır."""

    def __init__(self, a):
        self.a = a
        self.j = borular.index(a)
        self.ea = a.fetch['ea'] if a.fetch else None
        self.boyut = a.fetch['boyut'] if a.fetch else 0
        # soy talimatleri (lineage)
        from v415_1a2_duyarlilik import adim_analiz
        soy, _, _ = adim_analiz(a)
        self.ops = [a.emul[idx] for idx in sorted(soy)]
        self.donmus = dict(a.donmus)

    def calistir(self, bytes4, ebx):
        """bytes4: (n,4) uint8 (bu adımın fetch aralığı, yamalı) · ebx: (n,) u32.
        Dönüş: (delta (n,), yeni_ebx (n,))."""
        from capstone.x86_const import X86_OP_REG, X86_OP_IMM, X86_OP_MEM
        R = {ad: np.full(ebx.shape, self.donmus[ad], dtype=U32) for ad in self.donmus}
        R['ebx'] = ebx.astype(U32).copy()
        for (n, t, tur) in self.ops:
            mn, ops = t.mnemonic, t.operands
            if tur == 'FETCH':
                b = bytes4
                if self.boyut == 4:
                    v = (b[:, 0].astype(U32) | (b[:, 1].astype(U32) << U32(8)) |
                         (b[:, 2].astype(U32) << U32(16)) | (b[:, 3].astype(U32) << U32(24)))
                elif self.boyut == 1:
                    v = b[:, 0].astype(U32)
                elif self.boyut == 2:
                    v = b[:, 0].astype(U32) | (b[:, 1].astype(U32) << U32(8))
                hedef = self.a.fetch['hedef']
                self._yaz(R, hedef, v)
                continue
            # yardımcılar
            def oku(op):
                if op.type == X86_OP_REG:
                    ad = t.reg_name(op.reg)
                    return self._oku_reg(R, ad)
                if op.type == X86_OP_IMM:
                    return np.full(ebx.shape, op.imm & M32PY, dtype=U32)
                m = op.mem
                raise RuntimeError('derleyici: beklenmeyen mem operand')
            if mn == 'mov':
                self._yaz(R, t.reg_name(ops[0].reg), oku(ops[1]))
            elif mn in ('movzx', 'movsx'):
                v = oku(ops[1])
                if mn == 'movsx':
                    # (yalnız 8/16 → 32; nadiren)
                    pass
                self._yaz(R, t.reg_name(ops[0].reg), v)
            elif mn == 'lea':
                m = ops[1].mem
                toplam = np.zeros(ebx.shape, dtype=U32)
                if m.base != 0:
                    toplam = toplam + self._oku_reg(R, t.reg_name(m.base))
                if m.index != 0:
                    toplam = toplam + self._oku_reg(
                        R, t.reg_name(m.index)) * U32(m.scale)
                toplam = toplam + np.full(ebx.shape, m.disp & M32PY, dtype=U32)
                self._yaz(R, t.reg_name(ops[0].reg), toplam)
            elif mn in ('xor', 'or', 'and', 'add', 'sub'):
                x, y = oku(ops[0]), oku(ops[1])
                if mn == 'xor':
                    s = x ^ y
                elif mn == 'or':
                    s = x | y
                elif mn == 'and':
                    s = x & y
                elif mn == 'add':
                    s = x + y
                else:
                    s = x - y
                self._yaz(R, t.reg_name(ops[0].reg), s)
            elif mn == 'not':
                self._yaz(R, t.reg_name(ops[0].reg), ~oku(ops[0]))
            elif mn == 'neg':
                self._yaz(R, t.reg_name(ops[0].reg), U32(0) - oku(ops[0]))
            elif mn in ('inc', 'dec'):
                x = oku(ops[0])
                self._yaz(R, t.reg_name(ops[0].reg),
                          x + np.full(ebx.shape, 1, dtype=U32) if mn == 'inc'
                          else x - np.full(ebx.shape, 1, dtype=U32))
            elif mn == 'rol':
                x = oku(ops[0])
                k = ops[1].imm if ops[1].type == X86_OP_IMM else None
                gen = self._genislik(t.reg_name(ops[0].reg))
                kk = k % gen if k is not None else 0
                msk = np.full(x.shape, (1 << gen) - 1, dtype=U32)
                xx = x & msk
                s = ((xx << U32(kk)) | (xx >> U32(gen - kk))) & msk if kk else xx
                self._yaz(R, t.reg_name(ops[0].reg), s, gen)
            elif mn == 'ror':
                x = oku(ops[0])
                k = ops[1].imm if ops[1].type == X86_OP_IMM else 0
                gen = self._genislik(t.reg_name(ops[0].reg))
                kk = k % gen if gen else 0
                msk = np.full(x.shape, (1 << gen) - 1, dtype=U32)
                xx = x & msk
                s = ((xx >> U32(kk)) | (xx << U32(gen - kk))) & msk if kk else xx
                self._yaz(R, t.reg_name(ops[0].reg), s, gen)
            elif mn == 'bswap':
                x = oku(ops[0])
                s = ((x & U32(0xff)) << U32(24)) | ((x & U32(0xff00)) << U32(8)) | \
                    ((x >> U32(8)) & U32(0xff00)) | ((x >> U32(24)) & U32(0xff))
                self._yaz(R, t.reg_name(ops[0].reg), s)
            else:
                raise RuntimeError(f'derleyici: {mn} {t.op_str}')
        yeni = R['ebx']
        delta = yeni ^ ebx.astype(U32)
        return delta, yeni

    def _genislik(self, ad):
        return 32 if ad in REG32_SET else LANE[ad][2]

    def _oku_reg(self, R, ad):
        if ad in REG32_SET:
            return R[ad]
        tam, sh, bit = LANE[ad]
        return (R[tam] >> U32(sh)) & U32((1 << bit) - 1)

    def _yaz(self, R, ad, deger, gen=None):
        if ad in REG32_SET:
            R[ad] = deger.astype(U32)
        else:
            tam, sh, bit = LANE[ad]
            maske = U32(((1 << bit) - 1) << sh)
            R[tam] = (R[tam] & ~maske) | ((deger.astype(U32) << U32(sh)) & maske)


print('\n(2) derleyici kuruluyor (adım 329-359)...')
vadimlar = {j: VAdim(borular[j]) for j in range(REKEY_SON, N)}

# ---- derleyici doğrulaması: rastgele (bytes4, ebx) ↔ skalar ----
rng = np.random.default_rng(415)
dogrulama_hata = 0
for j in range(REKEY_SON, N):
    va = vadimlar[j]
    if not va.a.fetch:
        continue
    for deneme in range(30):
        b4 = rng.integers(0, 256, size=(64, 4), dtype=np.uint8)
        ebx = rng.integers(0, 2**32, size=64, dtype=np.uint64).astype(np.uint32)
        d_v, _ = va.calistir(b4, ebx)
        # skalar karşılaştırma: aynı girişlerle
        for i in range(64):
            yama = {}
            ea, boyut = va.ea, va.boyut
            for kk in range(boyut):
                yama[ea + kk] = int(b4[i, kk])
            d_s, _, _, _, _ = borular[j].replay(int(ebx[i]), yama=yama)
            if int(d_v[i]) != d_s:
                dogrulama_hata += 1
                print(f'  UYUŞMAZLIK adım {j} örnek {i}: v={hex(int(d_v[i]))} s={hex(d_s)}')
                break
print(f'derleyici doğrulama: {dogrulama_hata} uyumsuzluk (beklenen 0)')

# =============== (2) AYNI-FETCH 2-BAYT (vektör) ===============
def fetch_bytes4(j, n, yama_pos=None, yama_val=None):
    """Adım j fetch'inin (n,4) bytes4 dizisi — orig, isteğe göre 2 pozisyon yamalı."""
    ea, boyut = vadimlar[j].ea, vadimlar[j].boyut
    b4 = np.tile(bayt_dizi(ea, 4), (n, 1))
    if yama_pos is not None:
        for pos, val in zip(yama_pos, yama_val):
            d = pos - ea
            if 0 <= d < 4:
                b4[:, d] = val
    return b4


def vector_yuruyus(bas, bytes4_map, ebx0, n):
    """bas..359 vektör replay. bytes4_map: adım → (n,4) dizi."""
    ebx = np.full(n, ebx0, dtype=U32)
    for j in range(bas, N):
        va = vadimlar[j]
        if not va.a.fetch:
            d, yeni = va.calistir(None, ebx)  # fetch'siz adım — bytes4 yok
            ebx = yeni
            continue
        d, yeni = va.calistir(bytes4_map[j], ebx)
        ebx = yeni
    return ebx


ayni_hit = []
ayni_say = 0
print('\n(3) AYNI-FETCH 2-BAYT taraması...')
dword_fetchler = [(j, ea, boyut) for (j, ea, boyut, h) in fetchler if boyut == 4]
for (j, ea, boyut) in dword_fetchler:
    orig4 = bayt_dizi(ea, 4)
    for la in range(4):
        for lb in range(la + 1, 4):
            pa, pb = ea + la, ea + lb
            giris = min(min(kapama.get(pa, [j])), min(kapama.get(pb, [j])))
            va_grid = np.arange(256, dtype=np.uint8).reshape(256, 1)
            vb_grid = np.arange(256, dtype=np.uint8).reshape(1, 256)
            n = 256 * 256
            va_flat = np.repeat(va_grid.flatten(), 256)      # (65536,)
            vb_flat = np.tile(vb_grid.flatten(), 256)        # (65536,)
            # bytes4 haritası: her adım için orig + yamalı pozisyonlar
            b4map = {}
            for s in range(giris, N):
                vs = vadimlar[s]
                if not vs.a.fetch:
                    continue
                b4map[s] = fetch_bytes4(s, n, (pa, pb), (va_flat, vb_flat))
            k_final = vector_yuruyus(giris, b4map, EBX_ORIG[giris], n)
            dk_arr = (k_final.astype(np.uint64) ^ K_ORIG).astype(np.uint32)
            ayni_say += n
            # tam-ikili-değişim filtresi + hedef
            both = (va_flat != orig4[la]) & (vb_flat != orig4[lb])
            hitler = np.nonzero((dk_arr == np.uint32(DK_HEDEF)) & both)[0]
            for idx in hitler:
                ayni_hit.append({'adim': j, 'fetch': hex(ea),
                                 'pozlar': [hex(pa), hex(pb)],
                                 'degerler': [hex(int(va_flat[idx])),
                                              hex(int(vb_flat[idx]))],
                                 'orig': [hex(int(orig4[la])), hex(int(orig4[lb]))]})
    print(f'  fetch {hex(ea)} (adım {j}) tamam · hit={len(ayni_hit)}')
print(f'aynı-fetch 2-bayt: {ayni_say:,} aday · hit: {len(ayni_hit)}')
for h in ayni_hit:
    print('    ★', h)

# =============== (3) ÇAPRAZ-FETCH ε-MITM ===============
print('\n(4) ÇAPRAZ-FETCH 2-BAYT ε-MITM...')
tek_liste = [(p, b, d) for (p, b), d in tek_tablo.items() if d != 0]
print(f'tek-bayt etkili aday: {len(tek_liste):,}')
# MITM: Δk(p1,b1) ⊕ Δk(p2,b2) == DK_HEDEF
beklenen = len(tek_liste) ** 2 / 2 / 2**32
print(f'şans beklentisi (çiftler): {beklenen:.4f}')
mapA = {}
for (p, b, d) in tek_liste:
    mapA.setdefault(d, []).append((p, b))
bulunan = []
for (p2, b2, d2) in tek_liste:
    hedef2 = DK_HEDEF ^ d2
    for (p1, b1) in mapA.get(hedef2, []):
        if p1 < p2:
            bulunan.append((p1, b1, p2, b2))
print(f'ε-MITM aday çift: {len(bulunan)}')
# kesin doğrulama
dogru_cift = []
for (p1, b1, p2, b2) in bulunan:
    d = dk({p1: b1, p2: b2}, min(min(kapama[p1]), min(kapama[p2])))
    if d == DK_HEDEF:
        dogru_cift.append({'pozlar': [hex(p1), hex(p2)],
                           'degerler': [hex(b1), hex(b2)],
                           'orig': [hex(ORIG_BYTE[p1]), hex(ORIG_BYTE[p2])]})
print(f'KESİN doğrulanan çift: {len(dogru_cift)}')
for h in dogru_cift:
    print('    ★', h)

# ε-oranı ölçümü
ornek = []
tekler = [(p, b) for (p, b), d in tek_tablo.items() if d != 0]
rng2 = np.random.default_rng(715)
idxler = rng2.choice(len(tekler), size=min(400, len(tekler)), replace=False)
es_sifir = 0
es_toplam = 0
for i in idxler:
    for j in idxler:
        if i >= j:
            continue
        (p1, b1), (p2, b2) = tekler[i], tekler[j]
        if p1 == p2:
            continue
        d_ikisi = dk({p1: b1, p2: b2}, min(min(kapama[p1]), min(kapama[p2])))
        eps = d_ikisi ^ tek_tablo[(p1, b1)] ^ tek_tablo[(p2, b2)]
        es_toplam += 1
        if eps == 0:
            es_sifir += 1
        if es_toplam >= 400:
            break
    if es_toplam >= 400:
        break
print(f'ε-oranı örneklemesi: {es_sifir}/{es_toplam} çiftte ε=0 '
      f'({100*es_sifir/max(1,es_toplam):.1f}%)')

# =============== ÇIKTILAR ===============
ozet = {
    'uzay': {'bayt': len(baytlar), 'aralik': [hex(baytlar[0]), hex(baytlar[-1])],
             'etkili_bayt': len(etkili_bayt)},
    'tek_bayt': {'aday': len(tek_tablo), 'hit': tek_hit,
                 'sans_beklenti': len(tek_tablo) / 2**32},
    'ayni_fetch': {'aday': ayni_say, 'hit': ayni_hit,
                   'sans_beklenti': ayni_say / 2**32},
    'capraz_mitm': {'aday_cift': len(bulunan), 'dogrulanan': dogru_cift,
                    'sans_beklenti': beklenen,
                    'eps_sifir_orani': f'{es_sifir}/{es_toplam}'},
    'dk_hedef': hex(DK_HEDEF),
}
json.dump(ozet, open(f'{W}/v415_1b_tarama_ozet.json', 'w'), indent=1)
json.dump({f'{p}|{b}': hex(d) for (p, b), d in tek_tablo.items()},
          open(f'{W}/v415_1b_tekbayt_tablo.json', 'w'))
print('\n→ v415_1b_tarama_ozet.json · v415_1b_tekbayt_tablo.json')
