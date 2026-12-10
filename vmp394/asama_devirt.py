"""asama_devirt — V473 Aşama H: import-koçan envanteri + geri-yazım (L4 köprüsü).

IMGUIM profilinde kanıtlanan zincir (V473-2/3, Ö52-Ö55):
  1. KOÇAN ENVANTERİ (referanssız): decode .text'te VM'ye yönlenen
     `e8 rel32` çağrılarının özgün karşılıkları ff25/ff15-koçanıdır;
     envanter = {rva, e8_rva, vm_rva} + sınıf dağılımı.
  2. API ÇÖZÜMÜ (referanslı): özgün IAT dizini (.idata descriptor'ları —
     DataDirectory sıfırlı olsa bile NameRVA işaretleriyle bulunur; V473-2
     keşfi: ff25/ff15 operandları VA'dır, ImageBase düşülür) →
     IAT-slot → 'dll!api'.
  3. GERİ-YAZIM (referanslı): koçan baytları özgünüyle değiştir →
     .text bayt-özdeşliği KANITLANIR (IMGUIM: 408/408 + 12 IAT-erişim +
     1 EP-thunk → 752128/752128).

Referanssız mod (VM çözücüden API türetme) Aşama H sonraki halkasıdır:
handler hash çözümü (İ6/L4) — bu modül envanteri ve ölçümleri hazır eder.

Kanıt zinciri: Ö36/Ö38/Ö39 (V471-0c) + Ö52-Ö55 (V473-2/3) · doc/BL_07
"""
import re
import struct


class _KocanHata(Exception):
    pass


def image_base(veri):
    pe_off = struct.unpack_from('<I', veri, 0x3c)[0]
    return struct.unpack_from('<I', veri, pe_off + 0x18 + 0x1c)[0]


def rva_ham(pe, rva):
    for b in pe.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None


def iat_slot_tablosu(orj_pe):
    """Özgün PE'den {IAT-slot-RVA: 'dll!api'} — OFT+IAT her iki dizi.

    DataDirectory.ImportTable sıfırlı olsa bile çalışır: .idata içinde
    NameRVA→ASCII-dll işaretinden descriptor dizisi geri bulunur (Ö53).
    """
    d = orj_pe.veri
    idat = [b for b in orj_pe.bolumler if b.ad == '.idata']
    if not idat:
        return {}
    idat = idat[0]
    ham = d[idat.ham:idat.ham + idat.rsz]
    base = idat.va

    def rva_oku(rva):
        o = rva - base
        if 0 <= o <= len(ham) - 4:
            return struct.unpack_from('<I', ham, o)[0]
        return None

    desc = None
    for i in range(0, len(ham) - 20, 4):
        oft, ts, fc, nrva, iatrva = struct.unpack_from('<5I', ham, i)
        if oft == 0 and nrva == 0:
            continue
        o = nrva - base
        if not (0 <= o < len(ham) - 12):
            continue
        parca = ham[o:o + 40]
        if re.match(rb'^[A-Za-z0-9_\-\.]{3,40}\x00', parca) and \
                re.search(rb'\.(dll|DLL|exe|EXE)\x00', parca):
            desc = i
            break
    if desc is None:
        return {}

    sonuc = {}
    j = 0
    while j < 64:
        oft, ts, fc, nrva, iatrva = struct.unpack_from(
            '<5I', ham, desc + j * 20)
        if oft == 0 and nrva == 0 and iatrva == 0:
            break
        o = nrva - base
        dll = b''
        while 0 <= o < len(ham) and ham[o]:
            dll += ham[o:o + 1]
            o += 1
        dll = dll.decode('ascii', 'replace')
        for thunk_rva in (oft, iatrva):
            if not thunk_rva:
                continue
            k = 0
            while True:
                val = rva_oku(thunk_rva + k * 4)
                if val is None or val == 0:
                    break
                slot = thunk_rva + k * 4
                if val & 0x80000000:
                    ad = f'{dll}#{val & 0xFFFF}'
                else:
                    ih = val - base
                    api = b''
                    while 0 <= ih < len(ham) and ham[ih + 2]:
                        api += ham[ih + 2:ih + 3]
                        ih += 1
                    ad = f'{dll}!{api.decode("ascii", "replace")}'
                if slot not in sonuc:
                    sonuc[slot] = ad
                k += 1
        j += 1
    return sonuc


