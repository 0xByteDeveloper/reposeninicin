#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V390-1b: MOTOR'SUZ SAF-PYTHON VIP ZİNCİRİ + canlı izle çapraz doğrulama.

V390 önerisi madde 1 (dinamik yarısı). V390-1a'nın sonucu (633/633 kuyruk K=0,
iki ortak tramplen) ve V389 site→boru tablosuyla:

  SAF VM = durum (EBP, k, ESI) + statik yürüyüş (jmp takip · jcc karar/düşüş ·
  sembolik ESI/EBP izleme) + aritmetik (δ = boru([ESI]⊕k) · k⊕=δ · EBP+=δ).
  x86 emülasyonu YOK (unicorn yok, bayrak modeli yok) — motor'suz.

  1) ring'den TÜM dispatch olayları (iç içe dahil) + her olayın terminal/inişi
  2) çapa olayı: keylog+img tam kapsamalı ilk olay → (EBP, k, ESI) başlangıcı
  3) saf yürüyüş: iniş → kafa (sonraki site yüklemesine) → zincir (δ) → kuyruk
     (tramplen) → iniş = EBP → tekrar; ESI kafa+zincir+kuyruk boyunca izlenir
  4) doğrulama: site sırası · δ (kapsamalı olaylarda) · iniş adresi · k/EBP
     (keylog) · istisnalar (mutlak-çapa adımları, mov ebp,esp, yeniden-hizalama)

