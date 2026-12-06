#!/usr/bin/env python3
"""V380 MOTOR: SAF-PYTHON YÜRÜYÜŞ (ring'siz devirt — son katman).
Girdi: UNPACKED imaj (statik) + IV (EBP, EBX, ESI, EDI, ESP @ yürüyüş girişi)
Çıktı: tam yürüyüş olay akışı (yazar EIP, yeni EBX, ESI, EBP, insn#) + bellek okuma akışı
Doğrulama: v378b keylog (579 kayıt) + v378a kdf_reads (EDI/ESI akış adresleri)
Yöntem: capstone ile imajdan anlık disasm → tam x86 değerlendirici (bayraklı) → dispatch takibi.
"""
import capstone, json, struct, re, sys
from collections import Counter

WORK = '/home/z/my-project/work'
BASE = 0x10000000
M32 = 0xFFFFFFFF

# ---------- imaj ----------
img = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
e = struct.unpack('<I', img[0x3C:0x40])[0]
nsec = struct.unpack('<H', img[e+6:e+8])[0]; opts = struct.unpack('<H', img[e+20:e+22])[0]
so = e + 24 + opts
SEC = []
for i in range(nsec):
    s = img[so+40*i:so+40*i+40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24]); SEC.append((va, vs, ra, rs))

def img_read(adres, n):
    rva = adres - BASE
    for va, vs, ra, rs in SEC:
        if va <= rva < va + max(vs, rs):
            d = rva - va
            if 0 <= d and d + n <= rs:
                return img[ra+d:ra+d+n]
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False

# ---------- CPU ----------
REG32 = ['eax', 'ecx', 'edx', 'ebx', 'esp', 'ebp', 'esi', 'edi']
SUBREG = {  # ad: (tam, shift, bit)
    'al': ('eax', 0, 8), 'ah': ('eax', 8, 8), 'ax': ('eax', 0, 16),
    'cl': ('ecx', 0, 8), 'ch': ('ecx', 8, 8), 'cx': ('ecx', 0, 16),
    'dl': ('edx', 0, 8), 'dh': ('edx', 8, 8), 'dx': ('edx', 0, 16),
    'bl': ('ebx', 0, 8), 'bh': ('ebx', 8, 8), 'bx': ('ebx', 0, 16),
    'spl': ('esp', 0, 8), 'sp': ('esp', 0, 16),
    'bpl': ('ebp', 0, 8), 'bp': ('ebp', 0, 16),
    'sil': ('esi', 0, 8), 'si': ('esi', 0, 16),
    'dil': ('edi', 0, 8), 'di': ('edi', 0, 16),
}

class CPU:
    def __init__(self):
        self.R = {r: 0 for r in REG32}
        self.cf = self.zf = self.sf = self.of = self.pf = self.af = 0
        self.mem = {}          # yazma hafızası (VM yığını + diğer)
        self.eip = 0
        self.insn = 0
        self.okuma_log = []    # (insn, addr, value, eip)
        self.yazar_log = []    # (insn, eip_yazar, yeni_ebx, esi, ebp) — kanca modeli
        self._kl_last = None
        self._kl_prev = None
        self.tsc = 0x1000
        self.df = 0            # V383: yön bayrağı (std/cld; string talimatlar için)

    def get(self, ad):
        if ad in self.R: return self.R[ad]
        tam, sh, n = SUBREG[ad]
        return (self.R[tam] >> sh) & ((1 << n) - 1)

    def set(self, ad, v):
        if ad in self.R: self.R[ad] = v & M32; return
        tam, sh, n = SUBREG[ad]
        mask = ((1 << n) - 1) << sh
        self.R[tam] = (self.R[tam] & ~mask & M32) | ((v & ((1 << n) - 1)) << sh)

    def mem_read(self, addr, n, eip):
        addr &= M32
        # önce yazma hafızası (bayt-bayt)
        if all((addr + i) in self.mem for i in range(n)):
            ham = bytes(self.mem[addr + i] for i in range(n))
        else:
            imaj = img_read(addr, n)
            if imaj is not None:
                ham = imaj
            else:
                ham = bytes(self.mem.get(addr + i, 0) for i in range(n))
        v = int.from_bytes(ham, 'little')
        self.okuma_log.append((self.insn, addr, v, eip))
        return v

    def mem_write(self, addr, n, v):
        addr &= M32
        for i in range(n):
            self.mem[addr + i] = (v >> (8 * i)) & 0xFF

    # ---- bayrak yardımcıları ----
    def _parity(self, v):
        v &= 0xFF
        p = 1
        while v:
            p ^= v & 1
            v >>= 1
        return p

    def _logik(self, sonuc, bits):
        m = (1 << bits) - 1
        sonuc &= m
        self.zf = 1 if sonuc == 0 else 0
        self.sf = 1 if sonuc & (1 << (bits - 1)) else 0
        self.of = 0
        self.pf = self._parity(sonuc)
        self.cf = 0
        self.af = 0   # V381: unicorn ölçümü — TEST/AND/OR/XOR AF'yi sıfırlar
        return sonuc

    def _arith(self, a, b, cin, bits, islem, sonuclu_cf=None):
        m = (1 << bits) - 1
        a &= m; b &= m
        if islem == 'add':
            ham = a + b + cin
            sonuc = ham & m
            self.cf = 1 if ham > m else 0
            self.of = 1 if (~(a ^ b) & (a ^ sonuc) & (1 << (bits - 1))) else 0
        else:  # sub
            ham = a - b - cin
            sonuc = ham & m
            self.cf = 1 if ham < 0 else 0
            self.of = 1 if ((a ^ b) & (a ^ sonuc) & (1 << (bits - 1))) else 0
        self.zf = 1 if sonuc == 0 else 0
        self.sf = 1 if sonuc & (1 << (bits - 1)) else 0
        self.pf = self._parity(sonuc)
        self.af = 1 if ((a ^ b ^ sonuc) & 0x10) else 0
        return sonuc

    # ---- koşul kodları ----
    def kosul(self, cc):
        if cc in ('e', 'z'): return self.zf
        if cc in ('ne', 'nz'): return 1 - self.zf
        if cc == 'a': return (1 - self.cf) & (1 - self.zf)
        if cc == 'ae': return 1 - self.cf
        if cc == 'b': return self.cf
        if cc == 'be': return self.cf | self.zf
        if cc == 'g': return (1 - self.zf) & (1 - (self.sf ^ self.of))
        if cc == 'ge': return 1 - (self.sf ^ self.of)
        if cc == 'l': return self.sf ^ self.of
        if cc == 'le': return self.zf | (self.sf ^ self.of)
        if cc == 's': return self.sf
        if cc == 'ns': return 1 - self.sf
        if cc == 'o': return self.of
        if cc == 'no': return 1 - self.of
        if cc == 'p': return self.pf
        if cc == 'np': return 1 - self.pf
        raise ValueError(f'bilinmeyen koşul {cc}')

