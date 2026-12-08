#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432-2c: ÜRETİCİ YAŞAMDÖNGÜSÜ YASASI — [EBP+4] akümülatörü.
GAP-4 kanıtı (v431u1 yazma dökümü): her döngüde üretici [EBP]/[EBP+4]
çiftine 5 imzalı yazma yapar (GAP-4 sırası ve değerleri):
  1. EAX_kolu : [EBP+4]=0xf9a30010 @0x10bbb5fa (yürüyüşten ~11.020 satır önce)
  2. ECX_kolu : [EBP]  =0x0600962a @0x10b6bd91 (yürüyüşten ~7.030 satır önce)
  3. RVA      : [EBP+4]=0x5c69c5   @0x10556666 (kelebek: NOT(ECX_kolu)^EAX_kolu)
  4. CRC      : [EBP+4]=0x7e61bb61 @0x106db47f (yürüyüş gövdesinin crc'si —
                commit crc'sine EŞİT — öz-checksum yasasının KÖKÜ:
                üretici yürüyüşten ÖNCE crc'yi hesaplıyor)
  5. TABAN    : [EBP+4]=0x105c69c5 @0x105da89a (tam 32-bit taban — yürüyüş
                DONGU_A satırındaki EAX ile BİREBİR)
Ayrıca: ECX_kolu − tohum(0xfffaec0a) = 0x0605aa20 (mod 2^32) — V431'in
"kalan bilinmeyeni"nin çözümü: 0x0605aa20 bir YAZMAÇ DEĞERİ DEĞİL (GAP-4
izinde 39.495 satır tarandı, hiçbir yazmaçta görünmedi) — üretim
zincirinin ECX koluna uyguladığı NET ETKİ (toplayıcı): tohum + M.
Bu betik: v432u1'in TÜM bantlarında 5-imzalı yasayı doğrular.
Çıktı: v432_2c_uretici_yasalar.json
"""
import gzip
import json

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
TOHUM = 0xfffaec0a
SONUC = {}

# imzalar: (eip, hedef_adres)
IMZALAR = [
    ('eax_kolu', '0x10bbb5fa', '0x2f7b58'),
    ('ecx_kolu', '0x10b6bd91', '0x2f7b54'),
    ('rva', '0x10556666', '0x2f7b58'),
    ('crc', '0x106db47f', '0x2f7b58'),
    ('taban', '0x105da89a', '0x2f7b58'),
]


def bantlar_ve_crcler():
    t = json.load(open(f'{W}/v432_1_b123_test.json'))
    walks = t['iz']['yuruyusler']
    commits = t['iz']['commitler']
    dong = {d['yuruyus_basi']: d for d in t['donguler']}
    out = []
    ci = 0
    for w in walks:
        while ci < len(commits) and commits[ci][0] < w[0]:
            ci += 1
        onceki = commits[ci - 1][0] if ci > 0 else 0
        # bu yürüyüşün komiti: donguler'de varsa oradan, yoksa commits listesinde
        kendi = dong.get(w[0], {})
        if kendi.get('commit_insn'):
            crc = int(kendi['commit_crc'], 16)
        else:
            sonraki = [c for c in commits if c[0] > w[0]]
            crc = sonraki[0][1] if sonraki else None
        out.append({'bas': onceki, 'yuruyus': w[0], 'taban': w[1], 'boyut': w[2],
                    'commit_crc': crc})
    return out


def bant_imza(yazma, b):
    """Banttaki 5 imzalı yazmayı bul (insn sırasıyla)."""
    bulunan = {}
    for e in yazma:
        if not (b['bas'] <= e[0] <= b['yuruyus']):
            continue
        for ad, eip, hedef in IMZALAR:
            if ad not in bulunan and e[4] == eip and e[1] == hedef:
                bulunan[ad] = {'insn': e[0], 'deger': int(e[3], 16)}
    return bulunan


def yasalari_dogrula(yazma, bantlar, etiket):
    son = []
    for b in bantlar:
        if b['bas'] < 101_000_000 or b['commit_crc'] is None:
            continue
        imza = bant_imza(yazma, b)
        if len(imza) < 5:
            son.append({'yuruyus': b['yuruyus'], 'etiket': etiket,
                        'eksik': [i[0] for i in IMZALAR if i[0] not in imza]})
            print(f"   @{b['yuruyus']:,}: EKSİK imza — {[i[0] for i in IMZALAR if i[0] not in imza]}")
            continue
        ecx_kolu = imza['ecx_kolu']['deger']
        eax_kolu = imza['eax_kolu']['deger']
        rva = imza['rva']['deger']
        crc = imza['crc']['deger']
        taban32 = imza['taban']['deger']
        kelebek = ((~ecx_kolu) & M32) ^ eax_kolu
        kayit = {
            'etiket': etiket, 'yuruyus': b['yuruyus'],
            'taban': hex(b['taban']), 'boyut': b['boyut'],
            'ecx_kolu': hex(ecx_kolu), 'eax_kolu': hex(eax_kolu),
            'rva_yazma': hex(rva), 'crc_yazma': hex(crc),
            'taban_yazma': hex(taban32),
            'imza_sira': [imza[i[0]]['insn'] for i in IMZALAR],
            'kelebek_ongoru': hex(kelebek),
            'kelebek_uyum': kelebek == rva == (b['taban'] & 0xFFFFFF),
            'crc_uyum': crc == b['commit_crc'],
            'taban_uyum': taban32 == b['taban'],
            'sira_uyum': (imza['eax_kolu']['insn'] < imza['ecx_kolu']['insn']
                          < imza['rva']['insn'] < imza['crc']['insn']
                          < imza['taban']['insn']),
            'M_etkisi': hex((ecx_kolu - TOHUM) & M32),
            'M_0x0605aa20': ((ecx_kolu - TOHUM) & M32) == 0x0605aa20}
        son.append(kayit)
        print(f"   @{b['yuruyus']:,}: ECX_kolu {kayit['ecx_kolu']} · EAX_kolu "
              f"{kayit['eax_kolu']} → kelebek {kayit['kelebek_ongoru']} ↔ RVA "
              f"{kayit['rva_yazma']} ↔ taban&FFFFFF {b['taban'] & 0xFFFFFF:#x} "
              f"{'✓' if kayit['kelebek_uyum'] else '✗'} · CRC {kayit['crc_yazma']}"
              f"{'✓' if kayit['crc_uyum'] else '✗'} · TABAN {kayit['taban_yazma']}"
              f"{'✓' if kayit['taban_uyum'] else '✗'} · sıra "
              f"{'✓' if kayit['sira_uyum'] else '✗'} · M "
              f"{kayit['M_etkisi']} {'✓' if kayit['M_0x0605aa20'] else '✗'}")
    return son


# ---- v432u1: TÜM bantlar ----
print('=== v432u1 bantları — üretici 5-imza yasası:')
y32 = json.load(open(f'{W}/v432u1_son_yazma.json'))
bantlar = bantlar_ve_crcler()
son32 = yasalari_dogrula(y32, bantlar, 'v432u1')
SONUC['v432u1_bantlari'] = son32

# ---- v431u1: GAP-4 (b121) aynı yasa ----
print('=== v431u1 GAP-4 (b121) — aynı yasa:')
y31 = json.load(open(f'{W}/v431u1_son_yazma.json'))
b4 = [{'bas': 101_765_521, 'yuruyus': 101_805_015, 'taban': 0x105c69c5,
       'boyut': 24_359, 'commit_crc': 0x7e61bb61}]
son31 = yasalari_dogrula(y31, b4, 'v431u1')
SONUC['v431u1_gap4'] = son31

# ---- özet ----
tam = [s for s in son32 + son31
       if s.get('kelebek_uyum') and s.get('crc_uyum')
       and s.get('taban_uyum') and s.get('sira_uyum')]
eksik = [s for s in son32 + son31 if 'eksik' in s]
SONUC['ozet'] = {
    'imza_tam': f"{len(tam)}/{len(son32) + len(son31) - len(eksik)}",
    'eksik_bant': len(eksik),
    'M_0x0605aa20_sabit': all(s.get('M_0x0605aa20') for s in son32 + son31
                              if 'M_0x0605aa20' in s),
    'not': '5-imza yasası: EAX_kolu → ECX_kolu → RVA(=NOT(ECX)^EAX) → CRC(=commit crc) → TABAN(=yürüyüş EAX) — üretici yürüyüşten ÖNCE crc+tabanı hazırlar; M=0x0605aa20 ECX kolunun tohuma NET ETKİSİ (yazmaçta görünmez — gömülü)'}
print(f"ÖZET: imza tam {len(tam)}/{len(son32) + len(son31) - len(eksik)} · "
      f"M sabit 0x0605aa20: {SONUC['ozet']['M_0x0605aa20_sabit']}")
json.dump(SONUC, open(f'{W}/v432_2c_uretici_yasalar.json', 'w'), indent=1)
print('→ v432_2c_uretici_yasalar.json')
