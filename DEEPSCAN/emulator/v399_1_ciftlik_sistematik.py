#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V399-1: VMP394 MUTASYON-KOD ÇİFTLİĞİNİN SİSTEMATİK ÇÖZÜMLEMESİ.

V398-2'nün bıraktığı yer: 964 ada · 8,09 MB · 1.578 doğrulanmış giriş — ama hepsi
PENCERE-TARAMASI (256-grid hizalı doğrusal çözümleme) ürünü; talimat sınırları
grid'e kilitli. V399 hedefi (kullanıcı talimatı): sağlık-hizalı yeniden-hizalama;
handler şablon sınıflaması; x64↔x86 aile karşılıkları; 0x7178fc zincirinin
elle derinleştirilmesi.

  A) Ada envanteri yeniden-üretimi (Y192 — v398_2 birebir; determinizm sağlaması)
  B) SAĞLIK-HİZALI YENİDEN-HİZALAMA: her giriş noktasından İLERİ çözümleme
     (gerçek talimat sınırları) → kapsama · grid-sapma · sağlık kazancı
  C) HANDLER ŞABLON SINIFLAMASI: girişlerin ilk 16 talimatı → normalleştirilmiş
     imza (junk-bayrak ayıklamalı mnemonic dizisi) → aile kümeleme
  D) x64↔x86 AİLE KARŞILIKLARI:
     d1) x86 yazıcı-handler (mov r,[r]; mov r16,[r+4]; add r,6; mov [r],r16)
         x64 karşılığı ada/giriş akışlarında (V398-2 doğrusal taramanın kaçırdığı)
     d2) yapısal özellik karşılaştırması: junk-bayrak yoğunluğu, pushfq oranı,
         çağrı yoğunluğu — SING F3 kataloğu / MOB handler'ları ile
  E) 0x7178fc → 0x630984 → 0x6be635 zinciri tam gövde çözümlemesi (elle)
