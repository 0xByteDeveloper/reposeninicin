#!/usr/bin/env python3
"""V388-1a: MİNİ-HOST HAZIRLIK — el-sıkışma sonrası devam senaryolarının üretilmesi.

Bulunan mekanizma (v379a + v378m ring analizi):
  VM dispatch çekirdeği:  δ = T_site([ESI] ⊕ EBX)  →  EBX ⊕= δ;  EBP += δ;  jmp EBP
  - EBP = VIP (handler zinciri) · EBX = yuvarlanan anahtar · ESI = baytkod/delta akışı
  - verdict dispatch'i (#128,096,440-463, site 0x1058d8f7):
      c-kanal (doğal, yanlış anahtar): VIP = 0x106da258 (fail → MessageBoxW)
      b-kanal (REGPATCH, doğru anahtar k=0x79d9bb98): VIP = 0x042bb869 (HOST)
  - el-sıkışma sözleşmesi (v379a eips): EAX=0 · EBX=0x8ab6b572 · ECX=δ=0xf36f0eea
      · EDX=hash2=0x28381adf · ESI=0x10615b63 · EDI=0x2f7104 · EBP=0x042bb869
      · ESP=0x2f705c · [ESP]=0 (dönüşsüz)

Deney (V388-1): mini-host, el-sıkışmadan sonra zinciri sürdürür:
  δ_sonraki = T([ESI-4] ⊕ 0x8ab6b572) → EBX⊕=δ; EBP=0x042bb869+δ; jmp EBP
  T bilinmiyor (host kodu imaj dışı) → amprik süpürme: ring'lerden çıkarılan TÜM
  gözlemlenmiş dönüşüm boru-hattı kataloğu + iniş kısıtı (EBP+δ imaj içi).

Bu betik:
  1) runtime dump'tan delta akışını okur ([ESI], [ESI-4], ...)
  2) handshake δ'sını [ESI]'den YENİDEN üretir (dönüşüm zinciri doğrulaması)
  3) iki ring'den (v379a b-kanal + v378m c-kanal) [esi]-kaynaklı dispatch
     boru-hattı kataloğunu çıkarır
  4) aday senaryoları üretir: [ESI-4]⊕EBX × katalog → imaj-içi iniş filtresi
     + handler-girişi senaryoları (ring VIP frekansı) + referans senaryolar
  5) scripts/v388_host_senaryolar.json yazar
"""
import json, struct, re
from collections import Counter

