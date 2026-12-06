#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-4a: BÖLGE LİSTESİ ÜRETİM EMÜLASYONU — v417_4a penceresinin (10.3k
talimat, bölge-1) İLERİYE genişletilmesi: #546.900 → #973.042 (okuma-olay
ufku) ≈ 426.400 talimat · tam iz-oracle'ı (her talimatta 8 yazmaç + EIP).

HEDEFLER (V418 önerisi madde 4):
  (a) bölge LİSTESİ üretim döngüsü — bölge 2, 3 (+4 erken) paramlarının
      üretim sitelerinin bulunması ve doğrulanması;
  (b) envanterin beklenen erken-yazımlarının (insn, adres, değer) yazma
      düzeyinde teyidi;
  (c) ISA günlüğünün aralıklara bölünmesi — yığın makinesi patlamalarının
      bölge başına yinelenmesi (döngü yapısı kanıtı).

Beklenen paramlar (v411_2a envanteri):
  bölge 2: boyut=1 · crc=0xbf20f499 · bas=0x10589791 (erken yazım ~876.5k)
  bölge 3: boyut=862 · crc=0xc0ce978a · bas=0x106a886e (erken yazım ~916k)
  bölge 4: boyut=3583 · crc=0x9088cb2c · bas=0x10b6e579 (erken yazım ~969.3k)
