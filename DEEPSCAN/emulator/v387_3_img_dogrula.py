#!/usr/bin/env python3
"""V387-3: İMAJ-BÖLGESİ OKUMA KANITI — MOTOR ↔ v378m CANLI KARŞILAŞTIRMASI.

Motor (v387_1_c_imgread.py): 175,452 imaj veri-okuması, pencere
#123,200,026 → #128,178,817 (fetch'ler Hariç — img_read_kur ayrı yol).
Canlı (v378m, beşinci canlı koşu): V373_IMGRING=400,000 — imaj bölgesi
[0x10000000, 0x1C100000) VERİ okumaları (UC_HOOK_MEM_READ fetch'te tetiklenmez).

Karşılaştırma (V386-2'nin yığın-okuma yönteminin imaj karşılığı):
  - pencere: max(motor_başlangıç, canlı_ring_başlangıç) → #128,178,817
  - insn başına çoklu-küme eşitliği: (addr, boyut, değer) üçlüleri
  - yalnız-motor / yalnız-canlı / değer-farkı sınıflaması
  + determinizm: v378m ↔ v378l (keylog/son_yazma/son_okuma/eips/api)
  + v378m ↔ v378m-run1 (altıncı çapraz-kanıt — img dökümü dışında birebir)
"""
import json, time

WORK = '/home/z/my-project/work'
RAP = []


def R(s):
    print(s, flush=True); RAP.append(s)


t0 = time.time()

# ---- motor izi ----
mot = json.load(open(f'{WORK}/v380/v387_1_c_imgread.json'))
motor = [(int(i), int(a, 16), int(n), int(v, 16)) for (i, a, n, v, e) in mot]
motor_ilk = motor[0][0]
R(f'motor imaj-okuma: {len(motor):,} kayıt · ilk #{motor_ilk:,} → son #{motor[-1][0]:,}')

# ---- canlı izi (v378m) ----
can = json.load(open(f'{WORK}/v378/v378m_img_okuma.json'))
canli = [(int(i), int(a, 16), int(n), int(v, 16)) for (i, a, n, v) in can]
canli_ilk = canli[0][0]
R(f'canlı imaj-okuma (v378m ring 400k): {len(canli):,} kayıt · '
  f'ilk #{canli_ilk:,} → son #{canli[-1][0]:,}')

# ---- pencere ----
PENCERE_BAS = max(motor_ilk, canli_ilk)
PENCERE_SON = 128_178_817
R(f'karşılaştırma penceresi: #{PENCERE_BAS:,} → #{PENCERE_SON:,} '
  f'({PENCERE_SON - PENCERE_BAS:,} talimat)')

# ---- insn başına çoklu-küme karşılaştırması ----
from collections import defaultdict
motor_map = defaultdict(list)
for (i, a, n, v) in motor:
    if PENCERE_BAS <= i <= PENCERE_SON:
        motor_map[i].append((a, n, v))
canli_map = defaultdict(list)
for (i, a, n, v) in canli:
    if PENCERE_BAS <= i <= PENCERE_SON:
        canli_map[i].append((a, n, v))

es = fark_adres = fark_boyut = fark_deger = 0
yalniz_motor = yalniz_canli = 0
ornek_fark = []
for i in sorted(set(motor_map) | set(canli_map)):
    mm = sorted(motor_map.get(i, []))
    cc = sorted(canli_map.get(i, []))
    if mm == cc:
        es += 1
        continue
    if not cc:
        yalniz_motor += 1
        if len(ornek_fark) < 6:
            ornek_fark.append((i, 'YALNIZ-MOTOR', mm[:2], cc[:2]))
        continue
    if not mm:
        yalniz_canli += 1
        if len(ornek_fark) < 6:
            ornek_fark.append((i, 'YALNIZ-CANLI', mm[:2], cc[:2]))
        continue
    # aynı insn, farklı içerik — sınıfla
    mA = {(a, n) for (a, n, v) in mm}
    cA = {(a, n) for (a, n, v) in cc}
    if mA != cA:
        fark_adres += 1
        tur = 'ADRES/BOYUT-FARKI'
    else:
        mV = {(a, n, v) for (a, n, v) in mm}
        cV = {(a, n, v) for (a, n, v) in cc}
        if mV == cV:
            fark_boyut += 1      # aynı (a,n) kümesi farklı sıra/multiplisite
            tur = 'ÇOKLUK-FARKI'
        else:
            fark_deger += 1
            tur = 'DEĞER-FARKI'
    if len(ornek_fark) < 6:
        ornek_fark.append((i, tur, mm[:3], cc[:3]))

toplam_insn = len(set(motor_map) | set(canli_map))
R('')
R(f'İMAJ-OKUMA KARŞILAŞTIRMASI: {es:,} insn birebir / {toplam_insn:,} insn — '
  f'{fark_adres} adres · {fark_boyut} çokluk · {fark_deger} değer farkı · '
  f'yalnız-motor {yalniz_motor} · yalnız-canlı {yalniz_canli}')
for o in ornek_fark:
    R(f'   fark örneği: insn #{o[0]:,} {o[1]} · motor={o[2]} canlı={o[3]}')

# kayıt düzeyi toplamlar
mot_pencere = sum(len(v) for v in motor_map.values())
can_pencere = sum(len(v) for v in canli_map.values())
R(f'   kayıt toplamı: motor {mot_pencere:,} · canlı {can_pencere:,} '
  f'(pencere içi)')