Çıktı: work/v380/v390_vip_zinciri.json
"""
import json, re, struct
from collections import Counter
import capstone
import pefile

WORK = '/home/z/my-project/work'
BASE = 0x10000000
M32 = 0xFFFFFFFF
DUMP = open(f'{WORK}/v378/sing_runtime_dump.bin', 'rb').read()
_pe = pefile.PE(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll')
R1_VA = next(s.VirtualAddress for s in _pe.sections
             if s.Name.decode().rstrip('\0') == '.retard1')
R1_LO, R1_HI = BASE + R1_VA, BASE + 0xC00000

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


def dword(va):
    return struct.unpack('<I', DUMP[va - BASE:va - BASE + 4])[0]


def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x & M32


def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x & M32


def bswap32(x):
    return struct.unpack('<I', struct.pack('>I', x))[0]


def coz_ve_uygula(x, boru):
    for op, arg in boru:
        if op == 'sub':
            x = (x - arg) & M32
        elif op == 'add':
            x = (x + arg) & M32
        elif op == 'xor':
            x = (x ^ arg) & M32
        elif op == 'and':
            x = (x & arg) & M32
        elif op == 'or':
            x = (x | arg) & M32
        elif op == 'shr':
            x = (x >> (arg & 31)) & M32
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
        elif op == 'rot-cl':
            return None
    return x


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False
_dis_cache = {}


def insn_ala(va):
    if va in _dis_cache:
        return _dis_cache[va]
    for i in md.disasm(DUMP[va - BASE:va - BASE + 16], va):
        r = (i.mnemonic, i.op_str, i.size)
        break
    else:
        r = None
    if len(_dis_cache) > 600_000:
        _dis_cache.clear()
    _dis_cache[va] = r
    return r


IMM_RE = re.compile(r'^(0x[0-9a-f]+|\d+)$')

# ---------- boru operasyonu çözümleyici (modül düzeyi) ----------
OP_RE = re.compile(r'^(sub|add|xor|rol|ror|not|neg|dec|inc|bswap|and|or|shr)\s+(.+)$')


def OP_AYRISTIR(mn, ops, Rg):
    if mn == 'lea':
        m = re.match(r'^' + Rg + r', \[' + Rg + r' ([+-]) (0x[0-9a-f]+|\d+)\]$', ops)
        if m:
            return ('add' if m.group(1) == '+' else 'sub', int(m.group(2), 0) & M32)
        return None
    m = OP_RE.match(f'{mn} {ops}')
    if not m:
        return None
    op, rest = m.group(1), m.group(2).strip()
    if op in ('not', 'neg', 'dec', 'inc', 'bswap') and rest == Rg:
        return (op, None)
    if not rest.startswith(Rg + ','):
        return None
    arg = rest[len(Rg) + 1:].strip()
    if op in ('sub', 'add', 'xor', 'and', 'or') and IMM_RE.match(arg):
        return (op, int(arg, 0) & M32)
    if op == 'shr' and IMM_RE.match(arg):
        return (op, int(arg, 0))
    if op in ('rol', 'ror'):
        if arg == 'cl':
            return ('rot-cl', None)
        try:
            return (op, int(arg, 0) & 31)
        except ValueError:
            return None
    return None


# ---------- girdileri ----------
site_tablo = json.load(open(f'{WORK}/v380/v389_site_boru.json'))['tablo']
site_idx = {}                    # (load_va, R, kaynak) -> kayıt
for k, v in site_tablo.items():
    site_idx[(int(v['load_eip'], 16), v['R'], v['kaynak'])] = {
        'anahtar': k, 'boru': tuple(tuple(x) for x in v['boru']),
        'R': v['R'], 'kaynak': v['kaynak'],
        'xor_eip': int(v['xor_eip'], 16),
        'add_eip': int(v['add_eip'], 16) if v['add_eip'] else None,
        'son_yukleme': int(v['son_yukleme'], 16) if v.get('son_yukleme') else None,
        'ilerleme': v.get('kaynak_ilerleme', 0) or 0}

KAYIT_RE = re.compile(r'^#(\d+) 0x([0-9a-f]+): (.*)$')
satir = []
for line in open(f'{WORK}/v378/v378m_olay_ring.txt'):
    m = KAYIT_RE.match(line.strip())
    if m:
        satir.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
idx = {s[0]: i for i, s in enumerate(satir)}
R(f'ring: {len(satir)} insn')

YUKLE_RE = re.compile(r'^mov (e(?:ax|cx|dx|si|di)), dword ptr \[(esi|edi)\]$')


def ring_olaylar():
    """ring'den TÜM dispatch olayları + terminal/iniş bilgisi (v389 modeli)."""
    olaylar = []
    n = len(satir)
    for i in range(n - 60):
        m = YUKLE_RE.match(satir[i][2])
        if not m:
            continue
        Rg = m.group(1)
        boru, load_j, ilerleme, coklu = [], i, 0, False
        kaynak, keymix_j = m.group(2), None
        OP_RE = re.compile(r'^(sub|add|xor|rol|ror|not|neg|dec|inc|bswap|and|or|shr)\s+(.+)$')
        IMM_RE = re.compile(r'^(0x[0-9a-f]+|\d+)$')

        def op_ayristir(mn, ops, Rg):
            if mn == 'lea':
                mm = re.match(r'^' + Rg + r', \[' + Rg + r' ([+-]) (0x[0-9a-f]+|\d+)\]$', ops)
                if mm:
                    return ('add' if mm.group(1) == '+' else 'sub', int(mm.group(2), 0) & M32)
                return None
            mm = OP_RE.match(f'{mn} {ops}')
            if not mm:
                return None
            op, rest = mm.group(1), mm.group(2).strip()
            if op in ('not', 'neg', 'dec', 'inc', 'bswap') and rest == Rg:
                return (op, None)
            if not rest.startswith(Rg + ','):
                return None
            arg = rest[len(Rg) + 1:].strip()
            if op in ('sub', 'add', 'xor', 'and', 'or') and IMM_RE.match(arg):
                return (op, int(arg, 0) & M32)
            if op == 'shr' and IMM_RE.match(arg):
                return (op, int(arg, 0))
            if op in ('rol', 'ror'):
                if arg == 'cl':
                    return ('rot-cl', None)
                try:
                    return (op, int(arg, 0) & 31)
                except ValueError:
                    return None
            return None

        def ilerleme_hesapla(mn, ops, kaynak):
            if mn in ('inc', 'dec') and ops == kaynak:
                return 1 if mn == 'inc' else -1
            if mn in ('add', 'sub') and ops.startswith(kaynak + ','):
                arg = ops[len(kaynak) + 1:].strip()
                if IMM_RE.match(arg):
                    return int(arg, 0) if mn == 'add' else -int(arg, 0)
            if mn == 'lea':
                mm = re.match(r'^' + kaynak + r', \[' + kaynak + r' ([+-]) (0x[0-9a-f]+|\d+)\]$', ops)
                if mm:
                    return int(mm.group(2), 0) if mm.group(1) == '+' else -int(mm.group(2), 0)
            return None

        for j in range(i + 1, min(i + 61, n)):
            t = satir[j][2]
            m2 = YUKLE_RE.match(t)
            if m2 and m2.group(1) == Rg:
                boru, load_j, ilerleme, coklu, kaynak = [], j, 0, True, m2.group(2)
                keymix_j = None
                continue
            if t == f'xor {Rg}, ebx':
                keymix_j = j
                continue
            if t == f'xor ebx, {Rg}':
                if any(satir[j2][2] == f'add ebp, {Rg}'
                       for j2 in range(j + 1, min(j + 9, n))):
                    # terminal + iniş
                    terminal, terminal_tip, kuyruk_j = None, None, j
                    for j3 in range(j + 1, min(j + 120, n)):
                        t3 = satir[j3][2]
                        if t3 == 'jmp ebp':
                            terminal, terminal_tip, kuyruk_j = satir[j3][1], 'jmp-ebp', j3
                            break
                        if t3 == 'push ebp' and j3 + 1 < n and satir[j3 + 1][2] == 'ret':
                            terminal, terminal_tip, kuyruk_j = satir[j3][1], 'push-ebp-ret', j3
                            break
                    iniş = None
                    iniş_insn = None
                    if terminal is not None:
                        ii = kuyruk_j + (2 if terminal_tip == 'push-ebp-ret' else 1)
                        iniş = satir[ii][1]
                        iniş_insn = satir[ii][0]
                    olaylar.append({
                        'load_eip': satir[load_j][1], 'R': Rg, 'kaynak': kaynak,
                        'boru': tuple(boru), 'xor_insn': satir[j][0], 'xor_eip': satir[j][1],
                        'load_insn': satir[load_j][0],
                        'keymix_insn': satir[keymix_j][0] if keymix_j is not None else satir[j][0],
                        'ilerleme': ilerleme, 'coklu': coklu,
                        'terminal': terminal, 'terminal_tip': terminal_tip,
                        'iniş': iniş, 'iniş_insn': iniş_insn})
                break
            mn, _, rest = t.partition(' ')
            il = ilerleme_hesapla(mn, rest, kaynak)
            if il is not None:
                ilerleme += il
                continue
            o = op_ayristir(mn, rest, Rg)
            if o:
                boru.append(o)
    return olaylar


olaylar = ring_olaylar()
# çok-yüklemeli olaylarda aynı xor_insn iki kez kaydediliyor → tekilleştir
_tekil, _gorulen = [], set()
for o in olaylar:
    if o['xor_insn'] in _gorulen:
        continue
    _gorulen.add(o['xor_insn'])
    _tekil.append(o)
olaylar = sorted(_tekil, key=lambda o: o['xor_insn'])   # YÜRÜTME sırası
R(f'ring dispatch olayları (tekil, yürütme sırasında): {len(olaylar)}')

import bisect
kl = json.load(open(f'{WORK}/v378/v378m_keylog.json'))
kl_in = [r[0] for r in kl]


def kl_once(insn):
    i = bisect.bisect_left(kl_in, insn)
    return kl[i - 1] if i > 0 else None


def kl_tam(insn):
    i = bisect.bisect_left(kl_in, insn)
    if i < len(kl) and kl[i][0] == insn:
        return kl[i]
    return None


img = json.load(open(f'{WORK}/v378/v378m_img_okuma.json'))
img_idx = {}
for insn, adr, boy, deger in img:
    img_idx.setdefault(insn, []).append((int(adr, 16), boy, int(deger, 16)))


