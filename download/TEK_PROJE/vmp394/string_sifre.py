# -*- coding: utf-8 -*-
"""string_sifre — .data program-içi string şifresi (V487 · İş-1).

MODEL (V485'te KANITLANDI, V486'da 18 kanıtlı çifte büyütüldü):
    havuz[i] = F(düzmetin[i])      — TEK-ALFABETİK İKAME (mono-F), konumdan bağımsız
    F(0x00) = 0x00                 — null-dolgu kanıtı (havuz kuyruğundaki 00 koşuları)

V481'in `S(P) ⊕ CYCLE[(i+φ)%8]` modeli ÇÜRÜTÜLDÜ (V485):
  - Δ20 / Δ194 / Δ30 bayt-seviyesi tekrarlar 8'in katı DEĞİL → konum-XOR olamaz;
  - '14 06 2b 01' (Name) 8 hizanın TÜMÜNDE çıkar (93 kez) → yalnız ikame açıklar;
  - en sık şifreli bayt 0x01 (2044×) = F('e') — İngilizce en sık harf.
V481 S-kutusu ve 'ltE/ob/ET' okumaları GEÇERSİZDİR (faz-kirliliği).

KANIT ŞEKİLLERİ (V486):
  - Tohum-A 'Name: %s' → 14 06 2b 01 22 26 35 11 (18 konumda birebir);
  - 'DriveName' → D=33 r=32 i=16 v=1d (+ 'generic' çapraz-doğrulaması);
  - '3.11.3' → 3=13 .=0d 1=10.

YAPI (V486 keşif, V487 düzeltme):
  - Sayfa: [01][xx 00][uint16 ofset-dizisi][00 00][havuz][ikili kuyruk] (112 sayfa,
    .data ilk 0xD000);
  - Havuzda TEKRAR SATIRLAR: aynı 16B satır kalıbı sayfalar boyunca 4-10 kez
    tekrarlar ('DriveName: %s...' tarzı menü/HWID satırları); aralıklar
    değişkendir (baskın 64 ve 172-182). V486 raporundaki '26-bayt sabit
    periyot' iddiası V487 ölçümünde DOĞRULANAMADI — dürüst düzeltme;
  - .rdata 0x10171934 HWID alan-tablosu: MachineGUID/DriveSerial/MACAddress/
    ProcessorID/DriveName/PCName + 'Machine GUID: %s' ... 'PC Name: %s' şablonları
    (hwid_data.json'a yazılır) — havuz düzmetin etki alanı = HWID-spoofer veritabanı
    (V487 adres düzeltmesi: V486 raporundaki 0xaa3940 yanlıştı).
"""
import struct
from collections import Counter

# .data aile bölgesi: ilk 0xD000 bayt — V481 ölçümü: 112 sayfa
AILE_PENCERESI = 0xD000

# ---- F: kanıtlanmış 18 çift (şifreli bayt → düzmetin karakteri) ----
F_KANITLI = {
    0x14: 'N', 0x06: 'a', 0x2b: 'm', 0x01: 'e', 0x22: ':', 0x26: ' ',
    0x35: '%', 0x11: 's',                       # Tohum-A 'Name: %s' (V485)
    0x33: 'D', 0x32: 'r', 0x16: 'i', 0x1d: 'v',  # 'DriveName' imzası (V486)
    0x3e: 'g', 0x3b: 'n', 0x17: 'c',            # 'generic' çapraz-doğrulama (V486)
    0x13: '3', 0x0d: '.', 0x10: '1',            # '3.11.3' sürüm imzası (V486)
}
F_TERS = {v: k for k, v in F_KANITLI.items()}

# kanıt şablonları — tam F kapsamı gerektirmez; bilinmeyenler joker öğrenir
SABLONLAR = ['Name: %s', 'DriveName', 'generic', '3.11.3']

# kullanıcı stringleri — .data-GÖRELİ ofsetler (VA = 0x1017a000 + ofset)
KULLANICI_STRINGLERI = [
    (0x76F3, '5e5e422625'), (0x7701, '354c4c353635212f2f422f'),
    (0x771C, '33396a4b41'), (0x7741, '343d562a27'),
    (0x7753, '2d69262f5e'), (0x7769, '2f422f2f21'),
    (0x77E2, '3332362722263f'), (0x7804, '485931312e3e51'),
    (0x780E, '303c462431'), (0x7817, '392526273e64'),
    (0x781F, '3f4c26273e64'), (0x783F, '6a7e422f4624'),
    (0x7847, '6a7e42233a27'), (0x7897, '362627262322'),
    (0x78A3, '3332362732'),
]