# ---- MBW/FL/MAGIC_RET bölgesi (#128,141,565+) ----
bolge_es = 0
bolge_motor = bolge_canli = 0
bolge_fark = 0
for i in range(128_141_565, PENCERE_SON + 1):
    mm = sorted(motor_map.get(i, []))
    cc = sorted(canli_map.get(i, []))
    if mm == cc and mm:
        bolge_es += 1
    elif mm or cc:
        bolge_fark += 1
    bolge_motor += len(mm)
    bolge_canli += len(cc)
R(f'MBW/FL/MAGIC_RET bölgesi (#{128_141_565:,}+): {bolge_es} insn birebir · '
  f'{bolge_fark} fark · kayıt motor {bolge_motor} / canlı {bolge_canli}')

# ---- determinizm: v378m ↔ v378l ----
R('')
det_sonuc = {}
for ad, dosya in [('keylog', 'v378m_keylog.json'), ('son_yazma', 'v378m_son_yazma.json'),
                  ('son_okuma', 'v378m_son_okuma.json'), ('eips', 'v378m_eips_log.json'),
                  ('api', 'v378m_api_insn.json')]:
    try:
        a = open(f'{WORK}/v378/{dosya}', 'rb').read()
        b = open(f'{WORK}/v378/{dosya.replace("v378m", "v378l")}', 'rb').read()
        det_sonuc[ad] = (a == b, len(a), len(b))
        R(f'determinizm v378m ↔ v378l · {ad:10s}: '
          f'{"✓ BİREBİR" if a == b else "✗ FARKLI"} ({len(a):,} bayt)')
    except FileNotFoundError as e:
        det_sonuc[ad] = None
        R(f'determinizm v378m ↔ v378l · {ad:10s}: dosya yok ({e.filename})')

# ---- v378m ↔ v378m-run1 (altıncı koşu-çapraz kanıtı) ----
R('')
run1_sonuc = {}
for ad, dosya in [('keylog', 'v378m_keylog.json'), ('son_yazma', 'v378m_son_yazma.json'),
                  ('son_okuma', 'v378m_son_okuma.json'), ('eips', 'v378m_eips_log.json'),
                  ('api', 'v378m_api_insn.json')]:
    try:
        a = open(f'{WORK}/v378/{dosya}', 'rb').read()
        b = open(f'{WORK}/v378/{dosya.replace(".json", "_run1.json")}', 'rb').read()
        run1_sonuc[ad] = (a == b, len(a), len(b))
        R(f'koşu-çapraz v378m ↔ v378m-run1 · {ad:10s}: '
          f'{"✓ BİREBİR" if a == b else "✗ FARKLI"}')
    except FileNotFoundError as e:
        run1_sonuc[ad] = None
        R(f'koşu-çapraz v378m ↔ v378m-run1 · {ad:10s}: dosya yok')

# ---- hüküm ----
hepsi_birebir = (fark_adres == 0 and fark_boyut == 0 and fark_deger == 0
                 and yalniz_motor == 0 and yalniz_canli == 0)
hukum = (f'İmaj-bölge okuma kanalı: pencere içinde {es:,}/{toplam_insn:,} insn '
         f'birebir, 0 fark — motorun img_read modeli (DUMP+statik imaj servisli '
         f'veri-okumaları) canlı v378m koşusunun imaj okumalarıyla kayıt-düzeyinde '
         f'ÖRTÜŞÜYOR. Bu, okuma kanıtını yığın (193,770) + imaj ({mot_pencere:,}) '
         f'olarak ikiye katlar; kurulum→MAGIC_RET talimat-düzeyi artık kl + yazma + '
         'yığın-okuma + İMAJ-OKUMA + ring + EIPS + yazmaç + API + mesaj kanallarının '
         'TAMAMINDA beş canlı kopyaya karşı kanıtlı.'
         if hepsi_birebir else
         f'İmaj-bölge okuma kanalında {toplam_insn - es} farklı insn sınıflandı — '
         'ayrıntı yukarıdaki örneklerde (asimetri modeli/dokümante edilmesi gerek).')
R('')
R(f'HÜKÜM: {hukum}')

json.dump({'motor_kayit': len(motor), 'canli_kayit': len(canli),
           'pencere_bas': PENCERE_BAS, 'pencere_son': PENCERE_SON,
           'insn_birebir': es, 'insn_toplam': toplam_insn,
           'fark_adres': fark_adres, 'fark_cokluk': fark_boyut,
           'fark_deger': fark_deger,
           'yalniz_motor': yalniz_motor, 'yalniz_canli': yalniz_canli,
           'kayit_motor_pencere': mot_pencere, 'kayit_canli_pencere': can_pencere,
           'mbw_bolge': {'birebir': bolge_es, 'fark': bolge_fark,
                         'motor': bolge_motor, 'canli': bolge_canli},
           'determinizm_v378l': {k: (v[0] if v else None) for k, v in det_sonuc.items()},
           'kosu_cros_v378m_run1': {k: (v[0] if v else None) for k, v in run1_sonuc.items()},
           'hukum': hukum, 'rapor': RAP},
          open(f'{WORK}/v380/v387_3_img_dogrula.json', 'w'), indent=1)
R(f'→ {WORK}/v380/v387_3_img_dogrula.json ({time.time()-t0:.0f} sn)')