def esi_yuklemede(load_insn):
    for di in (-1, 0, 1, 2):
        for (a, b, v) in img_idx.get(load_insn + di, []):
            if b == 4 and R1_LO <= a < R1_HI:
                return a
    return None


# ---------- çapa olayı ----------
R('')
R('1) ÇAPA OLAYI — keylog+img tam kapsamalı ilk ring olayı:')
canka = None
for o in olaylar:
    krec = kl_once(o['keymix_insn'])
    erec = kl_tam(o['xor_insn'])
    esi0 = esi_yuklemede(o['load_insn'])
    if krec and erec and esi0:
        canka = (o, krec[2], erec[4], esi0)      # olay, k, EBP@xor, ESI@load
        break
if not canka:
    R('   çapa bulunamadı!'); raise SystemExit(1)
o0, k0, ebp0, esi0 = canka
# EDI başlangıcı: iniş talimatının [edi] img-okumasından (aynı kanal ailesi)
edi0 = None
for di in (0, 1, 2):
    for (a, b, v) in img_idx.get((o0.get('iniş_insn') or 0) + di, []):
        if b == 4 and R1_LO <= a < R1_HI:
            edi0 = a
            break
    if edi0:
        break
R(f"   olay insn#{o0['xor_insn']:,} site 0x{o0['load_eip']:08x}|{o0['R']}|{o0['kaynak']}"
  f' · k=0x{k0:08x} · EBP@xor=0x{ebp0:08x} · ESI@load=0x{esi0:08x}'
  f' · EDI@iniş={"0x%08x" % edi0 if edi0 else "?"}')
ci = next(i for i, o in enumerate(olaylar) if o['xor_insn'] == o0['xor_insn'])
R(f'   ring olay sırası: {ci}/{len(olaylar)} — bu noktadan itibaren saf yürüyüş')

# ---------- SAF VM ----------
JMP_RE = re.compile(r'^0x[0-9a-f]+$')
LEA_ESP_RE = re.compile(r'^(e(?:ax|bx|cx|dx|si|di)), \[esp ([+-]) (0x[0-9a-f]+|\d+)\]$')
LEA_EBP_ABS = re.compile(r'^ebp, \[(0x[0-9a-f]+)\]$')
LEA_EBP_REL = re.compile(r'^ebp, \[ebp ([+-]) (0x[0-9a-f]+|\d+)\]$')
LEA_ESI_REL = re.compile(r'^(esi|edi), \[(esi|edi) ([+-]) (0x[0-9a-f]+|\d+)\]$')
REGS = ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')


