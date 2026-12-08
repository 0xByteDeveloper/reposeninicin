#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-2a: EAX_kolu ÜRETİM ZİNCİRİ — geri-izleme (backward slicing).
V432'de kalan iki bilinmeyenden ilki: 0x10bbb5fa (mov [ebp+4],ecx) yazmasının
taşıdığı EAX_kolu değerinin ÜRETİM kaynağı. Yöntem (KOL-AND keşfinin aynası):

  FAZ 1 — ECX-pickup: her bantta 0x10bbb5fa satırında ECX == EAX_kolu doğrula;
     geriye doğru ECX'in hedef değere SON geçişini bul (üreten komut).
  FAZ 2 — EAX-yolu: hedef değer EAX'ten mi gelir? (isimlendirme EAX_kolu —
     EAX'taki son geçiş) — ECX-pickup'tan önceki EAX geçişi.
  FAZ 3 — slot kaynakları: KOL-AND'in okuduğu [EBP]_eski / [EBP+4]_eski
     değerlerini yazan SON komutlar (yazma-olay dökümünden) + bu değerler
     daha önce OKUNAN (fetch) değerler mi? (kapalı-form köprüsü)
  FAZ 4 — çapraz-bant sentezi: ortak üretici eip'ler, EAX_kolu↔slot
     dönüşümleri, fetch-köprüsü istatistiği.

Girdi: v432_2c_uretici_yasalar.json (14 bant) · v432_2d_kol_zinciri.json
  · v432u1_tamiz.txt.gz + v431u1_tamiz.txt.gz · olay_yazma/olay_okuma JSON.
