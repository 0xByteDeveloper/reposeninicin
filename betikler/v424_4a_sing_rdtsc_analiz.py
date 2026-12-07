#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V424-4: SING rdtsc ANTI-DEBUG — 4 alanın işlevsel analizi + dispatch
EIP envanteri.

Bilinen (V423-4b): 662 dispatch bloğundan 2'si rdtsc ile BAŞLIYOR (statik).
V424-4a bulgusu (bu turun girişi): çalışma-zamanı rdtsc logu (v421s5, 36
okuma) 2 site gösteriyor — 0x1062c719 (35×, #141.0-#141.047M) ve
0x105e8716 (1×, #141.214.332). Bunlar 662 ailesinde DEĞİL (0 dispatch) —
yani koruma rdtsc'yi İKİ katmanda kullanıyor:
  (A) VM dispatch blokları (statik, üretimde hiç tetiklenmedi)
  (B) bağımsız kod yolları (üretimde 36 kez çalıştı)

Bu adım:
  1. 4 alanın statik disasm'ı (derin) + TSC veri-akış takibi (EAX/EDX
     rdtsc'den sonra hangi yazmaya/kayda ulaşıyor — soyut yorumlayıcı)
  2. 0x105e8716 olayının İZ kanıtı: v414s3_tamiz #141.100.000-#141.307.784
     kapsıyor → #141.214.332'deki rdtsc'nin Unicorn TSC değeri + [edi]
     yazması + sonraki VM akışı
  3. 0x1062c719 4-siklus örneği (Δ=1494,1197,848,1846 tekrar) — üretim
     davranışının karakterizasyonu
  4. Dispatch EIP envanteri: 0x2f6de8 yuvasına yazan EIP'ler (0x1053b70b
     ×945 vb.) — 3-talimat bağlam + hedef çeşitliliği
  5. MOB rdtsc zemin tablosu (7 site / 30 okuma — v424u1 determinizm
     testi için beklenen değer)
"""
import json
import struct
import sys
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
import capstone

W = '/home/z/my-project/work/v393'
D = open('/home/z/my-project/work/binaries/'
         'Singularity_final.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    ad = D[o:o + 8].rstrip(b'\x00').decode('ascii', 'replace')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((ad, va, vsz, rsz, rp))


def konum(va_):
    off = va_ - 0x10000000
    for ad, va, vsz, rsz, rp in BOL:
        if va <= off < va + max(vsz, rsz):
            d = off - va
            if d < rsz:
                return rp + d, ad
    return None, '?'


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.det = None

SONUC = {'alanlar': {}, 'dispatch_envanter': {}, 'mobil_rdtsc': {},
         'iz_kaniti': {}, 'sonuc': ''}

# ---- 0) girdi kanıtları ----
yy = json.load(open(f'{W}/v421s5_olay_yazma.json'))
akis = [(e[0], int(e[3], 16), int(e[4], 16)) for e in yy
        if int(e[1], 16) == 0x2f6de8]
hedefler = sorted(set(v for _, v, _ in akis
                      if 0x10000000 <= v < 0x11000000))
rt = json.load(open(f'{W}/v421s5_rdtsc.json'))
print(f'dispatch akışı: {len(akis)} yazma · {len(hedefler)} hedef · '
      f'rdtsc logu: {len(rt)} okuma')

# A-blok dispatch anları (yazma günlüğünden — KEYLOG penceresi DIŞINDA:
# pencere #141.0M-#143.1M'ydi; bu yüzden rdtsc logunda yoklar —
# toplam üretim rdtsc = 38, kayıtlı = 36):
for site in ('0x10bb6316', '0x10bb9fc8'):
    _d = [e[0] for e in yy if e[3] == site and int(e[1], 16) == 0x2f6de8]
    print(f'{site} dispatch anları: {_d}')

SITELER = {
    '0x1062c719': {'tur': 'B-çalışan', 'adet': 35},
    '0x105e8716': {'tur': 'B-çalışan', 'adet': 1},
    '0x10bb6316': {'tur': 'A-dispatch', 'adet': 1,
                   'dispatch_insn': 139778111},
    '0x10bb9fc8': {'tur': 'A-dispatch', 'adet': 1,
                   'dispatch_insn': 140327035},
}

# ---- 1) statik disasm + TSC veri-akışı ----
# Soyut yorumlayıcı: EAX/EDX'e 'TSC' etiketi; her talimat sonrası etiketli
# kayıtların izini sür — talimat etiketli kaydı yok ediyorsa etiket düşer.
# Amaç: rdtsc değerinin blok sonunda HÂLÂ yaşayıp yaşamadığı (yazmaya/
# kayda ulaştığı) — anti-debug işlevi buna bağlı.
for site_s, bilgi in SITELER.items():
    site = int(site_s, 16)
    off, sec = konum(site)
    kod = D[off:off + 96] if off else b''
    satirlar, etiketli = [], {'eax': 'TSC-lo', 'edx': 'TSC-hi'}
    tsc_yazma, tsc_yasam = [], []
    for i in md.disasm(kod, site):
        satirlar.append(f'{i.address:x}: {i.mnemonic} {i.op_str}')
        m, p = i.mnemonic, i.op_str
        # --- etiket yayılımı (kaba ama güvenli: yalnız saf形式lar) ---
        if m in ('mov', 'movzx', 'movsx', 'lea', 'cmovb', 'cmovbe',
                 'cmove', 'cmovne') and ',' in p and '], ' not in p \
                and not p.startswith(('byte ptr', 'dword ptr', 'word ptr')):
            hedef_k, kaynak = [x.strip() for x in p.split(',', 1)]
            hedef_k = hedef_k.split()[0]
            if kaynak in etiketli and hedef_k not in ('[',):
                etiketli[hedef_k] = etiketli[kaynak] + "'" * (
                    kaynak in etiketli and m.startswith('cmov'))
                tsc_yasam.append((i.address, hedef_k, etiketli[hedef_k]))
            elif hedef_k in etiketli and m in ('mov', 'movzx', 'movsx'):
                del etiketli[hedef_k]   # üzerine yazıldı — etiket öldü
        if m == 'xor' and ',' in p:
            a, b = [x.strip() for x in p.split(',', 1)]
            if a in etiketli and b in etiketli:
                etiketli[a] = f'{etiketli[a]}⊕{etiketli[b]}'
            elif a in etiketli and b.startswith('0x'):
                etiketli[a] = f'{etiketli[a]}⊕c'   # sabit-xor: etiket yaşar
        if m in ('add', 'sub', 'and', 'or', 'shl', 'shr', 'ror', 'rol',
                 'neg', 'not') and ',' in p:
            a = p.split(',', 1)[0].strip()
            if a in etiketli:
                if m in ('and',):   # maske — alt-biti belirsiz: zayıflat
                    etiketli[a] = etiketli[a] + '&'
                else:
                    etiketli[a] = etiketli[a] + '~'
        if m in ('xchg',) and ',' in p:
            a, b = [x.strip() for x in p.split(',', 1)]
            if a in etiketli or b in etiketli:
                etiketli[a], etiketli[b] = etiketli.get(b, '?'), \
                    etiketli.get(a, '?')
        # bellek yazması: 'dword ptr [edi], edx' / '[edi], edx' ← etiketli kayıt?
        if m in ('mov', 'movzx', 'movsx') and '], ' in p and not p.startswith(
                ('byte ptr [e', 'word ptr [e')):
            hedef_k = p.split(',', 1)[0].strip()
            kaynak = p.split(',', 1)[1].strip()
            if kaynak in etiketli and hedef_k not in etiketli:
                tsc_yazma.append((i.address, hedef_k, etiketli[kaynak]))
        if i.mnemonic in ('jmp', 'ret') and not p.startswith('0x'):
            break
        if i.mnemonic == 'jmp':     # koşulsuz dal — blok sonu
            break
        if len(satirlar) >= 28:
            break
    SONUC['alanlar'][site_s] = {
        'tur': bilgi['tur'], 'bolum': sec, 'calisma_adedi': bilgi['adet'],
        'disasm': satirlar[:24],
        'tsc_etiket_sonu': dict(etiketli),
        'tsc_bellek_yazmasi': [(hex(a), k, e) for a, k, e in tsc_yazma],
        'tsc_yasam_izleri': [(hex(a), k, e) for a, k, e in tsc_yasam[:8]],
    }
    print(f'\n=== {site_s} ({bilgi["tur"]}, {sec}) ===')
    for s in satirlar[:20]:
        print('  ', s)
    print('   TSC etiketi blok sonunda:', etiketli or 'ÖLDÜ')
    print('   TSC bellek-yazması:', tsc_yazma or 'YOK')

# ---- 2) 0x105e8716 iz kanıtı (v414s3_tamiz #141.1M-#141.307M) ----
# DERS: iz satırı #N = N talimatının ÖN-durumu → rdtsc (#141.214.332)
# değerleri #141.214.333 satırındadır (bir SONRAKİ talimatın ön-durumu).
HEDEF_INSN = 141214332
post = None      # #N+1 satırı = rdtsc SONRASI (TSC değerleri)
kayit = None     # #N satırı (rdtsc ön-durumu)
with open(f'{W}/v414s3_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if not p:
            continue
        n = int(p[0])
        if n == HEDEF_INSN:
            kayit = p
        if n == HEDEF_INSN + 1:
            post = p
            break
        if n > HEDEF_INSN + 1:
            break
if post:
    tsc_lo = int(post[2], 16)   # EAX post-rdtsc = TSC düşük 32
    tsc_hi = int(post[5], 16)   # EDX post-rdtsc = TSC yüksek 32
    edi = int(post[7], 16)
    esp = int(post[8], 16)
    # [edi] yazması (mov dword ptr [edi], edx @0x105e8720) — yazma günlüğü
    yazma_var = [e for e in yy if e[4] == '0x105e8720'][:3]
    yazma_deger = int(yazma_var[0][3], 16) if yazma_var else None
    yazma_adres = yazma_var[0][1] if yazma_var else None
    eslesti = (yazma_deger == tsc_hi) if yazma_deger is not None else None
    print(f'\n=== 0x105e8716 İZ KANITI @#{HEDEF_INSN:,} ===')
    print(f'  iz #N+1 (rdtsc SONRASI): EAX(TSC-lo)=0x{tsc_lo:08x} '
          f'EDX(TSC-hi)=0x{tsc_hi:08x}')
    print(f'  EDI=0x{edi:08x} ESP=0x{esp:08x}')
    if yazma_var:
        print(f'  yazma günlüğü: @{yazma_adres} ← 0x{yazma_deger:x} '
              f'(TSC-hi ile eşleşir: {eslesti})')
    SONUC['iz_kaniti'] = {
        'insn': HEDEF_INSN, 'tsc_lo': hex(tsc_lo), 'tsc_hi': hex(tsc_hi),
        'edi': hex(edi), 'esp': hex(esp),
        'vm_yazma': [{'adres': yazma_adres, 'deger': hex(yazma_deger),
                      'tsc_hi_ile_eslesir': eslesti}
                     for e in yazma_var[:1]],
        'not': 'TSC-hi=0x0 → VM yığına 0 yazıldı; Unicorn TSC\'si '
               'deterministik (insn-sayaç türevli)'}
else:
    print('İZ KANITI BULUNAMADI')

# ---- 3) 0x1062c719 örneği + MOB tablosu ----
ns = [n for n, _ in rt]
deltas = [b - a for a, b in zip(ns, ns[1:])]
SONUC['sing_rdtsc'] = {'siteler': dict(Counter(hex(a) for _, a in rt)),
                       'deltas': deltas}
mob = json.load(open(f'{W}/v423u1_rdtsc.json'))
SONUC['mobil_rdtsc'] = {'siteler': dict(Counter(hex(a) for _, a in mob)),
                        'toplam': len(mob)}
print('\n=== MOB rdtsc zemin (v424u1 testi beklenen) ===')
print('  ', SONUC['mobil_rdtsc'])

# ---- 4) dispatch EIP envanteri ----
yazanlar = Counter(e for _, _, e in akis)
envanter = []
for e, c in yazanlar.most_common():
    off, sec = konum(e)
    baglam = []
    if off:
        kod = D[off:off + 40]
        for i in md.disasm(kod, e):
            baglam.append(f'{i.mnemonic} {i.op_str}')
            if len(baglam) >= 3:
                break
    hedef_cesidi = len(set(v for _, v, w in akis if w == e
                           and 0x10000000 <= v < 0x11000000))
    envanter.append({'eip': hex(e), 'adet': c, 'bolum': sec,
                      'baglam': baglam, 'hedef_cesidi': hedef_cesidi})
SONUC['dispatch_envanter'] = {'yazan_sayisi': len(yazanlar),
                              'toplam_yazma': len(akis),
                              'girdiler': envanter[:16]}
print(f'\n=== DISPATCH EIP ENVANTERİ ({len(yazanlar)} yazıcı EIP) ===')
for g in envanter[:12]:
    print(f"  {g['eip']} ×{g['adet']:<4} {g['bolum']:8s} "
          f"çeşit:{g['hedef_cesidi']:<3} {'; '.join(g['baglam'])[:70]}")

# ---- 5) değerlendirme ----
degerlendirme = []
for site_s, v in SONUC['alanlar'].items():
    if v['tsc_bellek_yazmasi']:
        degerlendirme.append(f"{site_s}: TSC → BELLEK YAZMASI (işlevsel — "
                             f"anahtar/veri akışına girer)")
    elif v['tsc_etiket_sonu']:
        degerlendirme.append(f"{site_s}: TSC yazmaçta yaşıyor (sonraki bloğa "
                             f"taşınıyor): {v['tsc_etiket_sonu']}")
    else:
        degerlendirme.append(f"{site_s}: TSC blok içinde ÖLDÜ — rdtsc = "
                             f"çöp/junk-karıştırıcı (değer kullanılmıyor)")
SONUC['sonuc'] = degerlendirme
print('\n=== DEĞERLENDİRME ===')
for d in degerlendirme:
    print('  ', d)

json.dump(SONUC, open(f'{W}/v424_4a_sing_rdtsc_analiz.json', 'w'), indent=1)
print(f'\n→ v424_4a_sing_rdtsc_analiz.json')