class SafVM:
    """Motor'suz VIP zincir yürütücüsü. Durum: ebp, k, esi, edi (+ al/ax alt-
    yazmaçları — baytkod handler'ları için). x86 bayrak modeli YOK; jcc'ler
    yalnız kararlanabilir sınıflarda (stream vs esp-türetilmiş) kararlanır."""

    def __init__(self, ebp, k, esi, pc, edi=None):
        self.ebp, self.k, self.esi, self.edi, self.pc = ebp, k, esi, edi, pc
        self.b8 = None      # (yazmaç, değer) — 8-bit boru
        self.w16 = None     # (yazmaç, değer) — 16-bit boru
        self.istisna, self.gunce = [], []
        self.reg_sinif = {'esi': 'stream', 'edi': 'stream', 'esp': 'stack', 'ebp': 'vip'}
        self.yigin = []
        self.bekleyen = {}      # R -> {'kaynak','akis','boru'} (mutasyon/junk yüklemeleri)
        self.yukler = {}        # R -> son yüklenen dword değeri (köprü devri)
        self.overlay = {}       # akış geri-yazmaları: va -> int

    def _oku(self, va, boy=4):
        """akış okuma: önce geri-yazma katmanı, sonra dump. Aralık dışı → None."""
        if va is None or not (BASE <= va <= BASE + len(DUMP) - boy):
            return None
        if boy == 4:
            if va in self.overlay:
                return self.overlay[va]
            return struct.unpack('<I', DUMP[va - BASE:va - BASE + 4])[0]
        if boy == 2:
            if va in self.overlay:
                return self.overlay[va] & 0xFFFF
            return struct.unpack('<H', DUMP[va - BASE:va - BASE + 2])[0]
        if va in self.overlay:
            return self.overlay[va] & 0xFF
        return DUMP[va - BASE]

    def _akis_ptr(self, kaynak):
        return self.esi if kaynak == 'esi' else self.edi

    def _esi_izle(self, mn, ops):
        """talimat ESI'yi değiştiriyorsa izle."""
        if mn in ('inc', 'dec') and ops == 'esi':
            if self.esi is not None:
                self.esi = (self.esi + (1 if mn == 'inc' else -1)) & M32
            return
        if mn in ('add', 'sub') and ops.startswith('esi, '):
            arg = ops[5:].strip()
            if IMM_RE.match(arg):
                if self.esi is not None:
                    v = int(arg, 0) * (1 if mn == 'add' else -1)
                    self.esi = (self.esi + v) & M32
            else:
                self.esi = None
            return
        if mn == 'lea':
            m = LEA_ESI_REL.match(ops)
            if m and m.group(1) == 'esi' and m.group(2) == 'esi':
                if self.esi is not None:
                    v = int(m.group(4), 0) * (1 if m.group(3) == '+' else -1)
                    self.esi = (self.esi + v) & M32
            return
        if mn == 'mov' and re.match(r'^esi, ', ops):
            kaynak_r = ops[5:].strip()
            self.esi = self.yukler.get(kaynak_r) if kaynak_r in self.yukler else None
            return
        if mn in ('mov', 'xchg') and re.match(r'^esi, ', ops):
            self.esi = None
            return

    def _edi_izle(self, mn, ops):
        if mn in ('inc', 'dec') and ops == 'edi':
            if self.edi is not None:
                self.edi = (self.edi + (1 if mn == 'inc' else -1)) & M32
            return
        if mn in ('add', 'sub') and ops.startswith('edi, '):
            arg = ops[5:].strip()
            if IMM_RE.match(arg):
                if self.edi is not None:
                    v = int(arg, 0) * (1 if mn == 'add' else -1)
                    self.edi = (self.edi + v) & M32
            else:
                self.edi = None
            return
        if mn == 'lea':
            m = re.match(r'^edi, \[edi ([+-]) (0x[0-9a-f]+|\d+)\]$', ops)
            if m and self.edi is not None:
                v = int(m.group(2), 0) * (1 if m.group(1) == '+' else -1)
                self.edi = (self.edi + v) & M32
            return
        if mn in ('mov', 'xchg') and re.match(r'^edi, ', ops):
            self.edi = None
            return

    R8LER = ('al', 'ah', 'bl', 'bh', 'cl', 'ch', 'dl', 'dh')
    R16LAR = ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'bp', 'sp')
    EBEVEYN = {'al': ('ax', 'eax'), 'ah': ('ax', 'eax'), 'bl': ('bx', 'ebx'),
               'bh': ('bx', 'ebx'), 'cl': ('cx', 'ecx'), 'ch': ('cx', 'ecx'),
               'dl': ('dx', 'edx'), 'dh': ('dx', 'edx'),
               'ax': ('eax',), 'bx': ('ebx',), 'cx': ('ecx',), 'dx': ('edx',),
               'si': ('esi',), 'di': ('edi',)}
    DUSUK = {'eax': 'ax', 'ebx': 'bx', 'ecx': 'cx', 'edx': 'dx',
             'esi': 'si', 'edi': 'di'}

    def _akis_yukle(self, mn, ops):
        """bayt/kelime akış yüklemesi — kayıt-bağımsız. b8/w16 durumunu kurar."""
        t = f'{mn} {ops}'
        m = re.match(r'^(?:movzx|movsx) (e(?:ax|bx|cx|dx|si|di)), byte ptr \[(esi|edi)\]$', t)
        if m:
            p = self._akis_ptr(m.group(2))
            self.b8 = ({'eax': 'al', 'ebx': 'bl', 'ecx': 'cl', 'edx': 'dl',
                        'esi': 'al', 'edi': 'al'}[m.group(1)],
                       self._oku(p, 1) if p is not None else None)
            self.w16 = None
            return True
        m = re.match(r'^(?:movzx|movsx) (e(?:ax|bx|cx|dx|si|di)), word ptr \[(esi|edi)\]$', t)
        if m:
            p = self._akis_ptr(m.group(2))
            self.w16 = (self.DUSUK[m.group(1)],
                        self._oku(p, 2) if p is not None else None)
            self.b8 = None
            return True
        m = re.match(r'^mov (a[lh]|b[lh]|c[lh]|d[lh]), byte ptr \[(esi|edi)\]$', t)
        if m:
            p = self._akis_ptr(m.group(2))
            self.b8 = (m.group(1), self._oku(p, 1) if p is not None else None)
            return True
        m = re.match(r'^mov (a x|b x|c x|d x|s i|d i|bp|sp), word ptr \[(esi|edi)\]$'.replace(' ', ''), t)
        if m:
            p = self._akis_ptr(m.group(2))
            self.w16 = (m.group(1), self._oku(p, 2) if p is not None else None)
            return True
        return False

    def _bekleyen_yukle(self, mn, ops):
        """dword akış yüklemesi (site OLMAYAN — mutasyon/junk): bekleyen boru aç."""
        m = re.match(r'^mov (e(?:ax|cx|dx|si|di)), dword ptr \[(esi|edi)\]$', f'{mn} {ops}')
        if not m:
            return False
        Rg, kaynak = m.group(1), m.group(2)
        p = self._akis_ptr(kaynak)
        self.bekleyen[Rg] = {'kaynak': kaynak, 'akis': p, 'boru': []}
        return True

    def _anahtar_evrim(self, mn, ops):
        """xor/add/sub bl|bh|bx, <boru-yazmacı> — alt-yazmaç anahtar evrimi."""
        t = f'{mn} {ops}'
        if self.b8 and self.b8[1] is not None:
            m = re.match(r'^(xor|add|sub) (b[lh]), (a[lh]|b[lh]|c[lh]|d[lh])$', t)
            if m and m.group(3) == self.b8[0]:
                v = self.b8[1] * (1 if m.group(1) == 'add' else
                                  (-1 if m.group(1) == 'sub' else 1))
                k = self.k
                if m.group(2) == 'bl':
                    self.k = (k & 0xFFFFFF00) | ((k + v) & 0xFF) if m.group(1) != 'xor' \
                        else (k & 0xFFFFFF00) | ((k ^ self.b8[1]) & 0xFF)
                else:
                    kb = (k >> 8) & 0xFF
                    kb = (kb + v) & 0xFF if m.group(1) != 'xor' else (kb ^ self.b8[1]) & 0xFF
                    self.k = (k & 0xFFFF00FF) | (kb << 8)
                return True
        if self.w16 and self.w16[1] is not None:
            m = re.match(r'^(xor|add|sub) bx, (a x|b x|c x|d x|s i|d i)$'.replace(' ', ''), t)
            if m and m.group(2) == self.w16[0]:
                v = self.w16[1]
                if m.group(1) == 'xor':
                    self.k = (self.k & 0xFFFF0000) | ((self.k ^ v) & 0xFFFF)
                else:
                    self.k = (self.k & 0xFFFF0000) | \
                        ((self.k + (v if m.group(1) == 'add' else -v)) & 0xFFFF)
                return True
        return False

    def _boru8(self, mn, ops):
        """izlenen b8/yazmacı üzerinde 8/16-bit işlem uygula; ilgisizse False."""
        t = f'{mn} {ops}'
        # 8-bit
        if self.b8 and self.b8[1] is not None:
            rg, v = self.b8
            m = re.match(r'^(xor|add|sub|and|or|shl|shr|sar) ' + rg +
                         r', (0x[0-9a-f]+|\d+)$', t)
            if m:
                iv = int(m.group(2), 0) & 0xFF
                op = m.group(1)
                v = {'xor': v ^ iv, 'add': (v + iv) & 0xFF, 'sub': (v - iv) & 0xFF,
                     'and': v & iv, 'or': v | iv,
                     'shl': (v << (iv & 7)) & 0xFF, 'shr': v >> (iv & 7),
                     'sar': (v >> (iv & 7)) | (0x80 if v & 0x80 else 0)}[op]
                self.b8 = (rg, v)
                return True
            m = re.match(r'^(xor|add|sub) ' + rg + r', (b[lh])$', t)
            if m:
                kv = (self.k & 0xFF) if m.group(2) == 'bl' else ((self.k >> 8) & 0xFF)
                op = m.group(1)
                v = {'xor': v ^ kv, 'add': (v + kv) & 0xFF, 'sub': (v - kv) & 0xFF}[op]
                self.b8 = (rg, v)
                return True
            m = re.match(r'^(rol|ror) ' + rg + r', (0x[0-9a-f]+|\d+)$', t)
            if m:
                for _ in range(int(m.group(2), 0) & 7):
                    v = ((v << 1) | (v >> 7)) & 0xFF if m.group(1) == 'rol' \
                        else ((v >> 1) | (v << 7)) & 0xFF
                self.b8 = (rg, v)
                return True
            if t == f'not {rg}':
                self.b8 = (rg, (~v) & 0xFF)
                return True
            if t == f'neg {rg}':
                self.b8 = (rg, (-v) & 0xFF)
                return True
            if t == f'inc {rg}':
                self.b8 = (rg, (v + 1) & 0xFF)
                return True
            if t == f'dec {rg}':
                self.b8 = (rg, (v - 1) & 0xFF)
                return True
            m = re.match(r'^mov ' + rg + r', (0x[0-9a-f]+|\d+)$', t)
            if m:
                self.b8 = (rg, int(m.group(1), 0) & 0xFF)
                return True
        # 16-bit
        if self.w16 and self.w16[1] is not None:
            rg, v = self.w16
            m = re.match(r'^(xor|add|sub) ' + rg + r', (0x[0-9a-f]+|\d+)$', t)
            if m:
                iv = int(m.group(2), 0) & 0xFFFF
                self.w16 = (rg, {'xor': v ^ iv, 'add': (v + iv) & 0xFFFF,
                                 'sub': (v - iv) & 0xFFFF}[m.group(1)])
                return True
            m = re.match(r'^(rol|ror) ' + rg + r', (0x[0-9a-f]+|\d+)$', t)
            if m:
                for _ in range(int(m.group(2), 0) & 15):
                    v = ((v << 1) | (v >> 15)) & 0xFFFF if m.group(1) == 'rol' \
                        else ((v >> 1) | (v << 15)) & 0xFFFF
                self.w16 = (rg, v)
                return True
            if t == f'not {rg}':
                self.w16 = (rg, (~v) & 0xFFFF)
                return True
        return False

    SADECE_OKU = {'cmp', 'test', 'bt', 'bts', 'btr', 'btc', 'bsf', 'bsr',
                  'push', 'lahf', 'sahf', 'fst', 'fcom'}

    def _alt_gecersiz(self, mn, ops):
        """boru yazmacını (veya ebeveynini) YAZAN ilgisiz talimat → iz geçersiz.
        (cmp/test/bt* ilk operandı YAZMAZ — yalnız-oku kümesi hariç tutuldu.)"""
        if not ops or mn in self.SADECE_OKU:
            return False
        hedef = ops.split(', ')[0].strip()
        if not re.match(r'^[a-z]{2,3}$', hedef):
            return False
        if self.b8:
            rg = self.b8[0]
            if hedef == rg or hedef in self.EBEVEYN.get(rg, ()):
                self.b8 = None
                return True
        if self.w16:
            rg = self.w16[0]
            if hedef == rg or hedef in self.EBEVEYN.get(rg, ()):
                self.w16 = None
                return True
        return False

    def adim(self, maks_insn=2500):
        """pc'den bir sonraki dispatch'e kadar yürür; (tip, değer) döndürür."""
        va = self.pc
        gorulen = Counter()
        bekleyen = None
        ziplama = 0
        aktif_site, stream_val = None, None
        bekleyen_delta = None
        for _ in range(maks_insn):
            ins = insn_ala(va)
            if not ins:
                return ('hata', f'insn-yok 0x{va:08x}')
            mn, ops, boy = ins
            nxt = va + boy
            gorulen[va] += 1
            if gorulen[va] > 6:
                return ('hata', f'döngü 0x{va:08x}')
            t = f'{mn} {ops}'
            # --- baytkod: bayt/kelime akış okuma ---
            if self._akis_yukle(mn, ops):
                va = nxt
                continue
            # --- site yüklemesi (dword) ---
            m = YUKLE_RE.match(t)
            if m:
                anahtar = (va, m.group(1), m.group(2))
                st = site_idx.get(anahtar)
                self.bekleyen.pop(m.group(1), None)
                if st:
                    aktif_site = st
                    stream_val = None
                    p = self._akis_ptr(st['kaynak'])
                    if st['son_yukleme'] == va and p is not None:
                        stream_val = self._oku(p, 4)
                        self.yukler[m.group(1)] = stream_val
                    va = nxt
                    continue
                else:
                    # site-dışı dword yüklemesi → bekleyen boru (mutasyon adayı)
                    p = self._akis_ptr(m.group(2))
                    if p is not None:
                        self.yukler[m.group(1)] = self._oku(p, 4)
                    self.bekleyen[m.group(1)] = {'kaynak': m.group(2), 'akis': p, 'boru': []}
                    va = nxt
                    continue
            # --- aktif site zinciri: xor ebx,R / add ebp,R ---
            if aktif_site:
                if va == aktif_site['xor_eip']:
                    if stream_val is None:
                        p = self._akis_ptr(aktif_site['kaynak'])
                        if p is None or self._oku(p, 4) is None:
                            return ('istisna-akis', f'akış izlenemedi {aktif_site["anahtar"]}')
                        stream_val = self._oku(p, 4)
                    d = coz_ve_uygula((stream_val ^ self.k) & M32, aktif_site['boru'])
                    if d is None:
                        return ('istisna-rotcl', f'site {aktif_site["anahtar"]}')
                    bekleyen_delta = d
                    self.k = (self.k ^ d) & M32
                    self.bekleyen.pop(aktif_site['R'], None)
                    va = nxt
                    continue
                if mn == 'add' and ops == f"ebp, {aktif_site['R']}" and bekleyen_delta is not None:
                    if self.ebp is not None:
                        self.ebp = (self.ebp + bekleyen_delta) & M32
                    bekleyen_delta = None
                    aktif_site = None
                    va = nxt
                    continue
            # --- genel anahtar evrimi (mutasyon-only site): xor ebx, R ---
            if mn == 'xor' and re.match(r'^ebx, e(?:ax|cx|dx|si|di)$', ops):
                Rg = ops.split(', ')[1]
                bk = self.bekleyen.get(Rg)
                if bk is not None and bk['akis'] is not None and not bk.get('bitti'):
                    d = coz_ve_uygula((self._oku(bk['akis'], 4) ^ self.k) & M32,
                                      tuple(bk['boru']))
                    if d is not None and not bk.get('bitti'):
                        self.k = (self.k ^ d) & M32
                        bk['son_deger'] = d
                        bk['bitti'] = True
                        self.istisna.append((hex(va), f'mutasyon-evrimi {Rg} δ={hex(d)}'))
                    va = nxt
                    continue
            # --- boru operasyonu yakalama (bekleyen R için) ---
            if self.bekleyen:
                for Rg in list(self.bekleyen):
                    if self.bekleyen[Rg].get('bitti'):
                        continue
                    o = OP_AYRISTIR(mn, ops, Rg)
                    if o:
                        self.bekleyen[Rg]['boru'].append(o)
                        va = nxt
                        break
                else:
                    pass
            # --- terminal ---
            if mn == 'jmp' and ops == 'ebp':
                if self.ebp is None:
                    return ('istisna-ebp', 'iniş: EBP bilinmiyor (stack/ezildi)')
                self.pc = self.ebp
                return ('dispatch', self.ebp)
            if mn == 'push' and ops == 'ebp':
                i2 = insn_ala(nxt)
                if i2 and i2[0] == 'ret':
                    if self.ebp is None:
                        return ('istisna-ebp', 'iniş: EBP bilinmiyor (stack/ezildi)')
                    self.pc = self.ebp
                    return ('dispatch', self.ebp)
            # --- EBX yazma izleme (anahtar değişimi — köprü k:=esi) ---
            if mn == 'mov' and ops.startswith('ebx, '):
                arg = ops[5:].strip()
                if arg == 'esi':
                    self.k = self.esi
                    self.istisna.append((hex(va), f'mov ebx,esi → k:={hex(self.esi) if self.esi is not None else "?"} (KÖPRÜ)'))
                elif arg == 'edi':
                    self.k = self.edi
                    self.istisna.append((hex(va), 'mov ebx,edi → k:=edi (KÖPRÜ)'))
                elif arg in ('eax', 'ecx', 'edx', 'esi', 'edi'):
                    self.k = self.yukler.get(arg)
                elif IMM_RE.match(arg):
                    self.k = int(arg, 0) & M32
                else:
                    self.k = None
                va = nxt
                continue
            if mn in ('xchg', 'pop') and 'ebx' in ops.split(', ')[0]:
                self.k = None
                va = nxt
                continue
            # --- akışa geri-yazma: mov [esi|edi], reg (overlay) ---
            m = re.match(r'^mov (?:dword|word|byte) ptr \[(esi|edi)\], '
                         r'(e(?:ax|bx|cx|dx|si|di)|b[lh]|a[lh]|c[lh]|d[lh])$', t)
            if m:
                p = self._akis_ptr(m.group(1))
                if p is not None:
                    boyut = 4 if m.group(2).startswith('e') else (2 if len(m.group(2)) == 2 else 1)
                    deger = None
                    if m.group(2) == 'ebx':
                        deger = self.k
                    elif self.b8 and m.group(2) == self.b8[0]:
                        deger = self.b8[1]
                    elif self.bekleyen.get(m.group(2), {}).get('son_deger') is not None:
                        deger = self.bekleyen[m.group(2)]['son_deger']
                    if deger is not None:
                        self.overlay[p] = deger
                va = nxt
                continue
            # --- alt-yazmaç aritmetiği (anahtar evrimi dahil) ---
            if self._anahtar_evrim(mn, ops):
                va = nxt
                continue
            if self._boru8(mn, ops):
                va = nxt
                continue
            if self._alt_gecersiz(mn, ops):
                va = nxt
                continue
            # --- EBP yazımları ---
            if mn in ('add', 'sub') and ops.startswith('ebp, '):
                arg = ops[5:].strip()
                if IMM_RE.match(arg) and self.ebp is not None:
                    v = int(arg, 0) * (1 if mn == 'add' else -1)
                    self.ebp = (self.ebp + v) & M32
                elif not IMM_RE.match(arg):
                    if aktif_site is None or ops != f"ebp, {aktif_site['R']}":
                        self.ebp = None      # add ebp,REG (site dışı) — dinamik
                va = nxt
                continue
            if mn in ('inc', 'dec') and ops == 'ebp' and self.ebp is not None:
                self.ebp = (self.ebp + (1 if mn == 'inc' else -1)) & M32
                va = nxt
                continue
            if mn == 'mov' and ops.startswith('ebp, '):
                arg = ops[5:].strip()
                if arg == 'esp':
                    self.ebp = None
                    self.istisna.append((hex(va), 'mov ebp,esp'))
                elif IMM_RE.match(arg):
                    self.ebp = int(arg, 0) & M32
                    self.istisna.append((hex(va), f'mov ebp,{arg} (mutlak-çapa)'))
                else:
                    self.ebp = None
                va = nxt
                continue
            if mn == 'lea' and ops.startswith('ebp, '):
                m2 = LEA_EBP_ABS.match(ops)
                if m2:
                    self.ebp = int(m2.group(1), 16) & M32
                    self.istisna.append((hex(va), 'lea ebp,[imm] (mutlak-çapa)'))
                    va = nxt
                    continue
                m2 = LEA_EBP_REL.match(ops)
                if m2 and self.ebp is not None:
                    v = int(m2.group(2), 0) * (1 if m2.group(1) == '+' else -1)
                    self.ebp = (self.ebp + v) & M32
                    va = nxt
                    continue
                self.ebp = None
                va = nxt
                continue
            if mn == 'xchg' and 'ebp' in ops:
                self.ebp = None
                va = nxt
                continue
            if mn == 'pop' and ops == 'ebp':
                self.ebp = None
                va = nxt
                continue
            # --- ESI/EDI izleme ---
            self._esi_izle(mn, ops)
            self._edi_izle(mn, ops)
            if mn == 'push' and ops in REGS:
                self.yigin.append(ops)
                va = nxt
                continue
            if mn == 'pop' and ops in REGS:
                if ops in self.yigin:
                    self.yigin.remove(ops)
                va = nxt
                continue
            # --- dallanmalar ---
            if mn == 'jmp':
                if not JMP_RE.match(ops):
                    return ('hata', f'jmp {ops} 0x{va:08x}')
                va = int(ops, 16)
                if not (R1_LO <= va < R1_HI):
                    return ('hata', f'jmp-dışarı 0x{va:08x}')
                ziplama += 1
                if ziplama > 400:
                    return ('hata', 'ziplama limiti')
                continue
            if mn in ('ret', 'retf', 'iret', 'hlt', 'int3', 'ud2'):
                return ('hata', f'{mn} 0x{va:08x}')
            if mn.startswith('j'):
                if bekleyen and JMP_RE.match(ops):
                    tur = bekleyen
                    alinir = mn in ('ja', 'jae', 'jg', 'jge', 'jnbe', 'jnb')
                    alinmaz = mn in ('jb', 'jbe', 'jl', 'jle', 'jnae', 'jna')
                    if tur == 'above' and alinir:
                        va = int(ops, 16)
                        ziplama += 1
                        bekleyen = None
                        continue
                    if tur == 'below' and alinmaz:
                        bekleyen = None
                        va = nxt
                        continue
                va = nxt
                bekleyen = None
                continue
            # --- sınıf izleme (jcc kararlanabilirliği) ---
            if mn == 'mov' and ops.endswith(', esp') and ops.count(', ') == 1:
                hedef = ops.split(', ')[0]
                if hedef in ('eax', 'ebx', 'ecx', 'edx'):
                    self.reg_sinif[hedef] = 'stackish'
                va = nxt
                continue
            if mn == 'lea':
                m2 = LEA_ESP_RE.match(ops)
                if m2 and m2.group(1) in ('eax', 'ebx', 'ecx', 'edx'):
                    self.reg_sinif[m2.group(1)] = 'stackish'
                va = nxt
                continue
            if mn == 'cmp':
                bekleyen = None
                parca = [p.strip() for p in ops.split(', ')]
                if len(parca) == 2:
                    s0 = self.reg_sinif.get(parca[0], '?')
                    s1 = self.reg_sinif.get(parca[1], '?')
                    if 'stream' in (s0, s1) and 'stackish' in (s0, s1):
                        bekleyen = 'above' if s0 == 'stream' else 'below'
                va = nxt
                continue
            if mn == 'test':
                bekleyen = None
                va = nxt
                continue
            if mn in ('and', 'or', 'xor', 'add', 'sub', 'adc', 'sbb') and ops.count(', ') == 1:
                bekleyen = None
                parca = [p.strip() for p in ops.split(', ')]
                if len(parca) == 2 and parca[0] == parca[1] and mn == 'xor':
                    self.reg_sinif[parca[0]] = 'sifir'
                elif len(parca) == 2 and parca[0] in ('eax', 'ebx', 'ecx', 'edx'):
                    if parca[1] in self.reg_sinif:
                        self.reg_sinif[parca[0]] = self.reg_sinif[parca[1]]
                    else:
                        self.reg_sinif.pop(parca[0], None)
                va = nxt
                continue
            if mn == 'mov' and ops.count(', ') == 1:
                parca = [p.strip() for p in ops.split(', ')]
                if len(parca) == 2 and parca[0] in ('eax', 'ebx', 'ecx', 'edx'):
                    if parca[1] in self.reg_sinif:
                        self.reg_sinif[parca[0]] = self.reg_sinif[parca[1]]
                    else:
                        self.reg_sinif.pop(parca[0], None)
                va = nxt
                continue
            if mn.startswith('rep') or mn in ('movsb', 'movsd', 'lodsb', 'stosd'):
                self.esi = None
                va = nxt
                continue
            va = nxt
        return ('hata', 'adım limiti')



