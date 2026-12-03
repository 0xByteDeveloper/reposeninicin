#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V389-1: STATİK δ ŞİFRE ÇÖZÜMÜ + FAIL-PATH AKIŞ HARİTASI + YAPISAL REZERV.

V389-2'nin ürettiği STATİK site→boru tablosu (v389_site_boru.json) ile:
  1) Her dinamik dispatch olayında δ STATİK olarak yeniden üretilir:
        δ_stat = boru_site([akış_dword] ⊕ k_keymix)      [kaynak: img-okuma kanalı]
     ve canlı anahtar-evrimiyle karşılaştırılır:
        δ_obs  = EBX@xor_sonrası ⊕ EBX@xor_öncesi         [keylog kanalı]
     → statik yöntem δ'yı üretiyorsa dispatch katmanı ARTIK emülasyonsuz çözülür.
  2) v379a (b-kanal, yamalı anahtar) ayrı doğrulama: ESI@keylog − ilerleme ile
     akış adresi geri-türetilir (img kanalına bağımlı olmayan ikinci yol).
  3) Fail-path akış haritası: dispatch olaylarının sıralı listesi
     (site, δ, anahtar evrimi) → work/v380/v389_failpath_akis.json
  4) YAPISAL REZERV: .retard1'in izlenen pencerede HİÇ okunmamış dword bölgeleri
     → payload programının gömülü akışı için aday alanlar (gerekli-koşul süzgeci)
     + hiç yürütülmemiş dispatch sitelerinin bölge dağılımı.
"""
import json, re, struct
from collections import Counter, defaultdict
import capstone
import pefile

WORK = '/home/z/my-project/work'
BASE = 0x10000000
M32 = 0xFFFFFFFF
DUMP = open(f'{WORK}/v378/sing_runtime_dump.bin', 'rb').read()
_pe = pefile.PE(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll')
R1_VA = next(s.VirtualAddress for s in _pe.sections
             if s.Name.decode().rstrip('\0') == '.retard1')
R1_LO, R1_HI = BASE + R1_VA, BASE + 0xC00000     # dump ucu

RAP, SONUC = [], []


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


YUKLE_RE = re.compile(r'^mov (e(?:ax|cx|dx|si|di)), dword ptr \[(esi|edi)\]$')
OP_RE = re.compile(r'^(sub|add|xor|rol|ror|not|neg|dec|inc|bswap|and|or|shr)\s+(.+)$')
IMM_RE = re.compile(r'^(0x[0-9a-f]+|\d+)$')
KAYIT = re.compile(r'^#(\d+) 0x([0-9a-f]+): (.*)$')


def op_ayristir(mn, ops, Rg):
    if mn == 'lea':
        m = re.match(r'^' + Rg + r', \[' + Rg + r' ([+-]) (0x[0-9a-f]+|\d+)\]$', ops)
        if m:
            v = int(m.group(2), 0) & M32
            return ('add' if m.group(1) == '+' else 'sub', v)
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


def ilerleme_hesapla(mn, ops, kaynak):
    if mn in ('inc', 'dec') and ops == kaynak:
        return 1 if mn == 'inc' else -1
    if mn in ('add', 'sub') and ops.startswith(kaynak + ','):
        arg = ops[len(kaynak) + 1:].strip()
        if IMM_RE.match(arg):
            v = int(arg, 0)
            return v if mn == 'add' else -v
    if mn == 'lea':
        m = re.match(r'^' + kaynak + r', \[' + kaynak + r' ([+-]) (0x[0-9a-f]+|\d+)\]$', ops)
        if m:
            v = int(m.group(2), 0)
            return v if m.group(1) == '+' else -v
    return None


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


def ring_oku(yol):
    s = []
    for line in open(yol):
        m = KAYIT.match(line.strip())
        if m:
            s.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return s


def dinamik_olaylar(satir):
    """1a ile aynı model + keymix (son 'xor R,ebx') ve xor insn konumları."""
    olaylar = []
    n = len(satir)
    for i in range(n - 60):
        m = YUKLE_RE.match(satir[i][2])
        if not m:
            continue
        Rg = m.group(1)
        boru, load_j, ilerleme, coklu = [], i, 0, False
        kaynak, keymix_j = m.group(2), None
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
                    olaylar.append({'load_eip': satir[load_j][1], 'R': Rg,
                                    'kaynak': kaynak, 'boru': tuple(boru),
                                    'xor_eip': satir[j][1], 'xor_j': j,
                                    'xor_insn': satir[j][0],
                                    'load_insn': satir[load_j][0],
                                    'keymix_insn': satir[keymix_j][0] if keymix_j is not None else satir[j][0],
                                    'ilerleme': ilerleme, 'coklu': coklu})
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


# ---------- girdiler ----------
site_tablo = json.load(open(f'{WORK}/v380/v389_site_boru.json'))['tablo']


def site_anahtari(load_eip, Rg, kaynak):
    return f'0x{load_eip:08x}|{Rg}|{kaynak}'


def kl_index(kl):
    """[(insn, eip, ebx, esi, ebp)] → insn-satırlı arama yapısı."""
    insns = [r[0] for r in kl]
    return kl, insns


import bisect


def kl_son_kayit(kl, insns, insn):
    """insn'den ÖNCEKI son kayıt (ebx değeri insn anında yürürlükte)."""
    i = bisect.bisect_left(insns, insn)
    return kl[i - 1] if i > 0 else None