# ---------- talimat çözümleme ----------
def adres_hesapla(ic, cpu):
    """'[esi+0x4]' iç ifadesi → adres değeri (okuma YAPMAZ)"""
    if ic.startswith('ptr['): ic = ic[4:]
    if ic.startswith('[') and ic.endswith(']'): ic = ic[1:-1]
    addr = 0
    for km in re.finditer(r'([+-]?)\s*([*\w]+)', ic):
        isaret = -1 if km.group(1) == '-' else 1
        token = km.group(2)
        # token: reg, reg*k, 0xhex, dec
        m2 = re.match(r'^(\w+)\*(\d+)$', token)
        if m2:
            reg, k = m2.group(1), int(m2.group(2))
            if reg in cpu.R: addr += isaret * k * cpu.R[reg]
            elif reg in SUBREG: addr += isaret * k * cpu.get(reg)
            else: raise ValueError(f'adres bilinmeyen reg {reg}')
        elif token in cpu.R:
            addr += isaret * cpu.R[token]
        elif token in SUBREG:
            addr += isaret * cpu.get(token)
        else:
            try:
                addr += isaret * int(token, 0)
            except ValueError:
                raise ValueError(f'adres token çözülemedi: {token}')
    return addr & M32

def parcala(insn):
    """capstone insn → (mnemonic, [operand stringleri])"""
    t = insn.op_str.replace(' ', '')
    return insn.mnemonic, (t.split(',') if t else [])

def bellek_operand(co, cpu, yazma_mi=False, boyut=4, eip=0):
    """'dwordptr[esi+0x4]' / 'byteptrss:[edx]' → (adres, boyut)"""
    co = re.sub(r'^(byte|word|dword|qword)?ptr(?:[cdefgs]s)?:', lambda m: (m.group(1) or '') + 'ptr', co)
    m = re.match(r'^(byte|word|dword|qword)?ptr\[(.+)\]$', co)
    if not m: return None, None
    boy, ic = m.group(1), m.group(2)
    n = {'byte': 1, 'word': 2, 'dword': 4, None: 4}[boy]
    return adres_hesapla(ic, cpu), n

def deger(co, cpu, eip=0, boyut=4):
    """operand → değer (register/sabit/bellek)"""
    if co in cpu.R: return cpu.R[co]
    if co in SUBREG: return cpu.get(co)
    m = re.match(r'^(byte|word|dword)?ptr\[', co)
    if m or co.endswith(']'):
        adr, n = bellek_operand(co, cpu, eip=eip)
        if adr is None: raise ValueError(f'bellek operand çözülemedi: {co}')
        return cpu.mem_read(adr, n, eip)
    if co.startswith('0x'): return int(co, 16) & M32
    try: return int(co) & M32
    except ValueError: raise ValueError(f'operand çözülemedi: {co}')

def boyut_bul(co):
    if co in SUBREG: return SUBREG[co][2]
    m = re.match(r'^(byte|word|dword)?ptr', co)
    # V383 düzeltmesi #10: ptr-operand boyutu BİT cinsinden (bayt değil!) —
    # kanıt: `cmp dword [ebp+8], ebx` @0x10559ddb post-handshake: bits=4 (4-bit
    # aritmetik!) → SF yanlış → jle alınmadı → akış #128,122,179'da saptı.
    # Register-operandlar 'return 32' ile doğruydu; bug yalnız bellek-operandlarda
    # (V382 #9 cmp bellek-operand desteğinden beri). C(-106) %100'u 4-bit maske
    # alt-indirgemesi aynı işaret verdiği için tesadüfen geçti.
    if m: return {'byte': 8, 'word': 16, 'dword': 32, None: 32}[m.group(1)]
    return 32

def yaz(ad, v, cpu):
    cpu.set(ad, v)

def hedefe_yaz(co, cpu, v, eip=0):
    """hedef operand (register VEYA bellek) → yaz"""
    if co in cpu.R or co in SUBREG:
        cpu.set(co, v)
    elif 'ptr' in co or co.endswith(']'):
        adr, n = bellek_operand(co, cpu)
        if adr is None: raise ValueError(f'hedef çözülemedi: {co}')
        cpu.mem_write(adr, n, v)
    else:
        raise ValueError(f'hedef türü bilinmiyor: {co}')

def bellek_yaz(co, cpu, v):
    adr, n = bellek_operand(co, cpu, yazma_mi=True)
    if adr is None: raise ValueError(f'yazma operandı çözülemedi: {co}')
    cpu.mem_write(adr, n, v)
