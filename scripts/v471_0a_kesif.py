#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V471-0a: IMGUIM PROFİLİ KEŞFİ — İlk aile-DIŞI canlı örnek (vmpliproje.rar).

Girdi çifti (kullanıcı teslimi 2026-12-10):
  ImguimDemo.exe      935.424 B  PE32 EXE, 8 bölüm, EP 0x1a9b (özgün — ALTIN)
  ImguimDemo.vmp.exe 18.900.992 B  PE32 EXE, 10 bölüm, EP 0xb0c175 (paketli)

Amaç (rehber §6 Aşama D giriş ölçümleri):
  Ö27 bölüm mimarisi farkı (6 özgün akış + .Okv VM + .]9M EP + .rsrc korunmuş)
  Ö28 akış↔özgün bayt-özdeşliği (genelleme kanıtı — 6/6 beklenir)
  Ö29 PACKER_INFO tablo yapısı (girdi sayısı, Src uzayı)
  Ö30 props konumu + tablo ham ofseti
  Ö31 EXE giriş noktası (DllMain imzası YOK — OEP aşaması boş kaldı; varyant gerekli)
  Ö32 sürüm işaretleri (VMProtect sürüm dizesi / SDK izleri)
  Ö33 IAT düzeni (.idata — özgün bölümde kalıcı IAT, SING tipi mi?)
  Ö34 .rsrc yeniden-inşa farkı (rsz 0x600→0x200; içerik farkı)