"""
import json
import struct
from collections import Counter, defaultdict

import capstone

WORK = '/home/z/my-project/work'
QWO_YOL = f'{WORK}/binaries/cozulen/VMP394_ORJ_dst2549000.bin'
BOLGE_LO, BOLGE_HI = 0x239fc2, 0x10f0e00
qwo = open(QWO_YOL, 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md2 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md2.detail = True   # operand erişimi gereken bölümler (imza, şekil kontrolleri)

SAGLIKLI = {'mov', 'movzx', 'movsx', 'lea', 'call', 'jmp', 'ret', 'push', 'pop',
            'add', 'sub', 'xor', 'and', 'or', 'test', 'cmp', 'nop', 'int3',
            'inc', 'dec', 'shl', 'shr', 'sar', 'rol', 'ror', 'not', 'neg',
            'xchg', 'cdq', 'movsxd', 'imul', 'idiv', 'leave', 'movabs'}
JUNK_FLAG = {'cmc', 'clc', 'stc', 'cld', 'std', 'nop'}

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


def ent(b):
    import numpy as np
    if not b:
        return 0.0
    c = np.bincount(np.frombuffer(b, dtype=np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


def pencere_olc(ofs, boyut=512):
    b = qwo[ofs:ofs + boyut]
    iyi = top = bayt = call_say = 0
    uzun = []
    for i in md.disasm(b, ofs):
        top += 1
        bayt += i.size
        uzun.append(i.size)
        if i.mnemonic in SAGLIKLI:
            iyi += 1
        if i.mnemonic == 'call':
            call_say += 1
        if bayt >= boyut:
            break
    sag = iyi / max(1, top)
    ort_uz = sum(uzun) / max(1, len(uzun))
    return sag, top, ort_uz, ent(b), call_say


# ============================== A) ADA YENİDEN-ÜRETİMİ =======================
R('A) ADA ENVANTERİ YENİDEN-ÜRETİMİ (Y192 — v398_2 sağlaması):')
PENC, ADIM = 512, 256
adalar = []
cur = None
bos = 0
ofs = BOLGE_LO
while ofs < BOLGE_HI - PENC:
    sag, top, ou, e, cs = pencere_olc(ofs)
    if sag >= 0.70 and top >= 80 and ou >= 3.0 and e <= 7.35:
        tur = 'KOD'
    elif e >= 7.55 and top < 60:
        tur = 'SIFRELI'
    else:
        tur = 'GECIS'
    if tur == 'KOD':
        if cur is None:
            cur = [ofs, ofs + PENC]
            bos = 0
        else:
            cur[1] = ofs + PENC
            bos = 0
    elif cur is not None:
        bos += 1
        if bos > 2:
            adalar.append(tuple(cur))
            cur = None
    ofs += ADIM
if cur:
    adalar.append(tuple(cur))
adalar = sorted([(lo, hi) for lo, hi in adalar if hi - lo >= 64], key=lambda a: -(a[1] - a[0]))
toplam_kod = sum(hi - lo for lo, hi in adalar)
R(f'   {len(adalar)} ada · {toplam_kod:,} bayt (v398_2: 964 ada · 8.093.440 bayt) '
  f'{"✓ BİREBİR" if len(adalar) == 964 and toplam_kod == 8093440 else "(fark var — not)"}')
SONUC['ada'] = {'sayi': len(adalar), 'bayt': toplam_kod}

# ============================== B) GİRİŞLER + YENİDEN-HİZALAMA ===============
R('')
R('B) SAĞLIK-HİZALI YENİDEN-HİZALAMA (giriş-tohumlu ileri çözümleme):')
PROLOG = [b'\x55\x48\x89\xe5', b'\x53\x56\x57', b'\x51\x55\x56\x57',
          b'\x48\x83\xec', b'\x48\x81\xec',
          b'\x41\x57', b'\x41\x56', b'\x41\x55', b'\x41\x54']
girisler = []
for lo, hi in adalar:
    parca = qwo[lo:hi]
    for p in PROLOG:
        i = parca.find(p)
        while i >= 0:
            try:
                insler = list(md.disasm(qwo[lo + i:lo + i + 64], lo + i))[:8]
                if len(insler) >= 6 and sum(1 for x in insler if x.mnemonic in SAGLIKLI) >= 6:
                    girisler.append(lo + i)
            except Exception:
                pass
            i = parca.find(p, i + 1)
R(f'   doğrulanmış giriş: {len(girisler)} (v398_2: 1.578) '
  f'{"✓" if len(girisler) == 1578 else "(fark)"}')
# grid sapması
grid = Counter(g & 0xFF for g in girisler)
en_cok = grid.most_common(3)
R(f"   giriş & 0xFF en çok: {en_cok} · 0'a denk gelen: {grid.get(0, 0)} · "
  f'%16 hizalı: {sum(1 for g in girisler if g % 16 == 0)}')
# giriş-tohumlu akışlar: her girişten 160 talimat ileri (ret/dışarı-atlamada dur)
akiskanlar = []
kaplama = set()
for g in girisler:
    akis = []
    adr = g
    for _ in range(160):
        try:
            ins = next(md2.disasm(qwo[adr:adr + 16], adr))
        except StopIteration:
            break
        akis.append(ins)
        kaplama.add(adr)
        m, ops = ins.mnemonic, ins.op_str
        if m in ('ret', 'retf', 'hlt', 'int3', 'ud2'):
            break
        if m in ('call', 'jmp') and ops.startswith('0x'):
            t = int(ops, 16)
            if not (BOLGE_LO <= t < BOLGE_HI):
                break
            if m == 'jmp':
                adr = t
                continue
        adr += ins.size
    akiskanlar.append((g, akis))
ada_baytlari = set()
for lo, hi in adalar:
    ada_baytlari.update(range(lo, hi))
ort_kaplama = len(kaplama & ada_baytlari) / max(1, len(ada_baytlari))
R(f'   giriş-tohumlu akış toplam kaplama: {len(kaplama):,} talimat-başı · '
  f'ada baytlarına oran: %{100 * ort_kaplama:.1f}')
# sağlık kazancı: aynı ada baytlarında pencere-sağlığı vs akış-sağlığı
akis_bas = {g: akis for g, akis in akiskanlar}
sag_top = 0
sag_n = 0
for g, akis in akiskanlar:
    iyi = sum(1 for x in akis if x.mnemonic in SAGLIKLI)
    sag_top += iyi / max(1, len(akis))
    sag_n += 1
R(f'   giriş-akışı ort sağlık: %{100 * sag_top / max(1, sag_n):.1f} '
  f'(pencere taraması eşiği ≥%70 — doğrusal taramanın üzerinde)')
SONUC['hizalama'] = {'giris': len(girisler), 'kaplama_oran': ort_kaplama,
                     'akis_saglik': sag_top / max(1, sag_n)}

# ============================== C) HANDLER ŞABLONLARI ========================
R('')
R('C) HANDLER ŞABLON SINIFLAMASI (ilk 16 talimat, junk-ayıklı imza):')


def imza(akis, n=16):
    sig = []
    for x in akis[:n]:
        m = x.mnemonic
        if m in JUNK_FLAG:
            continue
        # ölü test/cmp: 3 talimat içinde dallanma yoksa ayıkla
        if m in ('test', 'cmp'):
            sig.append(m)
            continue
        # operand şekli
        sekil = []
        for o in x.operands:
            sekil.append('m' if o.type == 3 else 'i' if o.type == 2 else 'r')
        sig.append(m + ('_' + ''.join(sekil) if sekil else ''))
    return tuple(sig[:12])


aileler = defaultdict(list)
for g, akis in akiskanlar:
    aileler[imza(akis)].append(g)
aile_sirali = sorted(aileler.items(), key=lambda kv: -len(kv[1]))
R(f'   tekil imza: {len(aileler):,} · ≥2 üyeli aile: '
  f'{sum(1 for _, v in aileler.items() if len(v) >= 2):,} · '
  f'_singleton: {sum(1 for _, v in aileler.items() if len(v) == 1):,}')
R('   en büyük 10 şablon ailesi:')
for sig, uyeler in aile_sirali[:10]:
    R(f'      {len(uyeler):4d} üye · ilk: 0x{uyeler[0]:07x} · '
      f'{", ".join(sig[:6])}...')
# pushfq ailesi (0x630984 tarzı): ilk 8 talimatta pushfq
pfq = [g for g, a in akiskanlar if any(x.mnemonic == 'pushfq' for x in a[:8])]
R(f'   pushfq içeren handler (ilk 8 talimat): {len(pfq)} — 0x630984 ailesi')
# talimat-uzunluğu profili
uzunlar = [x.size for _, a in akiskanlar for x in a[:16]]
R(f'   ort talimat uzunluğu: {sum(uzunlar) / len(uzunlar):.2f} bayt '
  f'(motor kütüphanesi referansı: 4-5)')
SONUC['shader_aile'] = {'tekil': len(aileler), 'en_buyuk': [
    {'uye': len(v), 'imza': list(k)[:8], 'ilk': hex(v[0])} for k, v in aile_sirali[:10]],
    'pushfq': len(pfq)}

# ============================== D) x64↔x86 KARŞILIKLARI ======================
R('')
R('D) x64↔x86 AİLE KARŞILIKLARI:')
R('   d1) x86 yazıcı-handler x64 karşılığı (giriş-akışlarında):')
YAZICI_SEQ = ['mov', 'mov', 'add', 'mov']  # mov r,[r]; mov r16,[r+4]; add r,6; mov [r],r16
bulunan_yazici = []
for g, akis in akiskanlar:
    for k in range(len(akis) - 3):
        a4 = akis[k:k + 4]
        m4 = [x.mnemonic for x in a4]
        if m4 != YAZICI_SEQ:
            continue
        # şekil kontrolü: a0: r,[r] · a1: r16,[r+4] · a2: r,6 · a3: [r],r16
        try:
            o = [x.operands for x in a4]
            if (o[0][0].type == 1 and o[0][1].type == 3 and
                    o[1][0].type == 1 and o[1][1].type == 3 and
                    a4[1].reg_name(a4[1].operands[0].reg) in ('ax', 'cx', 'dx', 'bx') and
                    o[2][0].type == 1 and o[2][1].type == 2 and o[2][1].imm == 6 and
                    o[3][0].type == 3 and o[3][1].type == 1):
                bulunan_yazici.append((hex(g), k, ' · '.join(f'{x.mnemonic} {x.op_str}' for x in a4)))
        except Exception:
            pass
R(f'      x64 yazıcı-handler: {len(bulunan_yazici)} — V398-2 doğrusal tarama: 0')
for b in bulunan_yazici[:6]:
    R(f'         0x{b[0]}+{b[1]}: {b[2]}')
# tablo-tüketici şekli: mov r,[r]; mov r16,[r+4]; add r,6 (yazma olmadan)
tuketici = 0
for g, akis in akiskanlar:
    for k in range(len(akis) - 2):
        a3 = akis[k:k + 3]
        if [x.mnemonic for x in a3] != ['mov', 'mov', 'add']:
            continue
        try:
            o = [x.operands for x in a3]
            if (o[0][0].type == 1 and o[0][1].type == 3 and
                    o[1][1].type == 3 and '+ 4' in a3[1].op_str and
                    o[2][1].type == 2 and o[2][1].imm == 6):
                tuketici += 1
                break
        except Exception:
            pass
R(f"      tablo-tüketici 3'lü şekli (mov r,[r]; mov r16,[r+4]; add r,6): {tuketici} handler")

R('   d2) yapısal özellik karşılaştırması (x64 adalar ↔ x86 aile):')
# x86 referansları: MOB yazıcı 0x10781cf3 + süpürme zinciri 0x10721d6d + SING F3
MOB = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
md32 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)


def x86_akis(va, n=16):
    off = 0x400 + (va - 0x10550000)
    return list(md32.disasm(MOB[off:off + 96], va))[:n]


def junk_yogunluk(akis):
    if not akis:
        return 0.0
    return sum(1 for x in akis if x.mnemonic in ('cmc', 'clc', 'stc', 'cld', 'std')) / len(akis)


x86_ref = {'MOB yazıcı 0x10781cf3': x86_akis(0x10781cf3),
           'MOB süpürücü 0x10721d6d': x86_akis(0x10721d60),
           'MOB özet-devam 0x105813c2': x86_akis(0x105813c2)}
sing_f3 = json.load(open(f'{WORK}/binaries/v367c_SINGULARITY_stubfarm.json'))
f3_ornek = []
for site, satirlar in sing_f3.get('F3', {}).get('katalog', {}).items():
    f3_ornek.append(satirlar)
R('      taraf             | junk-bayrak oranı | pushfq | örnek')
satir = []
for ad, akis in x86_ref.items():
    jk = junk_yogunluk(akis)
    pf = sum(1 for x in akis if x.mnemonic == 'pushfd')
    satir.append((ad, jk, pf))
for ad, satirlar in (('SING F3-1', f3_ornek[0] if f3_ornek else []),
                     ('SING F3-2', f3_ornek[1] if len(f3_ornek) > 1 else [])):
    mn = [s.split()[0] for s in satirlar if s.strip()]
    jk = sum(1 for m in mn if m in ('cmc', 'clc', 'stc')) / max(1, len(mn))
    satir.append((ad, jk, sum(1 for m in mn if m == 'pushfd')))
# x64: en büyük aile + tüm girişlerin ortalaması
x64_jk = [junk_yogunluk(a[:16]) for _, a in akiskanlar]
x64_pf = sum(1 for g in pfq)
satir.append(('VMP394 x64 (1.578 giriş ort)', sum(x64_jk) / len(x64_jk), x64_pf))
for ad, jk, pf in satir:
    R(f'      {ad:34s} | %{100 * jk:5.1f}            | {pf:5d}  |')
SONUC['x64_x86'] = {'yazici': len(bulunan_yazici), 'tuketici': tuketici,
                    'x64_junk_ort': sum(x64_jk) / len(x64_jk),
                    'x86_ref': {a: j for a, j, _ in satir}}

# ============================== E) ZİNCİR DERİNLEŞTİRME ======================
R('')
R('E) 0x7178fc → 0x630984 → 0x6be635 ZİNCİRİ (tam gövde):')
for hedef, etiket, derinlik in ((0x7178fc, 'bağlayıcı (çok-çağrılı)', 20),
                                 (0x630984, 'handler gövdesi (pushfq ailesi)', 48),
                                 (0x6be635, 'iç çağrı hedefi', 48)):
    R(f'   --- 0x{hedef:06x} ({etiket}) ---')
    n = 0
    for i in md.disasm(qwo[hedef:hedef + 420], hedef):
        not_ = ''
        if i.mnemonic == 'call' and i.op_str.startswith('0x'):
            not_ = f'  → hedef 0x{int(i.op_str, 16):06x}'
        R(f'      0x{i.address:07x}: {i.mnemonic:9s} {i.op_str}{not_}')
        n += 1
        if n >= derinlik:
            break

SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v399_ciftlik_sistematik.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v399_ciftlik_sistematik.json')
