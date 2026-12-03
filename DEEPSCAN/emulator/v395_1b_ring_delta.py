#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V395-1b (v2): SING δ-DEĞER ÜRETİMİ — ring-emülasyon + ters-çapa + statik boru.

MOB V389-1b eşleniği:
  δ_stat = boru_site([akış_dword] ⊕ k_keymix)   [statik üretim]
  δ_obs  = EBX@commit ⊕ EBX@önce                [keylog b-kanalı]

Yeni altyapı (v1'den farklar):
  A) RING EMÜLATÖRÜ — yazmaç zinciri None-yayılımıyla; keylog her EBX-yazımında
     EBX/ESI/EBP'yi yeniden senkronlar (sürükleme sayacı ile).
  B) TERS-ÇAPA (inverse-anchoring) — EDI keylog'da YOK:
       flow_calc = boru⁻¹(δ_obs) ⊕ k      (her olay için akış DEĞERİ)
       EDI zinciri adımları ringden (lea/add/inc/dec edi ±c);
       akış-değer dizisi + göreli ofsetler ⟹ imajda TEK konum (çapa);
       çapadan SONRAKİ olaylar İLERİ doğrulanır (dairesellik yalnız çapada).
  C) ESI olayları tamamen bağımsız: adres keylog ESI zincirinden ⟹ düz ileri
     üretim + karşılaştırma (MOB V389-1b'nin birebir eşleniği).
  D) Boru tersinirliği: tüm alfabe op'ları (add/sub/xor/rol/ror/not/neg/
     dec/inc/bswap) 32-bit bijeksiyon ⟹ boru⁻¹ meşru.

Çıktı: work/v380/v395_sing_delta.json
"""
import json, re, struct, bisect
from collections import Counter
import numpy as np

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
BASE = 0x10000000
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()
DUMP_HI = BASE + len(DUMP)

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


def dword(va):
    if BASE <= va <= DUMP_HI - 4:
        return struct.unpack('<I', DUMP[va - BASE:va - BASE + 4])[0]
    return None


def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x & M32


def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x & M32


def bswap32(x):
    return struct.unpack('<I', struct.pack('>I', x))[0]


TERS = {'add': 'sub', 'sub': 'add', 'xor': 'xor', 'rol': 'ror', 'ror': 'rol',
        'not': 'not', 'neg': 'neg', 'dec': 'inc', 'inc': 'dec', 'bswap': 'bswap'}


def coz_ve_uygula(x, boru):
    for op, arg in boru:
        if x is None:
            return None
        if op in ('sub', 'add', 'xor'):
            x = (x - arg) & M32 if op == 'sub' else \
                (x + arg) & M32 if op == 'add' else (x ^ arg) & M32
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
        elif op == 'bswap':
            x = bswap32(x)
        else:
            return None
    return x


def boru_ters(x, boru):
    """boru⁻¹: op'ları ters sırada ters işlevlerle uygula."""
    for op, arg in reversed(boru):
        if x is None:
            return None
        top = TERS.get(op)
        if top is None:
            return None
        if top in ('sub', 'add', 'xor'):
            x = (x - arg) & M32 if top == 'sub' else \
                (x + arg) & M32 if top == 'add' else (x ^ arg) & M32
        elif top == 'rol':
            x = rol(x, arg)
        elif top == 'ror':
            x = ror(x, arg)
        elif top == 'not':
            x = (~x) & M32
        elif top == 'neg':
            x = (-x) & M32
        elif top == 'dec':
            x = (x - 1) & M32
        elif top == 'inc':
            x = (x + 1) & M32
        elif top == 'bswap':
            x = bswap32(x)
    return x


# ---------- hafif yazmaç emülatörü (ESI/EBP zinciri için) ----------
REG32 = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp']
REG16 = {'ax': 'eax', 'bx': 'ebx', 'cx': 'ecx', 'dx': 'edx',
         'si': 'esi', 'di': 'edi', 'bp': 'ebp', 'sp': 'esp'}
REG8 = {'al': ('eax', 0), 'bl': ('ebx', 0), 'cl': ('ecx', 0), 'dl': ('edx', 0),
        'ah': ('eax', 8), 'bh': ('ebx', 8), 'ch': ('ecx', 8), 'dh': ('edx', 8)}


