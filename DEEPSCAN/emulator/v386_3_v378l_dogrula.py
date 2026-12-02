#!/usr/bin/env python3
"""V386-3: v378l KOŞUSU DOĞRULAMASI — OKUMA-TAMAMI + KANCASIZ-ORTAM MODELİ.

v378l = dördüncü canlı c-kanalı koşusu (yamasız), V386 harness yamasıyla:
  - KOŞU-SONU tam OKUMA dökümü ({TAG}_son_okuma.json) — olay_okuma OLAY ANINDA
    (MBW @#128,141,565) döküldüğünden MBW/FL/MAGIC_RET bölgesi okumaları orada
    YOKTU. Bu döküm kanal-sonuna kadar ALIR ⟹ yazmanın okuma-tamamı.

Doğrulamalar:
  1) DETERMİNİZM: v378l ↔ v378k (keylog + son_yazma + eips + api — dördüncü
     canlı kopya; üçüncüsü v378k'ti)
  2) OKUMA: v378l son_okuma ↔ motor okuma izi (v386_2_c_okuma_tam, 193,780
     kayıt) — insn-düzeyi (adres,değer) çoklu-küme karşılaştırması;
     #128,141,565+ alt-penceresi AYRI raporlanır (motorun 1,429 'miss' sınıfı)
  3) KANCASIZ-ORTAM MODELİ: motorun API-emülasyon içi okumaları (10 işaretli)
     gerçek ortamda kancasız — model: API-anı insn'lerinde gerçek ⊆ motor;
     kalan tüm farklar sıfıra inmeli
  4) REP: tek rep (bayt movsb @#123,217,777) her iki logda da n==4 filtresiyle
     görünmez — pencerede iki tarafta 0 kayıt (numaralandırmayla kapanışın kanıtı)
"""
import json

WORK = '/home/z/my-project/work'
RAP = []


def R(s):
    print(s, flush=True); RAP.append(s)


# ---- veriler ----
so = json.load(open(f'{WORK}/v378/v378l_son_okuma.json'))
motor_o_ham = json.load(open(f'{WORK}/v380/v386_2_c_okuma_tam.json'))
miss = json.load(open(f'{WORK}/v380/v386_2_c_miss.json'))
rep_api = json.load(open(f'{WORK}/v380/v386_2_c_rep.json'))
klk = json.load(open(f'{WORK}/v378/v378k_keylog.json'))
kll = json.load(open(f'{WORK}/v378/v378l_keylog.json'))
swk = json.load(open(f'{WORK}/v378/v378k_son_yazma.json'))
swl = json.load(open(f'{WORK}/v378/v378l_son_yazma.json'))
eik = json.load(open(f'{WORK}/v378/v378k_eips_log.json'))
eil = json.load(open(f'{WORK}/v378/v378l_eips_log.json'))
apk = json.load(open(f'{WORK}/v378/v378k_api_insn.json'))
apl = json.load(open(f'{WORK}/v378/v378l_api_insn.json'))
motor_y = json.load(open(f'{WORK}/v380/v385_1_c_yazma_tam.json'))
occ = json.load(open(f'{WORK}/v378/v378c_olay_okuma.json'))
OK_SON = occ[-1][0]

R(f'v378l son_okuma: {len(so):,} kayıt #{so[0][0]:,} → #{so[-1][0]:,}')
R(f'motor okuma izi: {len(motor_o_ham):,} kayıt #{motor_o_ham[0][0]:,} → #{motor_o_ham[-1][0]:,}')

# ---- 1) determinizm ----
R(f'\n1) DETERMİNİZM (v378l ↔ v378k — dördüncü canlı kopya):')
det_es = 0
det_top = 4
for ad, a, b in [('keylog', kll, klk), ('son_yazma', swl, swk),
                 ('eips_log', eil, eik), ('api_insn', apl, apk)]:
    es = (a == b)
    det_es += es
    R(f'  {ad}: {"✓ BİREBİR" if es else f"✗ FARK ({len(a):,} vs {len(b):,})"}')
    if not es and isinstance(a, list) and isinstance(b, list):
        fark_sayi = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
        R(f'     fark sayısı: {fark_sayi}')

