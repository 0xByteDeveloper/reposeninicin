#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V474-1: Aşama H adım-3 — VM stub gömülü API kimliği serimi (referanssız mod).

Bulgular bu betikle test edilir (BL_07 §4c):
  · Koçan deseni: `push reg; e8 rel32` → .Okv VM stub (Ö52).
  · Stub prologu (bu tur): 1-2 tek-bayt push/pop/pushfd + `mov reg, imm32`
    (B8+r) — büyük imm32 = API kimliği adayı (VMProtect import-hash).
  · Hipotez-1: aynı API'nin stub'ları AYNI imm32 taşır (korelasyon testi).
  · Hipotez-2: imm32 = isim-hash'i → hash fonksiyonu bulunursa referanssız
    çözümleme (hash tablosu) mümkün.

Kanıt zinciri: Ö52-Ö55 (V473) + BL_07 Aşama H planı adım-5 (Y73 VIP serimi
yerine stub-prolog kimliği — ilk ölçüm).
"""
import json
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, '/home/z/my-project')
from vmp394 import pe32, kb as kb_modul, asama_lzma, x86mini

KOK = '/home/z/my-project'
OKV_VA = 0xe8000


def imm32_bul(buf, gorunum=96, adim_siniri=20):
    """Stub başından doğrusal yürüyüş: ilk büyük imm32 (mov reg,imm32 /
    push imm32 / cmp reg,imm32). Dönüş: (deger, tur_metni, ofset) | None."""
    i = 0
    adim = 0
    while i < min(gorunum, len(buf) - 6) and adim < adim_siniri:
        boy, tur, a, b = x86mini.coz_hizli(buf, i, OKV_VA + i)
        if boy >= 5 and ((tur == 13 and b == 'imm') or
                         (tur == 9 and a == 'imm') or
                         (tur == 11 and ('imm' in (a, b)))):
            val = struct.unpack_from('<I', buf, i + boy - 4)[0]
            if val >= 0x10000:  # küçük sayılar junk (sayaç/index değil hash)
                return val, f'tur{tur}', i
        if boy == 0:
            boy = 1
        i += boy
        adim += 1
    return None


def main():
    pak = pe32.PE32(open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read())
    kb = kb_modul.kb_yukle()
    akislar, _detay, _kanit = asama_lzma.lzma_asamasi(pak, kb)
    okv = akislar[OKV_VA]
    print(f'.Okv decode: {len(okv):,} bayt')

    ENV = json.load(open(f'{KOK}/work/v473/v473_2_kocan_envanteri.json'))
    kocanlar = [k for k in ENV['kocanlar']
                if not k['paketli_ayni'] and k['vm_girisleri']]

    # --- her koçan → stub kimliği ---------------------------------------
    kayitlar = []
    kacmadi = 0
    for k in kocanlar:
        vm = int(k['vm_girisleri'][0]['vm_rva'], 16)
        off = vm - OKV_VA
        r = imm32_bul(okv[off:off + 96])
        if r is None:
            kacmadi += 1
            kayitlar.append({'api': k['api'], 'vm_rva': hex(vm),
                             'imm32': None})
            continue
        val, tur, ofs = r
        kayitlar.append({'api': k['api'], 'vm_rva': hex(vm),
                         'imm32': f'{val:#010x}', 'imm32_val': val,
                         'tur': tur, 'imm_ofset': ofs})

    print(f'koçan: {len(kocanlar)} · imm32 bulunan: '
          f'{len(kayitlar) - kacmadi} · kaçan: {kacmadi}')

    # --- Hipotez-1: API → imm32 tutarlılığı ------------------------------
    api2imm = defaultdict(set)
    imm2api = defaultdict(set)
    for r in kayitlar:
        if r['imm32'] is not None:
            api2imm[r['api']].add(r['imm32_val'])
            imm2api[r['imm32_val']].add(r['api'])
    tutarli = sum(1 for s in api2imm.values() if len(s) == 1)
    print(f'\nbenzersiz API: {len(api2imm)} · tek-imm32 (tutarlı): {tutarli} '
          f'· çoklu: {len(api2imm) - tutarli}')
    print(f'benzersiz imm32: {len(imm2api)} · çakışan (aynı imm32, farklı '
          f'API): {sum(1 for s in imm2api.values() if len(s) > 1)}')

    # tutarsız örnekler
    for api, s in list(api2imm.items()):
        if len(s) > 1:
            print(f'  ÇOKLU {api}: {[hex(v) for v in sorted(s)][:4]}')
    for imm, s in list(imm2api.items()):
        if len(s) > 1:
            print(f'  ÇAKIŞMA {imm:#x}: {sorted(s)[:3]}')

    # --- aynı-imm32 stub sayısı dağılımı ---------------------------------
    dag = Counter(len(v) for v in imm2api.values())
    print(f'\nimm32 başına API sayısı dağılımı: {dict(sorted(dag.items()))}')
    dag2 = Counter(len(v) for v in api2imm.values())
    print(f'API başına imm32 sayısı dağılımı: {dict(sorted(dag2.items()))}')

    json.dump({
        'kocan': len(kocanlar),
        'imm32_bulunan': len(kayitlar) - kacmadi,
        'kacan': kacmadi,
        'benzersiz_api': len(api2imm),
        'tek_imm32_tutarli': tutarli,
        'benzersiz_imm32': len(imm2api),
        'imm32_cakisan': sum(1 for s in imm2api.values() if len(s) > 1),
        'ornekler': [{k: v for k, v in r.items() if k != 'imm32_val'}
                     for r in kayitlar[:24]],
        'esleme': {api: [hex(v) for v in sorted(s)]
                   for api, s in sorted(api2imm.items())[:64]},
    }, open(f'{KOK}/work/v473/v474_1_stub_kimlik.json', 'w'),
        ensure_ascii=False, indent=1)
    print('\nJSON → work/v473/v474_1_stub_kimlik.json')


if __name__ == '__main__':
    main()