class Emu:
    def __init__(self):
        self.r = {n: None for n in REG32}
        self.drift = Counter()

    def senkron(self, ebx, esi, ebp):
        for ad, yeni in (('ebx', ebx), ('esi', esi), ('ebp', ebp)):
            eski = self.r[ad]
            if eski is not None and yeni is not None and eski != yeni:
                self.drift[ad] += 1
            self.r[ad] = yeni

    def _deger(self, tok):
        tok = tok.strip()
        if re.match(r'^0x[0-9a-f]+$', tok) or re.match(r'^\d+$', tok):
            return int(tok, 0) & M32
        if tok in REG32:
            return self.r[tok]
        if tok in REG16:
            p = self.r[REG16[tok]]
            return None if p is None else p & 0xFFFF
        if tok in REG8:
            p = self.r[REG8[tok][0]]
            return None if p is None else (p >> REG8[tok][1]) & 0xFF
        m = re.match(r'^(dword|word|byte) ptr \[(\w+)(?: ([+-]) (0x[0-9a-f]+|\d+))?\]$', tok)
        if m and m.group(2) in self.r:
            v = self.r[m.group(2)]
            if v is None:
                return None
            if m.group(3):
                of = int(m.group(4), 0)
                v = (v + of) & M32 if m.group(3) == '+' else (v - of) & M32
            d = dword(v)
            if d is None:
                return None
            if m.group(1) == 'word':
                return d & 0xFFFF
            if m.group(1) == 'byte':
                return d & 0xFF
            return d
        return None

    def _yaz(self, hedef, deger):
        if hedef in REG32:
            self.r[hedef] = None if deger is None else deger & M32
        elif hedef in REG16:
            p = self.r[REG16[hedef]]
            if deger is None or p is None:
                self.r[REG16[hedef]] = None
            else:
                self.r[REG16[hedef]] = (p & 0xFFFF0000) | (deger & 0xFFFF)
        elif hedef in REG8:
            p, sh = REG8[hedef]
            if deger is None or self.r[p] is None:
                self.r[p] = None
            else:
                self.r[p] = (self.r[p] & ~(0xFF << sh) & M32) | ((deger & 0xFF) << sh)

    def apply(self, text):
        yan = {'load': None, 'keymix': None, 'commit': None,
               'add_ebp': None, 'clobber': []}
        mn, _, ops = text.partition(' ')
        ops = ops.strip()
        parca = [p.strip() for p in ops.split(',')] if ops else []
        m = re.match(r'^mov (e(?:ax|cx|dx|si|di)), dword ptr \[(esi|edi)\]$', text)
        if m:
            Rg, src = m.group(1), m.group(2)
            adr = self.r[src]
            yan['load'] = (Rg, src, adr)
            self._yaz(Rg, dword(adr) if adr is not None else None)
            return yan
        if re.match(r'^xor e(?:ax|cx|dx), ebx$', text):
            Rg = parca[0]
            yan['keymix'] = Rg
            b, v = self.r['ebx'], self.r[Rg]
            self._yaz(Rg, None if (b is None or v is None) else (v ^ b) & M32)
            return yan
        if re.match(r'^xor ebx, e(?:ax|cx|dx)$', text):
            Rg = parca[1]
            yan['commit'] = Rg
            b, v = self.r['ebx'], self.r[Rg]
            self._yaz('ebx', None if (b is None or v is None) else (v ^ b) & M32)
            return yan
        if re.match(r'^add ebp, e(?:ax|cx|dx)$', text):
            Rg = parca[1]
            yan['add_ebp'] = Rg
            b, v = self.r['ebp'], self.r[Rg]
            self._yaz('ebp', None if (b is None or v is None) else (v + b) & M32)
            return yan
        if mn == 'mov' and len(parca) == 2:
            self._yaz(parca[0], self._deger(parca[1]))
            yan['clobber'].append(parca[0])
            return yan
        if mn in ('movzx', 'movsx') and len(parca) == 2:
            d = self._deger(parca[1])
            if d is not None and mn == 'movsx':
                if parca[1].lstrip('byte ptr ') in REG8 or parca[1] in REG8:
                    d = d - 0x100 if d & 0x80 else d
                else:
                    d = d - 0x10000 if d & 0x8000 else d
            self._yaz(parca[0], d)
            yan['clobber'].append(parca[0])
            return yan
        if mn == 'lea':
            m2 = re.match(r'^(\w+), \[(\w+)(?: ([+-]) (0x[0-9a-f]+|\d+))?\]$', ops)
            if m2:
                v = self.r.get(m2.group(2))
                if v is None:
                    self._yaz(m2.group(1), None)
                else:
                    if m2.group(3):
                        of = int(m2.group(4), 0)
                        v = (v + of) & M32 if m2.group(3) == '+' else (v - of) & M32
                    self._yaz(m2.group(1), v)
                yan['clobber'].append(m2.group(1))
            return yan
        if mn in ('add', 'sub', 'xor', 'or', 'and') and len(parca) == 2:
            a, b = self._deger(parca[0]), self._deger(parca[1])
            if a is None or b is None:
                self._yaz(parca[0], None)
            else:
                v = {'add': (a + b) & M32, 'sub': (a - b) & M32, 'xor': a ^ b,
                     'or': a | b, 'and': a & b}[mn]
                self._yaz(parca[0], v)
            yan['clobber'].append(parca[0])
            return yan
        if mn in ('rol', 'ror', 'shl', 'shr') and len(parca) == 2:
            a, b = self._deger(parca[0]), self._deger(parca[1])
            if a is None or b is None:
                self._yaz(parca[0], None)
            else:
                n = b & 31
                v = {'rol': rol(a, n), 'ror': ror(a, n), 'shl': (a << n) & M32,
                     'shr': a >> n}[mn]
                self._yaz(parca[0], v)
            yan['clobber'].append(parca[0])
            return yan
        if mn in ('neg', 'not', 'dec', 'inc', 'bswap') and parca:
            a = self._deger(parca[0])
            if a is None:
                self._yaz(parca[0], None)
            else:
                self._yaz(parca[0], {'neg': (-a) & M32, 'not': (~a) & M32,
                                     'dec': (a - 1) & M32, 'inc': (a + 1) & M32,
                                     'bswap': bswap32(a)}[mn])
            yan['clobber'].append(parca[0])
            return yan
        if mn == 'xchg' and len(parca) == 2:
            a, b = self._deger(parca[0]), self._deger(parca[1])
            self._yaz(parca[0], b)
            self._yaz(parca[1], a)
            yan['clobber'] += [parca[0], parca[1]]
            return yan
        if mn == 'pop' and parca:
            self._yaz(parca[0], None)
            yan['clobber'].append(parca[0])
            return yan
        if mn in ('btr', 'bts', 'btc') and len(parca) == 2:
            a, b = self._deger(parca[0]), self._deger(parca[1])
            if a is None or b is None:
                self._yaz(parca[0], None)
            else:
                msk = 1 << (b & 31)
                self._yaz(parca[0], {'btr': a & ~msk, 'bts': a | msk,
                                     'btc': a ^ msk}[mn] & M32)
            yan['clobber'].append(parca[0])
            return yan
        if (mn.startswith('cmov') or mn.startswith('set')) and parca:
            if parca[0] in REG32 or parca[0] in REG16 or parca[0] in REG8:
                self._yaz(parca[0], None)
                yan['clobber'].append(parca[0])
            return yan
        return yan


