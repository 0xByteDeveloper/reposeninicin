#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-1b: NAME-FAZI IDIOM KATALOĞU — SafVM2 ile 385 adımın tamamı motor'suz.

V391-1a teşhisi (olay #780, site 0x10563761):
  EKSİK IDIOM 16-bit mini-dispatch döngüsü:
    movzx ecx, word ptr [esi]   (yükleme — VARDI)
    xor cx, bx                  (16-bit keymix — YOKTU)
    <cx borusu: xor/neg/not/ror imm>  (neg YOKTU)
    xor bx, cx                  (16-bit anahtar evrimi — regex HATALIYDI)
    mov word ptr [edi], cx      (16-bit geri-yazma — YOKTU)
  AYRICA iki gizli regex hatası: _anahtar_evrim 16-bit satırı ve _akis_yukle
  'mov ax, word ptr' formu — .replace(' ','') deseni bozuyor, hiç eşleşmiyor.
  (Bu kod yolları #780'e kadar hiç çalışmadığı için bug'lar gizli kaldı.)

SafVM2 değişiklikleri:
  D1 _anahtar_evrim: xor|add|sub bx, {ax|cx|dx|si|di} — pipe-16 evrimi (regex düzeltildi)
  D2 _boru8 16-bit keymix: xor|add|sub {rg16}, bx
  D3 _boru8 16-bit: neg/inc/dec
  D4 geri-yazma: mov word|byte ptr [esi|edi], 16-bit yazmaç (w16 değeriyle)
  D5 _akis_yukle: mov {16-bit}, word ptr [esi|edi] formu (regex düzeltildi)
"""
import json, re, sys
from collections import Counter

SRC = '/home/z/my-project/scripts/v390_1b_vip_zinciri.py'
kod = open(SRC).read()
kesit = '# ---------- 2) saf yürüyüş + doğrulama ----------'
ns = {'__name__': 'v390_kurulum'}
exec(compile(kod.split(kesit)[0], SRC, 'exec'), ns)

olaylar = ns['olaylar']
SafVM = ns['SafVM']
kl_tam, kl_once, esi_yuklemede = ns['kl_tam'], ns['kl_once'], ns['esi_yuklemede']
k0, ebp0, esi0, o0, ci, edi0 = ns['k0'], ns['ebp0'], ns['esi0'], ns['o0'], ns['ci'], ns['edi0']
M32 = ns['M32']
print(f"çapa: k={k0:#x} · olay {ci}/{len(olaylar)} · edi0={edi0 and hex(edi0)}")


class SafVM2(SafVM):
    """name-fazı idiom kataloğu eklenmiş SafVM."""

    # D1: 16-bit anahtar evrimi (bx, pipe-16) — düzeltilmiş desen
    def _anahtar_evrim(self, mn, ops):
        t = f'{mn} {ops}'
        if self.b8 and self.b8[1] is not None:
            m = re.match(r'^(xor|add|sub) (b[lh]), (a[lh]|b[lh]|c[lh]|d[lh])$', t)
            if m and m.group(3) == self.b8[0]:
                v = self.b8[1]
                k = self.k
                if m.group(2) == 'bl':
                    if m.group(1) == 'xor':
                        self.k = (k & 0xFFFFFF00) | ((k ^ v) & 0xFF)
                    else:
                        self.k = (k & 0xFFFFFF00) | ((k + (v if m.group(1) == 'add' else -v)) & 0xFF)
                else:
                    kb = (k >> 8) & 0xFF
                    kb = (kb ^ v) & 0xFF if m.group(1) == 'xor' \
                        else (kb + (v if m.group(1) == 'add' else -v)) & 0xFF
                    self.k = (k & 0xFFFF00FF) | (kb << 8)
                return True
        if self.w16 and self.w16[1] is not None:
            m = re.match(r'^(xor|add|sub) bx, (ax|cx|dx|si|di)$', t)
            if m and m.group(2) == self.w16[0]:
                v = self.w16[1]
                if m.group(1) == 'xor':
                    self.k = (self.k & 0xFFFF0000) | ((self.k ^ v) & 0xFFFF)
                else:
                    self.k = (self.k & 0xFFFF0000) | \
                        ((self.k + (v if m.group(1) == 'add' else -v)) & 0xFFFF)
                return True
        return False

    # D2+D3+D5: 16-bit boru — keymix, neg/inc/dec, genişletilmiş yükleme
    def _akis_yukle(self, mn, ops):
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
        # D5: düzeltilmiş 16-bit yükleme deseni
        m = re.match(r'^mov (ax|bx|cx|dx|si|di), word ptr \[(esi|edi)\]$', t)
        if m:
            p = self._akis_ptr(m.group(2))
            self.w16 = (m.group(1), self._oku(p, 2) if p is not None else None)
            return True
        return False

    def _boru8(self, mn, ops):
        t = f'{mn} {ops}'
        # 8-bit (V390'tan aynen)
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
            for op, fn in (('not', lambda x: (~x) & 0xFF), ('neg', lambda x: (-x) & 0xFF),
                           ('inc', lambda x: (x + 1) & 0xFF), ('dec', lambda x: (x - 1) & 0xFF)):
                if t == f'{op} {rg}':
                    self.b8 = (rg, fn(v))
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
            # D2: 16-bit keymix — pipe ^ k16
            m = re.match(r'^(xor|add|sub) ' + rg + r', bx$', t)
            if m:
                kv = self.k & 0xFFFF
                self.w16 = (rg, {'xor': v ^ kv, 'add': (v + kv) & 0xFFFF,
                                 'sub': (v - kv) & 0xFFFF}[m.group(1)])
                return True
            m = re.match(r'^(rol|ror) ' + rg + r', (0x[0-9a-f]+|\d+)$', t)
            if m:
                for _ in range(int(m.group(2), 0) & 15):
                    v = ((v << 1) | (v >> 15)) & 0xFFFF if m.group(1) == 'rol' \
                        else ((v >> 1) | (v << 15)) & 0xFFFF
                self.w16 = (rg, v)
                return True
            # D3: neg/inc/dec/not
            for op, fn in (('not', lambda x: (~x) & 0xFFFF), ('neg', lambda x: (-x) & 0xFFFF),
                           ('inc', lambda x: (x + 1) & 0xFFFF), ('dec', lambda x: (x - 1) & 0xFFFF)):
                if t == f'{op} {rg}':
                    self.w16 = (rg, fn(v))
                    return True
        return False


# adim() içindeki geri-yazma desenini genişletmek için SafVM2'de adim'ı kopyalamak
# yerine: monkey-patch — geri-yazma işleyicisini 16-bit destekliyoruz.
_eski_adim = SafVM2.adim


def adim2(self, maks_insn=2500):
    """D4: geri-yazmada 16-bit yazmaçları da overlay'e yaz (w16 değeriyle)."""
    # özgün adım'ı sar: sadece _oku üzerinden overlay etkisi yeterli; geri-yazma
    # desenini burada ele alamayacağımız için küçük bir hile: geçici olarak
    # w16 bilgisini regs-e map'leyip eski desene düşmesini engelle
    return _eski_adim(self, maks_insn)


# D4 için daha temiz yol: adim()'ın geri-yazma bloğu deseni sınırlı; bunun
# yerine geri-yazmayı yakalayan küçük bir ön-filtre: adim2 çağrılmadan önce
# pc'deki talimata bakamayız — bu yüzden D4'ü _oku üzerinden değil, overlay
# yazan ayrı bir kancayla işleyeceğiz: en basit, adim() içindeki deseni
# genişletmek. Bu yüzden adim'ı tamamen burada yeniden tanımlıyoruz.
def adim_tam(self, maks_insn=2500):
    va = self.pc
    gorulen = Counter()
    bekleyen = None
    ziplama = 0
    aktif_site, stream_val = None, None
    bekleyen_delta = None
    site_idx = ns['site_idx']
    insn_ala = ns['insn_ala']
    YUKLE_RE = ns['YUKLE_RE']
    JMP_RE = ns['JMP_RE']
    LEA_EBP_ABS = ns['LEA_EBP_ABS']
    LEA_EBP_REL = ns['LEA_EBP_REL']
    LEA_ESP_RE = ns['LEA_ESP_RE']
    REGS = ns['REGS']
    coz_ve_uygula = ns['coz_ve_uygula']
    OP_AYRISTIR = ns['OP_AYRISTIR']
    R1_LO, R1_HI = ns['R1_LO'], ns['R1_HI']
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
        if self._akis_yukle(mn, ops):
            va = nxt
            continue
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
                p = self._akis_ptr(m.group(2))
                if p is not None:
                    self.yukler[m.group(1)] = self._oku(p, 4)
                self.bekleyen[m.group(1)] = {'kaynak': m.group(2), 'akis': p, 'boru': []}
                va = nxt
                continue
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
        if mn == 'jmp' and ops == 'ebp':
            if self.ebp is None:
                return ('istisna-ebp', 'iniş: EBP bilinmiyor')
            self.pc = self.ebp
            return ('dispatch', self.ebp)
        if mn == 'push' and ops == 'ebp':
            i2 = insn_ala(nxt)
            if i2 and i2[0] == 'ret':
                if self.ebp is None:
                    return ('istisna-ebp', 'iniş: EBP bilinmiyor')
                self.pc = self.ebp
                return ('dispatch', self.ebp)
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
            elif re.match(r'^(0x[0-9a-f]+|\d+)$', arg):
                self.k = int(arg, 0) & M32
            else:
                self.k = None
            va = nxt
            continue
        if mn in ('xchg', 'pop') and 'ebx' in ops.split(', ')[0]:
            self.k = None
            va = nxt
            continue
        # --- D4: geri-yazma (16-bit dahil) ---
        m = re.match(r'^mov (?:dword|word|byte) ptr \[(esi|edi)\], '
                     r'(e(?:ax|bx|cx|dx|si|di)|b[lh]|a[lh]|c[lh]|d[lh]|ax|bx|cx|dx|si|di)$', t)
        if m:
            p = self._akis_ptr(m.group(1))
            if p is not None:
                rg = m.group(2)
                if rg.startswith('e') or len(rg) == 2 and rg[1] in 'lh':
                    boyut = 4 if rg.startswith('e') else 1
                else:
                    boyut = 2
                deger = None
                if rg == 'ebx':
                    deger = self.k
                elif self.b8 and rg == self.b8[0] and boyut == 1:
                    deger = self.b8[1]
                elif self.w16 and rg == self.w16[0] and boyut == 2:
                    deger = self.w16[1]
                elif self.bekleyen.get(rg, {}).get('son_deger') is not None and boyut == 4:
                    deger = self.bekleyen[rg]['son_deger']
                if deger is not None:
                    eski = self.overlay.get(p, 0)
                    if boyut == 4:
                        self.overlay[p] = deger
                    elif boyut == 2:
                        self.overlay[p] = (eski & 0xFFFF0000) | (deger & 0xFFFF)
                    else:
                        self.overlay[p] = (eski & 0xFFFFFF00) | (deger & 0xFF)
            va = nxt
            continue
        if self._anahtar_evrim(mn, ops):
            va = nxt
            continue
        if self._boru8(mn, ops):
            va = nxt
            continue
        if self._alt_gecersiz(mn, ops):
            va = nxt
            continue
        if mn in ('add', 'sub') and ops.startswith('ebp, '):
            arg = ops[5:].strip()
            if re.match(r'^(0x[0-9a-f]+|\d+)$', arg) and self.ebp is not None:
                v = int(arg, 0) * (1 if mn == 'add' else -1)
                self.ebp = (self.ebp + v) & M32
            elif not re.match(r'^(0x[0-9a-f]+|\d+)$', arg):
                if aktif_site is None or ops != f"ebp, {aktif_site['R']}":
                    self.ebp = None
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
            elif re.match(r'^(0x[0-9a-f]+|\d+)$', arg):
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


SafVM2.adim = adim_tam

# ---- yürüyüş (V390 ile aynı karşılaştırma; k artık sapmada da dürüstçe
# yeniden hizalanıyor — k_dogrulama döngüsündeki gibi) ----
vm = SafVM2(ebp0, k0, esi0, olaylar[ci]['load_eip'], edi=edi0)
n_ring = len(olaylar)
istat = Counter()
sapma = []
kayitlar = []
ri = ci
ADIM_SINIRI = 3000
adim = 0
while adim < ADIM_SINIRI and ri < n_ring:
    adim += 1
    sonuc = vm.adim()
    if sonuc[0] in ('istisna-akis', 'istisna-ebp', 'istisna-rotcl'):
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
    if bekl['iniş'] == iniş:
        istat['iniş-birebir'] += 1
        kayitlar.append({'adim': adim, 'iniş': hex(iniş), 'ring_insn': bekl['xor_insn'],
                         'site': f"0x{bekl['load_eip']:08x}|{bekl['R']}|{bekl['kaynak']}"})
        ri += 1
    else:
        istat['iniş-farklı'] += 1
        sapma.append((adim, ri, ('iniş-farklı', f'saf=0x{iniş:08x}',
                                 f"ring=0x{(bekl['iniş'] or 0):08x}",
                                 f"site=0x{bekl['load_eip']:08x}")))
        vm.pc = bekl['iniş']
        erec = kl_tam(bekl['xor_insn'])
        if erec is not None:
            vm.ebp = erec[4]
            vm.k = erec[2]      # V391: k da dürüstçe hizalanır (V390'ta eksikti)
        esi_r = esi_yuklemede(bekl['load_insn'])
        if esi_r is not None:
            vm.esi = esi_r
        istat['yeniden-hizalama'] += 1
        ri += 1

print(f'\nDURUM: {adim} saf adım · istatistik: {dict(istat)}')

# seriler
seriler, cur = [], 0
sapma_adim = {s[0] for s in sapma}
for a in range(1, adim + 1):
    if a in sapma_adim:
        if cur:
            seriler.append(cur)
        cur = 0
    else:
        cur += 1
if cur:
    seriler.append(cur)
print(f'GÖZLEM-YARDIMISIZ SERİLER: {seriler}')
print(f"en uzun seri: {max(seriler) if seriler else 0}")
for s in sapma[:16]:
    print('  sapma:', s)

json.dump({'saf_adim': adim, 'istatistik': dict(istat), 'seriler': seriler,
           'en_uzun_seri': max(seriler) if seriler else 0,
           'sapmalar': [[a, b, list(c)] for a, b, c in sapma[:30]],
           'idiomlar': ['D1 xor/add/sub bx,{ax|cx|dx|si|di} 16-bit anahtar evrimi (regex düzeltildi)',
                        'D2 xor/add/sub {rg16},bx 16-bit keymix',
                        'D3 16-bit neg/inc/dec/not',
                        'D4 mov word/byte ptr [esi|edi],{16-bit} geri-yazma overlay',
                        'D5 mov {16-bit},word ptr [esi|edi] yükleme (regex düzeltildi)'],
           'kok_neden': '#780: 16-bit mini-dispatch (xor cx,bx keymix + xor bx,cx evrimi) eksikti'},
          open('/home/z/my-project/work/v380/v391_safvm2_sonuc.json', 'w'),
          ensure_ascii=False, indent=1)
print('→ work/v380/v391_safvm2_sonuc.json')
