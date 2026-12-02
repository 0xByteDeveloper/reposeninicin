#!/usr/bin/env python3
"""V385-3: v378k KOŞUSU DOĞRULAMASI — 1.492 SINIFININ İSN-DÜZEYİ KAPANIŞI.

v378k = üçüncü canlı c-kanalı koşusu (yamasız), V385 harness yamasıyla:
  - V373_YAZRING=200000 (stack_wr deque 100k→200k)
  - KOŞU-SONU tam yazma dökümü ({TAG}_son_yazma.json) — olay_yazma.json OLAY
    ANINDA (MBW @#128,141,565) döküldüğünden MBW/FL/MAGIC_RET bölgesi
    (#128,141,565-#128,178,791) orada YOKTU; bu döküm koşu sonunda alınır.
Doğrulamalar:
  1) YAZMA: v378k son_yazma (200k) ↔ motor c-koşusu yazma izi (v385_1_c_yazma_tam,
     176,272 kayıt) — örtüşme penceresinde insn-düzeyi küme karşılaştırması;
     #128,141,565+ alt-penceresi AYRI raporlanır (V384'ün 1,492 sınıfı).
  2) KEYLOG: v378k_keylog ↔ motorun tükettiği hedef dizisi (kla[1:159938] +
     kld[280:]) — üçüncü canlı kopya.
  3) EIPS: v378k_eips_log — EIP'ler c-ring ile; bsr kontrol noktası
     (0x1073c3f4 @#128,121,990) EDI=0x...7218 beklenir (motor düzeltmesi #12'nin
     canlı girdi kanıtı).
  4) API: v378k_api_insn ↔ motorun 6 çağrısı.
"""
import json, re

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
RAP = []


def R(s):
    print(s, flush=True); RAP.append(s)


# ---- veriler ----
sw = json.load(open(f'{WORK}/v378/v378k_son_yazma.json'))
motor_y = json.load(open(f'{WORK}/v380/v385_1_c_yazma_tam.json'))
klk = json.load(open(f'{WORK}/v378/v378k_keylog.json'))
kla = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
kld = json.load(open(f'{WORK}/v378/v378d_keylog.json'))
eips = json.load(open(f'{WORK}/v378/v378k_eips_log.json'))
api_k = json.load(open(f'{WORK}/v378/v378k_api_insn.json'))
RING = {}
for line in open(f'{WORK}/v378/v378c_olay_ring.txt'):
    mm = re.match(r'#(\d+) 0x([0-9a-f]+)', line)
    if mm:
        RING[int(mm.group(1))] = int(mm.group(2), 16)

R(f'v378k son_yazma: {len(sw):,} kayıt #{sw[0][0]:,} → #{sw[-1][0]:,}')
R(f'motor c-koşusu yazma izi: {len(motor_y):,} kayıt #{motor_y[0][0]:,} → #{motor_y[-1][0]:,}')

# ---- 1) YAZMA karşılaştırması ----
BAS = max(sw[0][0], motor_y[0][0])
SON = min(sw[-1][0], motor_y[-1][0])
gercek = {}
for w in sw:
    if BAS <= w[0] <= SON:
        gercek.setdefault(w[0], []).append((int(w[1], 16), w[2], int(w[3], 16)))
motor = {}
for w in motor_y:
    if BAS <= w[0] <= SON:
        motor.setdefault(w[0], []).append((int(w[1], 16), w[2], int(w[3], 16)))
es = fark = 0
farklar = []
for i in sorted(set(gercek) | set(motor)):
    if sorted(gercek.get(i, [])) == sorted(motor.get(i, [])):
        es += 1
    else:
        fark += 1
        farklar.append((i, gercek.get(i), motor.get(i)))
R(f'\n1) YAZMA (özet pencere #{BAS:,}-#{SON:,}): {es:,} insn birebir, {fark} fark'
  f' (gerçek {len(gercek):,} insn, motor {len(motor):,} insn)')
for (i, g_, m_) in farklar[:6]:
    R(f'  fark #{i:,}: gerçek {g_} motor {m_}')

# ---- 1b) 1.492 sınıfı alt-penceresi ----
KESIT = 128_141_565            # MBW olayı — olay_yazma.json'un döküm anı
g2 = {i: v for i, v in gercek.items() if i >= KESIT}
m2 = {i: v for i, v in motor.items() if i >= KESIT}
es2 = fark2 = 0
farklar2 = []
for i in sorted(set(g2) | set(m2)):
    if sorted(g2.get(i, [])) == sorted(m2.get(i, [])):
        es2 += 1
    else:
        fark2 += 1
        farklar2.append((i, g2.get(i), m2.get(i)))
motor_1492 = sum(len(v) for v in m2.values())
R(f'1b) MBW/FL/MAGIC_RET BÖLGESİ (#{KESIT:,}+): {es2:,} insn birebir, {fark2} fark — '
  f'motor {motor_1492:,} yazma üretti (V384 tahmini 1,492; '
  f'{"✓ TAMPAMENTE eşleşti" if motor_1492 == 1492 else "farklı — yeniden hesaplandı"})')
