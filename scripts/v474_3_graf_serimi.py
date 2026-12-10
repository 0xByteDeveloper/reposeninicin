#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V474-3: Aşama H adım-3 — gerçek-akış graf yürüyüşü (decoy eleyici).

Bulgu (V474-1/2 düzeltmesi): stub'taki ilk e8'den SONRAki kod decoy —
`add dword [esp+4], imm32` dönüş adresini yamalar, gerçek akış derine
gider. Bu betik ucuz graf yürüyüşü yapar:
  sev-0: stub (push reg; e8 T1)
  sev-1: T1 gövdesi — ilk e8'i bul → T2
  sev-2: T2 gövdesi — ilk `mov reg,imm32` (B8+r) / push imm32 değerini al
Dönüş: her koçan için (T1, T2, imm32) — API başına kesişim testi.
"""
import json
import struct
import sys
from collections import defaultdict

sys.path.insert(0, '/home/z/my-project')
from vmp394 import pe32, kb as kb_modul, asama_lzma, x86mini

KOK = '/home/z/my-project'
OKV_VA = 0xe8000
OKV_UST = OKV_VA + 0x9e5cdc


def e8_hedef(okv, rva, pencere=64, adim=12):
    """rva'dan doğrusal yürüyüş: ilk e8-rel32 hedefi (decoy olabilir ama
    sev-0/1 için akışın ilk dalış noktası)."""
    off = rva - OKV_VA
    i = 0
    n = 0
    while i < pencere and n < adim and off + i + 5 < len(okv):
        b = okv[off + i]
        if b == 0xe8:
            rel = struct.unpack_from('<i', okv, off + i + 1)[0]
            h = rva + i + 5 + rel
            if OKV_VA <= h < OKV_UST:
                return h, i
        boy, tur, a, bb = x86mini.coz_hizli(okv, off + i, rva + i)
        if boy == 0:
            boy = 1
        i += boy
        n += 1
    return None, None


def ilk_b8_imm(okv, rva, pencere=80, adim=14):
    """rva'dan yürüyüş: ilk B8+r imm32 (mov reg,imm32) değeri."""
    off = rva - OKV_VA
    i = 0
    n = 0
    while i < pencere and n < adim and off + i + 5 < len(okv):
        b = okv[off + i]
        if 0xb8 <= b <= 0xbf:
            return struct.unpack_from('<I', okv, off + i + 1)[0], i, b - 0xb8
        boy, tur, a, bb = x86mini.coz_hizli(okv, off + i, rva + i)
        if boy == 0:
            boy = 1
        i += boy
        n += 1
    return None, None, None


def main():
    pak = pe32.PE32(open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read())
    kb = kb_modul.kb_yukle()
    akislar, _, _ = asama_lzma.lzma_asamasi(pak, kb)
    okv = akislar[OKV_VA]

    ENV = json.load(open(f'{KOK}/work/v473/v473_2_kocan_envanteri.json'))
    kocanlar = [k for k in ENV['kocanlar']
                if not k['paketli_ayni'] and k['vm_girisleri']]

    api_veri = defaultdict(list)
    for k in kocanlar:
        vm = int(k['vm_girisleri'][0]['vm_rva'], 16)
        t1, _ = e8_hedef(okv, vm)
        if t1 is None:
            api_veri[k['api']].append({'vm': hex(vm), 't1': None})
            continue
        t2, _ = e8_hedef(okv, t1)
        imm = None
        if t2 is not None:
            imm, _, reg = ilk_b8_imm(okv, t2)
        api_veri[k['api']].append({
            'vm': hex(vm), 't1': hex(t1),
            't2': hex(t2) if t2 else None,
            'imm': f'{imm:#010x}' if imm is not None else None,
            'imm_val': imm})

    # --- istatistik + kesişim -------------------------------------------
    istat = {'t1_var': 0, 't2_var': 0, 'imm_var': 0, 'toplam': 0}
    api_imm = defaultdict(list)
    for api, kayitlar in api_veri.items():
        for r in kayitlar:
            istat['toplam'] += 1
            if r.get('t1'):
                istat['t1_var'] += 1
            if r.get('t2'):
                istat['t2_var'] += 1
            if r.get('imm_val') is not None:
                istat['imm_var'] += 1
                api_imm[api].append(r['imm_val'])
    print('yürüyüş:', istat)

    tekles = {}
    for api, imm in sorted(api_imm.items()):
        if len(imm) == 1:
            tekles[api] = imm[0]
        else:
            benzer = len(set(imm)) == 1
            tekles[api] = imm[0] if benzer else None
            if benzer:
                tekles[api] = imm[0]
            else:
                # kesişim yerine: en sık değer + tekrar sayısı
                from collections import Counter
                c = Counter(imm)
                tekles[api] = f'KARIŞIK {c.most_common(3)}'
    tutarli = sum(1 for v in tekles.values() if isinstance(v, int))
    karisik = sum(1 for v in tekles.values() if not isinstance(v, int))
    print(f'imm çıkan API: {len(tekles)} · tutarlı: {tutarli} · karışık: {karisik}')

    # API'ler-arası çakışma
    deger_api = defaultdict(list)
    for api, v in tekles.items():
        if isinstance(v, int):
            deger_api[v].append(api)
    cak = {v: a for v, a in deger_api.items() if len(a) > 1}
    print(f'tutarlı değer-çakışması: {len(cak)}')
    for v, a in list(cak.items())[:8]:
        print(f'  {v:#x} → {a}')

    print('\nörnek tablo:')
    for api, v in list(tekles.items())[:14]:
        print(f'  {api} = {v if isinstance(v, int) else v}')

    json.dump({
        'istatistik': istat,
        'api_sayisi': len(api_veri),
        'imm_cikan_api': len(tekles),
        'tutarli': tutarli,
        'cakisma': {hex(v): a for v, a in cak.items()},
        'tablo': {api: (hex(v) if isinstance(v, int) else v)
                  for api, v in tekles.items()},
        'ham_veri': {api: [{k: v for k, v in r.items() if k != 'imm_val'}
                           for r in kayitlar]
                     for api, kayitlar in api_veri.items()},
    }, open(f'{KOK}/work/v473/v474_3_graf_serim.json', 'w'),
        ensure_ascii=False, indent=1)
    print('JSON → work/v473/v474_3_graf_serim.json')


if __name__ == '__main__':
    main()