def kl_kayit_at(kl, insns, insn):
    i = bisect.bisect_left(insns, insn)
    if i < len(kl) and kl[i][0] == insn:
        return kl[i]
    return None


def img_index(img):
    d = defaultdict(list)
    for insn, adr, boy, deger in img:
        d[insn].append((int(adr, 16), boy, int(deger, 16)))
    return d


# ---------- 1) v378m (c-kanal): img-kanallı tam doğrulama ----------
R('=' * 78)
R('1) V378M (c-kanal, doğal anahtar) — δ STATİK ÜRETİM vs CANLI ANAHTAR EVRİMİ')
satir_m = ring_oku(f'{WORK}/v378/v378m_olay_ring.txt')
olay_m = dinamik_olaylar(satir_m)
kl_m, kl_in_m = kl_index(json.load(open(f'{WORK}/v378/v378m_keylog.json')))
img_m = img_index(json.load(open(f'{WORK}/v378/v378m_img_okuma.json')))
R(f'   {len(olay_m)} dispatch olayı · keylog {len(kl_m)} kayıt · img-okuma hazır')

sonuc_m = Counter()
akis_kayit = []
hatalar = []
for o in olay_m:
    ana = site_anahtari(o['load_eip'], o['R'], o['kaynak'])
    st = site_tablo.get(ana)
    if st is None:
        sonuc_m['tablo-yok'] += 1
        continue
    boru = tuple(tuple(x) for x in st['boru'])
    # keylog kapsama
    rec_xor = kl_kayit_at(kl_m, kl_in_m, o['xor_insn'])
    rec_keymix_prev = kl_son_kayit(kl_m, kl_in_m, o['keymix_insn'])
    rec_xor_prev = kl_son_kayit(kl_m, kl_in_m, o['xor_insn'])
    if rec_xor_prev is None or (rec_xor is None and o['xor_insn'] < kl_m[0][0]):
        sonuc_m['keylog-pencere-dışı'] += 1
        continue
    if any(x[0] == 'rot-cl' for x in boru):
        sonuc_m['rot-cl-boru'] += 1
        continue
    k_keymix = rec_keymix_prev[2] if rec_keymix_prev else None
    if k_keymix is None:
        sonuc_m['keylog-pencere-dışı'] += 1
        continue
    delta_obs = (rec_xor[2] ^ rec_xor_prev[2]) if rec_xor else 0
    # akış değeri: img-okuma kanalından — okuma, yüklemenin KENDİ insn'ında
    # (kanca sonraki talimatta görür → ±1 kayma olabilir; pencere −1..+2 tara)
    adaylar = []
    for di in (-1, 0, 1, 2):
        for (a, b, v) in img_m.get(o['load_insn'] + di, []):
            if b == 4:
                adaylar.append(v)
    if not adaylar:
        sonuc_m['img-okuma-yok'] += 1
        continue
    eslesti, kullanilan = None, None
    for s in adaylar:
        d_stat = coz_ve_uygula((s ^ k_keymix) & M32, boru)
        if d_stat is not None and d_stat == delta_obs:
            eslesti = True
            kullanilan = s
            break
    if eslesti:
        sonuc_m['BİREBİR'] += 1
        akis_kayit.append({'insn': o['xor_insn'], 'site': ana,
                           'load_eip': hex(o['load_eip']), 'R': o['R'],
                           'kaynak': o['kaynak'], 'delta': hex(delta_obs),
                           'k_keymix': hex(k_keymix),
                           'k_sonraki': hex((k_keymix ^ delta_obs) & M32)
                           if rec_xor is None else hex(rec_xor[2]),
                           'ebp@xor': hex(rec_xor[4]) if rec_xor else None,
                           'ilerleme': o['ilerleme'], 'coklu': o['coklu']})
    else:
        sonuc_m['FARK'] += 1
        if len(hatalar) < 6:
            hatalar.append((ana, hex(delta_obs),
                            [hex(coz_ve_uygula((s ^ k_keymix) & M32, boru))
                             for s in adaylar[:3]], adaylar[:3], hex(k_keymix)))