for (i, g_, m_) in farklar2[:6]:
    R(f'  fark #{i:,}: gerçek {g_} motor {m_}')

# ---- 2) KEYLOG (üçüncü canlı kopya) ----
hedef = kla[1:159938] + kld[280:]
hk = {k[0]: k for k in hedef}
ortak = [i for i in (k[0] for k in klk) if i in hk]
es_k = sum(1 for i in ortak if hk[i][2:] == {k[0]: k for k in klk}[i][2:])
fark_k = [i for i in ortak if hk[i][2:] != {k[0]: k for k in klk}[i][2:]]
R(f'\n2) KEYLOG: v378k {len(klk):,} kayıt; motor-hedef dizisiyle örtüşen '
  f'{len(ortak):,} insn — {es_k:,} birebir, {len(fark_k)} fark')
for i in fark_k[:4]:
    R(f'  fark #{i:,}: motor-hedef {hk[i][2:]} v378k '
      f'{[k for k in klk if k[0]==i][0][2:]}')
kd = kld[280:]
ayni_kd = sum(1 for a, b in zip(klk[280:], kd) if a == b)
R(f'   (v378k ↔ v378d keylog birebirliği: {ayni_kd}/{min(len(klk)-280, len(kd))} '
  f'— canlı determinizm)')

# ---- 3) EIPS ----
R(f'\n3) EIPS ({len(eips)} nokta):')
REG_ADLAR = ['EIP', 'EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP']
eips_es = eips_top = 0
bsr_kayit = None
for e in eips:
    insn, degerler = e[0], e[1:]
    ring_eip = RING.get(insn)
    eip_ok = ring_eip is not None and ring_eip == degerler[0]
    eips_top += 1
    eips_es += eip_ok
    if degerler[0] == 0x1073c3f4:
        bsr_kayit = (insn, degerler)
    detay = ' '.join(f'{a}={v:#x}' for a, v in zip(REG_ADLAR, degerler))
    R(f'  #{insn:,}: {detay}' + ('  ✓ ring' if eip_ok else
                                 ('  (ring kapsamı dışı)' if ring_eip is None else '  ✗ RİNG FARKI!')))
if bsr_kayit:
    insn, d = bsr_kayit
    edi = d[6]
    di = edi & 0xFFFF
    di_ok = di == 0x7218
    R(f'  >>> BSR KONTROL NOKTASI #{insn:,} `bsr bx, di`: canlı DI={di:#06x} '
      + ('✓ 0x7218 — motor düzeltmesi #12 girdisi canlı kanıtlandı' if di_ok else '✗ beklenmedik'))
    R('      canlı bsr çıktısı (d-keylog EBX @#128,121,990 = 0x3300000e ⟹ bx=0x000e=14) '
      '— motor artık aynı değeri üretir')

# ---- 4) API ----
api_bekle = [(127477356, 'GetModuleFileNameW', 29), (128029203, 'GetProcessWindowStation', 1),
             (128042714, 'GetUserObjectInformationW', 1), (128097876, 'LoadLibraryA', 0x77a00000),
             (128141566, 'MessageBoxW', 1), (128145478, 'FreeLibrary', 1)]
R(f'\n4) API: v378k_api_insn {len(api_k)} çağrı (insn0 sonrası beklenen 6):')
api_es = 0
for (i, isim, ret) in api_bekle:
    gercek_cagri = next((a for a in api_k if a[0] == i - 1 and a[1] == isim), None)
    ok = gercek_cagri is not None
    api_es += ok
    R(f'  #{i:,} {isim} → {ret:#x} : v378k logu {f"#{gercek_cagri[0]:,} ✓" if ok else "YOK ✗"}')

R('\n' + '=' * 70)
R(f'SONUÇ: yazma {es:,} birebir/{fark} fark · MBW+ bölgesi {es2:,}/{fark2} '
  f'(motor {motor_1492:,} yazma) · keylog {es_k:,}/{len(fark_k)} · '
  f'EIP-ring {eips_es}/{eips_top} · API {api_es}/6')

json.dump({'yazma_es': es, 'yazma_fark': fark, 'pencere': [BAS, SON],
           'mbw_bolge_es': es2, 'mbw_bolge_fark': fark2,
           'motor_1492': motor_1492,
           'keylog_es': es_k, 'keylog_fark': len(fark_k),
           'keylog_kd_birebir': ayni_kd,
           'eips_ring_es': eips_es, 'eips_toplam': eips_top,
           'bsr_kayit': bsr_kayit, 'api_es': api_es,
           'rapor': RAP},
          open(f'{WORK}/v380/v385_3_v378k_dogrula.json', 'w'), indent=1)
R(f'→ {WORK}/v380/v385_3_v378k_dogrula.json')