# ---------- kaynak-işaretçi adım günlüğü ----------
ADIM_RE = re.compile(
    r'^(?:lea (esi|edi), \[\1 ([+-]) (0x[0-9a-f]+|\d+)\]|'
    r'(add|sub) (esi|edi), (0x[0-9a-f]+|\d+)|'
    r'(inc|dec) (esi|edi))$')


def kaynak_adim(text):
    """esi/edi YAZAN talimat → (reg, +adım|-adım) | (reg, 'SET') | None"""
    m = ADIM_RE.match(text)
    if m:
        if m.group(1):
            of = int(m.group(3), 0)
            return (m.group(1), of if m.group(2) == '+' else -of)
        if m.group(4):
            of = int(m.group(6), 0)
            return (m.group(5), of if m.group(4) == 'add' else -of)
        return (m.group(8), 1 if m.group(7) == 'inc' else -1)
    # başka esi/edi yazan talimat → yeniden atama
    m2 = re.match(r'^(mov|lea|pop|xchg|movzx|movsx)\s+(esi|edi|si|di)\b', text)
    if m2:
        return (m2.group(2) if m2.group(2) in ('esi', 'edi') else
                {'si': 'esi', 'di': 'edi'}[m2.group(2)], 'SET')
    if text.startswith('xchg') and ('esi' in text or 'edi' in text):
        for rg in ('esi', 'edi'):
            if rg in text:
                return (rg, 'SET')
    return None