top_d = sum(sonuc_m.values())
R(f'   SONUÇ: {sonuc_m["BİREBİR"]}/{top_d} δ birebir üretildi '
  f'(%{100*sonuc_m["BİREBİR"]/max(1,top_d):.2f}) · dağılım: {dict(sonuc_m)}')
for h in hatalar:
    R(f'     FARK {h[0]}: δ_obs={h[1]} δ_stat={h[2]} k={h[4]} akış={h[3]}')

# ---------- 2) b-kanal: el-sıkışma δ'sı STATİK TABLODAN + keylog kapsam notu ----------
R('')
R('2) V379A/V388A (b-kanal, düzeltilmiş anahtar) — keylog kapsamı ve el-sıkışma δ')
kl_b, kl_in_b = kl_index(json.load(open(f'{WORK}/v379/v379a_keylog.json')))
kl_8a = json.load(open(f'{WORK}/v378/v388a_keylog.json'))
R(f'   v379a keylog: {len(kl_b)} kayıt (pencere: el-sıkışma anı) · v388a: {len(kl_8a)} kayıt')
R('   → b-kanalın TOPLU δ doğrulaması bu koşularda yapılamaz (keylog penceresi dar —')
R('     yöntem eksiği DEĞİL, iz eksikliği). Bunun yerine el-sıkışma dispatch\'inin')
R('     kendisi STATİK TABLODAN yeniden üretilir (v388_1a değerleriyle):')
# el-sıkışma sitesi: 0x1060b378|ecx|esi → xor 0x1058d8f8 (tablo girişi)
hs = site_tablo.get('0x1060b378|ecx|esi')
if hs:
    boru_hs = tuple(tuple(x) for x in hs['boru'])
    s_hs = dword(0x10615b63)          # [ESI] @ el-sıkışma (v379a/v388a sözleşmesi)
    k_hs = 0x79d9bb98                 # düzeltilmiş anahtar (REGPATCH sonrası)
    d_hs = coz_ve_uygula((s_hs ^ k_hs) & M32, boru_hs)
    R(f'   site 0x1060b378 (xor 0x1058d8f8, kuyruk {hs["kuyruk"]}): '
      f'[ESI]=0x{s_hs:08x} ⊕ k=0x{k_hs:08x} → δ=0x{d_hs:08x} '
      f'{"✓ (beklenen 0xf36f0eea — v388_1a ile birebir)" if d_hs == 0xf36f0eea else "✗"}')
    sonuc_b = {'el_sikisma_delta': 'BİREBİR' if d_hs == 0xf36f0eea else 'FARK',
               'keylog_kapsam': f'v379a={len(kl_b)} kayıt, v388a={len(kl_8a)} kayıt (pencere dar)'}