"""
import json
import sys
import time
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm

W = '/home/z/my-project/work/v393'
N0 = 546_900
SON = 973_042          # okuma-olay ufku (v415t1_olay_okuma son insn)
M32 = 0xFFFFFFFF

BOLGELER = {
    2: {'boyut': 1, 'crc': 0xbf20f499, 'bas': 0x10589791},
    3: {'boyut': 862, 'crc': 0xc0ce978a, 'bas': 0x106a886e},
    4: {'boyut': 3583, 'crc': 0x9088cb2c, 'bas': 0x10b6e579},
}

t0 = time.time()

# ---- 1) iz penceresi ----
iz = {}
with open(f'{W}/v415t1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < N0:
                continue
            if n > SON:
                break
            iz[n] = (int(p[1], 16), int(p[2], 16), int(p[3], 16),
                     int(p[4], 16), int(p[5], 16), int(p[6], 16),
                     int(p[7], 16), int(p[8], 16), int(p[9], 16))
print(f'iz penceresi: {len(iz)} satır [#{N0:,}, #{SON:,}] · {time.time()-t0:.0f} sn',
      flush=True)

# ---- 2) tohum: ilk-kapsayan okuma ----
yo = json.load(open(f'{W}/v415t1_olay_okuma.json'))
pencere_okuma = sorted(((int(i), int(a, 16), int(v, 16)) for i, a, v, e in yo
                        if N0 <= int(i) <= SON), key=lambda x: x[0])
tohum = {}
for i, a, v in pencere_okuma:
    for k in range(4):
        if (a + k) not in tohum:
            tohum[a + k] = (v >> (8 * k)) & 0xFF
print(f'okuma olayı: {len(pencere_okuma)} · tohum: {len(tohum)} bayt · '
      f'{time.time()-t0:.0f} sn', flush=True)

# ---- 3b) beklenen erken yazımlar — HAM olay günlüğünden (değer alanıyla) ----
# V418 düzeltmesi: v411_2a envanteri 'beklenen_erken_yazim' değer alanına
# EIP yazmış (etiket hatası) — ham günlükten (insn, adres, boyut, DEĞER) al.
yy = json.load(open(f'{W}/v415t1_olay_yazma.json'))
erken_yazim = {}      # insn -> [(adres, boyut, deger)]
for e in yy:
    insn, adres, boyut, deger = int(e[0]), int(e[1], 16), int(e[2]), int(e[3], 16)
    if N0 <= insn <= SON:
        erken_yazim.setdefault(insn, []).append((adres, boyut, deger))
print(f'pencere içi beklenen erken yazım: {len(erken_yazim)} insn (ham günlük)',
      flush=True)

# ---- 3) CPU kurulumu + ÇALIŞMA-ZAMANI KOD OVERLAY ----
# V418-4d keşfi: statik imaj ≠ v415t1 çalışma zamanı @0x10be804f.
# Statik `rcr ah,0xc8` (etkin sayı 8) izle uyuşmaz; (imm&0x1F)%9==0 no-op
# sınıfının 32 değerinin TÜMÜ izle birebir (yazmaç+CF özdeş — deterministik).
# Kanonik temsil: 0x09. Kaynak: koşular-arası açılma farkı (VMP polimorfizm).
KOD_OVERLAY = {0x10be804f: 0x09}
_gercek_img_read = vm.img_read


def overlay_img_read(adres, n):
    ham = _gercek_img_read(adres, n)
    if ham is None:
        return None
    if any(a in KOD_OVERLAY for a in range(adres, adres + n)):
        ham = bytearray(ham)
        for k in range(n):
            a = adres + k
            if a in KOD_OVERLAY:
                ham[k] = KOD_OVERLAY[a]
        return bytes(ham)
    return ham


vm.img_read = overlay_img_read

cpu = vm.CPU()
(eip0, eax, ebx, ecx, edx, esi, edi, esp, ebp) = iz[N0]
cpu.R.update(eax=eax, ebx=ebx, ecx=ecx, edx=edx, esi=esi, edi=edi,
             esp=esp, ebp=ebp)
for a, b_ in tohum.items():
    cpu.mem[a] = b_
cpu.eip = eip0
cpu.insn = N0

REG_SIRA = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
ISA_GUNLUK = Counter()
ISA_ARALIK = {}       # 50k'luk aralıklara ISA sayımı (döngü patlaması)
YAZIM_SONUC = {}      # insn -> [ {adres, beklenen, bulunan, tamam} ]
PARAM_ILET = {}       # (bolge, param) -> ilk görünüm insn + yazmaç
sapma = None
eslesme = 0
toplam_insn = 0

# param arama değerleri
ARAMA = {}
for b_no, pr in BOLGELER.items():
    for ad, deger in (('crc', pr['crc']), ('bas', pr['bas'])):
        ARAMA[deger] = (b_no, ad)
    ARAMA.setdefault(pr['crc'], (b_no, 'crc'))

# erkek yazım insn'leri hızlı erişim
EY_INSN = set(erken_yazim)


def isa_isaretle(insn_, hedef):
    mn, op = insn_.mnemonic, insn_.op_str
    etiket = None
    if mn == 'and' and ('dword ptr [ebp]' in op or 'dword ptr [ebp + 4]' in op):
        etiket = 'AND-yuva'
    elif mn == 'not':
        etiket = 'NOT'
    elif mn == 'add' and ('[ebp]' in op or '[ebp + 4]' in op):
        etiket = 'ADD-yuva'
    elif mn == 'mov' and ('[ebp]' in op or '[ebp + 4]' in op):
        etiket = 'MOV-yuva'
    if etiket:
        ISA_GUNLUK[etiket] += 1
        hedef[etiket] += 1


for n in sorted(iz):
    if sapma:
        break
    satir = iz[n]
    eip_b = satir[0]
    if cpu.eip != eip_b:
        sapma = {'insn': n, 'tur': 'EIP', 'motor': hex(cpu.eip),
                 'iz': hex(eip_b)}
        break
    ham = vm.img_read(cpu.eip, 16)
    if ham is None:
        sapma = {'insn': n, 'tur': 'KOD-OKUMA', 'adres': hex(cpu.eip)}
        break
    try:
        insn = next(vm.md.disasm(ham, cpu.eip))
    except StopIteration:
        sapma = {'insn': n, 'tur': 'DISASM', 'adres': hex(cpu.eip)}
        break
    aralik = ISA_ARALIK.setdefault((n // 50_000) * 50_000, Counter())
    isa_isaretle(insn, aralik)
    try:
        devam = vm.calistir(cpu, insn)
    except Exception as exc:
        sapma = {'insn': n, 'tur': 'CALISTIR-ISTISNA', 'mesaj': str(exc),
                 'talimat': f'{insn.mnemonic} {insn.op_str}'}
        break
    toplam_insn += 1
    cpu.insn = n + 1
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    # ORACLE
    sonraki_n = n + 1
    if sonraki_n in iz:
        (eip_s, eax_s, ebx_s, ecx_s, edx_s, esi_s, edi_s, esp_s,
         ebp_s) = iz[sonraki_n]
        beklenen = (eip_s, eax_s, ebx_s, ecx_s, edx_s, esi_s, edi_s,
                    esp_s, ebp_s)
        gercek = (cpu.eip, cpu.R['eax'], cpu.R['ebx'], cpu.R['ecx'],
                  cpu.R['edx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'],
                  cpu.R['ebp'])
        if beklenen != gercek:
            farkli = [REG_SIRA[i - 1] for i in range(9)
                      if beklenen[i] != gercek[i]]
            sapma = {'insn': n, 'tur': 'YAZMAÇ', 'yazmaclar': farkli,
                     'motor': [hex(x) for x in gercek],
                     'iz': [hex(x) for x in beklenen]}
            break
        eslesme += 1
    # PARAM İLK-GÖRÜNÜM (yazmaç değer araması)
    if ARAMA:
        for ad_ in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi'):
            v = cpu.R[ad_]
            if v in ARAMA:
                anahtar = ARAMA[v]
                if anahtar not in PARAM_ILET:
                    PARAM_ILET[anahtar] = {'insn': n, 'yazmac': ad_,
                                           'deger': hex(v)}
    # ERKEN YAZIM DENETİMİ
    if n in EY_INSN:
        kayit = []
        for (adres, boyut, deger) in erken_yazim[n]:
            if boyut == 4:
                bulunan = (cpu.mem.get(adres, 0) | cpu.mem.get(adres + 1, 0) << 8 |
                           cpu.mem.get(adres + 2, 0) << 16 |
                           cpu.mem.get(adres + 3, 0) << 24)
            elif boyut == 2:
                bulunan = cpu.mem.get(adres, 0) | cpu.mem.get(adres + 1, 0) << 8
            else:
                bulunan = cpu.mem.get(adres, 0)
            kayit.append({'adres': hex(adres), 'beklenen': hex(deger),
                          'bulunan': hex(bulunan),
                          'tamam': bulunan == deger})
        YAZIM_SONUC[n] = kayit

son_insn = n if sapma is None else sapma.get('insn', n)
print(f'\noynatım: {toplam_insn:,} talimat · birebir {eslesme:,} · '
      f'sapma: {sapma is not None} · {time.time()-t0:.0f} sn', flush=True)
if sapma:
    print('SAPMA:', json.dumps(sapma, indent=1)[:500])

print('\nPARAM İLK-GÖRÜNÜM:')
for k in sorted(PARAM_ILET):
    print(f'  bölge {k[0]} {k[1]}: {PARAM_ILET[k]}')
# boyut siteleri: crc sitesine yakın ecx taraması (üretim sırası boyut→crc)
print('\nERKEN YAZIM SONUÇLARI:')
for n_ in sorted(YAZIM_SONUC):
    for r in YAZIM_SONUC[n_]:
        print(f'  #{n_}: {r}')

print('\nISA ARALIK DAĞILIMI (yuva ops — döngü patlamaları):')
for a in sorted(ISA_ARALIK):
    c = ISA_ARALIK[a]
    top = sum(c.values())
    if top:
        print(f'  [{a//1000}k, {a//1000+50}k): {dict(c)}')

json.dump({
    'mod': 'V418-4a bölge listesi emülasyonu',
    'pencere': [N0, SON],
    'oynatilan_insn': toplam_insn,
    'birebir': eslesme,
    'sapma': sapma,
    'tohum_bayt': len(tohum),
    'param_ilk_gorunum': {f'{k[0]}_{k[1]}': v for k, v in PARAM_ILET.items()},
    'erken_yazim': {str(k): v for k, v in YAZIM_SONUC.items()},
    'isa_gunluk': dict(ISA_GUNLUK),
    'isa_aralik': {str(k): dict(v) for k, v in ISA_ARALIK.items()},
    'sure_sn': round(time.time() - t0, 1),
}, open(f'{W}/v418_4a_bolge_liste.json', 'w'), indent=1)
print('\n→ v418_4a_bolge_liste.json')