WORK = '/home/z/my-project/work'
BASE = 0x10000000
import pefile
_pe = pefile.PE(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll')
IMG_BOY = _pe.OPTIONAL_HEADER.SizeOfImage
IMG_LO, IMG_HI = 0x10000000, 0x10000000 + IMG_BOY
ESI_HS = 0x10615b63          # el-sıkışma anındaki akış işaretçisi
EBX_HS = 0x8ab6b572          # el-sıkışma anındaki anahtar
EBX_BEFORE = 0x79d9bb98      # verdict dispatch'inden önceki (düzeltilmiş) anahtar
EBP_HS = 0x042bb869
DELTA_HS = 0xf36f0eea
M32 = 0xFFFFFFFF

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


R(f'imaj sınırları (gerçek SizeOfImage): [0x{IMG_LO:08x}, 0x{IMG_HI:08x}) — 0x{IMG_BOY:x}')


def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x & M32


def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x & M32


# ---- 1) delta akışı ----
dump = open(f'{WORK}/v378/sing_runtime_dump.bin', 'rb').read()


def dword(rva):
    return struct.unpack('<I', dump[rva:rva + 4])[0]


akis = [dword(ESI_HS - BASE - 4 * i) for i in range(0, 17)]   # [ESI], [ESI-4], ...
R('1) DELTA AKIŞI (runtime dump — .retard1 VM yığını):')
for i, d in enumerate(akis[:8]):
    R(f'   [ESI-{4*i}] = 0x{d:08x}' + ('   ← tüketilen (verdict) delta' if i == 0 else ''))
SONUC['delta_akisi'] = [hex(a) for a in akis]

# ---- 2) handshake δ yeniden üretimi ----
# zincir (ring #128,096,440-463): δ = dec(not(add(not(neg(not(rol(sub(x,0x4b994f98),1)
#                                                ,0x68d63ccd)))))), x = [ESI] ⊕ EBX_before
def handshake_borusu(x):
    x = (x - 0x4b994f98) & M32
    x = rol(x, 1)
    x = (~x) & M32
    x = (-x) & M32
    x = (x + 0x68d63ccd) & M32
    x = (~x) & M32
    x = (x - 1) & M32
    return x


x0 = akis[0] ^ EBX_BEFORE
uretilen = handshake_borusu(x0)
R('')
R('2) HANDSHAKE δ YENİDEN ÜRETİMİ:')
R(f'   [ESI] ⊕ EBX_before = 0x{x0:08x} → boru → 0x{uretilen:08x} '
  f'(beklenen 0x{DELTA_HS:08x}) {"✓" if uretilen == DELTA_HS else "✗"}')
assert uretilen == DELTA_HS
# boru içi ara değer: cmp sabiti 0x5c454bb9 (verdict karşılaştırması borunun İÇİNDE)
ara = (~rol((x0 - 0x4b994f98) & M32, 1)) & M32
R(f'   boru içi ara değer (cmp ecx,0x5c454bb9 konumunda) = 0x{ara:08x} '
  f'{"✓ verdict sabiti" if ara == 0x5c454bb9 else "✗"}')
# EBX evrimi
assert (EBX_BEFORE ^ DELTA_HS) == EBX_HS
R(f'   EBX evrimi: 0x{EBX_BEFORE:08x} ⊕ 0x{DELTA_HS:08x} = 0x{EBX_HS:08x} ✓')
SONUC['handshake_dogrulama'] = {'uretilen_delta': hex(uretilen), 'verdict_sabiti': hex(ara)}

# ---- 3) ring'lerden boru-hattı kataloğu ----
KAYIT = re.compile(r'^#(\d+) 0x([0-9a-f]+): (.*)$')
OP_RE = re.compile(r'^(sub|add|rol|ror|not|neg|dec|inc|xor|lea)\s+(.+)$')
KAYNAK_RE = re.compile(r'^mov (e(?:ax|cx|dx|si|di)), dword ptr \[(esi|edi)\]$')


def ring_oku(yol):
    satir = []
    for line in open(yol):
        m = KAYIT.match(line.strip())
        if m:
            satir.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return satir


def op_ayristir(t, Rg):
    """t talimatı Rg üzerinde işlem yapıyorsa (op, arg) döndür."""
    m = OP_RE.match(t)
    if not m:
        return None
    op, rest = m.group(1), m.group(2).strip()
    if op in ('not', 'neg', 'dec', 'inc') and rest == Rg:
        return (op, None)
    if not rest.startswith(Rg + ','):
        return None
    arg = rest[len(Rg) + 1:].strip()
    if op in ('sub', 'add', 'xor') and re.match(r'^0x[0-9a-f]+$', arg):
        return (op, int(arg, 16) & M32)
    if op in ('rol', 'ror'):
        try:
            return (op, int(arg, 0) & 31)
        except ValueError:
            return None
    if op == 'lea':
        m2 = re.match(r'^\[' + re.escape(Rg) + r' (\+|-) (0x[0-9a-f]+)\]$', arg)
        if m2:
            v = int(m2.group(2), 16) & M32
            return ('add' if m2.group(1) == '+' else 'sub', v)
    return None


def boru_cikar(satir):
    """[esi]/[edi]-kaynaklı dispatch: mov R,[esi|edi] → (R ops) → xor ebx,R → add ebp,R"""
    borular = []
    n = len(satir)
    for i in range(n - 40):
        m = KAYNAK_RE.match(satir[i][2])
        if not m:
            continue
        Rg = m.group(1)
        ops = []
        hedef_var = False
        for j in range(i + 1, min(i + 41, n)):
            t = satir[j][2]
            if re.match(rf'^xor {Rg}, ebx$', t):
                continue                      # çözme adımı (boru başı)
            if re.match(rf'^xor ebx, {Rg}$', t):
                if j + 1 < n and re.match(rf'^add ebp, {Rg}$', satir[j + 1][2]):
                    hedef_var = True
                break
            o = op_ayristir(t, Rg)
            if o:
                ops.append(o)
        if hedef_var and ops:
            borular.append((m.group(2), tuple(ops)))
    return borular


katalog = {}
kaynak_say = Counter()
for yol, etiket in [(f'{WORK}/v379/v379a_olay_ring.txt', 'v379a-b'),
                    (f'{WORK}/v378/v378m_olay_ring.txt', 'v378m-c')]:
    satir = ring_oku(yol)
    bs = boru_cikar(satir)
    for (kaynak, boru) in bs:
        katalog[boru] = katalog.get(boru, 0) + 1
        kaynak_say[kaynak] += 1
    R('')
    R(f'3) {etiket}: {len(satir):,} ring satırı → {len(bs)} [esi/edi]-dispatch · '
      f'{len(set(b for _, b in bs))} tekil boru')
R(f'   KATALOG: {len(katalog)} tekil boru-hattı (iki ring birleşimi) · kaynaklar: {dict(kaynak_say)}')
en_cok = sorted(katalog.items(), key=lambda kv: -kv[1])[:10]
for b, c in en_cok:
    R(f'     ×{c}: {b}')
SONUC['boru_katalogu'] = {'tekil': len(katalog),
                          'ornekler': [[list(o for o in b), c] for b, c in en_cok]}


# ---- 4) aday üretimi ----
def boru_uygula(x, boru):
    for op, arg in boru:
        if op == 'sub':
            x = (x - arg) & M32
        elif op == 'add':
            x = (x + arg) & M32
        elif op == 'xor':
            x = (x ^ arg) & M32
        elif op == 'rol':
            x = rol(x, arg)
        elif op == 'ror':
            x = ror(x, arg)
        elif op == 'not':
            x = (~x) & M32
        elif op == 'neg':
            x = (-x) & M32
        elif op == 'dec':
            x = (x - 1) & M32
        elif op == 'inc':
            x = (x + 1) & M32
    return x


R('')
R('4) ADAY SENARYOLAR ([ESI-4] ⊕ 0x8ab6b572 → boru → EBP+δ imaj-içi?):')
ham_next = akis[1] ^ EBX_HS
R(f'   [ESI-4] = 0x{akis[1]:08x} · ⊕EBX → ham 0x{ham_next:08x}')

senaryolar = []
gorulen = set()

def ekle(ad, delta, notlar=''):
    vip = (EBP_HS + delta) & M32
    anahtar = (EBX_HS ^ delta) & M32
    ici = IMG_LO <= vip < IMG_HI
    if not ici or (ad, vip) in gorulen:
        return False
    gorulen.add((ad, vip))
    senaryolar.append({'ad': ad, 'vip': hex(vip), 'delta': hex(delta),
                       'anahtar_sonraki': hex(anahtar), 'not': notlar})
    R(f'   ✓ {ad:28s} δ=0x{delta:08x} → VIP 0x{vip:08x} (EBX→0x{anahtar:08x})')
    return True


# (a) düz (boru yok) + tekli-kısa borular
ekle('duz-boru-yok', ham_next, 'en basit host dispatch: xor ile çöz, doğrudan uygula')
# (b) katalog boruları
ic_vurus = 0
for boru, sayi in sorted(katalog.items(), key=lambda kv: -kv[1]):
    delta = boru_uygula(ham_next, boru)
    if ekle(f'katalog-x{sayi}', delta, f'boru={list(boru)}'):
        ic_vurus += 1
# (c) handshake'in kendi borusu (host aynı site stilini kullanırsa)
hs_boru = (('sub', 0x4b994f98), ('rol', 1), ('not', None), ('neg', None),
           ('add', 0x68d63ccd), ('not', None), ('dec', None))
ekle('handshake-borusu', boru_uygula(ham_next, hs_boru), 'verdict sitesiyle aynı boru')
# (c2) [ESI-8] ve [ESI-12] kaynakları (host birden çok delta tüketirse / model 1-off ise)
for ek, etiket in [(2, '[ESI-8]'), (3, '[ESI-12]')]:
    ham_e = akis[ek] ^ EBX_HS
    ekle(f'duz-{etiket}', ham_e, f'{etiket} ⊕EBX, boru yok')
    for boru, sayi in sorted(katalog.items(), key=lambda kv: -kv[1])[:25]:
        ekle(f'katalog-{etiket}-x{sayi}', boru_uygula(ham_e, boru), f'{etiket} × {list(boru)}')
R(f'   imaj-içi aday: {len(senaryolar)}')
SONUC['devam_adaylari'] = senaryolar

# ---- (d) handler-girişi senaryoları: ring VIP frekansı ----
vip_say = Counter()
for yol in (f'{WORK}/v379/v379a_olay_ring.txt', f'{WORK}/v378/v378m_olay_ring.txt'):
    for (_, a, _) in ring_oku(yol):
        vip_say[a] += 1
# el-sıkışma sonrası fail-yolunun ilk handler'ı (referans)
REFERANS = [0x106da258, 0x10bca97f]
girisler = []
for vip in REFERANS:
    girisler.append({'ad': f'referans-0x{vip:08x}', 'vip': hex(vip),
                     'not': 'fail-kolu handler / verdict handler — kontrol'})
for vip, c in vip_say.most_common(40):
    if BASE <= vip < IMG_HI and vip not in REFERANS:
        girisler.append({'ad': f'handler-x{c}', 'vip': hex(vip),
                         'not': f'ringde {c} kez ziyaret — doğrudan giriş'})
R(f'   handler-girişi senaryosu: {len(girisler)} (2 referans + {len(girisler)-2} frekans)')
SONUC['handler_girisleri'] = girisler

# ---- özet ----
R('')
R(f'ÖZET: {len(senaryolar)} devam adayı + {len(girisler)} handler-girişi = '
  f'{len(senaryolar) + len(girisler)} senaryo')
SONUC['ozet'] = {'devam': len(senaryolar), 'handler_girisi': len(girisler)}
SONUC['rapor'] = RAP
json.dump(SONUC, open('/home/z/my-project/scripts/v388_host_senaryolar.json', 'w'),
          indent=1, ensure_ascii=False)
R('→ scripts/v388_host_senaryolar.json')
