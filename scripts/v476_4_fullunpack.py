#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V476-4: x1 — ImguimDemo.vmp.exe → FULLUNPACK (referanssız) + derin karşılaştırma.

Kural (kullanıcı): kopya ÇEKME — özgün dosyadan hiçbir bayt kopyalanmaz;
özgün yalnız KARŞILAŞTIRMA (fark ölçümü) için okunur.
Adımlar:
  1) tespit→lzma→bölüm: bölümleri malzemeleştir (mevcut boru hattı)
  2) OEP: CRT imza taraması (B6) → EP-thunk yeniden yazımı (e9 hedefi)
  3) çıktı: download/ImguimDemo.vmp_FULLUNPACK.exe
  4) karşılaştırma: .text / .rdata (8 bölge DERİN) / .idata / .rsrc / EP
"""
import json
import os
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394.asama_bolum import bolum_asamasi
from vmp394.asama_oep import oep_asamasi
from vmp394 import kb as kb_modul

KOK = '/home/z/my-project'
pak_yolu = f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe'
orj_yolu = f'{KOK}/work/vmpliproje/ImguimDemo.exe'
pak_veri = open(pak_yolu, 'rb').read()
orj_veri = open(orj_yolu, 'rb').read()
kb = kb_modul.kb_yukle()
pak_pe = PE32(pak_veri)
orj_pe = PE32(orj_veri)

# ── 1) malzemeleştirme ────────────────────────────────────────────────
akislar, _d, _k = lzma_asamasi(pak_pe, kb)
yeni_veri, malzese = bolum_asamasi(pak_pe, akislar)
print(f"1) malzemeleşen bölüm: {malzese}")
tam = bytearray(yeni_veri)

# ── 2) OEP ayırtıcı (3 aday) + EP alanı yazımı ────────────────────────
tam_pe = PE32(bytes(tam))
girdi_sha = __import__('hashlib').sha256(pak_veri).hexdigest()
oep = oep_asamasi(tam_pe, akislar, kb, girdi_sha=girdi_sha)
adaylar = [int(x, 16) if isinstance(x, str) else x for x in oep.get('adaylar', [])]
print("2) OEP adayları (CRT imza):", [hex(a) for a in adaylar])
ep_off = struct.unpack_from('<I', tam, 0x3c)[0] + 0x18 + 0x10
ep_rva_pak = struct.unpack_from('<I', tam, ep_off)[0]
print("   paketli EP alanı =", hex(ep_rva_pak), "(VMP girişi — .text içinde)")


def oep_puanla(tam, rva):
    """Yapısal ayırtıcı (referanssız): cc-dolgu öncesi + 55 8b ec sonrası
    + saçma rel32 cezası (e9 rel<0x10)."""
    off = 0x400 + (rva - 0x1000)
    blok = bytes(tam[off - 4:off + 24])
    p = 0
    if blok[:4] == b'\xcc\xcc\xcc\xcc':
        p += 2
    if b'\x55\x8b\xec' in blok[8:20]:
        p += 2
    i = 0
    while i + 5 <= len(blok):
        if blok[i] in (0xe8, 0xe9):
            rel = struct.unpack_from('<i', blok, i + 1)[0]
            if 0 < rel < 0x10 or -0x10 < rel < 0:
                p -= 3
            if abs(rel) > 0x1000000:
                p -= 1
            break
        i += 1
    return p


puanlar = {a: oep_puanla(tam, a) for a in adaylar}
print("   yapısal puan:", {hex(a): p for a, p in puanlar.items()})
oep_sec = max(puanlar, key=puanlar.get) if puanlar else None
if oep_sec is not None:
    # EP alanını doğrudan OEP'ye yaz (özgün: EP=dolayımlı thunk@0x1a9b;
    # FULLUNPACK: EP doğrudan CRT — dürüst not, fark tablosuna işlenir)
    struct.pack_into('<I', tam, ep_off, oep_sec)
    print("   EP alanı yazıldı →", hex(oep_sec))

# ── 3) çıktı ─────────────────────────────────────────────────────────
out_yolu = f'{KOK}/download/ImguimDemo.vmp_FULLUNPACK.exe'
with open(out_yolu, 'wb') as f:
    f.write(bytes(tam))
import hashlib
sha = hashlib.sha256(bytes(tam)).hexdigest()
print(f"3) yazıldı: {out_yolu} · {len(tam)} bayt · sha256={sha[:16]}…")

# ── 4) karşılaştırma (özgün — yalnız fark ölçümü) ─────────────────────
print("\n4) KARŞILAŞTIRMA — FULLUNPACK vs özgün ImguimDemo.exe")
orj_bolum = {b.ad: b for b in orj_pe.bolumler}


def bolum_al(pe, veri, ad):
    for b in pe.bolumler:
        if b.ad == ad:
            return veri[b.ham:b.ham + b.rsz], b
    return None, None


def fark_bolgeleri(a, b, gap=16):
    ofsetler = []
    n = min(len(a), len(b))
    i = 0
    while i < n:
        if a[i] != b[i]:
            ofsetler.append(i)
        i += 1
    bolgeler = []
    if ofsetler:
        bas = ofsetler[0]
        onceki = ofsetler[0]
        for f in ofsetler[1:]:
            if f - onceki > gap:
                bolgeler.append((bas, onceki - bas + 1))
                bas = f
            onceki = f
        bolgeler.append((bas, onceki - bas + 1))
    return bolgeler, len(ofsetler), n


rapor = {}
for ad in ('.text', '.rdata', '.idata', '.rsrc'):
    yeni, byn = bolum_al(tam_pe, bytes(tam), ad)
    eski, besk = bolum_al(orj_pe, orj_veri, ad)
    if yeni is None or eski is None:
        print(f"  {ad}: bölüm yok — atlandı")
        continue
    bolgeler, nfark, n = fark_bolgeleri(yeni, eski)
    rapor[ad] = {'fark_bayt': nfark, 'boyut': n, 'bolge': len(bolgeler),
                 'oran': round(100 * nfark / max(1, n), 3)}
    print(f"  {ad:<8} fark {nfark}/{n} (%{100*nfark/n:.3f}) · bölge {len(bolgeler)}")

# ── 4a) .rdata derin: 8 bölgenin kimliği ──────────────────────────────
print("\n4a) .rdata fark bölgeleri — DERİN analizi (ilk kez):")
yeni_rd, _ = bolum_al(tam_pe, bytes(tam), '.rdata')
eski_rd, brd = bolum_al(orj_pe, orj_veri, '.rdata')
bolgeler, _, _ = fark_bolgeleri(yeni_rd, eski_rd)
rd_va = brd.va
for i, (bas, uz) in enumerate(bolgeler):
    eski8 = eski_rd[bas:bas + min(uz, 16)]
    yeni8 = yeni_rd[bas:bas + min(uz, 16)]
    rva = rd_va + bas
    # dword yorumlama — RVA uzayında bir yere mi işaret ediyor?
    dw_e = struct.unpack_from('<I', eski_rd, bas)[0] if uz >= 4 else 0
    dw_y = struct.unpack_from('<I', yeni_rd, bas)[0] if uz >= 4 else 0
    isaret = lambda v: next((f'{n}!{hex(v - b.va)}' for b in orj_pe.bolumler
                             for n in [b.ad] if b.va <= v < b.va + b.vsz), None)
    print(f"  bölge{i}: @{hex(rva)} uzunluk={uz}")
    print(f"    özgün : {eski8.hex(' ')}  dw={hex(dw_e)} {isaret(dw_e) or ''}")
    print(f"    yeni  : {yeni8.hex(' ')}  dw={hex(dw_y)} {isaret(dw_y) or ''}")

# ── 4b) .idata: yapı bazlı özet (bu turun keşfiyle) ───────────────────
print("\n4b) .idata özet (V476 keşfi: IAT+OFT dizileri şifreli, isimler sıyrılmış):")
yeni_id, bid = bolum_al(tam_pe, bytes(tam), '.idata')
eski_id, _ = bolum_al(orj_pe, orj_veri, '.idata')
id_va = bid.va
# özgün IAT/OFT yuva konumları
descs = []
p = 0xdba20
while True:
    oft, ts, fc, nrva, iat, boy = struct.unpack_from('<6I', orj_veri, p)
    if nrva == 0 and iat == 0:
        break
    descs.append((oft, iat))
    p += 20
yuva_toplam = 0
ayni_yuva = 0
for oft, iat in descs:
    off = iat - id_va
    n = 0
    while True:
        t = struct.unpack_from('<I', eski_id, off + n * 4)[0]
        if t == 0:
            break
        yuva_toplam += 1
        if struct.unpack_from('<I', yeni_id, off + n * 4)[0] == t:
            ayni_yuva += 1
        n += 1
print(f"  IAT yuvası: {yuva_toplam} · özgünle aynı kalan: {ayni_yuva}"
      f" (beş plaintext yuvası — V476-2 A-Test4)")
# isim tabloları bölgesi (0xe4620+): sıfır mı?
ust = yeni_id[0x620:]
nz = sum(1 for b_ in ust if b_)
print(f"  0xe4620+ (özgünde isim/dll tabloları): sıfır-olmayan {nz}/{len(ust)}")

# ── 4c) EP alanı ──────────────────────────────────────────────────────
print("\n4c) EP: özgün vs FULLUNPACK:")
o_ep = struct.unpack_from('<I', orj_veri, struct.unpack_from('<I', orj_veri, 0x3c)[0] + 0x18 + 0x10)[0]
o_off = 0x400 + (o_ep - 0x1000)
o_rel = struct.unpack_from('<i', orj_veri, o_off + 1)[0]
o_hedef = o_ep + 5 + o_rel
print(f"  özgün     : EP={hex(o_ep)} (thunk) → e9 {hex(o_hedef)} (CRT)")
n_ep = struct.unpack_from('<I', tam, ep_off)[0]
print(f"  FULLUNPACK: EP={hex(n_ep)} (doğrudan CRT — dolayımsız; dürüst fark: "
      f"özgün dolayımlıydı, 0x1a9b'daki e9 baytı bu yüzden kalır)")

json.dump({'rapor': rapor,
           'oep': hex(oep_sec) if oep_sec else None,
           'ep': hex(n_ep), 'sha256': sha,
           'rd_bolgeler': [(hex(rd_va + b), u) for b, u in bolgeler]},
          open(f'{KOK}/out/v476/fullunpack.json', 'w'), indent=1)
print(f"\nJSON → out/v476/fullunpack.json")