# .rdata HWID alan-tablosu (V487 düzeltmesi: 0xaa3940 değildi)
HWID_TABLO_VA = 0x10171934
HWID_ALANLAR = ['MachineGUID', 'DriveSerial', 'MACAddress',
                'ProcessorID', 'DriveName', 'PCName']
HWID_SABLONLARI = ['Machine GUID: %s', 'Drive Serial: %s', 'MAC Address: %s',
                   'Processor ID: %s', 'Drive Name: %s', 'PC Name: %s']


def sayfa_ayristir(dd, pencere=None):
    """[01][xx 00][ofset-dizisi][00 00][havuz] sayfalarını ayrıştır.

    dd: .data bölüm baytları. pencere: (bas, son) dd-göreli aile penceresi —
    verilmezse dd'nin tamamı. VMP-aile bölgesi .data'nın ilk 64KB'sindedir.
    """
    sayfalar = []
    i = 0
    n = len(dd)
    bas, son_pencere = pencere or (0, n)
    while bas <= i < son_pencere - 24:
        if dd[i] != 0x01 or dd[i + 2] != 0x00 or dd[i + 1] < 0x80:
            i += 1
            continue
        j = i + 3
        if j + 2 > n:
            break
        v0 = struct.unpack_from('<H', dd, j)[0]
        if not (0 < v0 < 0x800):
            i += 1
            continue
        offs = [v0]
        while j + 2 * len(offs) + 2 <= n:
            v = struct.unpack_from('<H', dd, j + 2 * len(offs))[0]
            if v == 0:
                break
            if offs[-1] < v < 0x800 and len(offs) < 60:
                offs.append(v)
            else:
                break
        if len(offs) < 3:
            i += 1
            continue
        pool_off = j + 2 * len(offs) + 2
        while pool_off < n and dd[pool_off] == 0x00:
            pool_off += 1
        k = pool_off
        son = pool_off + offs[-1]
        while k < min(pool_off + offs[-1] + 512, n):
            if dd[k] == 0x00 or dd[k] >= 0x80:
                r = k
                while r < n and (dd[r] == 0x00 or dd[r] >= 0x80):
                    r += 1
                if r - k >= 4:
                    son = k
                    break
                k = r
            else:
                k += 1
        if len(dd[pool_off:son]) >= 16:
            sayfalar.append(dict(offs=offs, pool_off=pool_off, pool_len=son - pool_off,
                                 pool=dd[pool_off:son]))
        i = max(son, i + 1)
    return sayfalar


def coz_havuz(pool):
    """Şifreli havuz baytlarını F ile düzmetine çevir.

    bilinen → karakter · 0x00 → '·' (null-dolgu) · bilinmeyen → '?'
    """
    out = []
    for b in pool:
        if b == 0:
            out.append('·')
        elif b in F_KANITLI:
            out.append(F_KANITLI[b])
        else:
            out.append('?')
    return ''.join(out)


def sablon_kalibi(sablon):
    """Şablonu F-kalıbına çevir: bilinen karakter → bayt, bilinmeyen → None."""
    return [F_TERS.get(ch) for ch in sablon]


def sablon_esle(havuz, sablon, min_bilinen=4):
    """Havuzda şablonun bilinen-bayt konumlarıyla eşleşen konumlar.

    Kabul kuralı (V486 dürüstlük kuralı): şablondaki BİLİNEN baytların
    TAMAMI birebir eşleşmeli; çelişki (aynı şifreli bayt farklı karakter)
    adayları eler.
    """
    kalip = sablon_kalibi(sablon)
    bilinen = [(k, b) for k, b in enumerate(kalip) if b is not None]
    if len(bilinen) < min_bilinen:
        return []
    konumlar = []
    for i in range(len(havuz) - len(kalip) + 1):
        if all(havuz[i + k] == b for k, b in bilinen):
            konumlar.append(i)
    return konumlar


def F_ogren(havuzlar, sablon, min_konum=2):
    """Şablondaki bilinmeyen karakterleri eşleşme konumlarından öğren.

    Yalnız TÜM konumlarda aynı baytla eşleşen ve mevcut F ile ÇELİŞMEYEN
    girişler döner (birebir kanıt kuralı). Dönüş: {karakter: bayt}
    """
    kalip = sablon_kalibi(sablon)
    bilinen = [(k, b) for k, b in enumerate(kalip) if b is not None]
    if len(bilinen) < 3:
        return {}
    adaylar = {}
    for havuz in havuzlar:
        for i in range(len(havuz) - len(kalip) + 1):
            if not all(havuz[i + k] == b for k, b in bilinen):
                continue
            for k, b in enumerate(kalip):
                if b is None:
                    ch = sablon[k]
                    adaylar.setdefault(ch, Counter())[havuz[i + k]] += 1
    ogrenilen = {}
    for ch, sayac in adaylar.items():
        if len(sayac) != 1:            # konumlar tutarsız → kanıt yok
            continue
        bayt = next(iter(sayac))
        if bayt == 0:                  # null-dolgu ile karışma
            continue
        if ch in F_TERS and F_TERS[ch] != bayt:
            continue                   # çelişki — kabul edilmez
        if bayt in F_KANITLI and F_KANITLI[bayt] != ch:
            continue                   # çelişki — kabul edilmez
        if next(iter(sayac.values())) >= min_konum:
            ogrenilen[ch] = bayt
    return ogrenilen