"""
import json
import os
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32  # noqa: E402

KOK = '/home/z/my-project'
ORIJ = f'{KOK}/work/vmpliproje/ImguimDemo.exe'
PAK = f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe'
CIKTI_DIZIN = f'{KOK}/work/v471'
os.makedirs(CIKTI_DIZIN, exist_ok=True)

D_orij = open(ORIJ, 'rb').read()
D_pak = open(PAK, 'rb').read()
pe_o = PE32(D_orij)
pe_p = PE32(D_pak)

rapor = {'girdi': {
    'orijinal': {'yol': ORIJ, 'boyut': len(D_orij),
                 'sha256': __import__('hashlib').sha256(D_orij).hexdigest()},
    'paketli': {'yol': PAK, 'boyut': len(D_pak),
                'sha256': __import__('hashlib').sha256(D_pak).hexdigest()},
}}


def bolum_tablosu(pe):
    return [{'ad': b.ad, 'va': b.va, 'vsz': b.vsz, 'rsz': b.rsz, 'ham': b.ham}
            for b in pe.bolumler]


def rva_ham(pe, rva):
    """RVA → ham ofset (bölüm tablosuyla)."""
    for b in pe.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
        # bölüm içi: ham veri sadece rsz kadar
            if rva - b.va < b.rsz:
                return b.ham + (rva - b.va)
            return None
    return None


rapor['bolumler'] = {'orijinal': bolum_tablosu(pe_o), 'paketli': bolum_tablosu(pe_p)}

# --- Ö29/Ö30: props + PACKER_INFO tablosu ------------------------------------
props = bytes.fromhex('5d00000001')
props_konumlar = []
k = D_pak.find(props)
while k >= 0:
    props_konumlar.append(k)
    k = D_pak.find(props, k + 1)

tablo_adaylari = []
for p in props_konumlar:
    for uzay, src in (('rva', pe_p.ham_rva(p)), ('ham', p)):
        if src is None:
            continue
        desen = struct.pack('<II', src, 5)
        k = D_pak.find(desen)
        while k >= 0:
            tablo_adaylari.append((uzay, k, p))
            k = D_pak.find(desen, k + 1)

tablo_raporu = []
akislar = []
for uzay, tablo_ham, props_ham in tablo_adaylari:
    girdiler = []
    for i in range(64):
        o = tablo_ham + i * 8
        if o + 8 > len(D_pak):
            break
        src, dst = struct.unpack_from('<II', D_pak, o)
        src_ham = rva_ham(pe_p, src) if uzay == 'rva' else (
            src if src < len(D_pak) else None)
        girdiler.append({'i': i, 'src': src, 'dst': dst, 'src_ham': src_ham,
                         'src_ham_gecerli': src_ham is not None})
        if src_ham is None and i > 0:
            break  # ilk geçersiz src = dizi sonu (Ö3 kuralı)
    gecerli = [g for g in girdiler if g['src_ham_gecerli']]
    if len(gecerli) < 2 or gecerli[0]['dst'] != 5:
        continue
    tablo_raporu.append({'uzay': uzay, 'tablo_ham': tablo_ham,
                         'props_ham': props_ham, 'girdi_sayisi': len(gecerli),
                         'girdiler': gecerli})
    # decode (ilk geçerli aday kazanır — araç aynı yolu izler)
    import lzma
    filtre = [{'id': lzma.FILTER_LZMA1, 'dict_size': 1 << 24,
               'lc': 3, 'lp': 0, 'pb': 2}]
    try:
        for g in gecerli[1:]:
            dec = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=filtre)
            akis = dec.decompress(D_pak[g['src_ham']:],
                                  max_length=512 * 1024 * 1024)
            akislar.append({'dst_rva': g['dst'], 'uzunluk': len(akis),
                            'akis': akis, 'girdi': g})
    except lzma.LZMAError as e:
        tablo_raporu[-1]['hata'] = str(e)
        akislar = []

rapor['props'] = {'konumlar': props_konumlar, 'sayi': len(props_konumlar)}
rapor['tablo'] = tablo_raporu

# --- Ö28: akış ↔ özgün bölüm bayt-özdeşliği (GENELLEME KANITI) ----------------
karsilastirma = []
orij_bol = {b.ad: b for b in pe_o.bolumler}
akis_dst_bol = {}
for b in pe_p.bolumler:
    akis_dst_bol[b.va] = b
for a in akislar:
    dst = a['dst_rva']
    bol = akis_dst_bol.get(dst)
    sonuc = {'dst_rva': hex(dst), 'akis_uzunluk': a['uzunluk'],
             'paketli_bolum': bol.ad if bol else None}
    # özgün bölümde bu VA'da ne var?
    eslesen = None
    for b in pe_o.bolumler:
        if b.va <= dst < b.va + max(b.vsz, b.rsz):
            eslesen = b
            break
    if eslesen is not None:
        sonuc['orijinal_bolum'] = eslesen.ad
        # özgün ham içerik: dst'den itibaren bölüm ham verisi
        bas_ice = dst - eslesen.va
        ham_icerik = D_orij[eslesen.ham + bas_ice:eslesen.ham + eslesen.rsz]
        sonuc['orijinal_kalan'] = len(ham_icerik)
        # akış, dst'den bölümün ham sonuna KADAR olan kısmıyla eşleşmeli;
        # akış bölüm ham ucunu aşarsa ötesi sanal (VMP) verisidir
        n = min(len(a['akis']), len(ham_icerik))
        esit = a['akis'][:n] == ham_icerik[:n]
        sonuc['kapsam_esit'] = esit
        sonuc['kapsam_n'] = n
        sonuc['tasma'] = len(a['akis']) - n
    else:
        sonuc['orijinal_bolum'] = None  # VMP-ekli (.Okv) — özgün karşılıksız
        sonuc['tasma'] = a['uzunluk']
    karsilastirma.append(sonuc)
rapor['akis_karsilastirma'] = karsilastirma

# --- Ö31: EXE giriş noktası analizi -------------------------------------------
ep_rva = pe_o.ep_rva
ep_ham = rva_ham(pe_o, ep_rva)
ep_bayt = D_orij[ep_ham:ep_ham + 48]
# decoded .text akışında ara
text_akis = None
for a in akislar:
    bol = akis_dst_bol.get(a['dst_rva'])
    if bol and bol.ad == '.text':
        text_akis = a
adaylar = []
if text_akis:
    i = 0
    while True:
        i = text_akis['akis'].find(ep_bayt[:8], i)
        if i < 0:
            break
        adaylar.append(text_akis['dst_rva'] + i)
        i += 1
rapor['oep'] = {
    'orijinal_ep_rva': hex(ep_rva), 'ep_ham': hex(ep_ham),
    'ep_bayt48': ep_bayt.hex(),
    'decoded_textte_ep_ilk8_konum_rva': [hex(x) for x in adaylar],
    'not': 'EXE girişi DllMain değil — CRT başlangıç; aile imzası (55 8B EC 83 '
           '7D 0C 01 75) bu profilde YOK — asama_oep EXE-varyantı gerekir (Ö31)',
}

# --- Ö32: sürüm işaretleri ----------------------------------------------------
isaretler = {}
for ad, D in (('orijinal', D_orij), ('paketli', D_pak)):
    bulunan = []
    for sabit in (b'VMProtect', b'vmprotect', b'VMProtectSDK',
                  b'vmpprotected', b'3.5.1', b'3.6', b'3.7', b'3.8', b'3.9'):
        k = D.find(sabit)
        if k >= 0:
            bulunan.append({'dize': sabit.decode('latin1'), 'ham': hex(k),
                            'bağlam': D[max(0, k - 16):k + 32].hex()})
    isaretler[ad] = bulunan
rapor['surum_isaretleri'] = isaretler

# --- Ö33: IAT (.idata decoded) ------------------------------------------------
idata_akis = None
for a in akislar:
    bol = akis_dst_bol.get(a['dst_rva'])
    if bol and bol.ad == '.idata':
        idata_akis = a
iat_rapor = {'bolum': '.idata', 'akis_uzunluk':
             idata_akis['uzunluk'] if idata_akis else None}
if idata_akis:
    dwordlar = struct.unpack_from('<%dI' % (idata_akis['uzunluk'] // 4),
                                  idata_akis['akis'][:idata_akis['uzunluk'] // 4 * 4])
    gecerli = [d for d in dwordlar
               if any(b.va <= d < b.va + max(b.vsz, b.rsz)
                      for b in pe_o.bolumler)]
    iat_rapor['gecerli_rva_dword'] = len(gecerli)
    iat_rapor['ornek'] = [hex(d) for d in gecerli[:8]]
rapor['iat'] = iat_rapor

# --- Ö34: .rsrc farkı ----------------------------------------------------------
o_rsrc = orij_bol.get('.rsrc')
p_rsrc = next((b for b in pe_p.bolumler if b.ad == '.rsrc'), None)
if o_rsrc and p_rsrc:
    rapor['rsrc'] = {
        'orijinal': {'va': hex(o_rsrc.va), 'vsz': o_rsrc.vsz, 'rsz': o_rsrc.rsz},
        'paketli': {'va': hex(p_rsrc.va), 'vsz': p_rsrc.vsz, 'rsz': p_rsrc.rsz},
        'icerik_esit': D_orij[o_rsrc.ham:o_rsrc.ham + o_rsrc.rsz] ==
                       D_pak[p_rsrc.ham:p_rsrc.ham + p_rsrc.rsz],
        'not': 'VMProtect kaynakları yeniden-inşa eder (Ö34) — fark beklenir',
    }

# --- düz metin import (Mod A) decoded .rdata ----------------------------------
import re
rdata_akis = next((a for a in akislar
                   if akis_dst_bol.get(a['dst_rva'])
                   and akis_dst_bol[a['dst_rva']].ad == '.rdata'), None)
if rdata_akis:
    isimler = re.findall(rb'[\w\-\.]{4,60}\.dll',
                         rdata_akis['akis'], re.IGNORECASE)
    rapor['duzmetin_dll_rdata'] = sorted({x.decode() for x in isimler})

with open(f'{CIKTI_DIZIN}/v471_0a_sonuc.json', 'w') as f:
    json.dump(rapor, f, ensure_ascii=False, indent=1, default=str)

# --- insan-okur özet -----------------------------------------------------------
print('=== V471-0a IMGUIM KEŞİF ===')
print('props konum sayısı:', len(props_konumlar),
      [hex(x) for x in props_konumlar])
for t in tablo_raporu:
    print(f"tablo[{t['uzay']}] ham={hex(t['tablo_ham'])} girdi={t['girdi_sayisi']}"
          f" (props ham {hex(t['props_ham'])})")
    for g in t['girdiler']:
        print(f"  g{g['i']}: src=0x{g['src']:x} dst=0x{g['dst']:x} "
              f"src_ham={hex(g['src_ham']) if g['src_ham'] is not None else 'YOK'}")
print('--- akış↔özgün karşılaştırma (Ö28) ---')
for s in karsilastirma:
    print(f"  dst={s['dst_rva']} {s['paketli_bolum']:<8} akis={s['akis_uzunluk']:>9} "
          f"orij={str(s['orijinal_bolum']):<8} kapsam_esit={s.get('kapsam_esit')} "
          f"n={s.get('kapsam_n')} taşma={s['tasma']}")
print('--- OEP (Ö31) ---')
print('  orijinal EP:', rapor['oep']['orijinal_ep_rva'],
      'bayt:', rapor['oep']['ep_bayt48'][:32])
print('  decoded .text içinde ilk-8 eşleşme:', rapor['oep']['decoded_textte_ep_ilk8_konum_rva'])
print('--- sürüm işaretleri (Ö32) ---')
for ad, lst in isaretler.items():
    print(f'  {ad}: {len(lst)}', [x["dize"] for x in lst][:8])
print('--- IAT (Ö33) ---', iat_rapor)
print('--- .rsrc (Ö34) ---', rapor.get('rsrc', {}).get('icerik_esit'))
print('--- düzmetin DLL (.rdata) ---', rapor.get('duzmetin_dll_rdata'))
print('JSON →', f'{CIKTI_DIZIN}/v471_0a_sonuc.json')
