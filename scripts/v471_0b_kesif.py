#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V471-0b: IMGUIM SANALLAŞTIRMA AYAK İZİ — özgün ↔ çözülmüş akış difleri.

Önceki bulgu (V471-0a): .data/.tls/.00cfg akışları özgünle bayt-özdeş;
.text/.rdata/.idata FARKLI — VMProtect korumalı işlevleri VM koçanlarıyla
değiştirdi. Bu betik farkı ölçer:

  Ö35 .text dif bölgesi envanteri (yer/uzunluk/dağılım) + EP bölgesi durumu
  Ö36 koçan (stub) desen analizi — değiştirilen bölge başları
  Ö37 .Okv akışı başı: özgün .rsrc (0x0) + .reloc (0x1000) yerleşimi
  Ö38 .rdata/.idata dif oranı + yapı (IAT/bağlama tablosu yeniden yazımı)
  Ö39 sanallaştırma kapsamı: değişen bayt oranı, işlev-sayısı tahmini
"""
import json
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32  # noqa: E402

KOK = '/home/z/my-project'
D_orij = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
D_pak = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
pe_o = PE32(D_orij)

# akışları yeniden çöz (V471-0a sonucundan bağımsız, aynı reçete)
import lzma
props = bytes.fromhex('5d00000001')
p_ham = D_pak.find(props)
tablo_ham = D_pak.find(struct.pack('<II', pe_o and
                                   (lambda rva: rva)(0) or 0, 5))  # yer tutucu
# doğru yol: props RVA'sını bölümlerden hesapla
pe_p = PE32(D_pak)
props_rva = pe_p.ham_rva(p_ham)
tablo_ham = D_pak.find(struct.pack('<II', props_rva, 5))
girdiler = []
for i in range(64):
    o = tablo_ham + i * 8
    src, dst = struct.unpack_from('<II', D_pak, o)
    src_ham = None
    for b in pe_p.bolumler:
        if b.va <= src < b.va + max(b.vsz, b.rsz) and src - b.va < b.rsz:
            src_ham = b.ham + (src - b.va)
            break
    if src_ham is None and i > 0:
        break
    girdiler.append((src_ham, dst))

filtre = [{'id': lzma.FILTER_LZMA1, 'dict_size': 1 << 24, 'lc': 3, 'lp': 0, 'pb': 2}]
akislar = {}
for src_ham, dst in girdiler[1:]:
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=filtre)
    akislar[dst] = dec.decompress(D_pak[src_ham:], max_length=512 * 1024 * 1024)


def bol(pe, ad):
    for b in pe.bolumler:
        if b.ad == ad:
            return b
    return None


def dif_bolgeleri(a, b):
    """a↔b fark bölgeleri; dönen: (start, uz, a_farkli, b_farkli) listesi."""
    n = min(len(a), len(b))
    out = []
    i = 0
    while i < n:
        if a[i] != b[i]:
            j = i
            while j < n and a[j] != b[j]:
                j += 1
            out.append((i, j - i))
            i = j
        else:
            i += 1
    return out


def birlesik(bolgeler, bosluk=16):
    """yakın bölgeleri birleştir (işlev sınırı tahmini)."""
    out = []
    for s, u in bolgeler:
        if out and s - (out[-1][0] + out[-1][1]) <= bosluk:
            out[-1][1] = s + u - out[-1][0]
        else:
            out.append([s, u])
    return out


rapor = {}
# --- Ö35/Ö36: .text ----------------------------------------------------------
o_text = D_orij[bol(pe_o, '.text').ham:bol(pe_o, '.text').ham + bol(pe_o, '.text').rsz]
p_text = akislar[0x1000]
assert len(o_text) == len(p_text), (len(o_text), len(p_text))
ham_bolgeler = dif_bolgeleri(o_text, p_text)
islev_bolgeleri = birlesik(ham_bolgeler, 32)
ep_rva = pe_o.ep_rva
ep_ice = ep_rva - 0x1000
ep_bolge = next(((s, u) for s, u in islev_bolgeleri if s <= ep_ice < s + u), None)

# koçan desenleri: değişen bölge başında ne var?
desen_sayaci = {}
for s, u in islev_bolgeleri[:400]:
    bas = p_text[s:s + 12]
    for ad, d in (('push-imm32', b'\x68'), ('call-rel32', b'\xe8'),
                  ('jmp-rel32', b'\xe9'), ('jmp-short', b'\xeb'),
                  ('push-imm32+call', None)):
        if d and bas.startswith(d):
            desen_sayaci[ad] = desen_sayaci.get(ad, 0) + 1
            break
    else:
        ilk = bas[:2].hex()
        desen_sayaci['diğer:' + ilk] = desen_sayaci.get('diğer:' + ilk, 0) + 1

farkli_bayt = sum(u for _, u in ham_bolgeler)
rapor['text'] = {
    'boyut': len(o_text),
    'ham_fark_bayt': farkli_bayt,
    'ham_fark_oran': round(farkli_bayt / len(o_text) * 100, 3),
    'ham_bolge_sayisi': len(ham_bolgeler),
    'islev_bolge_sayisi': len(islev_bolgeleri),
    'islev_bolge_boyut_dagilimi': {
        'min': min(u for _, u in islev_bolgeleri) if islev_bolgeleri else 0,
        'max': max(u for _, u in islev_bolgeleri) if islev_bolgeleri else 0,
        'medyan': sorted(u for _, u in islev_bolgeleri)[len(islev_bolgeleri) // 2]
        if islev_bolgeleri else 0,
        'toplam': sum(u for _, u in islev_bolgeleri),
    },
    'ep_rva': hex(ep_rva), 'ep_icdeki': hex(ep_ice),
    'ep_fark_bolgesinde': ep_bolge is not None,
    'ep_bolge': (hex(ep_bolge[0]), ep_bolge[1]) if ep_bolge else None,
    'koçan_desenleri': desen_sayaci,
    'ilk_12_bolge': [{'ofset': hex(s), 'uzunluk': u,
                      'özgün': o_text[s:s + 8].hex(),
                      'yeni': p_text[s:s + 8].hex()}
                     for s, u in islev_bolgeleri[:12]],
}

# EP yakını koçan içeriği
rapor['text']['ep_koçan'] = {
    'orijinal_16': o_text[ep_ice:ep_ice + 16].hex(),
    'cozulmus_16': p_text[ep_ice:ep_ice + 16].hex(),
}

# --- Ö37: .Okv akışı başı -----------------------------------------------------
okv = akislar[0xe8000]
o_rsrc = bol(pe_o, '.rsrc')
o_reloc = bol(pe_o, '.reloc')
rsrc_esit = okv[:o_rsrc.rsz] == D_orij[o_rsrc.ham:o_rsrc.ham + o_rsrc.rsz]
# .reloc özgün VA 0xe9000 → .Okv içindeki konum = 0xe9000-0xe8000 = 0x1000
rel_ofs = o_reloc.va - 0xe8000
reloc_esit = okv[rel_ofs:rel_ofs + o_reloc.rsz] == \
    D_orij[o_reloc.ham:o_reloc.ham + o_reloc.rsz]
# .Okv'nin kalanı: sanal makine verisi
vm_bas = max(o_reloc.va + o_reloc.rsz - 0xe8000, o_rsrc.rsz)
rapor['okv'] = {
    'akis_uzunluk': len(okv),
    'basi_rsrc_esit': rsrc_esit,
    'reloc_konum_esit': reloc_esit,
    'reloc_ofset': hex(rel_ofs),
    'vm_veri_basi': hex(vm_bas),
    'not': 'Ö37 — .Okv akışı = özgün .rsrc + .reloc + VM verisi (paketli düzende '
           'birleştirilmiş sanal görüntü)',
}

# --- Ö38: .rdata/.idata -------------------------------------------------------
for ad, dst in (('.rdata', 0xb9000), ('.idata', 0xe4000)):
    o = bol(pe_o, ad)
    o_ham = D_orij[o.ham:o.ham + o.rsz]
    p_h = akislar[dst]
    n = min(len(o_ham), len(p_h))
    bolgeler = dif_bolgeleri(o_ham[:n], p_h[:n])
    fark = sum(u for _, u in bolgeler)
    rapor[ad.strip('.')] = {
        'boyut_orij': len(o_ham), 'boyut_akis': len(p_h),
        'fark_bayt': fark, 'fark_oran': round(fark / max(n, 1) * 100, 2),
        'bolge_sayisi': len(bolgeler),
        'ilk_8': [{'ofset': hex(s), 'uzunluk': u,
                   'orij': o_ham[s:s + 8].hex(), 'yeni': p_h[s:s + 8].hex()}
                  for s, u in bolgeler[:8]],
    }

# --- Ö39: özet ----------------------------------------------------------------
toplam_değişen = rapor['text']['islev_bolge_boyut_dagilimi']['toplam']
rapor['ozet'] = {
    'text_değişen_bayt': toplam_değişen,
    'text_değişen_oran': round(toplam_değişen / len(o_text) * 100, 2),
    'korunan_bölümler': ['.data', '.tls', '.00cfg'],
    'değişen_bölümler': ['.text', '.rdata', '.idata'],
    'not': 'Ö39 — sanallaştırma ayak izi: .text işlev bölgeleri koçanla değişti; '
           'EP thunk bölgesi değişim kümesinde → OEP statik prolog taramasıyla '
           'bu profilde geri gelmez (referans çiftten bilinen-değer yolu)',
}

with open(f'{KOK}/work/v471/v471_0b_sonuc.json', 'w') as f:
    json.dump(rapor, f, ensure_ascii=False, indent=1)

print('=== V471-0b SANALLAŞTIRMA AYAK İZİ ===')
t = rapor['text']
print(f".text: {t['boyut']} B · ham fark {t['ham_fark_bayt']} B "
      f"(%{t['ham_fark_oran']}) · {t['ham_bolge_sayisi']} ham / "
      f"{t['islev_bolge_sayisi']} işlev bölgesi")
print(f"  işlev bölge boyutu: min {t['islev_bolge_boyut_dagilimi']['min']} · "
      f"medyan {t['islev_bolge_boyut_dagilimi']['medyan']} · "
      f"max {t['islev_bolge_boyut_dagilimi']['max']} · "
      f"toplam {t['islev_bolge_boyut_dagilimi']['toplam']}")
print(f"  EP {t['ep_rva']} fark bölgesinde mi: {t['ep_fark_bolgesinde']}",
      t['ep_bolge'])
print('  EP özgün :', t['ep_koçan']['orijinal_16'])
print('  EP çözülmüş:', t['ep_koçan']['cozulmus_16'])
print('  koçan desenleri:', dict(list(sorted(
    t['koçan_desenleri'].items(), key=lambda x: -x[1]))[:10]))
for b in t['ilk_12_bolge'][:6]:
    print(f"    {b['ofset']} +{b['uzunluk']}: {b['özgün']} → {b['yeni']}")
print('--- .Okv (Ö37) ---', rapor['okv']['basi_rsrc_esit'],
      rapor['okv']['reloc_konum_esit'], 'VM veri başı',
      rapor['okv']['vm_veri_basi'])
print('--- .rdata ---', rapor['rdata']['fark_bayt'], 'B /',
      rapor['rdata']['fark_oran'], '% ·', rapor['rdata']['bolge_sayisi'], 'bölge')
for b in rapor['rdata']['ilk_8'][:4]:
    print(f"    {b['ofset']} +{b['uzunluk']}: {b['orij']} → {b['yeni']}")
print('--- .idata ---', rapor['idata']['fark_bayt'], 'B /',
      rapor['idata']['fark_oran'], '% ·', rapor['idata']['bolge_sayisi'], 'bölge')
for b in rapor['idata']['ilk_8'][:4]:
    print(f"    {b['ofset']} +{b['uzunluk']}: {b['orij']} → {b['yeni']}")
print('--- Ö39 ---', rapor['ozet']['text_değişen_oran'], '% .text değişti')
print('JSON → work/v471/v471_0b_sonuc.json')