# ---------- 2) saf yürüyüş + doğrulama ----------
R('')
R('2) SAF YÜRÜYÜŞ (motor\'suz) — ring olaylarıyla adım adım karşılaştırma:')
vm = SafVM(ebp0, k0, esi0, None, edi=edi0)
# yürüyüş çapa olayın KENDİ yüklemesinden başlar: ilk adim() olayı işler
# (k ^= δ, EBP += δ, kuyruk → iniş) — böylece durum çapadan saf türetilir
vm.pc = olaylar[ci]['load_eip']
istat = Counter()
kayitlar = []
sapma = []
n_ring = len(olaylar)
ri = ci                                   # ilk karşılaştırılan: çapanın kendisi
ADIM_SINIRI = 3000
adim = 0
while adim < ADIM_SINIRI and ri < n_ring:
    adim += 1
    sonuc = vm.adim()
    if sonuc[0] in ('istisna-akis', 'istisna-ebp', 'istisna-rotcl'):
        # KÖPRÜ/YAPISAL İSTİSNA: durumu gözlemden yeniden hizala, saf yürüyüş sürer
        bekl = olaylar[ri]
        esi_r = esi_yuklemede(bekl['load_insn'])
        krec = kl_once(bekl['keymix_insn'])
        erec = kl_tam(bekl['xor_insn'])
        if esi_r is None and krec is None:
            istat['kopru-resync-basarisiz'] += 1
            sapma.append((adim, ri, sonuc))
            break
        if esi_r is not None:
            vm.esi = esi_r
        if krec is not None:
            vm.k = krec[2]
        if erec is not None:
            vm.ebp = erec[4]
        vm.pc = bekl['load_eip']
        vm.bekleyen.clear()
        istat['kopru-resync'] += 1
        sapma.append((adim, ri, ('KÖPRÜ-RESYNC',
                                 f"esi←{'0x%08x' % esi_r if esi_r else '?'} "
                                 f"k←{'0x%08x' % krec[2] if krec else '?'}",
                                 f"site 0x{bekl['load_eip']:08x}")))
        continue
    if sonuc[0] != 'dispatch':
        istat[sonuc[0]] += 1
        sapma.append((adim, ri, sonuc))
        break
    iniş = sonuc[1]
    bekl = olaylar[ri]
    eslesti = (bekl['iniş'] == iniş)
    if eslesti:
        istat['iniş-birebir'] += 1
        kayitlar.append({'adim': adim, 'iniş': hex(iniş),
                         'ring_insn': bekl['xor_insn'],
                         'site': f"0x{bekl['load_eip']:08x}|{bekl['R']}|{bekl['kaynak']}"})
        ri += 1
    else:
        istat['iniş-farklı'] += 1
        sapma.append((adim, ri, ('iniş-farklı', f'saf=0x{iniş:08x}',
                                 f"ring=0x{(bekl['iniş'] or 0):08x}",
                                 f"site=0x{bekl['load_eip']:08x}")))
        # yeniden hizala: saf VM'i ring'in gözleminiyle eşitle
        vm.pc = bekl['iniş']
        erec = kl_tam(bekl['xor_insn'])
        if erec is not None:
            vm.ebp = erec[4]
        esi_r = esi_yuklemede(bekl['load_insn'])
        if esi_r is not None:
            vm.esi = esi_r
        istat['yeniden-hizalama'] += 1
        ri += 1
    if adim % 250 == 0:
        R(f'   ... {adim} adım · iniş-birebir {istat["iniş-birebir"]} · '
          f'farklı {istat["iniş-farklı"]}')