def satir_tekrar_analiz(dd, pencere=(0, AILE_PENCERESI), uzunluk=16, min_tekrar=3):
    """Havuzlardaki tekrar satır kalıplarını ölç (V486 keşfi, V487 düzeltmesi).

    Aynı 16B kalıp sayfalar boyunca tekrarlar ('DriveName: %s' tarzı satırlar).
    Dönüş: tekrarlı grup sayısı + baskın aralıklar. V486 raporundaki sabit
    26-bayt periyot iddiası bu ölçümle DOĞRULANAMAZ — aralıklar değişkendir.
    """
    from collections import defaultdict
    blok = dd[pencere[0]:pencere[1]]
    konum = defaultdict(list)
    for i in range(len(blok) - uzunluk):
        konum[blok[i:i + uzunluk]].append(i)
    araliklar = Counter()
    grup = 0
    for k, v in konum.items():
        if len(v) >= min_tekrar and k.count(0) <= 4 and any(b < 0x80 for b in k):
            grup += 1
            for a, b in zip(v, v[1:]):
                araliklar[b - a] += 1
    return dict(tekrarli_grup=grup,
                baskin_araliklar={str(k): v for k, v in araliklar.most_common(6)})


def string_asamasi(pe, veri, kb=None):
    """.data string şifresi aşaması — asla hata üretmez (K13).

    pe: PE32 (açık/paketli fark etmez; yalnız .data bölümü kullanılır)
    veri: pe'ye denk bayt tamponu
    """
    sonuc = {'durum': 'ok', 'model': 'mono-F: havuz[i] = F(düzmetin[i])',
             'f_giris_sayisi': len(F_KANITLI),
             'f': {hex(k): v for k, v in sorted(F_KANITLI.items())}}
    try:
        ds = pe.bolum('.data')
        if ds is None:
            sonuc.update(durum='yok', neden='.data bölümü yok')
            return sonuc
        ham = ds.ham
        dd = veri[ham:ham + min(ds.rsz, 0x400000)]  # aile ilk 4MB'de (K13 hız)
        if len(dd) < 0x100:
            sonuc.update(durum='yok', neden='.data bölümü çok küçük')
            return sonuc
        pencere = (0, min(AILE_PENCERESI, len(dd)))
        dva = ds.va
        sayfalar = sayfa_ayristir(dd, pencere)
        havuzlar = [s['pool'] for s in sayfalar]

        # kanıt şablonu konumları (Tohum-A ölçümü: 18 konum)
        tohum_konum = []
        for havuz in havuzlar:
            tohum_konum.extend(sablon_esle(havuz, 'Name: %s'))

        satir_tekrar = satir_tekrar_analiz(dd, pencere)

        # kullanıcı 15 (altın aile: Singularity) — .data-göreli ofsetler
        kull = []
        for ofset, hx in KULLANICI_STRINGLERI:
            ham_uz = len(hx) // 2
            seg = dd[ofset:ofset + ham_uz] if ofset + ham_uz <= len(dd) else b''
            hit = None
            for s in sayfalar:
                if s['pool_off'] <= ofset < s['pool_off'] + len(s['pool']) + 8:
                    hit = s
                    break
            kull.append(dict(
                ofset=hex(ofset), va=hex(dva + ofset),
                havuz_va=hex(dva + hit['pool_off']) if hit else None,
                havuz=seg.hex(), cozum=coz_havuz(seg) if seg else ''))

        sonuc.update(
            data_va=hex(dva), data_boy=len(dd),
            sayfa_sayisi=len(sayfalar),
            tohum_a_konum=len(tohum_konum),
            satir_tekrar=satir_tekrar,
            hwid_tablo=dict(va=hex(HWID_TABLO_VA), alanlar=HWID_ALANLAR,
                            sablonlar=HWID_SABLONLARI),
            kullanici_stringleri=kull)
    except Exception as e:  # K13
        sonuc = {'durum': 'hata', 'neden': str(e)}
    return sonuc
