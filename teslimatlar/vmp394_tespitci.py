#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V467: VMProtect 3.9.4 AİLE TESPİTÇİSİ + ÖZELLİK PARMAK İZİ (prototip).

Kullanım:
    python3 vmp394_tespitci.py <dosya> [<dosya2> ...] [--json]

Çıktı: her dosya için —
  · teşhis: PACKED (aynı packer ailesi) / ACILMIS (d önce unpack edilmiş) /
    TEMIZ / PE-DEGIL
  · güven skoru (0-5 yapısal imza)
  · özellik parmak izi: bölümler, EP, LZMA konumu, VM akış bölgesi, IAT ipucu

İmza temeli (V466-1 dört-ikili ölçümü + V365-V393 kanıt zinciri):
  S1 ≥3 bölüm vsz>0 & rsz=0        (MOB/SING packed'da birebir)
  S2 LZMA props 5D 00 00 00 01 tek konum (başlıksız LZMA akışı)
  S3 EP dev şifreli bölüm içinde (MOB .retard1, SING .UzA2)
  S4 bölüm ad ailesi .retard*/.UzA*/.vmp*
  S5 32-bit PE + IMAGE_FILE_DLL

Yanlış-pozitif direnci: imzalar İÇERİK değil YAPI üzerine — stub baytları
dosyadan dosyaya değişse de (3/4033 ortak — V466-1) yapı korunur.
"""
import json
import struct
import sys

LZMA_PROPS = b'\x5d\x00\x00\x00\x01'
AD_AILELERI = ('.retard', '.UzA', '.vmp', '.vmp0', '.vmp1', '.vmp2')


def pe_ayristir(veri):
    """PE başlıklarını ayrıştır; hata olursa None."""
    if len(veri) < 0x40 or veri[:2] != b'MZ':
        return None
    e_lfanew = struct.unpack_from('<I', veri, 0x3c)[0]
    if e_lfanew + 24 > len(veri) or veri[e_lfanew:e_lfanew + 4] != b'PE\0\0':
        return None
    n_bolum = struct.unpack_from('<H', veri, e_lfanew + 6)[0]
    karakteristik = struct.unpack_from('<H', veri, e_lfanew + 22)[0]
    opt_boyut = struct.unpack_from('<H', veri, e_lfanew + 20)[0]
    opt = e_lfanew + 24
    sihirli = struct.unpack_from('<H', veri, opt)[0]
    if sihirli != 0x10b:            # yalnız 32-bit (bu aile 32-bit)
        return {'hata': 'PE32-DEGIL', 'sihirli': hex(sihirli)}
    ep_rva = struct.unpack_from('<I', veri, opt + 16)[0]
    bolumler = []
    bt = opt + opt_boyut
    for i in range(n_bolum):
        o = bt + i * 40
        if o + 40 > len(veri):
            break
        ad = veri[o:o + 8].rstrip(b'\0').decode('ascii', errors='replace')
        vsz, va, rsz = struct.unpack_from('<III', veri, o + 8)
        bolumler.append({'ad': ad, 'vsz': vsz, 'va': va, 'rsz': rsz})
    return {'ep_rva': ep_rva, 'bolumler': bolumler,
            'dll': bool(karakteristik & 0x2000), '32bit': True}


def tespit(yol):
    """Tek dosya teşhisi + parmak izi."""
    veri = open(yol, 'rb').read()
    sonuc = {'dosya': yol, 'boyut': len(veri)}
    pe = pe_ayristir(veri)
    if pe is None:
        sonuc.update({'teshis': 'PE-DEGIL', 'guven': 0,
                      'not': 'MZ/PE başlığı yok'})
        return sonuc
    if 'hata' in pe:
        sonuc.update({'teshis': 'PE-DEGIL', 'guven': 0, 'not': pe['hata']})
        return sonuc

    bolumler = pe['bolumler']
    ep = pe['ep_rva']

    # --- S1: RSZ=0 deseni ---------------------------------------------------
    rsz0 = [b for b in bolumler if b['vsz'] > 0 and b['rsz'] == 0]
    s1 = len(rsz0) >= 3

    # --- S2: LZMA props tek konum ------------------------------------------
    lzma_konum = [i for i in range(len(veri) - 5)
                  if veri[i:i + 5] == LZMA_PROPS]
    s2 = (len(lzma_konum) >= 1)

    # --- S3: EP dev ham-veri bölgesi içinde --------------------------------
    ep_bolum = None
    for b in bolumler:
        if b['va'] <= ep < b['va'] + max(b['vsz'], 1):
            ep_bolum = b
            break
    s3 = False
    vm_akis = None
    ham_veri_bolumler = [b for b in bolumler if b['rsz'] >= 0x100000]
    if ham_veri_bolumler:
        vm_akis = max(ham_veri_bolumler, key=lambda b: b['rsz'])
        if ep_bolum is not None and vm_akis is not None:
            s3 = (ep_bolum['ad'] == vm_akis['ad'])

    # --- S4: bölüm ad ailesi ------------------------------------------------
    ad_eslesme = [b['ad'] for b in bolumler
                  if any(b['ad'].startswith(a) for a in AD_AILELERI)]
    s4 = len(ad_eslesme) >= 1

    # --- S5: 32-bit DLL -----------------------------------------------------
    s5 = pe['dll']

    imzalar = {'S1_rsz0_deseni': s1,
               'S2_lzma_props': s2,
               'S3_ep_vm_akisinda': s3,
               'S4_ad_ailesi': bool(ad_eslesme),
               'S5_32bit_dll': s5}
    skor = sum(imzalar.values())

    # --- teşhis -------------------------------------------------------------
    if skor >= 4 and s1:
        tes = 'PACKED — VMProtect 3.9.4 AİLESİ'
    elif skor >= 3 and s1:
        tes = 'PACKED — VMProtect ailesi (muhtemel)'
    elif not s1 and s2 and vm_akis and ad_eslesme:
        tes = ('ACILMIS — bölümler maddeleşmiş, VM akışı hâlâ paketli '
               '(önceden unpack edilmiş kopya)')
    else:
        tes = 'TEMIZ / FARKLI PACKER'

    # --- parmak izi ---------------------------------------------------------
    iat_ipucu = None
    for b in bolumler:
        if 0x400 <= b['rsz'] <= 0x2000 and b['rsz'] > 0 and b['vsz'] < 0x2000:
            if b['ad'] not in ('.reloc', '.rsrc'):
                iat_ipucu = {'bolum': b['ad'], 'boyut': hex(b['rsz']),
                             'yorum': 'ham-verili küçük bölüm — IAT adayı '
                                      '(SING .UzA1 düzeni)'}

    sonuc.update({
        'teshis': tes,
        'guven': f'{skor}/5',
        'imzalar': imzalar,
        'parmak_izi': {
            'ep_rva': hex(ep),
            'ep_bolumu': ep_bolum['ad'] if ep_bolum else None,
            'bolumler': [{'ad': b['ad'], 'vsz': hex(b['vsz']),
                          'rsz': hex(b['rsz'])} for b in bolumler],
            'lzma_props_konum': [hex(k) for k in lzma_konum[:3]],
            'rsz0_bolumler': [b['ad'] for b in rsz0],
            'vm_akis_bolumu': {'ad': vm_akis['ad'], 'rsz': hex(vm_akis['rsz'])}
                              if vm_akis else None,
            'ad_ailesi_eslesme': ad_eslesme,
            'iat_ipucu': iat_ipucu,
            'not': ('dispatch profili / mutasyon sitesi / complexity katmanı '
                    'statik taramayla ÇIKMAZ — devirt hattı (Y13/Y32/Y167) '
                    'gerekir; bu çıktı YAPISAL parmak izidir'),
        },
    })
    return sonuc


def main():
    args = [a for a in sys.argv[1:] if a != '--json']
    json_mod = '--json' in sys.argv
    if not args:
        print(__doc__)
        sys.exit(1)
    tumu = [tespit(yol) for yol in args]
    if json_mod:
        print(json.dumps(tumu, indent=1, ensure_ascii=False))
    else:
        for s in tumu:
            print(f"### {s['dosya']} ({s['boyut']:,} B)")
            print(f"  TEŞHİS: {s['teshis']}  [güven {s.get('guven', '?')}]")
            if 'imzalar' in s:
                imz = ' · '.join(f"{k.split('_', 1)[1]}={'✓' if v else '✗'}"
                                 for k, v in s['imzalar'].items())
                print(f"  imzalar: {imz}")
                pz = s['parmak_izi']
                print(f"  EP={pz['ep_rva']} ({pz['ep_bolumu']}) · "
                      f"LZMA@{pz['lzma_props_konum']} · "
                      f"VM akış: {pz['vm_akis_bolumu']['ad'] if pz['vm_akis_bolumu'] else '-'}"
                      f" · RSZ0: {pz['rsz0_bolumler']}")
                if pz['iat_ipucu']:
                    print(f"  IAT ipucu: {pz['iat_ipucu']['bolum']} "
                          f"({pz['iat_ipucu']['boyut']})")
            print()


if __name__ == '__main__':
    main()