R(f'   DURUM: {adim} saf adım · istatistik: {dict(istat)}')
# seri (streak) metriği: gözlem-yardımsız ardışık eşleşme uzunlukları
seriler, cur_seri = [], 0
for a in range(1, adim + 1):
    if any(s[0] == a and s[2][0] == 'KÖPRÜ-RESYNC' for s in sapma):
        if cur_seri:
            seriler.append(cur_seri)
        cur_seri = 0
        continue
    # adım a eşleşti mi? kayitlarda var mı — basitçe: sapma listesinde iniş-farklı varsa kesilmiş say
    if any(s[0] == a for s in sapma):
        if cur_seri:
            seriler.append(cur_seri)
        cur_seri = 0
    else:
        cur_seri += 1
if cur_seri:
    seriler.append(cur_seri)
R(f'   GÖZLEM-YARDIMISIZ SERİLER (köprü-resync ve sapmalar arası): {seriler}')
R(f'   en uzun seri: {max(seriler) if seriler else 0} · toplam seri-olayı: {sum(seriler)}')
for s in sapma[:12]:
    R(f'     sapma: {s}')
R(f'   istisna (EBP yazımı) sayısı: {len(vm.istisna)} · ilk 8: {vm.istisna[:8]}')

# k doğrulaması: hizalanan adımlarda saf k ile keylog k karşılaştır
k_esit, k_toplam = 0, 0
vm2 = SafVM(ebp0, k0, esi0, olaylar[ci]['load_eip'], edi=edi0)
ri2 = ci
for adim2 in range(adim):
    s2 = vm2.adim()
    if s2[0] != 'dispatch':
        break
    if ri2 >= n_ring:
        break
    bekl = olaylar[ri2]
    if bekl['iniş'] == s2[1]:
        krec = kl_tam(bekl['xor_insn'])
        if krec is not None:
            k_toplam += 1
            if vm2.k == krec[2]:
                k_esit += 1
        ri2 += 1
    else:
        vm2.pc = bekl['iniş']
        erec = kl_tam(bekl['xor_insn'])
        if erec is not None:
            vm2.ebp = erec[4]
            vm2.k = erec[2]                 # k de yeniden hizalanır (dürüst sayım)
        esi_r = esi_yuklemede(bekl['load_insn'])
        if esi_r is not None:
            vm2.esi = esi_r
        ri2 += 1
R(f'   k zinciri (yeniden-hizalamasız ardışık bölüm): {k_esit}/{k_toplam} '
  f'keylog-kapsamalı adda birebir')

SONUC = {
    'seriler': seriler,
    'en_uzun_seri': max(seriler) if seriler else 0,
    'canka': {'insn': o0['xor_insn'], 'site': f"0x{o0['load_eip']:08x}|{o0['R']}|{o0['kaynak']}",
              'k': hex(k0), 'ebp': hex(ebp0), 'esi': hex(esi0), 'ring_sira': ci},
    'saf_adim': adim, 'istatistik': dict(istat),
    'sapmalar': [[a, b, list(c)] for a, b, c in sapma[:30]],
    'istisnalar': [[a, b] for a, b in vm.istisna],
    'k_dogrulama': {'esit': k_esit, 'toplam': k_toplam},
    'ilk_50_adim': kayitlar[:50],
    'rapor': RAP}
json.dump(SONUC, open(f'{WORK}/v380/v390_vip_zinciri.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v390_vip_zinciri.json')