# ---------- ana talimat çalıştırıcı ----------
def calistir(cpu, insn):
    """bir talimat çalıştır; True = devam, False = kontrol-aktarımı işlendi (eip güncel)"""
    mn, par = parcala(insn)
    eip = insn.address
    R = cpu.R
    try:
        if mn == 'mov':
            if (par[0].endswith(']') or 'ptr' in par[0]):
                # bellek-hedef: kaynak değer boyutu hedefin
                adr, n = bellek_operand(par[0], cpu)
                v = deger(par[1], cpu, eip)
                cpu.mem_write(adr, n, v)
            else:
                v = deger(par[1], cpu, eip)
                cpu.set(par[0], v)
        elif mn in ('movzx', 'movsx'):
            v = deger(par[1], cpu, eip)
            kaynak_bit = boyut_bul(par[1]) if par[1] in SUBREG else (8 if 'byte' in par[1] else 16 if 'word' in par[1] else 32)
            if mn == 'movsx':
                if v & (1 << (kaynak_bit - 1)): v -= (1 << kaynak_bit)
            cpu.set(par[0], v & M32)
        elif mn == 'lea':
            # 'lea reg, [ifade]' — adresi hesapla (okuma YAPMA)
            cpu.set(par[0], adres_hesapla(par[1], cpu))
        elif mn in ('xor', 'and', 'or', 'add', 'sub', 'adc', 'sbb'):
            bits = boyut_bul(par[0])
            a = cpu.get(par[0]) & ((1 << bits) - 1) if par[0] in SUBREG else R[par[0]]
            b = deger(par[1], cpu, eip) & ((1 << bits) - 1)
            if mn == 'xor': sonuc = cpu._logik(a ^ b, bits)
            elif mn == 'and': sonuc = cpu._logik(a & b, bits)
            elif mn == 'or': sonuc = cpu._logik(a | b, bits)
            elif mn == 'add': sonuc = cpu._arith(a, b, 0, bits, 'add')
            elif mn == 'adc': sonuc = cpu._arith(a, b, cpu.cf, bits, 'add')
            elif mn == 'sub': sonuc = cpu._arith(a, b, 0, bits, 'sub')
            else: sonuc = cpu._arith(a, b, cpu.cf, bits, 'sub')  # sbb
            cpu.set(par[0], sonuc) if par[0] in cpu.R or par[0] in SUBREG else hedefe_yaz(par[0], cpu, sonuc, eip)
        elif mn == 'cmp':
            # V382 düzeltmesi: par[0] bellek operandı olabilir ('wordptr[edi]', ax) —
            # deger() register+bellek+imm hepsini çözer (ilk karşılaşma @0x106e1f78)
            bits = boyut_bul(par[0])
            a = deger(par[0], cpu, eip) & ((1 << bits) - 1)
            b = deger(par[1], cpu, eip) & ((1 << bits) - 1)
            cpu._arith(a, b, 0, bits, 'sub')
        elif mn == 'test':
            bits = boyut_bul(par[0])
            a = deger(par[0], cpu, eip) & ((1 << bits) - 1)
            b = deger(par[1], cpu, eip) & ((1 << bits) - 1)
            cpu._logik(a & b, bits)
        elif mn == 'not':
            bits = boyut_bul(par[0])
            a = (cpu.get(par[0]) if par[0] in SUBREG else (R[par[0]] if par[0] in R else deger(par[0], cpu, eip))) & ((1 << bits) - 1)
            hedefe_yaz(par[0], cpu, (~a) & ((1 << bits) - 1), eip)
        elif mn == 'neg':
            bits = boyut_bul(par[0])
            a = (cpu.get(par[0]) if par[0] in SUBREG else (R[par[0]] if par[0] in R else deger(par[0], cpu, eip))) & ((1 << bits) - 1)
            hedefe_yaz(par[0], cpu, cpu._arith(0, a, 0, bits, 'sub'), eip)
        elif mn in ('inc', 'dec'):
            bits = boyut_bul(par[0])
            a = (cpu.get(par[0]) if par[0] in SUBREG else R[par[0]]) & ((1 << bits) - 1)
            # V418 düzeltmesi #8 (iz-pinli @#849.471): inc/dec CF'yi KORUR
            # (x86: OF/SF/ZF/AF/PF etkilenir, CF etkilenmez). Eski kod yanlışlıkla
            # OF'yi koruyup CF'yi _arith'den bırakıyordu → `inc ecx` sonrası
            # CF=0 yazılıyor, 4 talimat sonra `sbb ecx,imm` 1 sapsıyordu
            # (rol al,1 CF=1 → inc ecx → [sayı-0 rol/shr CF korur] → sbb:
            # iz 0xf4e3f607, motor 0xf4e3f608). OF artık _arith'den (doğru).
            onceki_cf = cpu.cf
            sonuc = cpu._arith(a, 1, 0, bits, 'add' if mn == 'inc' else 'sub')
            cpu.cf = onceki_cf  # inc/dec CF'yi KORUR
            cpu.set(par[0], sonuc)
        elif mn in ('rol', 'ror', 'rcl', 'rcr', 'shl', 'sal', 'shr', 'sar'):
            bits = boyut_bul(par[0])
            m = (1 << bits) - 1
            a = (cpu.get(par[0]) if par[0] in SUBREG else R[par[0]]) & m
            # V381R düzeltmesi: rotasyon/shift sayısı 32-bit modda 5-bit maskelenir
            # (unicorn 16/16 ölçüm: rcr bx,0x79 → efektif (0x79&0x1F)%17=8; eski &0xFF
            #  121%17=2 üretiyordu — kayıt 41,707 sapması @#128,029,181 `rcr bx,0x79`)
            sayi = (cpu.get('cl') if par[1] == 'cl' else deger(par[1], cpu, eip)) & 0x1F
            if mn in ('rol', 'ror', 'rcl', 'rcr'):
                g = sayi % bits if bits else 0
                g2 = 0
                if mn == 'rol':
                    sonuc = ((a << g) | (a >> (bits - g))) & m if g else a
                    # V417 düzeltmesi (T1 iz-pinli @#547,043): ROL CF yazar —
                    # son dışarı çıkan bit = kaynağın (bits-g). biti.
                    # V420 düzeltmesi #12 (unicorn tam tarama 8/16/32-bit ×
                    # sayı 0..31 + iz-pini #123,339): sayı≠0 iken efektif
                    # döndürme 0 olsa bile CF YAZILIR — genel formül:
                    # ROL CF = bit((w-c) mod w) · ROR CF = bit((c-1) mod w)
                    # (c≡0 mod w iken: ROL→bit0 · ROR→MSB). Eski kod sayı≠0 &
                    # efektif-0'da CF'yi koruyordu → #123,339 `ror al,cl`
                    # (al=0x0b, cl=0x38→c=24) CF=0 yazmalıydı, korudu →
                    # #123,341 `rcl eax,0xf0` CF=1 ile 0x000BFFF6 üretti, iz
                    # 0x000B7FD3 istiyordu.
                    if sayi: cpu.cf = (a >> ((bits - sayi) % bits)) & 1
                elif mn == 'ror':
                    sonuc = ((a >> g) | (a << (bits - g))) & m if g else a
                    # V417: ROR CF = kaynağın (g-1). biti
                    # V420 #12: genel formül bit((c-1) mod w) — c≡0 mod w'de
                    # MSB (iz-pini #123,339: c=24, 8-bit → CF=bit7=0 ✓)
                    if sayi: cpu.cf = (a >> ((sayi - 1) % bits)) & 1
                elif mn == 'rcl':
                    v = a | (cpu.cf << bits)
                    g2 = sayi % (bits + 1)
                    sonuc = ((v << g2) | (v >> (bits + 1 - g2))) & m if g2 else a
                    # V417 düzeltmesi (T1 iz-pinli @#552,484): RCL CF = v'nin
                    # (bits-g2). biti — eski (bits+1-g2) formülü 1 kayıyordu
                    # (rcl eax,0xdf: v=0xc, g2=31 → CF=bit1=0, eski bit2=1 ✗)
                    if g2: cpu.cf = (v >> (bits - g2)) & 1
                else:  # rcr
                    v = a | (cpu.cf << bits)
                    g2 = sayi % (bits + 1)
                    sonuc = ((v >> g2) | (v << (bits + 1 - g2))) & m if g2 else a
                    if g2: cpu.cf = (v >> (g2 - 1)) & 1
                if g or g2:
                    # V419 düzeltmesi #10 (unicorn 504/504 ölçüm + SING iz pini
                    # @#141.100.065→066): döndürme-OF semantiği TALİMAT BAZINDA
                    # (eski tek-formül: sonuc[MSB]^sonuc[MSB-1] — RCL/RCR/ROL
                    # için yanlıştı; yalnız ROR doğruydu):
                    #   ROL:     OF = sonuc[MSB] ^ CF_çıkış   (84/84)
                    #   ROR:     OF = sonuc[MSB] ^ sonuc[MSB-1] (84/84 — değişmedi)
                    #   RCL/RCR: OF = orig[MSB] ^ sonuc[MSB]  (432/432; sayı=1'de
                    #     Intel tanımıyla özdeş). İZ PİNİ: SING iz @#141.100.065
                    #     `rcr al,cl` (al=0xC1, cl=7, CF=0) → gerçek CPU OF=1
                    #     (sonraki `cmovl dx,sp` ALINDI); eski formül 0 veriyordu
                    #     → #141.100.066'da edx sapması.
                    if bits > 1:
                        if mn == 'rol':
                            cpu.of = ((sonuc >> (bits - 1)) & 1) ^ cpu.cf
                        elif mn == 'ror':
                            cpu.of = ((sonuc >> (bits - 1)) ^ (sonuc >> (bits - 2))) & 1
                        else:  # rcl / rcr
                            cpu.of = ((a >> (bits - 1)) ^ (sonuc >> (bits - 1))) & 1
                    else:
                        cpu.of = 0
            else:
                g = sayi & 31
                if g >= bits:
                    # sayı operand boyutunu aşıyor: sonuç 0 (veya sar'da işaret-dolgu)
                    if mn == 'sar':
                        isaret = (a >> (bits - 1)) & 1
                        sonuc = ((1 << bits) - 1) if isaret else 0
                        cpu.cf = isaret
                    else:
                        sonuc = 0
                        # V420 düzeltmesi #12b: sayı=genişlik'te SHL/SAL CF =
                        # kaynağın bit-0'ı (son dışarı çıkan bit: kaynak bit
                        # (w-k), k=w → bit0) — eski kod bit (w-1) yazıyordu.
                        # Kanıt: unicorn taraması (shl ax,16: 0x8000→CF=0,
                        # 0x0001→CF=1, 0xe1f0→CF=0, 0xB4B3→CF=1 — hepsi bit0 ✓)
                        # + iz-pini #161.892 `sal ax,cl` (ax=0xe1f0, cl=0xf0→
                        # sayı 16, bit0=0) → iz CF=0 (sonraki `rcl al,cl`
                        # al=0'da 0x40 üretirdi). SHR için bit (w-1) DOĞRU
                        # kalır (kaynak bit (k-1), k=w → bit w-1).
                        if g == bits:
                            cpu.cf = (a & 1) if mn in ('shl', 'sal') \
                                else (a >> (bits - 1)) & 1
                        else:
                            cpu.cf = 0
                elif mn in ('shl', 'sal'):
                    sonuc = (a << g) & m if g else a
                    if g: cpu.cf = (a >> (bits - g)) & 1
                    cpu.of = ((sonuc >> (bits - 1)) & 1) ^ cpu.cf if g else cpu.of
                elif mn == 'shr':
                    sonuc = (a >> g) if g else a
                    if g: cpu.cf = (a >> (g - 1)) & 1
                    # V420 düzeltmesi #12c (unicorn ölçümü 8/16/32-bit × sayı
                    # 1..31 + iz-pini #164.758): SHR OF yalnız sayı=1'de
                    # kaynak-MSB; sayı>1'de 0. Eski kod her zaman kaynak-MSB
                    # yazıyordu → #164.758 `shr ax,cl` (ax=0xd63f, cl=0x84→
                    # sayı 4) OF=1 üretüyor, iz #164.760 `setl cl` SF≠OF=1
                    # istemiyordu (iz cl=0).
                    cpu.of = (a >> (bits - 1)) & 1 if g == 1 else 0
                else:  # sar
                    isaretli = a | (-(a & (1 << (bits - 1))))
                    sonuc = (isaretli >> g) & m if g else a
                    if g: cpu.cf = (a >> (g - 1)) & 1
                    cpu.of = 0
                cpu.zf = 1 if sonuc == 0 else 0
                cpu.sf = 1 if sonuc & (1 << (bits - 1)) else 0
                cpu.pf = cpu._parity(sonuc)
                cpu.af = 0   # V381: qemu — shift'ler AF'yi sıfırlar
            cpu.set(par[0], sonuc)
        elif mn in ('shld', 'shrd'):
            bits = boyut_bul(par[0]); m = (1 << bits) - 1
            a = (cpu.get(par[0]) if par[0] in SUBREG else R[par[0]]) & m
            b = (cpu.get(par[1]) if par[1] in SUBREG else R[par[1]]) & m
            g = deger(par[2], cpu, eip) & 31
            yazilsin = True
            if g == 0:
                sonuc = a
            elif g < bits:
                if mn == 'shld': sonuc = ((a << g) | (b >> (bits - g))) & m
                else: sonuc = ((a >> g) | (b << (bits - g))) & m
            else:
                # tanımsız bölge (sayı >= bits) — unicorn/qemu ÖLÇÜLMÜŞ davranış
                # (V417-4b unicorn 32×2 ölçümü, T1 iz-pinli @#547,663):
                #   16-bit: değer YAZILIR — yön TERSİNE döner, sayı = 32-c
                #     (shld ax,sp,0x17 ≡ shrd ax,sp,0x09 → 0x3259 birebir;
                #      shld/shrd 0x10 → dest=src — çift-döndürme sarması)
                #   32-bit: değer YAZILIR (eski V381 ölçümü geçerli).
                if bits == 16:
                    c2 = 32 - g
                    if mn == 'shld':
                        sonuc = ((a >> c2) | (b << (16 - c2))) & m
                    else:
                        sonuc = ((a << c2) | (b >> (16 - c2))) & m
                else:
                    if mn == 'shld': sonuc = ((a >> (32 - g)) | ((b << (g - bits)) & m)) & m
                    else: sonuc = (((a << (32 - g)) & m) | (b >> (g - bits))) & m
            if g:
                # V385 motor düzeltmesi #14 — QEMU kesin bayrak modeli
                # (unicorn 2.1.4 qemu/target/i386/translate.c gen_shiftd_rm_T1 +
                # gen_shift_flags + cc_helper_template.h SHL/SAR şablonu):
                #   kompozisyon: 16-bit: comp = dst | (src<<16) | (dst<<32)  (A:B:A)
                #                32-bit: shld: src | (dst<<32) · shrd: dst | (src<<32)
                #   cc_src = comp<>(g-1), cc_dst = comp<>g (S-bit maskeli; shld'de
                #   64-bit kaydırmadan sonra >>32) → bayraklar:
                #     cf = cc_src bit(S-1) [shld] / bit 0 [shrd]
                #     of = MSB(cc_src) ^ MSB(cc_dst)
                #     pf/zf/sf = cc_dst'ten · af = 0
                #   Kanıtlar: shrd cx,bp,6 → OF = bp4^bp5 (1,500/1,500 Unicorn
                #   ölçümü + kaynak türetimi); v378k pushfd #128,171,145 OF=1
                #   (V381'in 'SHRD OF=0 ağırlıklı' sabiti yanlıştı); 32-bit SHLD
                #   için V381 formülü (CF^MSB) bu modelin özel durumu.
                # (#13: g==0'da HİÇBİR bayrak değişmez — yukarıdaki guard)
                if bits == 16:
                    comp = a | (b << 16) | (a << 32)
                    if mn == 'shld':
                        cc_src = ((comp << (g - 1)) >> 32) & 0xFFFF
                        cc_dst = ((comp << g) >> 32) & 0xFFFF
                    else:
                        cc_src = (comp >> (g - 1)) & 0xFFFF
                        cc_dst = (comp >> g) & 0xFFFF
                else:
                    comp = (b | (a << 32)) if mn == 'shld' else (a | (b << 32))
                    if mn == 'shld':
                        cc_src = ((comp << (g - 1)) >> 32) & M32
                        cc_dst = ((comp << g) >> 32) & M32
                    else:
                        cc_src = (comp >> (g - 1)) & M32
                        cc_dst = (comp >> g) & M32
                cpu.cf = (cc_src >> (bits - 1)) & 1 if mn == 'shld' else cc_src & 1
                cpu.of = ((cc_src ^ cc_dst) >> (bits - 1)) & 1
                cpu.zf = 1 if cc_dst == 0 else 0
                cpu.sf = 1 if cc_dst & (1 << (bits - 1)) else 0
                cpu.pf = cpu._parity(cc_dst)
                cpu.af = 0
            if yazilsin:
                cpu.set(par[0], sonuc)
        elif mn == 'bswap':
            if par[0] in cpu.R:
                a = R[par[0]]
                cpu.set(par[0], int.from_bytes(a.to_bytes(4, 'little'), 'big'))
            else:
                # 16-bit bswap (66 önekli) — unicorn/qemu davranışı: alt word ← 0, üst korunur
                tam = SUBREG[par[0]][0]
                R[tam] = R[tam] & 0xFFFF0000
        elif mn == 'xchg':
            a = cpu.get(par[0]); b = cpu.get(par[1])
            cpu.set(par[0], b); cpu.set(par[1], a)
        elif mn == 'xadd':
            bits = boyut_bul(par[0]); m = (1 << bits) - 1
            a = cpu.get(par[0]) & m; b = deger(par[1], cpu, eip) & m
            sonuc = cpu._arith(a, b, 0, bits, 'add')
            cpu.set(par[1], a); cpu.set(par[0], sonuc)
        elif mn in ('bt', 'bts', 'btr', 'btc'):
            bits = boyut_bul(par[0]); m = (1 << bits) - 1
            hedef_reg = par[0] in cpu.R or par[0] in SUBREG
            a = (cpu.get(par[0]) if par[0] in SUBREG else R[par[0]]) & m if hedef_reg else deger(par[0], cpu, eip) & m
            if par[1] in cpu.R or par[1] in SUBREG:
                indx = cpu.get(par[1])
                bit = indx & (bits - 1) if hedef_reg else indx
            else:
                bit = deger(par[1], cpu, eip) & (bits - 1)
            cpu.cf = (a >> bit) & 1
            if mn == 'bts': sonuc = a | (1 << bit)
            elif mn == 'btr': sonuc = a & ~(1 << bit)
            elif mn == 'btc': sonuc = a ^ (1 << bit)
            else: sonuc = a
            if mn != 'bt':
                if hedef_reg: cpu.set(par[0], sonuc)
                else: bellek_yaz(par[0], cpu, sonuc)
        elif mn in ('bsf', 'bsr'):
            bits = boyut_bul(par[1]); m = (1 << bits) - 1
            v = deger(par[1], cpu, eip) & m
            cpu.af = 0   # V381: qemu ölçümü
            # V418 düzeltmesi #9 (iz-pinli @#859.534→859.536): unicorn'da
            # BSF/BSR CF'yi TEMİZLER (ölçüm: CF_giriş=1 → EFLAGS'CF=0; Intel
            # 'tanımsız' der, qemu sıfırlar). Eski kod CF'yi koruyordu →
            # `bsr ecx,ebp` sonrası CF=1 taşıyor, 2 talimat sonra `rcl ecx,0xdb`
            # 0xAC000000 üretirken iz 0xA8000000 istiyordu.
            cpu.cf = 0
            cpu.of = 0
            # V420 düzeltmesi #11 (Y321 kökü çözüldü): QEMU bayrakları MANTIK-
            # işlem modeliyle KAYNAK üzerinden hesaplar — V418-#9'un 'PF/SF=0'
            # genellemesi yetersizdi: PF=0 yalnız tek-parite alt-baytlı kaynaklarda
            # görülmüştü. Kanıt zinciri (V420-2b/2c ölçüm + V420-2a iz-pinleri):
            #   · unicorn 2.1.4: 24 nokta (16/32-bit × bsf/bsr × yazmaç/bellek)
            #     — ZF=(kaynak==0) · PF=çift-parite(kaynak&0xFF) · SF=kaynak-MSB
            #     (genişlik-bazlı) · CF=OF=AF=0 · kaynak=0'da hedef DEĞİŞMEZ
            #   · iz-pinleri (3/3): SING #141.193.085 `bsf dx,di` di=0x6b36 →
            #     setp dh PF=1 [parite(0x36)=çift ✓]; MOB #171.305 cmovp
            #     PF=0 [di=0x3dfb, parite(0xfb)=tek ✓]; MOB #303.520 cmovp
            #     TIKENMİŞ PF=1 [di=0xfda6, parite(0xa6)=çift ✓]
            #   · elenen adaylar: kaynak-16-par, kaynak-32-par, sonuç-paritesi,
            #     hep-1, hep-0 (3 pinden elendi)
            cpu.zf = 1 if v == 0 else 0
            cpu.pf = 1 if bin(v & 0xFF).count('1') % 2 == 0 else 0
            cpu.sf = (v >> (bits - 1)) & 1
            if v:
                # V385 motor düzeltmesi #12: bsr = EN YÜKSEK set bit'in İNDEKSİ
                # = bit_length-1. Eski formül (bits - bit_length) hiçbir değerde
                # doğruya eşit değil (2L=bits+1 tam sayı değil) — c-kanalı kl
                # kaydı #128,121,990 `bsr bx,di` (v=0x7218): gerçek 14, eski 1.
                cpu.set(par[0], (v & -v).bit_length() - 1 if mn == 'bsf' else v.bit_length() - 1)
        elif mn == 'imul':
            cpu.af = 0   # V381: qemu ölçümü
            if len(par) == 3:
                a = deger(par[1], cpu, eip); b = deger(par[2], cpu, eip)
                cpu.set(par[0], (a * b) & M32)
            elif len(par) == 2:
                a = cpu.get(par[0]) if par[0] in SUBREG else R[par[0]]
                b = deger(par[1], cpu, eip)
                cpu.set(par[0], (a * b) & M32)
            else:
                a = R['eax']; b = deger(par[0], cpu, eip)
                R['eax'] = (a * b) & M32
        elif mn == 'mul':
            bits = boyut_bul(par[0])
            a = deger(par[0], cpu, eip)
            if bits == 32:
                ham = R['eax'] * a
                R['eax'] = ham & M32; R['edx'] = (ham >> 32) & M32
                yuk = (ham >> 32) & M32
                son = R['eax']
            elif bits == 16:
                ham = (R['eax'] & 0xFFFF) * a
                R['eax'] = (R['eax'] & 0xFFFF0000) | (ham & 0xFFFF); R['edx'] = (R['edx'] & 0xFFFF0000) | ((ham >> 16) & 0xFFFF)
                yuk = (ham >> 16) & 0xFFFF
                son = ham & 0xFFFF
            else:
                ham = (R['eax'] & 0xFF) * a
                R['eax'] = (R['eax'] & 0xFFFFFF00) | (ham & 0xFF)
                yuk = (ham >> 8) & 0xFF
                son = ham & 0xFF
            # V382 düzeltmesi (unicorn ölçümü, 9 vaka): mul bayrakları qemu'da HESAPLANIYOR
            # (Intel tanımsız der): CF=OF=(yüksek yarı ≠ 0); AF=0; PF=parity(düşük sonuç);
            # ZF=(sonuç==0); SF=MSB(sonuç). Kanıt: mul edx @#128,110,040 → pushfd 0x6
            # ([0x2f7020] gerçek 6 vs motor 18 — AF sızıntısı).
            cpu.cf = 1 if yuk else 0
            cpu.of = cpu.cf
            cpu.af = 0
            v = son & 0xFF
            p = v; c = 0
            while p:
                c ^= p & 1; p >>= 1
            cpu.pf = 1 - c
            cpu.zf = 1 if son == 0 else 0
            cpu.sf = (son >> (bits - 1)) & 1
        elif mn == 'div':
            bits = boyut_bul(par[0])
            bolen = deger(par[0], cpu, eip)
            if bolen:
                if bits == 32:
                    ham = ((R['edx'] << 32) | R['eax'])
                    R['eax'] = (ham // bolen) & M32; R['edx'] = (ham % bolen) & M32
                elif bits == 16:
                    ham = ((R['edx'] & 0xFFFF) << 16) | (R['eax'] & 0xFFFF)
                    R['eax'] = (R['eax'] & 0xFFFF0000) | ((ham // bolen) & 0xFFFF)
                    R['edx'] = (R['edx'] & 0xFFFF0000) | ((ham % bolen) & 0xFFFF)
        elif mn == 'cbw':
            # V417 düzeltmesi (T1 iz-pinli @#553,854): CBW tüm AX'i yeniler
            # (AH yok olur) — eski formül AH'yi koruyordu (0xff14 ✗ / 0x0014 ✓)
            al = R['eax'] & 0xFF
            R['eax'] = (R['eax'] & 0xFFFF0000) | (al - 0x100 if al & 0x80 else al) & 0xFFFF
        elif mn == 'cwde': R['eax'] = ((R['eax'] & 0xFFFF) ^ 0x8000) - 0x8000 & M32
        elif mn == 'cwd':
            # V417 düzeltmesi (T1 iz-pinli @#547,112): unicorn/qeu 66 99 =
            # DX ← sext(AX), EDX üst-16 KORUNUR (0x104009c4→0x10400000 iz-teyitli)
            R['edx'] = (R['edx'] & 0xFFFF0000) | (0xFFFF if R['eax'] & 0x8000 else 0)
        elif mn == 'cdq': R['edx'] = 0xFFFFFFFF if R['eax'] & 0x80000000 else 0
        elif mn.startswith('set'):
            cc = mn[3:]
            cpu.set(par[0], cpu.kosul(cc))
        elif mn.startswith('cmov'):
            cc = mn[4:]
            if cpu.kosul(cc):
                cpu.set(par[0], deger(par[1], cpu, eip))
        elif mn == 'lahf':
            # V417 düzeltmesi (T1 iz-pinli @#551,252): bit-5 (0x20) SIFIR okunur —
            # AH = SF ZF 0 AF 0 PF 1 CF (0x37 değil 0x17 iz-teyitli)
            ah = (cpu.sf << 7) | (cpu.zf << 6) | (cpu.af << 4) | (cpu.pf << 2) | 0x2 | cpu.cf
            cpu.set('ah', ah & 0xFF)
        elif mn == 'sahf':
            v = cpu.get('ah')
            cpu.sf = (v >> 7) & 1; cpu.zf = (v >> 6) & 1; cpu.af = (v >> 4) & 1
            cpu.pf = (v >> 2) & 1; cpu.cf = v & 1
        elif mn == 'stc': cpu.cf = 1
        elif mn == 'clc': cpu.cf = 0
        elif mn == 'cmc': cpu.cf ^= 1
        elif mn == 'std': cpu.df = 1
        elif mn == 'cld': cpu.df = 0
        elif mn in ('outsb', 'outsw', 'outsd', 'outs'):
            # V383: string-out — gerçek koşuda harness I/O yazmayı görünmez no-op
            # yapıyor (unicorn OUT; log yok). [esi] okuması mem_read'tan geçer
            # (okuma-tohum kancasına düşer); ESI DF'e göre ±boyut. ECX etkilenmez
            # (rep öneki bu akışta yok — kanıt: logda tek okuma).
            _boyut = {'outsb': 1, 'outs': 2, 'outsw': 2, 'outsd': 4}[mn]
            cpu.mem_read(R['esi'], _boyut, cpu.eip)
            R['esi'] = (R['esi'] + (-_boyut if cpu.df else _boyut)) & M32
        elif mn.split()[-1] in ('movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd',
                                'lodsb', 'lodsw', 'lodsd'):
            # V383 düzeltmesi #11: string talimatları + rep öneki — kurulum fazında
            # `rep movsb byteptres:[edi], byteptr[esi]` @0x105ae4b5 (kl[7] bölgesi).
            # DF'e göre yön; rep ECX sayar; erişimler mem_read/write (kancalara düşer).
            _cekirdek = mn.split()[-1]
            _rep = mn.startswith('rep')
            _b = {'movsb': 1, 'movsw': 2, 'movsd': 4,
                  'stosb': 1, 'stosw': 2, 'stosd': 4,
                  'lodsb': 1, 'lodsw': 2, 'lodsd': 4}[_cekirdek]
            _adim = -_b if cpu.df else _b
            for _ in range(R['ecx'] if _rep else 1):
                if _cekirdek.startswith('movs'):
                    _v = cpu.mem_read(R['esi'], _b, cpu.eip)
                    cpu.mem_write(R['edi'], _b, _v)
                    R['esi'] = (R['esi'] + _adim) & M32
                    R['edi'] = (R['edi'] + _adim) & M32
                elif _cekirdek.startswith('stos'):
                    cpu.mem_write(R['edi'], _b, cpu.get({1: 'al', 2: 'ax', 4: 'eax'}[_b]))
                    R['edi'] = (R['edi'] + _adim) & M32
                else:   # lods
                    cpu.set({1: 'al', 2: 'ax', 4: 'eax'}[_b],
                            cpu.mem_read(R['esi'], _b, cpu.eip))
                    R['esi'] = (R['esi'] + _adim) & M32
            if _rep:
                R['ecx'] = 0
        elif mn == 'nop': pass
        elif mn == 'push':
            v = deger(par[0], cpu, eip)
            R['esp'] = (R['esp'] - 4) & M32
            cpu.mem_write(R['esp'], 4, v)
        elif mn == 'pop':
            v = cpu.mem_read(R['esp'], 4, eip)
            R['esp'] = (R['esp'] + 4) & M32
            hedefe_yaz(par[0], cpu, v, eip)
        elif mn == 'pushfd':
            # V381 düzeltmesi: TF/IF (bit 8-9) = 0 — kanca davranışı (gerçek kayıt 0x6;
            # motorun eski (1<<8)|(1<<9) sabiti 0x300 farkı üretip flags-hücre tabanlı
            # pointer üretimini (0x57d880 vs 0x77802b40) bozuyordu)
            fl = (cpu.cf) | (1 << 1) | (cpu.pf << 2) | (0 << 3) | (cpu.af << 4) | (0 << 5) | (cpu.zf << 6) | (cpu.sf << 7) | (0 << 8) | (0 << 9) | (0 << 10) | (cpu.of << 11)
            R['esp'] = (R['esp'] - 4) & M32
            cpu.mem_write(R['esp'], 4, fl)
        elif mn == 'popfd':
            fl = cpu.mem_read(R['esp'], 4, eip)
            R['esp'] = (R['esp'] + 4) & M32
            cpu.cf = fl & 1; cpu.pf = (fl >> 2) & 1; cpu.af = (fl >> 4) & 1
            cpu.zf = (fl >> 6) & 1; cpu.sf = (fl >> 7) & 1; cpu.of = (fl >> 11) & 1
        elif mn == 'rdtsc':
            # V381R: TSC-tohum — gerçek koşunun rdtsc anlık görüntüsü (logdan bilinen
            # host-TSC değerleri) insn bazında enjekte edilir; yoksa tsc+=0x10 modeli.
            # Kanıt: #128,059,696 rdtsc → EAX=0x1e8834c7 ([0x2f7104]'e yazıldı — v378b log).
            _tv = getattr(cpu, 'tsc_tohum', {}).get(cpu.insn)
            if _tv is not None:
                R['eax'] = _tv & 0xFFFFFFFF
                R['edx'] = (_tv >> 32) & 0xFFFFFFFF
            else:
                cpu.tsc += 0x10
                R['eax'] = cpu.tsc; R['edx'] = 0
        elif mn == 'jmp':
            if par[0] in cpu.R:
                cpu.eip = R[par[0]]; return False
            cpu.eip = int(par[0], 16); return False
        elif mn.startswith('j') and (mn[1:] in ('e','ne','z','nz','a','ae','b','be','g','ge','l','le','s','ns','o','no','p','np')):
            cc = mn[1:]
            if cpu.kosul(cc):
                cpu.eip = int(par[0], 16)
                return False
            # alınmadı → düşer
        elif mn == 'ret':
            v = cpu.mem_read(R['esp'], 4, eip)
            R['esp'] = (R['esp'] + 4) & M32
            cpu.eip = v
            return False
        elif mn == 'call':
            hedef = int(par[0], 16) if par[0].startswith('0x') else R[par[0]]
            R['esp'] = (R['esp'] - 4) & M32
            cpu.mem_write(R['esp'], 4, (insn.address + insn.size) & M32)
            cpu.eip = hedef
            return False
        else:
            raise ValueError(f'desteklenmeyen talimat: {mn} {" ".join(par)} @ {eip:#x}')
    except (ValueError, KeyError, IndexError, ZeroDivisionError) as ex:
        raise ValueError(f'HATA: {mn} {par} @ {eip:#x}: {ex}')
    return True

# ---------- yürüyüş simülatörü ----------
def yuruyus(iv, maks_insn=200_000, maks_olay=700, tohum=None, regpatch=None):
    """regpatch: (insn#, yazmaç, xor_değeri) — harness REGPATCH modeli"""
    cpu = CPU()
    cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = iv['ebp'], iv['ebx'], iv['esi'], iv['edi'], iv['esp']
    cpu.R['eax'], cpu.R['ecx'], cpu.R['edx'] = iv.get('eax', 0), iv.get('ecx', 0), iv.get('edx', 0)
    if tohum:
        for a, v in tohum.items():
            cpu.mem_write(a, 4, v)
    cpu.eip = iv['ebp']
    insn_say = iv.get('insn0', 0)
    kod_oku = set()
    while insn_say < iv.get('insn0', 0) + maks_insn and len(cpu.yazar_log) < maks_olay:
        # REGPATCH modeli: hedef insn# çalıştırılmadan ÖNCE xor uygula
        if regpatch and insn_say == regpatch[0]:
            cpu.R[regpatch[1]] = (cpu.R[regpatch[1]] ^ regpatch[2]) & M32
            print(f'  [REGPATCH] #{insn_say:,} {regpatch[1].upper()} ^= {regpatch[2]:#x} → {cpu.R[regpatch[1]]:#x}')
        ham = img_read(cpu.eip, 16)
        if ham is None:
            return cpu, f'EŞLENMEMİŞ kod okuması: {cpu.eip:#x} (insn #{insn_say:,})'
        try:
            insn = next(md.disasm(ham, cpu.eip))
        except StopIteration:
            return cpu, f'disasm başarısız: {cpu.eip:#x}'
        onceki_ebx = cpu.R['ebx']
        # kanca modeli (harness ile birebir): talimat ÖNCESİ EBX kontrolü
        ebx_simdi = cpu.R['ebx']
        if ebx_simdi != cpu._kl_last:
            if cpu._kl_last is not None:
                cpu.yazar_log.append((cpu._kl_prev[0], cpu._kl_prev[1], ebx_simdi,
                                      cpu.R['esi'], cpu.R['ebp']))
            cpu._kl_last = ebx_simdi
        cpu._kl_prev = (insn_say, cpu.eip)
        devam = calistir(cpu, insn)
        insn_say += 1
        cpu.insn = insn_say
        if not devam:
            cpu.eip = cpu.eip & M32
        else:
            cpu.eip = (insn.address + insn.size) & M32
    return cpu, None

# ---------- doğrulama ----------
if __name__ == '__main__':
    kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
    yo = json.load(open(f'{WORK}/v378/v378a_olay_okuma.json'))
    # ---- IV: #128,050,025 dispatch'i (handler 0x10bd2aab) ----
    # yazmaçlar: ring + keylog kayıt-1 + pushfd/pop dörtlemesinden
    IV = {'ebp': 0x10bd2aab, 'ebx': 0xe9103b4b, 'esi': 0x10b87f42,
          'edi': 0x2f70fc, 'esp': 0x2f705c, 'eax': 0, 'ecx': 0, 'edx': 0,
          'insn0': 128050025}
    # VM yığını tohumu: kronolojik BAYT-BAZLI (ilk-kapsayan-okuma kazanır — 2-bayt hizalı
    # çakışan dword okumaları nedeniyle hücre-bazlı tohumlama BİRBİRİNİ EZER)
    bayt_tohum = {}
    okumalar = sorted(((int(i), int(a, 16), int(v, 16)) for i, a, v, e in yo
                       if int(i) >= 128050025 and 0x2f6000 <= int(a, 16) < 0x2f8000), key=lambda x: x[0])
    for i, a, v in okumalar:
        for k in range(4):
            if (a + k) not in bayt_tohum:
                bayt_tohum[a + k] = (v >> (8 * k)) & 0xFF
    print(f"IV hazır: {len(bayt_tohum)} bayt tohumlandı ({len(okumalar)} okumadan)")

    cpu, hata = yuruyus(IV, maks_insn=120_000, maks_olay=2000, tohum=bayt_tohum,
                       regpatch=(128066700, 'ebx', 0x8a231d78))
    if hata:
        print(f'DURDU: {hata}')
    print(f'olay: {len(cpu.yazar_log)}, insn: #{cpu.insn:,} (son EIP {cpu.eip:#x})')

    # ---- karşılaştırma: olay DEĞER akışı vs keylog (kayıt-2'den itibaren) ----
    motor_olaylar = cpu.yazar_log
    hedef = kl[1:]   # kayıt-1 motor-başlangıcından önce
    eslesen = 0
    ilk_fark = None
    for j, (m, k) in enumerate(zip(motor_olaylar, hedef)):
        if (m[2], m[3], m[4]) == (k[2], k[3], k[4]):
            eslesen += 1
        elif ilk_fark is None:
            ilk_fark = (j, m, k)
    print(f'\nDEĞER-AKIŞI KARŞILAŞTIRMASI: {eslesen}/{min(len(motor_olaylar), len(hedef))} kayıt birebir (yeniEBX, ESI, EBP)')
    print(f'motor olay: {len(motor_olaylar)}, keylog hedef: {len(hedef)}')
    if ilk_fark:
        j, m, k = ilk_fark
        print(f'İLK FARK (kayıt {j+2}):')
        print(f'  motor : yazar={m[1]:#x} yeniEBX={m[2]:#x} ESI={m[3]:#x} EBP={m[4]:#x} (#{m[0]:,})')
        print(f'  keylog: yazar={k[1]:#x} yeniEBX={k[2]:#x} ESI={k[3]:#x} EBP={k[4]:#x} (#{k[0]:,})')
    # ilk 5 olay örneği
    print('\nmotor ilk 5 olay:')
    for m in motor_olaylar[:5]:
        print(f'  yazar={m[1]:#x} yeniEBX={m[2]:#x} ESI={m[3]:#x} EBP={m[4]:#x} (#{m[0]:,})')
    print('keylog ilk 5 hedef:')
    for k in hedef[:5]:
        print(f'  yazar={k[1]:#x} yeniEBX={k[2]:#x} ESI={k[3]:#x} EBP={k[4]:#x} (#{k[0]:,})')