def ring_oku(yol):
    r = []
    for line in open(yol):
        m = re.match(r'^#(\d+) 0x([0-9a-f]+): (.*)$', line.strip())
        if m:
            r.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return r


# ---------- statik tablolar ----------
UZA0D = json.load(open(f'{WORK}/v380/v391_sing_site_boru.json'))['tablo']
UZA0M = json.load(open(f'{WORK}/v380/v394_sing_mutasyon_tablosu.json'))['tablo']
UZA2 = json.load(open(f'{WORK}/v380/v395_uza2_tablo.json'))['tablo']
SITE = {}
for tb in (UZA0D, UZA0M, UZA2):
    for k, v in tb.items():
        SITE[k] = v


def site_anahtari(load_eip, Rg, kaynak):
    return f'0x{load_eip:08x}|{Rg}|{kaynak}'


# ---------- imaj dword arama (ters-çapa için, hizasız!) ----------
_IMG8 = np.frombuffer(DUMP, dtype=np.uint8)
_DW = (_IMG8[0:len(DUMP) - 3].astype(np.uint32) |
       _IMG8[1:len(DUMP) - 2].astype(np.uint32) << 8 |
       _IMG8[2:len(DUMP) - 1].astype(np.uint32) << 16 |
       _IMG8[3:len(DUMP) - 0].astype(np.uint32) << 24)


def dword_konumlar(deger):
    """imajdaki (hizasız) dword konumlarının VA listesi."""
    off = np.where(_DW == np.uint32(deger))[0]
    return (off + BASE).tolist()


# ---------- olay çıkarıcı ----------
def olaylari_cikar(tag):
    ring = ring_oku(f'{WORK}/v379/{tag}_olay_ring.txt')
    kl = json.load(open(f'{WORK}/v379/{tag}_keylog.json'))
    kl_insn = [k[0] for k in kl]
    emu = Emu()
    i0 = bisect.bisect_right(kl_insn, ring[0][0]) - 1
    if i0 >= 0:
        rec = kl[i0]
        emu.senkron(rec[2], rec[3], rec[4])
    ring_idx = {r[0]: i for i, r in enumerate(ring)}
    kl_pos = i0 + 1
    bekleyen = {}
    olaylar = []
    kirilma = Counter()
    # kaynak adım günlüğü (insn → (reg, adım|SET))
    adimlar = {}
    for (insn, eip, text) in ring:
        ka = kaynak_adim(text)
        if ka:
            adimlar[insn] = ka
    adim_insn = sorted(adimlar)

    def ebx_at(insn_):
        i = bisect.bisect_right(kl_insn, insn_) - 1
        return kl[i][2] if i >= 0 else None

    for (insn, eip, text) in ring:
        rec = None
        while kl_pos < len(kl) and kl[kl_pos][0] == insn:
            rec = kl[kl_pos]
            kl_pos += 1
        yan = emu.apply(text)
        if rec is not None:
            emu.senkron(rec[2], rec[3], rec[4])
        if yan['load']:
            Rg, src, adr = yan['load']
            bekleyen[Rg] = {'load_insn': insn, 'load_eip': eip, 'R': Rg,
                            'src': src, 'akim_adr': adr, 'boru': [],
                            'keymix_insn': None}
            continue
        for Rg in list(bekleyen):
            ev = bekleyen[Rg]
            if yan['keymix'] == Rg:
                ev['keymix_insn'] = insn
                continue
            if yan['commit'] == Rg:
                sinif = 'mutasyon'
                for j in range(1, 9):
                    k2 = ring_idx.get(insn + j)
                    if k2 is not None and ring[k2][2] == f'add ebp, {Rg}':
                        sinif = 'dispatch'
                        break
                ev['sinif'] = sinif
                ev['commit_insn'] = insn
                ev['commit_eip'] = eip
                # δ_obs ve k
                k_insn = ev['keymix_insn'] if ev['keymix_insn'] is not None else ev['load_insn']
                ev['k'] = ebx_at(k_insn)
                # commit'teki EBX yazımı (keylog)
                ev['delta_obs'] = None
                i2 = bisect.bisect_left(kl_insn, insn)
                if i2 < len(kl) and kl_insn[i2] == insn:
                    if ev['k'] is not None:
                        ev['delta_obs'] = (kl[i2][2] ^ ev['k']) & M32
                # flow_calc (ters)
                if ev['delta_obs'] is not None and \
                   not any(o[0] == 'rot-cl' for o in ev['boru']):
                    ev['flow_calc'] = boru_ters(ev['delta_obs'], ev['boru'])
                    if ev['flow_calc'] is not None and ev['k'] is not None:
                        ev['flow_calc'] = (ev['flow_calc'] ^ ev['k']) & M32
                else:
                    ev['flow_calc'] = None
                olaylar.append(ev)
                del bekleyen[Rg]
                continue
            o = boru_op_cikar(text, Rg)
            if o == 'ezildi':
                kirilma['Rg-ezildi'] += 1
                del bekleyen[Rg]
            elif o is not None:
                ev['boru'].append(o)
    kirilma['ring-sonu'] += len(bekleyen)
    return ring, kl, emu, olaylar, kirilma, adimlar, adim_insn, ebx_at


