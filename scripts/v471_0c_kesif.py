#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V471-0c: IMGUIM PROFİL SINIFLANDIRMASI — koçan türleri + CRT başlangıcı.

Soru: 162 işlev bölgesinin KAÇI saf import-koçanı (ff25/ff15 → push/e8),
kaçı başka? CRT başlangıcı (özgün EP thunk hedefi) çözülmüş .text'te
yaşıyor mu? En büyük 611 B bölge ne?

  Ö40 koçan tür envanteri (import-koçanı / yönlendirme / diğer)
  Ö41 özgün EP hedefi (CRT başlangıcı) çözülmüş .text içinde bayt-özdeş mi?
  Ö42 en büyük 5 bölgenin içeriği (sanallaştırılmış işlev adayı mı?)
  Ö43 .Okv çözülmüş akışının ilk baytları (VM veri başı — başlık/varlık deseni)
"""
import json
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32  # noqa: E402
import lzma

KOK = '/home/z/my-project'
D_orij = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
D_pak = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
pe_o = PE32(D_orij)
pe_p = PE32(D_pak)

p_ham = D_pak.find(bytes.fromhex('5d00000001'))
props_rva = pe_p.ham_rva(p_ham)
tablo_ham = D_pak.find(struct.pack('<II', props_rva, 5))
girdiler = []
for i in range(64):
    src, dst = struct.unpack_from('<II', D_pak, tablo_ham + i * 8)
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

o_text_ham = 0x400
o_text = D_orij[o_text_ham:o_text_ham + 0xb7a00]
p_text = akislar[0x1000]

# dif bölgeleri (V471-0b ile aynı yöntem)
def dif_bolgeleri(a, b, bosluk=32):
    n = min(len(a), len(b))
    ham = []
    i = 0
    while i < n:
        if a[i] != b[i]:
            j = i
            while j < n and a[j] != b[j]:
                j += 1
            ham.append([i, j - i])
            i = j
        else:
            i += 1
    out = []
    for s, u in ham:
        if out and s - (out[-1][0] + out[-1][1]) <= bosluk:
            out[-1][1] = s + u - out[-1][0]
        else:
            out.append([s, u])
    return out

bolgeler = dif_bolgeleri(o_text, p_text)

# --- Ö40: koçan türleri --------------------------------------------------------
turler = {'import-jmp-ff25': 0, 'import-call-ff15': 0, 'diger-opcode': {}}
for s, u in bolgeler:
    bas = o_text[s:s + 6]
    if bas[:2] == b'\xff\x25':
        turler['import-jmp-ff25'] += 1
    elif bas[:2] == b'\xff\x15':
        turler['import-call-ff15'] += 1
    else:
        anahtar = bas[:1].hex()
        turler['diger-opcode'][anahtar] = turler['diger-opcode'].get(anahtar, 0) + 1

# --- Ö41: özgün EP hedefi (CRT başlangıcı) -------------------------------------
ep_rva = pe_o.ep_rva
thunk = o_text[ep_rva - 0x1000:ep_rva - 0x1000 + 5]
rel = struct.unpack('<i', thunk[1:5])[0]
crt_rva = ep_rva + 5 + rel
crt_ice = crt_rva - 0x1000
# çözülmüş .text'te CRT konumu bayt-özdeş mi? (32 bayt)
esit32 = o_text[crt_ice:crt_ice + 32] == p_text[crt_ice:crt_ice + 32]
# CRT bölgesi dif kümesinde mi?
crt_bolge = next(((s, u) for s, u in bolgeler if s <= crt_ice < s + u), None)
# yeni thunk hedefi (VM'ye)
yeni_thunk = p_text[ep_rva - 0x1000:ep_rva - 0x1000 + 5]
yeni_rel = struct.unpack('<i', yeni_thunk[1:5])[0]
yeni_hedef_rva = ep_rva + 5 + yeni_rel

# --- Ö42: en büyük 5 bölge -----------------------------------------------------
buyukler = sorted(bolgeler, key=lambda x: -x[1])[:5]
buyuk_rapor = []
for s, u in buyukler:
    buyuk_rapor.append({
        'ofset': hex(s), 'rva': hex(0x1000 + s), 'uzunluk': u,
        'orijinal_32': o_text[s:s + 32].hex(),
        'cozulmus_32': p_text[s:s + 32].hex(),
        'esit_mi': o_text[s:s + u] == p_text[s:s + u],
    })

# --- Ö43: .Okv ilk baytları -----------------------------------------------------
okv = akislar[0xe8000]
# yaygın VM başlık desenleri
vm_bas = okv[:64]
# .Okv içinde dword analizi — ilk 0x10000'de desen
ilk_dwordler = struct.unpack_from('<16I', okv, 0)

rapor = {
    'kocan_turleri': turler,
    'bolge_sayisi': len(bolgeler),
    'ep_thunk': {
        'ep_rva': hex(ep_rva),
        'orijinal_hedef_rva': hex(crt_rva),
        'yeni_hedef_rva': hex(yeni_hedef_rva),
        'yeni_hedef_bolum': '.Okv (VM)' if 0xe8000 <= yeni_hedef_rva < 0xac5cdc
        else ('.]9M' if 0xacf000 <= yeni_hedef_rva else 'dış'),
        'crt_baslangic': {
            'rva': hex(crt_rva),
            'cozulmus_textte_32_bayt_esit': esit32,
            'dif_bolgesinde': crt_bolge is not None,
            'dif_bolge': (hex(crt_bolge[0]), crt_bolge[1]) if crt_bolge else None,
            'orijinal_baytlar': o_text[crt_ice:crt_ice + 16].hex(),
        },
    },
    'en_buyuk_5_bolge': buyuk_rapor,
    'okv_ilk_64_bayt': vm_bas.hex(),
    'okv_ilk_dwordler': [hex(x) for x in ilk_dwordler],
}

with open(f'{KOK}/work/v471/v471_0c_sonuc.json', 'w') as f:
    json.dump(rapor, f, ensure_ascii=False, indent=1)

print('=== V471-0c PROFİL SINIFLANDIRMASI ===')
print('koçan türleri:', turler['import-jmp-ff25'], 'ff25 ·',
      turler['import-call-ff15'], 'ff15 · diğer:',
      dict(sorted(turler['diger-opcode'].items(), key=lambda x: -x[1])[:6]))
print('toplam bölge:', len(bolgeler))
e = rapor['ep_thunk']
print('EP thunk:', e['ep_rva'], '→ özgün hedef', e['orijinal_hedef_rva'],
      '/ yeni hedef', e['yeni_hedef_rva'], e['yeni_hedef_bolum'])
c = e['crt_baslangic']
print('CRT başlangıcı', c['rva'], '· çözülmüş .text 32B eşit:', c['cozulmus_textte_32_bayt_esit'],
      '· dif bölgesinde:', c['dif_bolgesinde'], c['dif_bolge'])
print('CRT baytları:', c['orijinal_baytlar'])
print('--- en büyük 5 bölge ---')
for b in buyuk_rapor:
    print(f"  {b['rva']} +{b['uzunluk']}  orij:{b['orijinal_32'][:24]}…")
    print(f"             çöz:{b['cozulmus_32'][:24]}…")
print('--- .Okv ilk 64 bayt ---', rapor['okv_ilk_64_bayt'])
print('JSON → work/v471/v471_0c_sonuc.json')
