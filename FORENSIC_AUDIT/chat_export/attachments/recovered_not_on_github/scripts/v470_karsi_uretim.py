#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V470: KARŞI-ÜRETİM KAPSÜLÜ — bilinen-ayarlı fikstür havuzu + tam doğrulama.

Y24/Y25 kapalı döngüsü (rehber §6 Aşama C): üretici (vmp394/uretici.py) aile
paketleme biçiminde YENİ dosyalar üretir; her ayarın gerçek bilgisi bilinir →
tespitçi/unpacker çıktısı bu gerçekle kanıtıyla karşılaştırılır.

Çıkışlar:
  work/karsi_uretim/<ayar>_packed.dll + <ayar>_altin.dll  (regresyon havuzu)
  knowledge/karsi_uretim.yaml                             (makine-okur kayıt)
  work/v393/v470_karsi_uretim_sonuc.json                  (ham sonuç — kanıt)

Kabul (rehber §6 C): "yeni dosya × 5 ayar: teşhis doğru + unpack tam".
"""
import hashlib
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, '/home/z/my-project')
from vmp394 import kb as kb_modul                     # noqa: E402
from vmp394.asama_bolum import bolum_asamasi          # noqa: E402
from vmp394.asama_import import import_asamasi        # noqa: E402
from vmp394.asama_lzma import lzma_asamasi            # noqa: E402
from vmp394.asama_oep import oep_asamasi              # noqa: E402
from vmp394.asama_tespit import tespit_asamasi        # noqa: E402
from vmp394.asama_tohum import tohum_asamasi          # noqa: E402
from vmp394.pe32 import PE32                          # noqa: E402
from vmp394.uretici import AYARLAR, ayar_listesi, kapsul_uret  # noqa: E402

KOK = '/home/z/my-project'
HAVUZ = os.path.join(KOK, 'work', 'karsi_uretim')
t0 = time.time()

kb = kb_modul.kb_yukle()
kb_modul.kb_dogrula(kb)
os.makedirs(HAVUZ, exist_ok=True)


def kabul_sinavi(packed, altin, b):
    """Bir ayarın TAM kabul zinceri: 7 kanıt halkası."""
    pe = PE32(packed)

    # K1 teşhis — PACKED 3.9.4 ailesi, 5/5
    t = tespit_asamasi(pe, kb)
    k1 = t['teshis'].startswith('PACKED — VMProtect 3.9.4') \
        and t['guven'] == '5/5'

    # K2 LZMA — tablo + akışlar; akış baytları altın içerikle birebir
    akislar, detay, _ = lzma_asamasi(pe, kb)
    pe_altin = PE32(altin)
    birebir = detay['akis_sayisi'] == b['akis_sayisi'] \
        and detay['src_yorumu'] == 'rva' \
        and detay['tablo_ham'] == b['tablo_ham']
    for va_hex, uz in b['akis_uzunluklari'].items():
        va = int(va_hex, 16)
        blg = next(x for x in pe_altin.bolumler
                   if x.va <= va < x.va + max(x.vsz, 1))
        if akislar.get(va) != altin[blg.ham:blg.ham + uz]:
            birebir = False
    k2 = birebir

    # K3 unpack TAM — yeniden-inşa ↔ bağımsız altın (bayt-özdeşlik)
    yeni, malz = bolum_asamasi(pe, akislar)
    k3 = hashlib.sha256(yeni).hexdigest() == b['altin_sha256'] \
        and len(malz) == b['malzelesen_sayisi']

    # K4 import — Mod A isimleri / Mod B key geri kazanımı (+ IAT)
    pe_m = PE32(yeni)
    imp = import_asamasi(pe_m, akislar, kb)
    if b['import_mod'] == 'A':
        tumu = [x for lst in imp['duzmetin_dll'].values() for x in lst]
        k4 = imp['mod'].startswith('A') and 'sbiedll.dll' in tumu
    else:
        y17 = imp['y17_saldırı']
        k4 = (imp['mod'].startswith('B') and len(y17) >= 2
              and y17[0]['key'] == b['y17']['key']
              and y17[0]['kaynak'] == 'ham_dosya')
    if b['iat']:
        k4 = k4 and imp['iat']['bolum'] == b['iat']['bolum'] \
            and imp['iat']['gecerli_rva_dword'] == b['iat']['gecerli_rva_dword']

    # K5 OEP — aday listesi gerçekle eşit + bilinen-yolu davranışı
    oep = oep_asamasi(pe_m, akislar, kb)
    k5 = sorted(oep['adaylar']) == sorted(b['adaylar']) \
        and b['oep_rva'] in oep['adaylar'] \
        and oep['bilinen_adayda'] == b['oep_bilinen_eslesme']

    # K6 tohum — üretilmiş dosyada da koşar (§6 bağımlılık notu)
    t_tohum = time.time()
    tohum = tohum_asamasi(pe_m, kb)
    tohum_sn = round(time.time() - t_tohum, 1)
    k6 = isinstance(tohum.get('site_sayisi'), int)

    # K7 dönüş yönü — altın dosya ACILMIS teşhis edilir
    k7 = tespit_asamasi(PE32(altin), kb)['teshis'].startswith('ACILMIS')

    return {
        'tespit_5_5': k1, 'lzma_akis_birebir': k2, 'unpack_altin_ozdes': k3,
        'import_dogrulama': k4, 'oep_adaylar': k5, 'tohum_kosusu': k6,
        'altin_acilmis': k7,
        'tam': bool(k1 and k2 and k3 and k4 and k5 and k6 and k7),
        'olculen': {
            'akis_sayisi': detay['akis_sayisi'],
            'malzelesen': len(malz),
            'dll_adlari': sorted({x for lst in imp['duzmetin_dll'].values()
                                  for x in lst}),
            'y17_bulgu': len(imp['y17_saldırı']),
            'y17_key': (imp['y17_saldırı'][0]['key']
                        if imp['y17_saldırı'] else None),
            'oep_adaylar': oep['adaylar'],
            'oep_bilinen_eslesme': oep['bilinen_adayda'],
            'iat_gecerli_rva_dword': (imp['iat'].get('gecerli_rva_dword')
                                      if b['iat'] else None),
            'tohum_site_sayisi': tohum.get('site_sayisi'),
            'tohum_bolum_secimi': tohum.get('bolum_secimi'),
            'tohum_sure_sn': tohum_sn,
        },
    }


# --- üretim + kabul turu --------------------------------------------------
sonuclar = {}
tum_tam = True
for ad in ayar_listesi():
    t_ayar = time.time()
    packed, altin, b = kapsul_uret(ad, kb)
    with open(os.path.join(HAVUZ, f'{ad}_packed.dll'), 'wb') as f:
        f.write(packed)
    with open(os.path.join(HAVUZ, f'{ad}_altin.dll'), 'wb') as f:
        f.write(altin)
    sonuc = kabul_sinavi(packed, altin, b)
    sonuc['sure_sn'] = round(time.time() - t_ayar, 1)
    sonuc['beklenen'] = b
    sonuclar[ad] = sonuc
    tum_tam = tum_tam and sonuc['tam']
    print(f"{ad:24s} {'TAM ✓' if sonuc['tam'] else 'EKSİK ✗'} "
          f"({sonuc['sure_sn']} sn) — tohum site="
          f"{sonuc['olculen']['tohum_site_sayisi']} "
          f"({sonuc['olculen']['tohum_sure_sn']} sn)")

# --- CLI duman: tek komut, tam hat (Ayar A) -------------------------------
r = subprocess.run(
    [sys.executable, '-m', 'vmp394', 'unpack',
     os.path.join(HAVUZ, 'A_mob_temel_packed.dll'), '--stage', 'all',
     '--cikti-dizin', os.path.join(KOK, 'out', 'v470_cli')],
    cwd=KOK, capture_output=True, text=True, timeout=900)
cli_tam = (r.returncode == 0)
print(f"CLI tek-komut            {'TAM ✓' if cli_tam else 'EKSİK ✗'} "
      f"(rc={r.returncode})")
if not cli_tam:
    print(r.stdout[-1500:])
    print(r.stderr[-1500:])

# --- KB kaydı (karsi_uretim.yaml) -----------------------------------------
def d(y):
    return f'"{y}"'


satirlar = [
    '# karsi_uretim.yaml — V470 karşı-üretim kapsülü kaydı (kapalı döngü Y24/Y25)',
    '# Üretici: vmp394/uretici.py — DETERMİNİSTİK (hashlib tohumları + LZMA',
    '# FORMAT_RAW); bu sha256ler yeniden-üretimle birebir çıkar',
    '# (tests/test_karsi_uretim.py test 15 çapraz-denetimi).',
    '# Havuz: work/karsi_uretim/ (regresyon dosyaları; yeniden üretilebilir).',
    'surum: 1',
    'kanit_kaynagi: "Y24, Y25, V470"',
    'kabul_kurali: "her ayar: tespit PACKED 5/5 + unpack altınla bayt-özdeş + '
    'import doğrulama (Mod A isim / Mod B key) + OEP aday gerçekle eşit + '
    'tohum koşusu hatasız + altın ACILMIS"',
    '',
    'ayarlar:',
]
for ad in ayar_listesi():
    bk = sonuclar[ad]['beklenen']
    kl = sonuclar[ad]
    satirlar += [
        f'  {ad}:',
        f'    aciklama: {d(AYARLAR[ad]["aciklama"])}',
        f'    profil: {bk["profil"]}',
        f'    packed_sha256: {d(bk["packed_sha256"])}',
        f'    packed_boyut: {bk["packed_boyut"]}',
        f'    altin_sha256: {d(bk["altin_sha256"])}',
        f'    altin_boyut: {bk["altin_boyut"]}',
        f'    oep_rva: {d(bk["oep_rva"])}',
        f'    oep_bilinen_eslesme: '
        + ('evet' if bk['oep_bilinen_eslesme'] else 'hayır'),
        f'    akis_sayisi: {bk["akis_sayisi"]}',
        f'    import_mod: {bk["import_mod"]}',
        '    kabul_tespit: ' + ('gecti' if kl['tespit_5_5'] else 'EKSIK'),
        '    kabul_unpack: '
        + ('gecti' if kl['unpack_altin_ozdes'] else 'EKSIK'),
        '    kabul_import: '
        + ('gecti' if kl['import_dogrulama'] else 'EKSIK'),
        '    kabul_oep: ' + ('gecti' if kl['oep_adaylar'] else 'EKSIK'),
        '    kabul_tohum: ' + ('gecti' if kl['tohum_kosusu'] else 'EKSIK'),
        '    kabul_altin_acilmis: '
        + ('gecti' if kl['altin_acilmis'] else 'EKSIK'),
        '',
    ]
with open(os.path.join(KOK, 'knowledge', 'karsi_uretim.yaml'), 'w',
          encoding='utf-8') as f:
    f.write('\n'.join(satirlar).rstrip() + '\n')

# KB geri-okuma denetimi (mini-ayrıştırıcı tanımalı)
kb2 = kb_modul.kb_yukle()
kb_modul.kb_dogrula(kb2)
assert len(kb2['karsi_uretim']['ayarlar']) == len(ayar_listesi()), \
    'karsi_uretim.yaml geri-okunamadı'

# --- ham sonuç ------------------------------------------------------------
json.dump(
    {'tur': 'V470 karşı-üretim kapsülü — kabul turu',
     'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
     'ayar_sayisi': len(ayar_listesi()),
     'tum_ayarlar_tam': bool(tum_tam),
     'cli_tek_komut_tam': bool(cli_tam),
     'kabul_halkalari': ['tespit 5/5', 'lzma akış birebir',
                         'unpack altın bayt-özdeş', 'import doğrulama',
                         'OEP aday gerçekle eşit', 'tohum koşusu',
                         'altın ACILMIS'],
     'sonuclar': sonuclar,
     'sure_sn': round(time.time() - t0, 1)},
    open(os.path.join(KOK, 'work', 'v393', 'v470_karsi_uretim_sonuc.json'),
         'w', encoding='utf-8'),
    indent=1, ensure_ascii=False)

print()
for ad in ayar_listesi():
    s = sonuclar[ad]
    halka = ' '.join('✓' if s[k] else '✗' for k in (
        'tespit_5_5', 'lzma_akis_birebir', 'unpack_altin_ozdes',
        'import_dogrulama', 'oep_adaylar', 'tohum_kosusu', 'altin_acilmis'))
    print(f'  {ad:24s} teşhis|akış|altın|import|oep|tohum|dönüş : {halka}')
print(f'\nTOPLAM: {"5/5 ayar TAM + CLI TAM" if tum_tam and cli_tam else "EKSİK VAR"}'
      f' · {time.time() - t0:.0f} sn')
sys.exit(0 if (tum_tam and cli_tam) else 1)