def boru_op_cikar(text, Rg):
    m = re.match(rf'^(bswap|neg|not|dec|inc) {Rg}$', text)
    if m:
        return (m.group(1), None)
    m = re.match(rf'^(add|sub|xor) {Rg}, (0x[0-9a-f]+|\d+)$', text)
    if m:
        return (m.group(1), int(m.group(2), 0) & M32)
    m = re.match(rf'^(rol|ror) {Rg}, (0x[0-9a-f]+|\d+|cl)$', text)
    if m:
        if m.group(2) == 'cl':
            return ('rot-cl', None)
        return (m.group(1), int(m.group(2), 0) & 31)
    m = re.match(rf'^lea {Rg}, \[{Rg} ([+-]) (0x[0-9a-f]+|\d+)\]$', text)
    if m:
        v = int(m.group(2), 0) & M32
        return ('add' if m.group(1) == '+' else 'sub', v)
    m = re.match(rf'^(mov|movzx|movsx|pop|cmov\w+|set\w+|xchg|btr|bts|btc)\s+'
                 rf'({Rg}|{Rg[:2]}|{Rg[1]}l|{Rg[1]}h)\b', text)
    if m:
        return 'ezildi'
    if text.startswith('xchg') and (f', {Rg}' in text or f'{Rg}, ' in text):
        return 'ezildi'
    return None


# ---------- EDI zinciri: göreli ofset hesabı ----------
def edi_zinciri(olaylar, adimlar, adim_insn):
    """edi-kaynaklı olaylar için önceki olaya göreli ofset (kırılma=None)."""
    edi_olay = [ev for ev in olaylar if ev['src'] == 'edi']
    ofset = {}
    onceki = None
    onceki_insn = None
    for ev in edi_olay:
        if onceki is None:
            ofset[id(ev)] = 0
        else:
            # (onceki_insn, ev.load_insn] aralığındaki edi adımları
            toplam, kirildi = 0, False
            i = bisect.bisect_right(adim_insn, onceki_insn)
            while i < len(adim_insn) and adim_insn[i] <= ev['load_insn']:
                rg, d = adimlar[adim_insn[i]]
                if rg == 'edi':
                    if d == 'SET':
                        kirildi = True
                        break
                    toplam += d
                i += 1
            ofset[id(ev)] = None if kirildi else toplam
        onceki, onceki_insn = ev, ev['load_insn']
    # göreli ofsetleri mutlak zincir ofsetine çevir (kırılmada yeni kök)
    kok = 0
    for ev in edi_olay:
        o = ofset[id(ev)]
        if o is None:
            kok = 0          # kırılma — yeni kök (çapa gerekli)
            ev['edi_goreli'] = 0
        else:
            kok += o
            ev['edi_goreli'] = kok
    # kök grupları (kırılmalar arası)
    grup, gno = [], 0
    bekli_kok = True
    for ev in edi_olay:
        o = ofset[id(ev)]
        if o is None:
            gno += 1
        ev['edi_grup'] = gno
        grup.append(ev)
    return edi_olay