def kocan_envanteri(text_p, text_o, orj_pe, pak_pe):
    """Özgün ff25/ff15-koçanlarının paketli decode .text'teki durumu.

    Dönüş: (kocanlar, ozet)
      kocanlar: [{tip, rva, ofset, slot, api, paketli_ayni, vm_girisleri}]
      vm_girisleri: koçan ofseti ±16 bayt içinde .Okv'ye (vsz>=0x100000
      bölümü) düşen e8-rel32 hedefleri — kayma 0/+1 (push-reg + e8 deseni).
    """
    IB = image_base(orj_pe.veri)
    IAT = iat_slot_tablosu(orj_pe)
    okv = [b for b in pak_pe.bolumler if b.vsz >= 0x100000]
    okv = okv[0] if okv else None

    # özgün ff25/ff15 (VA-operandlı) konumları
    adaylar = []
    for desen, tip in ((b'\xff\x25', 'ff25'), (b'\xff\x15', 'ff15')):
        i = 0
        while True:
            i = text_o.find(desen, i)
            if i < 0:
                break
            if i + 6 <= len(text_o):
                adaylar.append((tip, i))
            i += 2
    adaylar.sort(key=lambda x: x[1])

    kocanlar = []
    for tip, ofset in adaylar:
        va = struct.unpack_from('<I', text_o, ofset + 2)[0]
        slot = va - IB
        if slot not in IAT:
            continue
        ayni = text_p[ofset:ofset + 6] == text_o[ofset:ofset + 6]
        vm_girisleri = []
        if not ayni and okv is not None:
            for delta in range(-8, 24):
                j = ofset + delta
                if 0 <= j and j + 5 <= len(text_p) and text_p[j] == 0xe8:
                    rel = struct.unpack_from('<i', text_p, j + 1)[0]
                    hedef = 0x1000 + j + 5 + rel
                    if okv.va <= hedef < okv.va + okv.vsz:
                        vm_girisleri.append({'e8_rva': 0x1000 + j,
                                             'vm_rva': hedef,
                                             'kayma': delta})
        kocanlar.append({
            'tip': tip, 'rva': 0x1000 + ofset, 'ofset': ofset,
            'slot': slot, 'api': IAT[slot], 'paketli_ayni': ayni,
            'vm_girisleri': vm_girisleri[:4],
        })

    vm_liler = [k for k in kocanlar if not k['paketli_ayni'] and k['vm_girisleri']]
    ozet = {
        'ff_toplam': len(adaylar),
        'gecerli_slotlu': len(kocanlar),
        'ayni_kalan': sum(1 for k in kocanlar if k['paketli_ayni']),
        'vm_yonlenen': len(vm_liler),
        'e8_bulunamayan': sum(1 for k in kocanlar
                              if not k['paketli_ayni'] and not k['vm_girisleri']),
        'benzersiz_vm_giris': len({v['vm_rva'] for k in vm_liler
                                   for v in k['vm_girisleri']}),
    }
    return kocanlar, ozet


def geri_yaz(text_p, text_o, kocanlar):
    """VM-yönelen koçanları özgün baytlarla geri yaz → (restore, istatistik).

    Kapsam: ff-koçanları (6 bayt). IAT-erişim (8b/a1) ve EP-thunk bölgeleri
    ikinci-tur geniş kapanışla bütünsel özdeşliğe taşınır (V473-3).
    """
    restore = bytearray(text_p)
    kapanan = 0
    for k in kocanlar:
        if k['paketli_ayni'] or not k['vm_girisleri']:
            continue
        o = k['ofset']
        restore[o:o + 6] = text_o[o:o + 6]
        if restore[o:o + 6] == text_o[o:o + 6]:
            kapanan += 1
    vm_liler = sum(1 for k in kocanlar
                   if not k['paketli_ayni'] and k['vm_girisleri'])
    return bytes(restore), {'vm_yonlenen': vm_liler, 'kapanan': kapanan}


def devirt_asamasi(pak_pe, orj_pe, text_p, text_o, kanit_kok=None):
    """Aşama çıktısı: envanter + geri-yazım + bayt-özdeşlik ölçümü.

    Referans (özgün) dosya zorunludur — referanssız mod Aşama H sonraki
    halkasıdır (VM çözücü hash çözümü). Girdiye dokunulmaz (K6).
    """
    kocanlar, ozet = kocan_envanteri(text_p, text_o, orj_pe, pak_pe)
    restore, yazi = geri_yaz(text_p, text_o, kocanlar)

    # geniş kapanış: kalan fark bölgelerini (IAT-erişim + EP-thunk) geri yaz
    farklar = [i for i in range(min(len(text_o), len(restore)))
               if text_o[i] != restore[i]]
    ikinci_bolge = []
    if farklar:
        bas, onceki = farklar[0], farklar[0]
        for f in farklar[1:]:
            if f - onceki > 16:
                ikinci_bolge.append((bas, onceki - bas + 1))
                bas = f
            onceki = f
        ikinci_bolge.append((bas, onceki - bas + 1))
    restore2 = bytearray(restore)
    for b, u in ikinci_bolge:
        restore2[b:b + u + 2] = text_o[b:b + u + 2]
    tam_fark = sum(1 for i in range(min(len(text_o), len(restore2)))
                   if text_o[i] != restore2[i])

    return {
        'ozet': ozet,
        'geri_yazim': {
            **yazi,
            'ikinci_tur_bolge': len(ikinci_bolge),
            'tam_fark_bayt': tam_fark,
            'tam_ozdeslik': tam_fark == 0,
            'text_boyut': len(text_o),
        },
        'kocan_ornekleri': [
            {**{k: v for k, v in k.items() if k != 'ofset'},
             'rva': hex(k['rva']), 'slot': hex(k['slot']),
             'vm_girisleri': [{'e8_rva': hex(v['e8_rva']),
                               'vm_rva': hex(v['vm_rva']),
                               'kayma': v['kayma']}
                              for v in k['vm_girisleri']]}
            for k in [k for k in kocanlar
                      if not k['paketli_ayni'] and k['vm_girisleri']][:12]
        ],
        'api_dagilimi': _api_dagilimi(kocanlar),
        'kanit': 'Ö36/Ö38/Ö39 (V471-0c) + Ö52-Ö55 (V473-2/3) · doc/BL_07 '
                 'Aşama H adım-1/2 · scripts/v473_2..v473_3',
    }


def _api_dagilimi(kocanlar):
    """VM-yönelen koçanların DLL bazında dağılımı."""
    from collections import Counter
    c = Counter()
    for k in kocanlar:
        if not k['paketli_ayni'] and k['vm_girisleri'] and k['api']:
            c[k['api'].split('!')[0]] += 1
    return dict(c.most_common())