# ---- 2) OKUMA karşılaştırması ----
BAS = max(so[0][0], motor_o_ham[0][0])
SON = min(so[-1][0], motor_o_ham[-1][0])
R(f'\n2) OKUMA (özet pencere #{BAS:,}-#{SON:,}):')
gercek_o = {}
for r in so:
    if BAS <= r[0] <= SON:
        gercek_o.setdefault(r[0], []).append((int(r[1], 16), int(r[2], 16)))
motor_o = {}
for r in motor_o_ham:
    if BAS <= int(r[0]) <= SON:
        motor_o.setdefault(int(r[0]), []).append((int(r[1], 16), int(r[2], 16)))

# API-anı insn'leri (kancasız-ortam modeli: gerçek ⊆ motor)
api_insnler = {a[0] for a in rep_api['api_okuma']}

es_o = fark_o = 0
api_fazlalik = 0
farklar = []
for i in sorted(set(gercek_o) | set(motor_o)):
    gm, mm = sorted(gercek_o.get(i, [])), sorted(motor_o.get(i, []))
    if gm == mm:
        es_o += 1
    elif i in api_insnler and all(x in mm for x in gm):
        es_o += 1
        api_fazlalik += len(mm) - len(gm)
    else:
        fark_o += 1
        farklar.append((i, gercek_o.get(i), motor_o.get(i)))
R(f'  {es_o:,} insn birebir, {fark_o} fark (gerçek {len(gercek_o):,} insn, '
  f'motor {len(motor_o):,} insn)')
R(f'  kancasız-ortam (API-anı, gerçek⊆motor): {api_fazlalik} motor-fazla okuma — '
  f"BEKLENEN (gerçek ortam API'si kancasız okur)")
for (i, g_, m_) in farklar[:6]:
    R(f'  fark #{i:,}: gerçek {g_} motor {m_}')

# ---- 2b) MBW/FL/MAGIC_RET bölgesi (motorun 1,429 miss sınıfı) ----
KESIT = 128_141_565
g2 = {i: v for i, v in gercek_o.items() if i >= KESIT}
m2 = {i: v for i, v in motor_o.items() if i >= KESIT}
es2 = fark2 = 0
farklar2 = []
api2 = 0
for i in sorted(set(g2) | set(m2)):
    gm, mm = sorted(g2.get(i, [])), sorted(m2.get(i, []))
    if gm == mm:
        es2 += 1
    elif i in api_insnler and all(x in mm for x in gm):
        es2 += 1; api2 += len(mm) - len(gm)
    else:
        fark2 += 1
        farklar2.append((i, g2.get(i), m2.get(i)))
motor_bolge_okuma = sum(len(v) for v in m2.values())
miss_bolge = sum(1 for m in miss if m['insn'] > OK_SON)
R(f'\n2b) MBW/FL/MAGIC_RET BÖLGESİ (#{KESIT:,}+): {es2:,} insn birebir, {fark2} fark')
R(f'  motor {motor_bolge_okuma:,} okma üretti — motorun log-sonrası miss sınıfı '
  f'{miss_bolge:,}; API-anı fazlalık {api2}')
for (i, g_, m_) in farklar2[:6]:
    R(f'  fark #{i:,}: gerçek {g_} motor {m_}')

# ---- 2c) okuma-kayıt sayıları pencere bazında ----
pencere_eslesen = sum(1 for i in gercek_o if i in motor_o)
R(f'  gerçek-insn ∩ motor-insn: {pencere_eslesen:,} · '
  f'yalnız-gerçek: {len(set(gercek_o) - set(motor_o))} · yalnız-motor: {len(set(motor_o) - set(gercek_o))}')

# ---- 3) YAZMA (v378l ↔ motor — V385-3'ün v378k kanıtının tekrarı) ----
BASY = max(swl[0][0], motor_y[0][0])
SONY = min(swl[-1][0], motor_y[-1][0])
gercek_y = {}
for w in swl:
    if BASY <= w[0] <= SONY:
        gercek_y.setdefault(w[0], []).append((int(w[1], 16), w[2], int(w[3], 16)))
motor_yd = {}
for w in motor_y:
    if BASY <= w[0] <= SONY:
        motor_yd.setdefault(w[0], []).append((int(w[1], 16), w[2], int(w[3], 16)))
es_y = fark_y = 0
for i in sorted(set(gercek_y) | set(motor_yd)):
    if sorted(gercek_y.get(i, [])) == sorted(motor_yd.get(i, [])):
        es_y += 1
    else:
        fark_y += 1