# ---------- kanal işleme ----------
def kanal_isle(tag):
    R('')
    R(f'=== {tag.upper()} — ring emülasyon + ters-çapa + δ üretimi ===')
    ring, kl, emu, olaylar, kirilma, adimlar, adim_insn, ebx_at = \
        olaylari_cikar(tag)
    R(f'   ring: {len(ring):,} · keylog: {len(kl):,} · olay: {len(olaylar)} '
      f'({Counter(o["sinif"] for o in olaylar)})')
    R(f'   kaynaklar: {Counter(o["src"] for o in olaylar)} · '
      f'sürükleme: {dict(emu.drift)} · kırılma: {dict(kirilma)}')
    keymixli = sum(1 for o in olaylar if o['keymix_insn'] is not None)
    R(f'   keymix\'li olay: {keymixli}/{len(olaylar)}')

    # ---------- ESI olayları: doğrudan ileri üretim ----------
    esi_olay = [ev for ev in olaylar if ev['src'] == 'esi']
    esi_sonuc = Counter()
    esi_detay = []
    for ev in esi_olay:
        ana = site_anahtari(ev['load_eip'], ev['R'], ev['src'])
        st = SITE.get(ana)
        akim = dword(ev['akim_adr']) if ev['akim_adr'] is not None else None
        if ev['k'] is None:
            esi_sonuc['anahtar-pencere-dışı'] += 1
            continue
        if akim is None:
            # ESI sürüklenmesi olabilir: komşu keylog ESI'lerini dene
            akim = None
            esi_sonuc['ESI-adres-bilinmiyor'] += 1
            continue
        d_stat = coz_ve_uygula((akim ^ ev['k']) & M32, ev['boru'])
        if d_stat is None:
            esi_sonuc['rot-cl-joker'] += 1
            continue
        if ev['delta_obs'] is None:
            esi_sonuc['δ=0-kayıtsız' if d_stat == 0 else 'keylog-kayıtsız-commit'] += 1
        elif d_stat == ev['delta_obs']:
            esi_sonuc['BİREBİR'] += 1
        else:
            # komşu keylog ESI dene (sürükleme düzeltmesi)
            duzeltildi = False
            kl_insn = [k[0] for k in kl]
            i = bisect.bisect_left(kl_insn, ev['load_insn'])
            for di in (-1, 0, 1):
                j = i + di
                if 0 <= j < len(kl):
                    alt = dword(kl[j][3])
                    if alt is not None:
                        d2 = coz_ve_uygula((alt ^ ev['k']) & M32, ev['boru'])
                        if d2 is not None and d2 == ev['delta_obs']:
                            duzeltildi = True
                            break
            esi_sonuc['BİREBİR (ESI-sürükleme düzeltmesi)' if duzeltildi
                      else 'FARK'] += 1
        esi_detay.append({'site': ana, 'sinif': ev['sinif'],
                          'adr': hex(ev['akim_adr']) if ev['akim_adr'] else None})
    R(f'   ESI olayları: {dict(esi_sonuc)}')

    # ---------- EDI olayları: ters-çapa ----------
    edi_olay = edi_zinciri(olaylar, adimlar, adim_insn)
    edi_sonuc = Counter()
    capalar = 0
    for gno in sorted(set(ev['edi_grup'] for ev in edi_olay)):
        grup = [ev for ev in edi_olay if ev['edi_grup'] == gno]
        saglam = [ev for ev in grup if ev['flow_calc'] is not None]
        if len(saglam) < 2:
            edi_sonuc[f'grup-küçük ({len(saglam)} sağlam)'] += len(grup)
            continue
        # çapa: ilk sağlam olayın flow_calc konum adayları
        e0 = saglam[0]
        adaylar0 = dword_konumlar(e0['flow_calc'])
        if not adaylar0:
            edi_sonuc['çapa-aday-yok'] += len(grup)
            continue
        # en iyi tabanı seç: en çok olay doğrulayan
        en_iyi = None
        for taban in adaylar0[:8]:
            dogru = 0
            for ev in saglam[1:6]:
                adr = taban + (ev['edi_goreli'] - e0['edi_goreli'])
                if dword(adr) == ev['flow_calc']:
                    dogru += 1
            if en_iyi is None or dogru > en_iyi[1]:
                en_iyi = (taban, dogru)
            if dogru == 4:
                break
        taban, dogru = en_iyi
        if dogru < 2:
            edi_sonuc['çapa-doğrulanamadı'] += len(grup)
            continue
        capalar += 1
        # çapadan SONRAKİ olaylar: ileri doğrulama
        for ev in grup:
            adr = taban + (ev['edi_goreli'] - e0['edi_goreli'])
            if ev is e0:
                edi_sonuc['BİREBİR (çapa-olayı)'] += 1
                continue
            akim = dword(adr)
            if akim is None:
                edi_sonuc['adres-imaj-dışı'] += 1
                continue
            if ev['k'] is None:
                edi_sonuc['anahtar-pencere-dışı'] += 1
                continue
            d_stat = coz_ve_uygula((akim ^ ev['k']) & M32, ev['boru'])
            if d_stat is None:
                edi_sonuc['rot-cl-joker'] += 1
            elif ev['delta_obs'] is None:
                edi_sonuc['δ=0-kayıtsız' if d_stat == 0
                          else 'keylog-kayıtsız-commit'] += 1
            elif d_stat == ev['delta_obs']:
                edi_sonuc['BİREBİR (ileri-doğrulama)'] += 1
            else:
                edi_sonuc['FARK'] += 1
    R(f'   EDI olayları ({capalar} çapa): {dict(edi_sonuc)}')

    # ---------- statik tablo uyumu ----------
    uyumlu = toplu = 0
    for ev in olaylar:
        ana = site_anahtari(ev['load_eip'], ev['R'], ev['src'])
        st = SITE.get(ana)
        if st is not None:
            toplu += 1
            if tuple(tuple(o) for o in st['boru']) == \
               tuple(tuple(o) for o in ev['boru']):
                uyumlu += 1
    R(f'   statik tablo: {toplu}/{len(olaylar)} olay sitede kayıtlı · '
      f'boru uyumu {uyumlu}/{toplu}')
    bol = Counter('.UzA0' if ev['load_eip'] < 0x10505000 else '.UzA2'
                  for ev in olaylar)
    R(f'   olay bölüm dağılımı: {dict(bol)}')

    bir = (esi_sonuc.get('BİREBİR', 0) +
           esi_sonuc.get('BİREBİR (ESI-sürükleme düzeltmesi)', 0) +
           edi_sonuc.get('BİREBİR (çapa-olayı)', 0) +
           edi_sonuc.get('BİREBİR (ileri-doğrulama)', 0))
    return {'olay': len(olaylar), 'birebir': bir,
            'esi': dict(esi_sonuc), 'edi': dict(edi_sonuc),
            'edi_capa': capalar, 'drift': dict(emu.drift),
            'kirilma': dict(kirilma), 'statik_uyum': [uyumlu, toplu],
            'bolum': dict(bol)}


SONUC['v392b'] = kanal_isle('v392b')
SONUC['v392c'] = kanal_isle('v392c')

bir = SONUC['v392b']['birebir'] + SONUC['v392c']['birebir']
top = SONUC['v392b']['olay'] + SONUC['v392c']['olay']
R('')
R('=' * 70)
R(f'BİRLEŞİK: {bir}/{top} δ üretildi+doğrulandı (%{100*bir/max(1,top):.1f})')
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v395_sing_delta.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v395_sing_delta.json')