else:
    sonuc_b = {'el_sikisma_delta': 'TABLO-YOK'}

# ---------- 3) akış haritası kaydı ----------
json.dump(akis_kayit, open(f'{WORK}/v380/v389_failpath_akis.json', 'w'),
          indent=1, ensure_ascii=False)
vip_set = set(int(a['load_eip'], 16) for a in akis_kayit)
R('')
R(f'3) FAIL-PATH AKIŞ HARİTASI: {len(akis_kayit)} doğrulanmış dispatch olayı · '
  f'{len(vip_set)} tekil site · → work/v380/v389_failpath_akis.json')
coklu_say = sum(1 for a in akis_kayit if a['coklu'])
R(f'   çok-yüklemeli handler payı: {coklu_say}/{len(akis_kayit)} '
  f'(%{100*coklu_say/max(1,len(akis_kayit)):.1f})')

# ---------- 4) yapısal rezerv: hiç okunmamış .retard1 bölgeleri ----------
R('')
R('4) YAPISAL REZERV — .retard1 veri-okuma kapsamı (img kanalı, izlenen pencere)')
img_all = json.load(open(f'{WORK}/v378/v378m_img_okuma.json'))
okunan = bytearray(R1_HI - R1_LO)
for insn, adr, boy, deger in img_all:
    a = int(adr, 16)
    if R1_LO <= a < R1_HI:
        for q in range(a, min(a + boy, R1_HI)):
            okunan[q - R1_LO] = 1
oran = sum(okunan) / len(okunan)
R(f'   .retard1 {len(okunan):,} baytın %{100*oran:.2f}\'i izlenen pencerede veri-okuması gördü')
# bitişik hiç-okunmamış bölgeler (≥4096 bayt) — payload akışı için aday alanlar
bolgeler = []
bas = None
for i, v in enumerate(okunan):
    if not v and bas is None:
        bas = i
    elif v and bas is not None:
        if i - bas >= 4096:
            bolgeler.append((bas, i))
        bas = None
if bas is not None and len(okunan) - bas >= 4096:
    bolgeler.append((bas, len(okunan)))
bolgeler.sort(key=lambda b: -(b[1] - b[0]))
R(f'   hiç-okunmamış bölge (≥4KB): {len(bolgeler)} · en büyük 8:')
for b in bolgeler[:8]:
    R(f'     0x{R1_LO+b[0]:08x} - 0x{R1_LO+b[1]:08x}  ({(b[1]-b[0])/1024:,.0f} KB)')
# hiç yürütülmemiş dispatch sitelerinin bölge dağılımı
hic = [(int(v['load_eip'], 16)) for v in site_tablo.values() if not v['dinamik_goruldu']]
ic_ice = sum(1 for a in hic if any(b[0] <= a - R1_LO < b[1] for b in bolgeler))
R(f'   hiç yürütülmemiş {len(hic)} dispatch sitesinden {ic_ice} tanesi hiç-okunmamış '
  f'bölgelerin İÇİNDE (payload-program adayı sinyali)')
SONUC_JSON = {
    'v378m_statik_delta': dict(sonuc_m),
    'b_kanal_elsikisma': dict(sonuc_b),
    'akis_harita': {'olay': len(akis_kayit), 'tekil_site': len(vip_set)},
    'yapisal_rezerv': {
        'retard1_bayt': len(okunan),
        'okunan_oran': round(oran, 6),
        'hic_okunmayan_bolge_4kb': [[hex(R1_LO + b[0]), hex(R1_LO + b[1]), b[1] - b[0]]
                                    for b in bolgeler],
        'hic_yurutulmemis_site': len(hic),
        'bunun_icinde_hic_okunmayan_bolgede': ic_ice},
    'rapor': RAP}
json.dump(SONUC_JSON, open(f'{WORK}/v380/v389_statik_devirt.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v389_statik_devirt.json · work/v380/v389_failpath_akis.json')