Çıktı: v433_2a_eax_zinciri.json
"""
import gzip
import json
import struct
import time
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
t0 = time.time()

# ---- DLL çözümleyici ----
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


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


md = Cs(CS_ARCH_X86, CS_MODE_32)
ONB = {}


def coz(a):
    """adres → 'mnemonic op_str' (önbellekli)."""
    if a not in ONB:
        o = va2off(a)
        if o is None:
            ONB[a] = '(imge dışı)'
        else:
            i = next(md.disasm(D[o:o + 16], a), None)
            ONB[a] = f'{i.mnemonic} {i.op_str}' if i else '(çözülemedi)'
    return ONB[a]


# ---- bantlar ----
d2c = json.load(open(f'{W}/v432_2c_uretici_yasalar.json'))
d2d = json.load(open(f'{W}/v432_2d_kol_zinciri.json'))
kol_and = {r['yuruyus']: r for r in d2d['kol_and']}
bantlar = [dict(b, etiket='v432u1') for b in d2c['v432u1_bantlari']] + \
          [dict(b, etiket='v431u1') for b in d2c['v431u1_gap4']]
print(f'{len(bantlar)} bant yüklendi')

# ---- iz erişimi ----
def iz_pencere(yol, bas, son, gz=False):
    """[bas, son] insn aralığı satırları: (insn, eip, eax, ecx)."""
    ac = (lambda p: gzip.open(p, 'rt')) if gz else (lambda p: open(p))
    out = []
    with ac(yol) as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n > son:
                break
            if n >= bas:
                out.append((n, int(p[1], 16), int(p[2], 16), int(p[4], 16)))
    return out


def iz_yolu(etiket):
    if etiket == 'v432u1':
        return f'{W}/v432u1_tamiz.txt.gz', True
    return f'{W}/v431u1_tamiz.txt.gz', True


# ---- yazma/okuma olayları ----
YAZ = {  # (etiket → liste)
    'v432u1': json.load(open(f'{W}/v432u1_olay_yazma.json')),
    'v431u1': json.load(open(f'{W}/v431u1_olay_yazma.json')),
}
OKU = {
    'v432u1': json.load(open(f'{W}/v432u1_olay_okuma.json')),
    'v431u1': json.load(open(f'{W}/v431u1_olay_okuma.json')),
}
print(f"yazma olayları: {sum(len(v) for v in YAZ.values()):,} · "
      f"okuma olayları: {sum(len(v) for v in OKU.values()):,}")

SONUC = {'bantlar': []}

# ============ FAZ 1+2: ECX-pickup ve EAX-yolu ============
print('\n=== FAZ 1+2: EAX_kolu geri-izleme ===')
for b in bantlar:
    kol_insn = b['imza_sira'][0]
    hedef = int(b['eax_kolu'], 16)
    yol, gz = iz_yolu(b['etiket'])
    # 0x10bbb5fa satırı ± doğrulama + geriye 60K satır
    satir = iz_pencere(yol, kol_insn - 60_000, kol_insn + 5, gz=gz)
    yazma_satiri = next((s for s in satir if s[0] == kol_insn), None)
    ecx_ok = yazma_satiri is not None and yazma_satiri[3] == hedef
    # ECX-pickup: ECX'in hedefe SON geçişi (bir önceki satırda != hedef)
    pickup = None
    for i in range(len(satir) - 1, 0, -1):
        n, eip, eax_v, ecx_v = satir[i]
        if ecx_v == hedef and satir[i - 1][3] != hedef:
            pickup = satir[i]
            break
    # EAX-yolu: pickup'tan önce EAX'in hedefe son geçişi
    eax_gecis = None
    if pickup:
        for i in range(len(satir) - 1, 0, -1):
            n, eip, eax_v, ecx_v = satir[i]
            if n >= pickup[0]:
                continue
            if eax_v == hedef and satir[i - 1][2] != hedef:
                eax_gecis = satir[i]
                break
    kayit = {
        'etiket': b['etiket'], 'yuruyus': b['yuruyus'],
        'kol_insn': kol_insn, 'eax_kolu': b['eax_kolu'],
        'ecx_yazma_anda': ecx_ok,
        'ecx_pickup': pickup and {
            'insn': pickup[0], 'eip': hex(pickup[1]),
            'komut': coz(pickup[1]),
            'onceki_ecx': hex(satir[[s[0] for s in satir].index(pickup[0]) - 1][3])
            if pickup else None},
        'eax_yolu': eax_gecis and {
            'insn': eax_gecis[0], 'eip': hex(eax_gecis[1]),
            'komut': coz(eax_gecis[1])},
    }
    SONUC['bantlar'].append(kayit)
    pk = kayit['ecx_pickup']
    ex = kayit['eax_yolu']
    print(f"@{b['yuruyus']:,}: yazmda ECX={'✓' if ecx_ok else '✗'} · "
          f"pickup @{pk['insn']:,} {pk['eip']} {pk['komut']} (önc. {pk['onceki_ecx']})"
          + (f" · EAX-yolu @{ex['insn']:,} {ex['eip']} {ex['komut']}"
             if ex else ' · EAX-yolu yok'))

# ============ FAZ 3: slot kaynakları + fetch köprüsü ============
print('\n=== FAZ 3: [EBP]/[EBP+4] eski-değer yazıcıları + fetch köprüsü ===')
SLOT_AD = ('0x2f7b54', '0x2f7b58')
for b, kayit in zip(bantlar, SONUC['bantlar']):
    ka = kol_and.get(b['yuruyus'])
    if not ka:
        continue
    oku_n = ka['mov_satiri']              # 0x1059459c satırı
    ebp_eski = int(ka['ebp_eski'], 16)
    ebp4_eski = int(ka['ebp4_eski'], 16)
    yaz, oku = YAZ[b['etiket']], OKU[b['etiket']]
    # slot yazıcıları: mov_satiri'ndan önceki SON aynı-değerli yazma
    def son_yazici(deger):
        aday = None
        for r in yaz:
            if r[0] >= oku_n:
                break
            if r[1] in SLOT_AD and r[2] == 4 and int(r[3], 16) == deger:
                aday = r
        return aday
    y_ebp = son_yazici(ebp_eski)
    y_ebp4 = son_yazici(ebp4_eski)
    # fetch köprüsü: bu değerler daha önce OKUNDU mu? (son okuma olayı)
    def son_okuma(deger, ust_sinir):
        aday = None
        for r in oku:
            if r[0] >= ust_sinir:
                break
            if int(r[2], 16) == deger:
                aday = r
        return aday
    kopruler = {}
    for ad, deger, y in (('[EBP]_eski', ebp_eski, y_ebp),
                         ('[EBP+4]_eski', ebp4_eski, y_ebp4)):
        k = {'deger': hex(deger)}
        if y:
            k['yazici'] = {'insn': y[0], 'adres': y[1], 'eip': y[4],
                           'komut': coz(int(y[4], 16))}
            o = son_okuma(deger, y[0])
            if o:
                k['fetch_okuma'] = {'insn': o[0], 'adres': o[1], 'eip': o[3]}
        else:
            k['yazici'] = 'iz-dışı/bulunamadı'
        kopruler[ad] = k
    kayit['slot_kaynak'] = kopruler
    kayit['kol_and_baglam'] = ka
    for ad, k in kopruler.items():
        yz = k.get('yazici')
        fc = k.get('fetch_okuma')
        print(f"@{b['yuruyus']:,} {ad}={k['deger']}: "
              + (f"yazıcı {yz['eip']} {yz['komut']} @{yz['insn']:,}"
                 if isinstance(yz, dict) else 'yazıcı yok')
              + (f" · fetch @{fc['insn']:,} {fc['adres']}←{fc['eip']}"
                 if fc else ' · fetch köprüsü YOK'))

# ============ FAZ 4: çapraz-bant sentezi ============
print('\n=== FAZ 4: çapraz-bant sentezi ===')
from collections import Counter
c_pick = Counter(k['ecx_pickup']['eip'] for k in SONUC['bantlar'] if k['ecx_pickup'])
c_eaxy = Counter(k['eax_yolu']['eip'] for k in SONUC['bantlar'] if k['eax_yolu'])
c_yz = Counter()
c_fetch = 0
c_slot_top = 0
for k in SONUC['bantlar']:
    for ad, s in (k.get('slot_kaynak') or {}).items():
        c_slot_top += 1
        if isinstance(s.get('yazici'), dict):
            c_yz[s['yazici']['eip']] += 1
        if s.get('fetch_okuma'):
            c_fetch += 1
SONUC['sentez'] = {
    'ecx_pickup_eip_dagilimi': dict(c_pick),
    'eax_yolu_eip_dagilimi': dict(c_eaxy),
    'slot_yazici_eip_dagilimi': dict(c_yz),
    'fetch_kopru': f'{c_fetch}/{c_slot_top} slot değeri daha önce okunan (fetch) değer',
    'not': 'dağılımlar tekil ise üretim zinciri deterministik tek-komut; '
           'çeşitli ise veri-akışı graph çözümü gerekir (V433-2b)',
}
print('ECX-pickup eip dağılımı:', dict(c_pick))
print('EAX-yolu eip dağılımı:', dict(c_eaxy))
print('slot yazıcı eip dağılımı:', dict(c_yz))
print(f"fetch köprüsü: {c_fetch}/{c_slot_top}")

json.dump(SONUC, open(f'{W}/v433_2a_eax_zinciri.json', 'w'), indent=1)
print(f'\n→ v433_2a_eax_zinciri.json ({time.time()-t0:.0f} sn)')
