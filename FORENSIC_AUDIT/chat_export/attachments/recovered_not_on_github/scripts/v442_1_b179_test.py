#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V442-1: b179 KOMİT ÖNCÜLÜ + b180 TABAN ÖNCÜLÜ TESTİ — altı-eksen doğrulama.
v442u1 koşusu (bütçe 119,78M; iz #101,0M'den — ~18,78M satır).
Öngörüler (v442_pre_ongoru.json — Y398, koşu-öncesi):
  - b179 KOMİT @#117.628.586 + crc 0x9279017b (YEDİNCİ tur üst üste);
  - b180 yürüyüş @#117.668.080 (zincir +39.494);
  - b180 TABAN 0x10b9262a (YEDİNCİ koşu-öncesi taban);
  - w_b179 = 0x220204e5 r=7 (shld @117.168.585; Y407 tümleyen-çifti).
DÜZELTME (V442): olay-çapası karşılaştırma isimleri v439'dan beri stale
  (v438↔v437) test ediyordu — bu koşudan itibaren doğru çift (yeni↔önceki)
  test edilir; v441↔v440 geriye dönük DOĞRULANDI (4/4 önek-birebir).
Eksenler: A) çapalar + ON ALTINCI tam-band (v441u1 tamamı 16.219.784)
B) Δ≠1 · C) b179+ üç-eksen · D) A-çizelge + b179/b180 öncülleri ·
E) B-formülü + RVA çevrimi · F) V443 öngörü malzemesi.
Çıktı: v442_1_b179_test.json
"""
import gzip
import json
import struct
import time

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v442u1_tamiz.txt'
IZ_ONCEKI = f'{W}/v441u1_tamiz.txt.gz'
M32 = 0xFFFFFFFF
DONGU_A = 0x10721d6d
COMMIT_ON = 0x106141e9
ZINCIR_GAP = 39_494
B178_COMMIT = 117_132_623
TABLO_B120 = 0x1074848f
t0 = time.time()
SONUC = {}

PRE = json.load(open(f'{W}/v442_pre_ongoru.json'))

# ---- DLL + oku + crc ----
D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK:
        return D[img:img + n]
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def crc_aile(data):
    s = 0
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & M32


def rol(x, r):
    r &= 31
    return ((x << r) | (x >> (32 - r))) & M32


# ---- A/B/D/E) TEK GEÇİŞ: çapa karşılaştırması + olay toplama ----
print('A/B) tek-geçiş tarama başlıyor...')
ort_uyum = ort_toplam = 0
commitler, yuruyus = [], []
son_dongu = None
son_eip = None
delta_ne1 = 0
onceki_insn = None
satir = 0
b_site = []
shld_olay = []
akol_satir = []
wsite_satir = []
qsite_satir = []   # 0x10be9651-69 Q-üretim bölgesi (V442-2 girdi zinciri)
with gzip.open(IZ_ONCEKI, 'rt') as f_prev, open(IZ) as f_new:
    prev_line = f_prev.readline().rstrip('\n')
    for line in f_new:
        p = line.split()
        if len(p) < 2:
            continue
        satir += 1
        insn = int(p[0])
        eip = int(p[1], 16)
        # A) çapa: önceki izin satırları tükenene dek birebir karşılaştır
        if prev_line is not None:
            ort_toplam += 1
            if prev_line == line.rstrip('\n'):
                ort_uyum += 1
            prev_line = f_prev.readline().rstrip('\n')
            if prev_line == '':
                prev_line = None
        # B) Δ≠1
        if onceki_insn is not None and insn - onceki_insn != 1:
            delta_ne1 += 1
        onceki_insn = insn
        if len(p) == 10:
            eax, ecx, edx = int(p[2], 16), int(p[4], 16), int(p[5], 16)
            # yürüyüş-başı sezgisi
            if eip == DONGU_A:
                if son_dongu is None or (insn - 1) - son_dongu > 1_000:
                    yuruyus.append((insn, eax, edx))
                son_dongu = insn - 1
            # komit sezgisi
            if son_eip == COMMIT_ON:
                commitler.append((insn - 1, ecx))
            # B-site ailesi
            if 0x1055ec80 <= eip <= 0x1055ec9a:
                b_site.append((insn, eip, eax, ecx))
            # shld: PRE-state EDX = w, ECX&0x1F = r
            if eip == 0x1061be48:
                shld_olay.append((insn, edx, ecx & 0x1F))
            # A-kol sahneleme ailesi
            if eip in (0x1059459c, 0x105945a0, 0x105945a5):
                akol_satir.append((insn, eip, ecx))
            # w üretim sitesi ailesi
            if 0x105a1080 <= eip <= 0x105a10a0:
                wsite_satir.append((insn, eip, eax, ecx, edx, int(p[9], 16)))
            # Q-üretim bölgesi (V441-2 bulgusu — V442-2 girdi zinciri)
            if 0x10be9651 <= eip <= 0x10be9679:
                qsite_satir.append((insn, eip, eax, ecx, edx, int(p[9], 16)))
        son_eip = eip
if yuruyus and yuruyus[0][0] <= 101_000_100:
    yapay = yuruyus.pop(0)
    print(f"B) iz-başı yapay yürüyüş ayıklandı: @{yapay[0]:,}")
print(f"A2) ham iz tam-band: {ort_uyum:,}/{ort_toplam:,} satır birebir "
      f"({time.time()-t0:.0f} sn)")
print(f"B) iz: {satir:,} satır · Δ≠1: {delta_ne1} · {len(commitler)} komit · "
      f"{len(yuruyus)} yürüyüş · {len(shld_olay)} shld · {len(b_site)} B-site · "
      f"{len(akol_satir)} A-kol · {len(wsite_satir)} w-site · "
      f"{len(qsite_satir)} Q-site ({time.time()-t0:.0f} sn)")

capalar = {'ham_iz_tamband': {'uyum': ort_uyum, 'toplam': ort_toplam,
                              'birebir': ort_uyum == ort_toplam}}
# DÜZELTME (V442): doğru çift — v442u1 ↔ v441u1 (v439'dan beri stale idi)
for ad, yeni_d, eski_d in (
        ('yazma', 'v442u1_son_yazma.json', 'v441u1_son_yazma.json'),
        ('okuma', 'v442u1_son_okuma.json', 'v441u1_son_okuma.json'),
        ('rdtsc', 'v442u1_rdtsc.json', 'v441u1_rdtsc.json'),
        ('keylog', 'v442u1_keylog.json', 'v441u1_keylog.json')):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = json.load(open(f'{W}/{eski_d}'))
    capalar[ad] = {'yeni': len(yeni), 'onceki': len(eski),
                   'birebir': eski == yeni[:len(eski)]}
capalar['duzeltme_notu'] = ('olay-çapası çifti v439-V441 arasında stale '
                            '(v438↔v437) idi; V442''den itibaren doğru çift '
                            'test edilir; v441↔v440 geriye dönük 4/4 '
                            'önek-birebir DOĞRULANDI (V442-1 kaydı)')
print('A) olay çapaları (DÜZELTİLMİŞ çift):',
      json.dumps({k: v.get('birebir') for k, v in capalar.items()
                  if isinstance(v, dict)}))
SONUC['capalar'] = capalar
SONUC['iz'] = {'satir': satir, 'delta_ne1': delta_ne1,
               'commitler': commitler, 'yuruyusler': yuruyus,
               'shld_olaylar': [{'insn': n, 'w': hex(w), 'r': r}
                                for n, w, r in shld_olay]}

# ---- C) blok taraması: b179+ ----
donguler = []
onceki_commit_insn = B178_COMMIT
kalan_yuruyus = [y for y in yuruyus if y[0] > B178_COMMIT]
for y in kalan_yuruyus:
    bas, taban, boyut = y
    zincir_fark = bas - (onceki_commit_insn + ZINCIR_GAP)
    statik = crc_aile(oku(taban, boyut))
    denklem_commit = bas + 16 * boyut + 5
    aday = [c for c in commitler if c[0] > bas]
    kayit = {
        'yuruyus_basi': bas, 'taban': hex(taban), 'boyut': boyut,
        'statik_crc': hex(statik), 'zincir_fark': zincir_fark,
        'zincir_tam': zincir_fark == 0}
    if aday:
        c_insn, c_crc = aday[0]
        kayit.update({
            'commit_insn': c_insn, 'commit_crc': hex(c_crc),
            'denklem_fark': c_insn - denklem_commit,
            'denklem_tam': c_insn == denklem_commit,
            'crc_fark': (c_crc - statik) & M32,
            'yasa_tam': c_crc == statik,
            'govde_talimat': c_insn - bas - 5,
            'talimat_bayt': round((c_insn - bas - 5) / boyut, 4) if boyut else 0})
        onceki_commit_insn = c_insn
    else:
        kayit['commit'] = 'bütçe dışı'
    donguler.append(kayit)

blok_no = 179
for d in donguler:
    tam = (d.get('yasa_tam') and d.get('denklem_tam') and d['zincir_tam'])
    print(f"C) b{blok_no}: @{d['yuruyus_basi']:,} · taban {d['taban']} · "
          f"boyut {d['boyut']:,} · zincir {d['zincir_fark']:+d}"
          + (f" · komit @{d['commit_insn']:,} · denklem {d.get('denklem_fark'):+d}"
             f" · crc {'✓' if d.get('yasa_tam') else '✗'}"
             f" · {'ÜÇ-EKSEN TAM' if tam else '✗'}"
             if d.get('commit_insn') else ' · komit bütçe dışı'))
    blok_no += 1
SONUC['donguler'] = donguler

# ---- b179 KOMİT ÖNCÜL karşılaması (YEDİNCİ tur) ----
d0 = donguler[0] if donguler else {}
b179_oncul = {}
if d0:
    b179_oncul = {
        'komit_ongoru': PRE['ongoruler']['b179_komit_insn'],
        'komit_gercek': d0.get('commit_insn'),
        'komit_uyum': d0.get('commit_insn') == PRE['ongoruler']['b179_komit_insn'],
        'crc_ongoru': PRE['ongoruler']['b179_komit_crc'],
        'crc_gercek': d0.get('commit_crc'),
        'crc_uyum': d0.get('commit_crc') == PRE['ongoruler']['b179_komit_crc'],
        'yuruyus_ongoru': PRE['ongoruler']['b180_yuruyus_basi'],
    }
    print(f"ÖNCÜL) b179 komit: öngörü @{PRE['ongoruler']['b179_komit_insn']:,} "
          f"· gerçek @{d0.get('commit_insn'):,} · "
          f"{'BİREBİR' if b179_oncul['komit_uyum'] else '✗'}")
    print(f"ÖNCÜL) b179 crc: öngörü {PRE['ongoruler']['b179_komit_crc']} · "
          f"gerçek {d0.get('commit_crc')} · "
          f"{'BİREBİR' if b179_oncul['crc_uyum'] else '✗'}")
SONUC['b179_komit_oncul'] = b179_oncul

# ---- D) A-çizelge + b180 TABAN öncülü ----
print('\nD) A-çizelge + TABAN öncül ekseni:')
YAZ = json.load(open(f'{W}/v442u1_olay_yazma.json'))
bantlar = []
ci = 0
for w in yuruyus:
    while ci < len(commitler) and commitler[ci][0] < w[0]:
        ci += 1
    onceki = commitler[ci - 1][0] if ci > 0 else 0
    bantlar.append((onceki, w[0], w[1], w[2]))

tablo_b120 = struct.unpack('<I', oku(TABLO_B120, 4))[0]

AKOL_9C = sorted(a for a in akol_satir if a[1] == 0x1059459c)
AKOL_Y = sorted((a for a in akol_satir if a[1] in (0x105945a0, 0x105945a5)))


def a_cek(kol_insn):
    idx_k = None
    for i, a in enumerate(AKOL_9C):
        if kol_insn - 40 <= a[0] <= kol_insn + 2:
            idx_k = i
            break
    if idx_k is None:
        return None
    n9c = AKOL_9C[idx_k][0]
    for a in AKOL_Y:
        if n9c < a[0] <= n9c + 4:
            return a[2]
    return None


ilk_kol = None
for e in YAZ:
    if int(e[4], 16) == 0x10b6bd91 and int(e[1], 16) == 0x2f7b54:
        ilk_kol = e[0]
        break
ilk_A = a_cek(ilk_kol) if ilk_kol else None
kayma = 0
if ilk_A is not None:
    if ilk_A == tablo_b120:
        kayma = 0
        print('  çapraz-çapa: ilk bant = b120 ✓ (sıfır kayma)')
    else:
        for k in range(1, 40):
            ad = TABLO_B120 + 12 * k
            if ilk_A == struct.unpack('<I', oku(ad, 4))[0]:
                kayma = k
                print(f'  çapraz-çapa: ilk bant = b{120+k} (+{k})')
                break

tablo_sonuc = []
tablo_tam = 0
for idx, (bas, yur, taban, boyut) in enumerate(bantlar):
    blok = 120 + kayma + idx
    if bas < 101_000_000 or blok < 133:
        continue
    kol = None
    for e in YAZ:
        if bas <= e[0] <= yur and int(e[4], 16) == 0x10b6bd91 \
                and int(e[1], 16) == 0x2f7b54:
            kol = e[0]
            break
    if kol is None:
        continue
    A = a_cek(kol)
    if A is None:
        continue
    tablo_ad = TABLO_B120 + 12 * (blok - 120)
    tablo_A = struct.unpack('<I', oku(tablo_ad, 4))[0]
    uyum = A == tablo_A
    ongoru_uyum = None
    if blok >= 180:
        ong = PRE['ongoruler']['cizelge_ileri_b180_b190'].get(str(blok))
        ongoru_uyum = ong is not None and int(ong['A'], 16) == A
    taban_ongoru = None
    if blok == 180:
        taban_ongoru = {'ongoru': PRE['ongoruler']['b180_taban_ongoru'],
                        'gercek': hex(taban),
                        'uyum': hex(taban) == PRE['ongoruler']['b180_taban_ongoru']}
    if uyum:
        tablo_tam += 1
    tablo_sonuc.append({
        'blok': blok, 'yuruyus': yur, 'A': hex(A), 'tablo_A': hex(tablo_A),
        'tablo_uyum': uyum, 'oncul_uyum': ongoru_uyum,
        'taban': hex(taban), 'taban_ongoru': taban_ongoru,
        'not': 'ÖNCÜL' if blok >= 180 else 'geri-dönüşüm'})
    ek = f" · ÖNCÜL {'✓' if ongoru_uyum else '✗'}" if ongoru_uyum is not None else ''
    ek2 = f" · TABAN öncül {taban_ongoru['uyum']}" if taban_ongoru else ''
    print(f"  b{blok}: A={A:#010x} ↔ tablo={tablo_A:#010x} "
          f"{'✓' if uyum else '✗✗✗'}{ek}{ek2}")
SONUC['tablo_ekseni'] = {'tam': tablo_tam,
                         'toplam': len(tablo_sonuc),
                         'bantlar': tablo_sonuc}

# ---- E) B-formülü + RVA çevrimi ----
print('\nE) B-formülü + RVA kapalı çevrim:')
q_deger = p_deger = None
b_kayitlar = []
for n, eip, eax, ecx in b_site:
    if eip == 0x1055ec85:
        q_deger = ecx
    if eip == 0x1055ec8b:
        p_deger = eax
    if eip == 0x1055ec93:
        if p_deger is not None and q_deger is not None:
            b_kayitlar.append({'insn': n, 'P': p_deger, 'Q': q_deger,
                               'B': eax,
                               'formul_uyum': eax == (~(p_deger & q_deger)) & M32})
for b in b_kayitlar:
    if b['insn'] >= 117_100_000:
        print(f"  @{b['insn']:,}: B={b['B']:#010x} = ~(P&Q) "
              f"{'✓' if b['formul_uyum'] else '✗'}")
SONUC['b_formul_ekseni'] = {
    'olay': [{'insn': b['insn'], 'P': hex(b['P']), 'Q': hex(b['Q']),
              'B': hex(b['B']), 'formul_uyum': b['formul_uyum']}
             for b in b_kayitlar if b['insn'] >= 117_100_000],
    'tam': sum(1 for b in b_kayitlar if b['insn'] >= 117_100_000
               and b['formul_uyum']),
    'toplam': sum(1 for b in b_kayitlar if b['insn'] >= 117_100_000)}

rva_cevrim = []
print('  RVA = A⊕B kapalı çevrim (yeni bantlar):')
for t in tablo_sonuc:
    blok = t['blok']
    if blok < 180:
        continue
    onceki_t = next((x for x in tablo_sonuc if x['blok'] == blok - 1), None)
    if not onceki_t:
        continue
    yur_onceki = onceki_t['yuruyus']
    aday_b = [b for b in b_kayitlar
              if yur_onceki - 1500 < b['insn'] <= yur_onceki - 500]
    if not aday_b:
        continue
    B_deger = aday_b[-1]['B']
    A_deger = int(t['A'], 16)
    rva = A_deger ^ B_deger
    taban_gercek = int(t['taban'], 16)
    uyum = (0x10000000 | rva) == taban_gercek
    rva_cevrim.append({'blok': blok, 'A': t['A'], 'B': hex(B_deger),
                       'rva_hesap': hex(rva), 'taban_gercek': t['taban'],
                       'uyum': uyum})
    print(f"  b{blok}: A⊕B={rva:#010x} → TABAN {0x10000000|rva:#010x} "
          f"↔ gerçek {taban_gercek:#010x} {'✓' if uyum else '✗'}")
SONUC['rva_cevrim'] = rva_cevrim

# ---- F) V443 öngörü malzemesi ----
print('\nF) V443 öngörü malzemesi:')
if donguler:
    son = donguler[-1]
    son_blok = 179 + len(donguler) - 1
    v443 = {}
    rekor_tum = max([d['boyut'] for d in donguler] + [86_512])
    if not son.get('commit_insn'):
        denklem_son = son['yuruyus_basi'] + 16 * son['boyut'] + 5
        ongoru_yur = denklem_son + ZINCIR_GAP
        tablo_ad = TABLO_B120 + 12 * (son_blok + 1 - 120)
        tablo_A, _, _ = struct.unpack('<III', oku(tablo_ad, 12))
        aday_b2 = [b for b in b_kayitlar
                   if son['yuruyus_basi'] - 1500 < b['insn']
                   <= son['yuruyus_basi'] - 500]
        B_sonraki = aday_b2[-1]['B'] if aday_b2 else None
        w_kayit = None
        if aday_b2:
            _, _, Y_son = struct.unpack(
                '<III', oku(TABLO_B120 + 12 * (son_blok - 120), 12))
            for n, w, r in shld_olay:
                if (Y_son ^ w ^ rol(w, r)) & M32 == B_sonraki:
                    w_kayit = {'insn': n, 'w': hex(w), 'r': r,
                               'blok_k': son_blok}
                    break
        TABAN_ongoru = (0x10000000 | (tablo_A ^ B_sonraki)) \
            if B_sonraki is not None else None
        v443 = {
            'b_komit_denklem': {'blok': son_blok, 'komit_insn': denklem_son,
                                'govde': son['boyut'],
                                'komit_crc_ongoru': hex(crc_aile(
                                    oku(int(son['taban'], 16), son['boyut']))),
                                'not': 'bütçe dışı — V443 hedefi'},
            'sonraki_yuruyus_basi': ongoru_yur,
            'sonraki_blok': son_blok + 1,
            'tablo_A_ongorusu': hex(tablo_A),
            'B_sonraki_blok': hex(B_sonraki) if B_sonraki is not None else None,
            'B_sonraki_kaynak': f"v442u1 izinden @{aday_b2[-1]['insn']:,}"
                                if aday_b2 else None,
            'TABAN_sonraki_ongoru': hex(TABAN_ongoru)
            if TABAN_ongoru is not None else None,
            'w_son_blok': w_kayit,
            'rekor_govde': rekor_tum,
            'v443_butce': ongoru_yur + 16 * rekor_tum + 5 + 50_000}
        SONUC['v443_ongoru'] = v443
        print(f"  b{son_blok} komit denklem @{denklem_son:,} (bütçe dışı — "
              f"V443) · gövde {son['boyut']:,} · crc öngörüsü "
              f"{v443['b_komit_denklem']['komit_crc_ongoru']}")
        print(f"  b{son_blok+1} yürüyüş @#{ongoru_yur:,} · A={tablo_A:#010x} · "
              f"B={B_sonraki:#010x} · TABAN öngörüsü {TABAN_ongoru:#010x} · "
              f"bütçe {v443['v443_butce']:,}")
    elif son.get('commit_insn'):
        ongoru_yur = son['commit_insn'] + ZINCIR_GAP
        tablo_ad = TABLO_B120 + 12 * (son_blok + 1 - 120)
        tablo_A, _, _ = struct.unpack('<III', oku(tablo_ad, 12))
        aday_b2 = [b for b in b_kayitlar
                   if son['yuruyus_basi'] - 1500 < b['insn']
                   <= son['yuruyus_basi'] - 500]
        B_sonraki = aday_b2[-1]['B'] if aday_b2 else None
        v443 = {
            'sonraki_yuruyus_basi': ongoru_yur,
            'sonraki_blok': son_blok + 1,
            'tablo_A_ongorusu': hex(tablo_A),
            'B_sonraki_blok': hex(B_sonraki) if B_sonraki is not None else None,
            'rekor_govde': rekor_tum,
            'v443_butce': ongoru_yur + 16 * rekor_tum + 5 + 50_000}
        SONUC['v443_ongoru'] = v443
        print(f"  b{son_blok+1} yürüyüş @#{ongoru_yur:,} · "
              f"A={tablo_A:#010x} · bütçe {v443['v443_butce']:,}")

# bütçe modeli kalibrasyonu (Y385/Y395 — tahmin edilen vs gerçek talimat)
if donguler and donguler[0].get('commit_insn'):
    g0 = donguler[0]
    model_tahmin = 16 * 86_512 + 5  # en kötü gövde varsayımı
    gercek = g0['commit_insn'] - g0['yuruyus_basi'] - 5
    SONUC['butce_kalibrasyon'] = {
        'blok': 179, 'model_en_kotu_talimat': model_tahmin,
        'gercek_talimat': gercek,
        'model_kapsama': gercek <= model_tahmin,
        'yuzde_kullanim': round(100 * gercek / model_tahmin, 2)}
    print(f"  bütçe kalibrasyonu b179: gerçek {gercek:,} / en kötü model "
          f"{model_tahmin:,} = {SONUC['butce_kalibrasyon']['yuzde_kullanim']}%")

SONUC['ozet'] = {
    'capalar': 'hepsi birebir: ' + str(all(c['birebir'] for c in capalar.values()
                                           if isinstance(c, dict))),
    'yasa': 'b1-b178: 178/178 (V441) · bu koşu: '
            + f"{sum(1 for d in donguler if d.get('yasa_tam'))}/{len(donguler)}",
    'denklem': 'b84-b178: 98/98 (V441) · bu koşu: '
               + f"{sum(1 for d in donguler if d.get('denklem_tam'))}/{len(donguler)}",
    'zincir': 'b116→b178: 70/70 (V441) · bu koşu: '
              + f"{sum(1 for d in donguler if d['zincir_tam'])}/{len(donguler)}",
    'tablo': f"A-çizelge: {tablo_tam}/{SONUC['tablo_ekseni']['toplam']}",
    'b_formul': f"üst birleştirme: {SONUC['b_formul_ekseni']['tam']}/"
                f"{SONUC['b_formul_ekseni']['toplam']}",
    'rva_cevrim': f"{sum(1 for r in rva_cevrim if r['uyum'])}/{len(rva_cevrim)}"}
json.dump(SONUC, open(f'{W}/v442_1_b179_test.json', 'w'), indent=1)
print(f'\n→ v442_1_b179_test.json ({time.time()-t0:.0f} sn)')
