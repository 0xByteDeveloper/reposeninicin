"""asama_oep — Aşama 5: OEP aday üretimi + 32/32 doğrulama (B6 protokolü).

Keşif: DllMain prolog imzası (V468-0c) · aile-bilinen değerler (Y60/Y63) ·
EP yazımı yalnız --oep-duzurt bayrağıyla, doğrulanmış adayla.
"""
from . import kb as kb_modul


def _profil(pe):
    """Bölüm adından aile profili: MOB (.retard*) / SING (.UzA*)."""
    for b in pe.bolumler:
        if b.ad.startswith('.retard'):
            return 'MOB'
        if b.ad.startswith('.UzA'):
            return 'SING'
    return None


def oep_asamasi(pe, akislar, kb):
    """OEP raporu: adaylar + bilinen değer karşılaştırması + 32/32."""
    desen = kb['oep']['dllmain_prolog_imzasi']['bayt']
    metin_bolum = pe.metin_bolumu()
    if metin_bolum is None or metin_bolum.va not in akislar:
        return {'adaylar': [], 'durum': '.text akışı yok — OEP taraması atlandı',
                'kanit': 'BL_04'}
    akis = akislar[metin_bolum.va]

    # aday üretimi (maskeli prolog taraması — 6d/7d iki varyant)
    adaylar = [metin_bolum.va + k for k in kb_modul.desen_ara(akis, desen)]
    adaylar_rva = [hex(a) for a in adaylar]

    # aile-bilinen değer
    profil = _profil(pe)
    bilinen = None
    if profil and profil in kb['oep']['aile_bilinen_degerler']:
        bilinen = kb_modul.hex_int(
            kb['oep']['aile_bilinen_degerler'][profil]['oep_rva'])
    bilinen_eslesme = (bilinen in adaylar) if bilinen is not None else None

    # 32/32 doğrulama (KB referans baytlarıyla — aile dosyaları için)
    dogrulama_32 = None
    if bilinen is not None and bilinen in adaylar:
        off = bilinen - metin_bolum.va
        bayt32 = akis[off:off + 32]
        referans_anahtari = f'{profil}_{bilinen:x}'
        referanslar = kb['oep'].get('olculmus_32bayt_v468', {})
        if referans_anahtari in referanslar:
            referans = kb_modul.bayt_dizisi(referanslar[referans_anahtari])
            dogrulama_32 = {'beklenen': referans_anahtari,
                            'birebir_32': bayt32 == referans,
                            'olculen': bayt32.hex()}
        else:
            dogrulama_32 = {'beklenen': referans_anahtari,
                            'birebir_32': None,
                            'not': 'KB referansı yok — bayt32 raporlandı',
                            'olculen': bayt32.hex()}

    # durum hükmü
    if bilinen_eslesme:
        durum = ('DOĞRULANDI — prolog adayı aile-bilinen değerle eşleşti'
                 + (' ve 32/32 birebir' if dogrulama_32 and
                    dogrulama_32['birebir_32'] else ''))
    elif adaylar:
        durum = (f'{len(adaylar)} aday — aile-bilinen değerle eşleşme YOK; '
                 'EP yazımı için insan onayı gerekir (B6 adım 4)')
    else:
        durum = 'adaya rastlanmadı — .text içinde DllMain prologu yok'

    return {
        'profil': profil,
        'adaylar': adaylar_rva,
        'aile_bilinen_oep': hex(bilinen) if bilinen is not None else None,
        'bilinen_adayda': bilinen_eslesme,
        'dogrulama_32': dogrulama_32,
        'durum': durum,
        'ep_yazimi': 'yalnız --oep-duzurt bayrağıyla, doğrulanmış adayla; '
                     'varsayılan altın düzen EP dokunmaz (V468-0d Ö7)',
        'kanit': 'Y18/Y60/Y63/B6 + V468-0c Ö9 · doc/BL_04_OEP.md',
    }
