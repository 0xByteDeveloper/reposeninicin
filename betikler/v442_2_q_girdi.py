#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V442-2: Q GİRDİ ZİNCİRİ — 0x10be9651-69 üretim bölgesinin girdi izi (kapalı
formül yolu). V441-2 bulgusu: Q-üretim bölgesi = mov ecx,[ebp] → (xor/shr/sar
al) → mov eax,[ebp+4] → not ecx → not eax → and ecx,eax → jmp Q-relay
(0x10b44d93). Statik çözümleme (V442): son üç işlem = ~in1 & ~in2 =
~(in1|in2) — w = ~(P|Q) ile AYNI De Morgan ailesi.

BU BETİK v442u1 izinden:
  1) bölge TÜM çalıştırmalarını çıkarır (kayıt ön-durumlarıyla);
  2) her üretim olayında [ebp]/[ebp+4] girdilerini ve son ECX'i belirler;
  3) Q_blok == ~(in1|in2) doğrulaması (blok-bazlı seri);
  4) girdi slotlarının YAZARLARINI bulur (olay_yazma) + çözümler;
  5) yazar kaynaklarının bir düzey gerisini izler (okuma olaylarıyla).
Çıktı: v442_2_q_girdi.json
"""
import json
import struct
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v442u1_tamiz.txt'
M32 = 0xFFFFFFFF
t0 = time.time()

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
md = Cs(CS_ARCH_X86, CS_MODE_32)


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


def coz(a):
    o = va2off(a)
    if o is None:
        return '(imge-dışı)'
    i = next(md.disasm(D[o:o + 15], a), None)
    return f'{i.mnemonic} {i.op_str}' if i else '(çözülemedi)'


BOLGE = (0x10be9651, 0x10be966c)
Q_RELAY = 0x10b44d93

# ---- 1) bölge çalıştırmaları (tek geçiş) ----
olaylar = []
komsu = {}   # insn → (eip, eax, ebx, ecx, edx, esi, edi, esp, ebp) — bölge ±2
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        eip = int(p[1], 16)
        if BOLGE[0] - 40 <= eip <= BOLGE[1] + 40:
            komsu[n] = (eip, int(p[2], 16), int(p[3], 16), int(p[4], 16),
                        int(p[5], 16), int(p[6], 16), int(p[7], 16),
                        int(p[8], 16), int(p[9], 16))
        if eip == BOLGE[0]:  # mov ecx,[ebp] — üretim olayı başı
            olaylar.append(n)
print(f'1) bölge: {len(olaylar)} üretim olayı · {len(komsu)} satır '
      f'({time.time()-t0:.0f} sn)')

# ---- 2) olay analizi: girdiler + sonuç ----
kayitlar = []
for n0 in olaylar:
    satir = {m: komsu[m] for m in range(n0, n0 + 12) if m in komsu}
    if not satir:
        continue
    ebp = satir[n0][8]
    in1 = in2 = son_ecx = None
    for m in sorted(satir):
        eip, eax, ebx, ecx, edx, esi, edi, esp, ebp2 = satir[m][:9]
        # iz ön-durum kaydeder: mov'in etkisi BİR SONRAKİ satırda görünür
        if eip == 0x10be9655:      # mov ecx,[ebp]'ten hemen sonra → ecx=in1
            in1 = ecx
        if eip == 0x10be965f:      # mov eax,[ebp+4]'ten hemen sonra → eax=in2
            in2 = eax
        if eip == 0x10be966b:      # and ecx,eax'ten hemen sonra → ecx=sonuç
            son_ecx = ecx
    kayitlar.append({'insn': n0, 'ebp': hex(ebp),
                     'adres_girdi1': hex(ebp), 'adres_girdi2': hex(ebp + 4),
                     'in1': hex(in1) if in1 is not None else None,
                     'in2': hex(in2) if in2 is not None else None,
                     'son_ecx': hex(son_ecx) if son_ecx is not None else None,
                     'demorgan': None not in (in1, in2, son_ecx)
                     and son_ecx == (~(in1 | in2)) & M32})
print(f'2) {sum(1 for k in kayitlar if k["demorgan"])}'
      f'/{len(kayitlar)} olay De Morgan (~(in1|in2)) uyumlu')

# ---- 3) Q_blok karşılaştırması (w-site P/Q — p/q yasaları ailesi) ----
T1 = json.load(open(f'{W}/v442_1_b179_test.json'))
donguler = T1['donguler']
govdeler = {179 + i: d['boyut'] for i, d in enumerate(donguler)}
# sahneleme = yürüyüş − 4.590 (SABİT — V438): her blok için w-site P/Q çıkar
staging_pencereleri = []
for i, d in enumerate(donguler):
    blok = 179 + i
    staging = d['yuruyus_basi'] - 4_590
    staging_pencereleri.append((blok, staging - 260, staging + 60))
sig2 = sorted(staging_pencereleri, key=lambda x: x[1])
w_pq = {}
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if n < sig2[0][1]:
            continue
        if n > sig2[-1][2]:
            break
        eip = int(p[1], 16)
        for blok, lo, hi in sig2:
            if lo <= n <= hi and eip in (0x105a1088, 0x105a108a):
                w_pq.setdefault(blok, {})[eip] = (
                    n, int(p[2], 16), int(p[4], 16))
print(f'3a) w-site P/Q sahneleme: {len(w_pq)}/{len(donguler)} blok')
q_seri = []
for i, d in enumerate(donguler):
    blok = 179 + i
    staging = d['yuruyus_basi'] - 4_590
    wp = w_pq.get(blok, {})
    P = wp.get(0x105a1088, (None, None, None))[2]   # ecx @0x105a1088
    Q = wp.get(0x105a108a, (None, None, None))[1]   # eax @0x105a108a
    adaylar = [k for k in kayitlar
               if k['son_ecx'] is not None
               and staging - 12_000 <= k['insn'] <= staging]
    eslesen = [k for k in adaylar if int(k['son_ecx'], 16) == Q] if Q else []
    q_seri.append({
        'blok': blok, 'govde': govdeler.get(blok), 'staging': staging,
        'P': hex(P) if P is not None else None,
        'Q': hex(Q) if Q is not None else None,
        'Q_kucuk_mu': Q is not None and Q <= (govdeler.get(blok) or 0),
        'bolge_calisma': len(adaylar),
        'eslesen_insn': eslesen[-1]['insn'] if eslesen else None,
        'in1': eslesen[-1]['in1'] if eslesen else None,
        'in2': eslesen[-1]['in2'] if eslesen else None,
        'uyum': bool(eslesen)})
print(f"3b) Q-blok serisi: {sum(1 for q in q_seri if q['uyum'])}/{len(q_seri)} "
      f"birebir (bölge çıkışı == w-site Q, sahneleme penceresi)")
for q in q_seri:
    durum = ('✓ bölge @' + format(q['eslesen_insn'], ',')
             + f" (in1={q['in1']} · in2={q['in2']})") if q['uyum'] \
        else f"pencerede {q['bolge_calisma']} çalıştırma — eşleşme YOK"
    print(f"  b{q['blok']}: Q={q['Q']} (gövde {q['govde']:,} · "
          f"Q≤gövde {q['Q_kucuk_mu']}) · {durum}")

# ---- 3c) KAPALI YAPI doğrulaması: in2=~gövde · P⊆in1 · δ⊆gövde ----
print('3c) KAPALI YAPI (Q = gövde & ~in1):')
kapali = []
for q in q_seri:
    if not q['uyum']:
        kapali.append({'blok': q['blok'], 'eslesti': False})
        continue
    govde = q['govde']
    in1 = int(q['in1'], 16)
    in2 = int(q['in2'], 16)
    P = int(q['P'], 16) if q['P'] else 0
    Q = int(q['Q'], 16)
    inv_in2 = (~in2) & M32
    delta = in1 & ~P & M32
    kayit = {
        'blok': q['blok'], 'eslesti': True,
        'in2_tumlugu_govde': inv_in2 == govde,
        'P_in1_alt_kumesi': (P & ~in1) == 0,
        'delta_govde_alt_kumesi': (delta & ~govde) == 0,
        'P_govde_kesisim_sifir': (P & govde) == 0,
        'q_formul_kanit': Q == (govde & ~in1 & M32),
        'delta': hex(delta)}
    kapali.append(kayit)
    print(f"  b{q['blok']}: in2=~gövde {kayit['in2_tumlugu_govde']} · "
          f"P⊆in1 {kayit['P_in1_alt_kumesi']} · δ⊆gövde "
          f"{kayit['delta_govde_alt_kumesi']} · P∩gövde=0 "
          f"{kayit['P_govde_kesisim_sifir']} · Q=gövde&~in1 "
          f"{kayit['q_formul_kanit']} (δ={kayit['delta']})")
n_es = sum(1 for k in kapali if k.get('eslesti'))
print(f"3c-ÖZET: {sum(1 for k in kapali if k.get('in2_tumlugu_govde'))}/{n_es} "
      f"in2=~gövde · {sum(1 for k in kapali if k.get('P_in1_alt_kumesi'))}/{n_es} "
      f"P⊆in1 · {sum(1 for k in kapali if k.get('delta_govde_alt_kumesi'))}/{n_es} "
      f"δ⊆gövde · {sum(1 for k in kapali if k.get('q_formul_kanit'))}/{n_es} "
      f"Q=gövde&~in1")

# ---- 4) girdi slotlarının yazarları ----
YAZ = json.load(open(f'{W}/v442u1_olay_yazma.json'))
OKU = json.load(open(f'{W}/v442u1_olay_okuma.json'))
yazar_kayitlari = []
for k in kayitlar[:16]:
    ebp = int(k['ebp'], 16)
    yaz1 = [r for r in YAZ if r[1] == hex(ebp) and r[0] < k['insn']][-3:]
    yaz2 = [r for r in YAZ if r[1] == hex(ebp + 4) and r[0] < k['insn']][-3:]
    yazar_kayitlari.append({
        'insn': k['insn'], 'girdi1': k['in1'], 'girdi2': k['in2'],
        'yazar_girdi1': [{'insn': r[0], 'deger': r[3], 'eip': r[4],
                          'komut': coz(int(r[4], 16))} for r in yaz1],
        'yazar_girdi2': [{'insn': r[0], 'deger': r[3], 'eip': r[4],
                          'komut': coz(int(r[4], 16))} for r in yaz2]})
print(f'4) girdi yazarları ({time.time()-t0:.0f} sn):')
for y in yazar_kayitlari[:8]:
    print(f"  @{y['insn']:,}: in1={y['girdi1']} in2={y['girdi2']}")
    for z in y['yazar_girdi1'][-1:]:
        print(f"    [ebp]  ← @{z['insn']:,} {z['eip']}: {z['komut']}"
              f"  (değer {z['deger']})")
    for z in y['yazar_girdi2'][-1:]:
        print(f"    [ebp+4]← @{z['insn']:,} {z['eip']}: {z['komut']}"
              f"  (değer {z['deger']})")

# ---- 5) yazar kaynaklarının bir düzey gerisi ----
derin = []
for y in yazar_kayitlari[:8]:
    for z in (y['yazar_girdi1'][-1:], y['yazar_girdi2'][-1:]):
        if not z:
            continue
        w_insn = z[0]['insn']
        w_eip = int(z[0]['eip'], 16)
        # yazar talimatının okuduğu adresler (yakın geçmiş okuma olayları)
        okuma = [r for r in OKU if w_insn - 3 <= r[0] <= w_insn
                 and int(r[3], 16) == w_eip]
        derin.append({'yazar_insn': w_insn, 'yazar_eip': z[0]['eip'],
                      'komut': z[0]['komut'],
                      'okudugu': [{'insn': r[0], 'adres': r[1],
                                   'deger': r[2]} for r in okuma]})
print(f'5) yazar kaynakları ({time.time()-t0:.0f} sn):')
for d in derin[:12]:
    print(f"  @{d['yazar_insn']:,} {d['yazar_eip']}: {d['komut']}")
    for o in d['okudugu']:
        print(f"      okudu: [{o['adres']}] = {o['deger']} @{o['insn']:,}")

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'bolge_cozumlemesi': {
        '0x10be9651': 'mov ecx,[ebp]  → ECX=in1',
        '0x10be9655': 'xor al,dl      → (al hattı — eax yüklenince ölü)',
        '0x10be9657': 'shr al,cl',
        '0x10be9659': 'sar ax,cl',
        '0x10be965c': 'mov eax,[ebp+4] → EAX=in2',
        '0x10be965f': 'not ecx        → ~in1',
        '0x10be9661': 'test esi,0x7019028b (bayrak)',
        '0x10be9667': 'not eax        → ~in2',
        '0x10be9669': 'and ecx,eax    → ~(in1|in2)  [De Morgan — w ailesi]',
        '0x10be966b': f'jmp {Q_RELAY:#x} (Q-relay)'},
    'olay_sayisi': len(olaylar),
    'demorgan_seri': f"{sum(1 for k in kayitlar if k['demorgan'])}"
                     f"/{len(kayitlar)}",
    'q_blok_serisi': q_seri,
    'kapali_yapi': {
        'formul': 'Q = gövde & ~in1 · in2 = ~gövde · in1 = P|δ · δ⊆gövde · '
                  'P∩gövde=0',
        'kanitlar': kapali,
        'ozet': {'in2_tumlugu_govde':
                     f"{sum(1 for k in kapali if k.get('in2_tumlugu_govde'))}/{n_es}",
                 'P_in1_alt_kumesi':
                     f"{sum(1 for k in kapali if k.get('P_in1_alt_kumesi'))}/{n_es}",
                 'delta_govde_alt_kumesi':
                     f"{sum(1 for k in kapali if k.get('delta_govde_alt_kumesi'))}/{n_es}",
                 'P_govde_kesisim_sifir':
                     f"{sum(1 for k in kapali if k.get('P_govde_kesisim_sifir'))}/{n_es}",
                 'q_formul_kanit':
                     f"{sum(1 for k in kapali if k.get('q_formul_kanit'))}/{n_es}"},
        'q_kucuk_govde_aciklamasi': 'Q ≤ gövde yasası (V440, ~10⁻⁴¹) ARTIK '
                                    'TEOREM: Q = gövde & ~in1 bit-VE olduğu '
                                    'için Q, gövdenin alt-kümesidir'},
    'girdi_yazarlari': yazar_kayitlari,
    'yazar_kaynaklari': derin,
}
json.dump(SONUC, open(f'{W}/v442_2_q_girdi.json', 'w'), indent=1)
print(f'→ v442_2_q_girdi.json ({time.time()-t0:.0f} sn)')
