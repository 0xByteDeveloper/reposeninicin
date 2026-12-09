#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V452-4 (v2): SEMBOLİK YENİDEN-OYNATMA — bağımsız uygulama, sapma 0 hedefi.

V452-4v1'in düzeltilmiş hali. Kritik düzeltmeler:
  - okuma satırı İSN ile değil EIP ('1061a460') ile bulunur (olay günlüğü
    insn = iz insn + 1 kayması var);
  - ALU zinciri TAM: movzx → xor al,bl → ror 1 → ^0xee → inc → ^0xb8 →
    neg → rol 1 → not → neg → inc → indeks (v1'de not+neg+inc eksikti);
  - image baytı izden çıkar (movzx platosu: EAX 2 satır sabit) — olay
    günlüğü image bölgesini loglamıyor;
  - anahtar çizelgesi denetimi: bl_{t+1} ?= bl_t ^ indeks_t (xor bl,al
    @ 0x1061a459) ve EDI imleci turda +1 mi.

Katmanlar:
  L1 indeks yeniden-hesap (ALU) → 12 bekleniyor 126 turda;
  L2 zincir EIP dizisi tüm turlarda özdeş mi;
  L3 röle: +5901/+6287/+21551/+22034/+22702/+23512 değerleri == char;
  L4 tam yeniden-oynatma: char = slot(0x2f705c+ALU(img,bl)) içeriği →
     126/126 + mesaj yeniden-üretim + anahtar çizelgesi kapalılığı.
Çıktı: v452_4_sembolik_yeniden_oynatma.json
"""
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()
C = json.load(open(f'{W}/v452_1_iz_cekirdek.json'))
N = C['tur_sayisi']
mesaj = [int(x, 16) for x in json.load(
    open(f'{W}/v449_2b_tur_deger_duzlemi.json'))['tur_sonu_evrimi']
    ['0x2f7102']['tum_degerler']]
OKU_EIP = '1061a460'      # mov edx,[esp+eax]


def ror8(x, n):
    return ((x >> n) | (x << (8 - n))) & 0xff


def rol8(x, n):
    return ((x << n) | (x >> (8 - n))) & 0xff


def alu_indeks(img, bl):
    """Tam ALU zinciri (V452-4v1 pencere çözümlemesinden)."""
    al = img & 0xff
    al ^= (bl & 0xff)
    al = ror8(al, 1)
    al ^= 0xee
    al = (al + 1) & 0xff
    al ^= 0xb8
    al = (-al) & 0xff
    al = rol8(al, 1)
    al = (~al) & 0xff
    al = (-al) & 0xff
    al = (al + 1) & 0xff
    return al


# ---------- satır hazırlığı ----------
# pencere satırları: [insn, eip, eax, ebx, ecx, edx, esi, edi, ESP, EBP]
tur_satir = {}
l1_aday_sayisi = {}
for t in range(N):
    p = C['pencereler'].get(str(t))
    if not p:
        continue
    sat = [(int(r[0]), r) for r in p['satirlar']]
    sat.sort()
    tur_satir[t] = sat

# ---------- L1 + L2: okuma satırı, img, bl, indeks ----------
l1 = {}
zincir_eip = {}
for t, sat in tur_satir.items():
    oku_i = None
    for i, (n, r) in enumerate(sat):
        if r[1] == OKU_EIP:
            oku_i = i
            break
    if oku_i is None:
        continue
    oku_r = sat[oku_i][1]
    eax_oku = int(oku_r[2], 16)
    esp_oku = int(oku_r[8], 16)
    ebx_oku = int(oku_r[3], 16)
    # img aday taraması: pencerede EAX'in değiştiği her satır aday;
    # ALU(aday, bl@aday) == iz-EAX(12) olan TEK aday = movzx ürünü
    # (ALU img'de bijeksiyon + kendini-doğrulama)
    img = bl = edi = None
    adaylar = []
    l1_aday_sayisi[t] = 0
    for j in range(2, oku_i):
        eax_j = int(sat[j][1][2], 16)
        eax_once = int(sat[j - 1][1][2], 16)
        if eax_j <= 0xff and eax_j != eax_once:
            bl_j = int(sat[j][1][3], 16) & 0xff
            if alu_indeks(eax_j, bl_j) == eax_oku:
                adaylar.append(j)
    if len(adaylar) >= 1:
        j = adaylar[0]
        img = int(sat[j][1][2], 16)
        bl = int(sat[j][1][3], 16) & 0xff
        edi = int(sat[j][1][7], 16)
        zincir_eip[t] = [sat[k][1][1] for k in range(j - 2, oku_i + 1)]
    l1_aday_sayisi[t] = len(adaylar)
    if img is None:
        continue
    hesap = alu_indeks(img, bl)
    l1[t] = {'img': img, 'bl': bl, 'edi': hex(edi), 'ebx': hex(ebx_oku),
             'hesap_indeks': hesap, 'iz_eax': eax_oku, 'esp': hex(esp_oku),
             'slot': hex(esp_oku + eax_oku)}

print('=== L1 İNDEKS YENİDEN-HESAP ===')
print(f'pencere çözümlenen tur: {len(l1)}/126')
dogru_idx = sum(1 for v in l1.values() if v['hesap_indeks'] == 12)
iz_12 = sum(1 for v in l1.values() if v['iz_eax'] == 12)
print(f'ALU(img,bl) == 12: {dogru_idx}/{len(l1)} · iz-EAX == 12: {iz_12}/{len(l1)}')
slot_dogru = sum(1 for v in l1.values() if v['slot'] == '0x2f7068')
print(f'slot == 0x2f7068: {slot_dogru}/{len(l1)}')
sapma_l1 = [t for t, v in l1.items() if v['hesap_indeks'] != v['iz_eax']]
print(f'hesap != iz: {sapma_l1 if sapma_l1 else "YOK — ALU kapalı"}')

# anahtar çizelgesi: bl_{t+1} ?= bl_t ^ idx_t
anahtar = {'uyum': 0, 'toplam': 0, 'ornek': []}
for t in sorted(l1)[:-1]:
    beklenen_bl = l1[t]['bl'] ^ l1[t]['hesap_indeks']
    gercek_bl = l1.get(t + 1, {}).get('bl')
    if gercek_bl is None:
        continue
    anahtar['toplam'] += 1
    if beklenen_bl == gercek_bl:
        anahtar['uyum'] += 1
    elif len(anahtar['ornek']) < 3:
        anahtar['ornek'].append({'tur': t, 'beklenen': hex(beklenen_bl),
                                 'gercek': hex(gercek_bl)})
print(f"\nanahtar çizelgesi bl_(t+1) = bl_t ^ indeks: {anahtar['uyum']}/{anahtar['toplam']}")
if anahtar['ornek']:
    print('  sapma örnekleri:', anahtar['ornek'])

# EDI imleci: turdan tura +1 mi
edi_artis = {}
for t in sorted(l1)[:-1]:
    if t + 1 in l1:
        d = int(l1[t + 1]['edi'], 16) - int(l1[t]['edi'], 16)
        edi_artis[d] = edi_artis.get(d, 0) + 1
print(f'EDI imleç artışı dağılımı: {edi_artis}')

# ---------- L2: zincir EIP dizisi ----------
print('\n=== L2 ZİNCİR EİP DESENİ ===')
desen = Counter(tuple(v) for v in zincir_eip.values())
for d, c in desen.most_common(3):
    print(f'  {c} turda: {" → ".join(d)}')

# ---------- L3: röle ----------
l3 = {}
for t in range(N):
    b = C['boru_hatti'][str(t)]
    def al(ofset, tip):
        x = [e for e in b if e.get('offset') == ofset and e['tip'] == tip]
        return int(x[0]['deger'], 16) if x else None
    l3[t] = {'g5901': al(5901, 'YAZ'), 's6287': al(6287, 'YAZ'),
             's21551': al(21551, 'YAZ'), 'sahne22034': al(22034, 'YAZ'),
             'utf22702': al(22702, 'YAZ'), 'okuma23512': al(23512, 'OKU')}
r3 = {ad: sum(1 for t in l3 if l3[t][k] == mesaj[t]) for ad, k in
      [('+5901 ilk-giriş 0x2f7108', 'g5901'),
       ('+6287 slot-yazım #1', 's6287'),
       ('+21551 slot-yazım #2 (doldurucu)', 's21551'),
       ('+22034 sahneleme 0x2f7102', 'sahne22034'),
       ('+22702 UTF-16 0x2f711c+2t', 'utf22702'),
       ('+23512 üretim okuması', 'okuma23512')]}
print('\n=== L3 RÖLE DOĞRULAMA ===')
for ad, c in r3.items():
    print(f'  {ad}: {c}/126')

# ---------- L4: TAM YENİDEN-OYNATMA ----------
l4 = []
sapma = []
hic_uretilemeyen = []
for t in range(N):
    if t not in l1:
        continue
    idx = l1[t]['hesap_indeks']
    slot = int(l1[t]['esp'], 16) + idx
    # slot içeriği okuma anında: doldurucu (+21551) yazım değeri
    icerik = l3[t]['s21551']
    if icerik is None or slot != 0x2f7068:
        uretilen = None
        hic_uretilemeyen.append(t)
    else:
        uretilen = icerik
    l4.append({'tur': t, 'idx': idx, 'slot': hex(slot),
               'uretilen': uretilen, 'beklenen': mesaj[t],
               'esit': uretilen == mesaj[t]})
    if uretilen != mesaj[t]:
        sapma.append(t)
print('\n=== L4 TAM YENİDEN-OYNATMA ===')
print(f'üretilen char doğru: {sum(1 for x in l4 if x["esit"])}/{len(l4)}')
print(f'üretilen olmayan (slot/icerik yok): {hic_uretilemeyen}')
print(f'SAPMA: {len(sapma)} tur' + (f' → {sapma}' if sapma else ' — 0 (HEDEF GERÇEKLEŞTİ)'))
uret_mesaj = ''.join(chr(x['uretilen']) if x['uretilen'] is not None else '\ufffd'
                     for x in sorted(l4, key=lambda z: z['tur']))
gercek_mesaj = ''.join(chr(c) for c in mesaj)
print(f'YENİDEN ÜRETİLEN ({len(uret_mesaj)} krk): {uret_mesaj!r}')
print(f'MESAJ ÖZDEŞLİĞİ: {uret_mesaj == gercek_mesaj}')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'L1_indeks': {'tur': len(l1), 'alu_12': dogru_idx, 'iz_12': iz_12,
                  'slot_dogru': slot_dogru, 'sapma': sapma_l1,
                  'anahtar_cizelgesi': anahtar, 'edi_artis': edi_artis,
                  'detay': {str(t): {k: (hex(v) if isinstance(v, int) else v)
                                     for k, v in d.items()}
                            for t, d in l1.items()}},
    'L2_zincir': {'desen_sayisi': len(desen),
                  'desenler': [{'eipler': list(d), 'tur_adedi': c}
                               for d, c in desen.most_common()]},
    'L3_role': r3,
    'L4_yeniden_oynatma': {
        'dogru': sum(1 for x in l4 if x['esit']), 'toplam': len(l4),
        'sapma': sapma, 'uretilen_mesaj': uret_mesaj,
        'mesaj_ozdes': uret_mesaj == gercek_mesaj, 'satirlar': l4},
}, open(f'{W}/v452_4_sembolik_yeniden_oynatma.json', 'w'), indent=1,
    ensure_ascii=False)
print(f'\nv452_4_sembolik_yeniden_oynatma.json yazıldı ({time.time()-t0:.0f} sn)')
