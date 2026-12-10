#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V474-2: Aşama H adım-3 — diferansiyel imm32 serimi (kopyalar-arası kesişim).

Yöntem: her stub gövdesinden ilk 15 talimattaki TÜM imm32'ler toplanır
(mov reg,imm32 / push imm32 / cmp imm32 / arithmetic imm32). Aynı API'nin
kopyaları arasındaki KESİŞİM sabit kalan değeri verir — mutasyon kopyaya
özgü junk'ı eler. Çıktı: api → kesim değeri + doğruluk ölçümü.
"""
import json
import struct
import sys
from collections import defaultdict

sys.path.insert(0, '/home/z/my-project')
from vmp394 import pe32, kb as kb_modul, asama_lzma, x86mini

KOK = '/home/z/my-project'
OKV_VA = 0xe8000


def imm32_kumesi(buf, gorunum=120, adim_siniri=15):
    """Stub başından doğrusal yürüyüş: gömülü TÜM imm32 değerleri (küçük
    değerler dahil — hash aritmetikle bölünmüş olabilir)."""
    i = 0
    adim = 0
    degerler = []
    while i < min(gorunum, len(buf) - 6) and adim < adim_siniri:
        boy, tur, a, b = x86mini.coz_hizli(buf, i, OKV_VA + i)
        if boy >= 5 and ((tur == 13 and b == 'imm') or
                         (tur == 9 and a == 'imm') or
                         (tur == 11 and ('imm' in (a, b)))):
            degerler.append(struct.unpack_from('<I', buf, i + boy - 4)[0])
        if boy == 0:
            boy = 1
        i += boy
        adim += 1
    return degerler


def main():
    pak = pe32.PE32(open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read())
    kb = kb_modul.kb_yukle()
    akislar, _, _ = asama_lzma.lzma_asamasi(pak, kb)
    okv = akislar[OKV_VA]

    ENV = json.load(open(f'{KOK}/work/v473/v473_2_kocan_envanteri.json'))
    kocanlar = [k for k in ENV['kocanlar']
                if not k['paketli_ayni'] and k['vm_girisleri']]

    api_kumeler = defaultdict(list)      # api -> [frozenset(imm32) per kopya]
    for k in kocanlar:
        vm = int(k['vm_girisleri'][0]['vm_rva'], 16)
        off = vm - OKV_VA
        degerler = imm32_kumesi(okv[off:off + 120])
        if degerler:
            api_kumeler[k['api']].append(frozenset(degerler))

    print(f'API (imm32 çıkan kopya): {len(api_kumeler)}')
    kesim_sonuc = {}
    istat = {'tek_kopya': 0, 'bos_kesim': 0, 'tek_deger': 0, 'coklu': 0}
    for api, kumeler in sorted(api_kumeler.items()):
        if len(kumeler) == 1:
            istat['tek_kopya'] += 1
            kesim_sonuc[api] = sorted(kumeler[0])
            continue
        it = iter(kumeler)
        kes = set(next(it)).intersection(*it)
        if not kes:
            istat['bos_kesim'] += 1
        elif len(kes) == 1:
            istat['tek_deger'] += 1
            kesim_sonuc[api] = [next(iter(kes))]
        else:
            istat['coklu'] += 1
            kesim_sonuc[api] = sorted(kes)
    print('istatistik:', istat)

    # tek-değer kesimler: API'ler-arası çakışma var mı?
    tekler = {a: v[0] for a, v in kesim_sonuc.items() if len(v) == 1}
    deger_api = defaultdict(list)
    for a, v in tekler.items():
        deger_api[v].append(a)
    cakisan = {v: a for v, a in deger_api.items() if len(a) > 1}
    print(f'tek-değer API: {len(tekler)} · değer-çakışması: {len(cakisan)}')
    for v, a in list(cakisan.items())[:6]:
        print(f'  {v:#x} → {a}')

    print('\nönekler (tek-değer):')
    for a, v in list(tekler.items())[:16]:
        print(f'  {a} = {v:#010x}')

    # çakışmasız tek-değer tablosu = referanssız çözümleme adayı
    temiz = {a: v for a, v in tekler.items()
             if len(deger_api[v]) == 1}
    print(f'\nÇAKIŞMASIZ tek-değer tablo: {len(temiz)} API')

    json.dump({
        'istatistik': istat,
        'tek_deger_sayisi': len(tekler),
        'cakisma': {hex(v): a for v, a in cakisan.items()},
        'temiz_tablo': {a: hex(v) for a, v in sorted(temiz.items())},
        'tum_kesimler': {a: [hex(x) for x in v]
                         for a, v in kesim_sonuc.items()},
    }, open(f'{KOK}/work/v473/v474_2_kesim_tablosu.json', 'w'),
        ensure_ascii=False, indent=1)
    print('JSON → work/v473/v474_2_kesim_tablosu.json')


if __name__ == '__main__':
    main()