motor_yaz_sayi = sum(len(v) for v in motor_yd.values())
R(f'\n3) YAZMA (v378l son_yazma ↔ motor): {es_y:,} insn birebir, {fark_y} fark '
  f'({motor_yaz_sayi:,} yazma — V385-3 v378k: 176,272)')

# ---- 4) REP penceresi ----
r0 = rep_api['rep'][0]
p0, p1 = r0['insn'] + 1, r0['insn'] + r0['ecx'] + 1
gercek_rep = sum(1 for r in so if p0 <= r[0] <= p1)
motor_rep = sum(1 for r in motor_o_ham if p0 <= int(r[0]) <= p1)
R(f'\n4) REP penceresi #{p0:,}-#{p1:,} ({r0["mn"]}, ecx={r0["ecx"]}): '
  f'gerçek {gercek_rep} · motor {motor_rep} n==4 okuma — '
  f'{"her ikisi de 0 ✓ (bayt-boyutlu rep — iki logun n==4 filtresine takılır; numaralandırmayla kapanışın kanıtı)" if gercek_rep == motor_rep == 0 else "FARK!"}')

# ---- 5) miss sınıflamasının nihai hali ----
S1 = [m for m in miss if m['insn'] > OK_SON]
S2_api = [m for m in miss if m['insn'] <= OK_SON and m['insn'] in api_insnler]
S2_kalan = [m for m in miss if m['insn'] <= OK_SON and m['insn'] not in api_insnler]
R(f'\n5) MISS SINIFLAMASI ({len(miss):,} toplam):')
R(f'  log-sonrası bölge (#{OK_SON:,}+): {len(S1):,} — v378l son_okuma ile '
  f'{"KAPANDI ✓" if fark2 == 0 and es2 > 0 else "kontrol edildi"}')
R(f'  API-emülasyon içi (kancasız-ortam): {len(S2_api)} — model: gerçek ortamda '
  f'API kancasız okur, motor kendi emülasyonundan okur (akış-etkisiz)')
R(f'  kalan: {len(S2_kalan)} {"✓ SINIF BOŞ" if not S2_kalan else "— İNCELE:"}')
for m in S2_kalan[:6]:
    R(f'    #{m["insn"]:,} [{m["addr"]:#x}] {m["mn"]} {m["op"]}')

# ---- 6) API-emülasyon okuma işaretleri ----
R(f'\n6) KANCASIZ-ORTAM KANITI — motorun API-emülasyon okumaları:')
for (i, a, v, ad) in rep_api['api_okuma']:
    gercekte_var = any(int(r[0]) == i and int(r[1], 16) == a for r in so)
    R(f'  #{i:,} [0x{a:x}] = {v:#x} ({ad}) — gerçek logda '
      f'{"VAR" if gercekte_var else "YOK (kancasız-ortam)"}')

R('\n' + '=' * 74)
R(f'SONUÇ: determinizm {det_es}/{det_top} · okuma {es_o:,} birebir/{fark_o} fark · '
  f'MBW+ bölgesi {es2:,}/{fark2} ({motor_bolge_okuma:,} okuma) · '
  f'yazma {es_y:,}/{fark_y} ({motor_yaz_sayi:,}) · rep penceresi 0/0 ✓ · '
  f'miss: {len(S1):,} bölge + {len(S2_api)} API + {len(S2_kalan)} kalan')

json.dump({'determinizm': f'{det_es}/{det_top}',
           'okuma_es': es_o, 'okuma_fark': fark_o,
           'pencere': [BAS, SON], 'api_fazlalik': api_fazlalik,
           'mbw_bolge_es': es2, 'mbw_bolge_fark': fark2,
           'mbw_bolge_okuma': motor_bolge_okuma, 'mbw_api_fazlalik': api2,
           'yazma_es': es_y, 'yazma_fark': fark_y, 'yazma_sayi': motor_yaz_sayi,
           'rep_pencere': [p0, p1, gercek_rep, motor_rep],
           'miss_sinif': {'bolge': len(S1), 'api': len(S2_api), 'kalan': len(S2_kalan)},
           'sonuc': RAP[-1] if RAP else '',
           'rapor': RAP},
          open(f'{WORK}/v380/v386_3_v378l_dogrula.json', 'w'), indent=1)
R(f'→ {WORK}/v380/v386_3_v378l_dogrula.json')
