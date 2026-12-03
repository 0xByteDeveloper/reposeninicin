#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V395-1a: SING .UzA2 STATİK δ-BORU SÜPÜRMESİ (ikinci handler popülasyonu).

V395 keşfi: v392b/c ring pencerelerinde yürütülen δ-boru olaylarının TAMAMI
.UzA2'de (v392c: %99,99 EIP .UzA2; 646 olay .UzA2'de, .UzA0 envanteriyle
eşleşme 0). .UzA0 süpürmesi (V391-3 + V394-1) bu popülasyonu KAPSAMIYOR.

Bu betik V394-1 ileri-yürüyüşçüsünü (son-yükleme-kazanır; MOB V389-1b devri)
.UzA2'ye uyarlar:
  - skipdata süpürme → mov R,[esi|edi] yükleme adayları
  - statik_yuru: yükleme → boru → (xor ebx,R [+ add ebp,R]) sınıflaması
  - .UzA2'nin %96,6'sı şifreli akım olduğundan CANLI-BÖLGE filtresi:
    dinamik ring EIP'lerinin ±64 bayt mahallesi = yürütülen kod mahallesi
    (V394-4'ün 46-canlı-talimat yönteminin ölçeklenmişi)

Çıktı: work/v380/v395_uza2_tablo.json
  istatistik + tablo[site] = {boru, sinif, xor_eip, ...} + canli_bolge bayrağı
"""
import json, re
from collections import Counter
import capstone
import pefile

WORK = '/home/z/my-project/work'
BASE = 0x10000000
M32 = 0xFFFFFFFF
SING_DOSYA = f'{WORK}/binaries/Singularity_final.UNPACKED.dll'
SING_B = open(SING_DOSYA, 'rb').read()

_pe = pefile.PE(SING_DOSYA)
SEC = {}
for s in _pe.sections:
    SEC[s.Name.decode().rstrip('\0')] = (s.VirtualAddress, s.Misc_VirtualSize,
                                         s.PointerToRawData, s.SizeOfRawData)
IMG_HI = BASE + _pe.OPTIONAL_HEADER.SizeOfImage

BOLGELER = []
for va0, vs, ptr, rs in SEC.values():
    if rs > 0:
        BOLGELER.append((BASE + va0, BASE + va0 + min(vs, rs), ptr))
BOLGELER.sort()


def dosyede(va):
    return any(lo <= va < hi for lo, hi, _ in BOLGELER)


def sing_imaj(va, n=16):
    for lo, hi, ptr in BOLGELER:
        if lo <= va < hi:
            return SING_B[ptr + (va - lo):ptr + (va - lo) + n]
    return None


UZ2_VA, UZ2_VS, UZ2_RP, UZ2_RS = SEC['.UzA2']
S_UZA2 = (BASE + UZ2_VA, BASE + UZ2_VA + min(UZ2_VS, UZ2_RS))
LO_UZ0, HI_UZ0 = BASE + SEC['.UzA0'][0], BASE + SEC['.UzA0'][0] + min(SEC['.UzA0'][1], SEC['.UzA0'][3])

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


R(f'SING .UzA2 [{S_UZA2[0]:#x},{S_UZA2[1]:#x}) = {S_UZA2[1]-S_UZA2[0]:,} bayt')

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False
_dis_cache = {}


def insn_ala(va):
    if va in _dis_cache:
        return _dis_cache[va]
    b = sing_imaj(va, 16)
    r = None
    if b:
        for i in md.disasm(b, va):
            r = (i.mnemonic, i.op_str, i.size)
            break
    if len(_dis_cache) > 800_000:
        _dis_cache.clear()
    _dis_cache[va] = r
    return r


YUKLE_RE = re.compile(r'^mov (e(?:ax|cx|dx|si|di)), dword ptr \[(esi|edi)\]$')
OP_RE = re.compile(r'^(sub|add|xor|rol|ror|not|neg|dec|inc|bswap|and|or|shr)\s+(.+)$')
JMP_RE = re.compile(r'^0x[0-9a-f]+$')
JCC_RE = re.compile(r'^j[a-z]+ ')
IMM_RE = re.compile(r'^(0x[0-9a-f]+|\d+)$')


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


def add_kuyruk_var(va, Rg, adim=14):
    gorus = 0
    while gorus < adim:
        ins = insn_ala(va)
        if not ins:
            return False
        mn, ops, boy = ins
        if mn == 'jmp':
            if not JMP_RE.match(ops):
                return False
            va = int(ops, 16)
            gorus += 1
            continue
        if mn == 'add' and ops == f'ebp, {Rg}':
            return True
        va += boy
        gorus += 1
    return False


def statik_yuru(load_va, Rg, kaynak, maks_adim=120):
    if not dosyede(load_va):
        return ('kirildi', 'bolge-disi')
    va = load_va
    ins = insn_ala(va)
    if not ins or ins[0] != 'mov' or ins[1] != f'{Rg}, dword ptr [{kaynak}]':
        return ('kirildi', 'hizalama')
    va += ins[2]
    boru, belirsiz = [], 0
    son_load, ilerleme, coklu = load_va, 0, False
    for _ in range(maks_adim):
        ins = insn_ala(va)
        if not ins:
            return ('kirildi', 'insn-yok')
        mn, ops, boy = ins
        if mn == 'mov' and re.match(rf'^{Rg}, dword ptr \[(esi|edi)\]$', ops):
            boru, son_load, ilerleme, coklu = [], va, 0, True
            kaynak = re.match(rf'^{Rg}, dword ptr \[(esi|edi)\]$', ops).group(1)
            va += boy
            continue
        if mn == 'mov' and ops.startswith(Rg + ','):
            return ('kirildi', 'Rg-ezildi')
        if mn == 'xchg' and Rg in ops:
            return ('kirildi', 'xchg')
        if mn == 'xor' and ops == f'{Rg}, ebx':
            va += boy
            continue
        if mn == 'xor' and ops == f'ebx, {Rg}':
            if add_kuyruk_var(va + boy, Rg):
                return ('dispatch', tuple(boru), va, None, None, belirsiz,
                        son_load, ilerleme, coklu)
            return ('mutasyon', tuple(boru), va, belirsiz, son_load, ilerleme, coklu)
        if mn == 'jmp':
            if not JMP_RE.match(ops):
                return ('kirildi', f'jmp-{ops}')
            va = int(ops, 16)
            if not dosyede(va):
                return ('kirildi', 'jmp-disari')
            continue
        if JCC_RE.match(mn + ' '):
            belirsiz += 1
            va += boy
            continue
        il = ilerleme_hesapla(mn, ops, kaynak)
        if il is not None:
            ilerleme += il
            va += boy
            continue
        o = op_ayristir(mn, ops, Rg)
        if o:
            boru.append(o)
        va += boy
    return ('kirildi', 'adim-limiti')


# ---------- canlı-bölge filtresi: ring EIP mahalleleri ----------
RING_EIP_SET = set()
for tag in ('v392b', 'v392c'):
    for line in open(f'{WORK}/v379/{tag}_olay_ring.txt'):
        m = re.match(r'^#(\d+) 0x([0-9a-f]+): ', line)
        if m:
            e = int(m.group(2), 16)
            if S_UZA2[0] <= e < S_UZA2[1]:
                RING_EIP_SET.add(e)
R(f'canlı-bölge kaynağı: ring tekil .UzA2 EIP {len(RING_EIP_SET):,} '
  f'(±64 bayt mahalle = yürütülen kod mahallesi)')


def canli_bolgede(va):
    return any(va - 64 <= e <= va + 64 for e in RING_EIP_SET)


# ---------- süpürme ----------
R('')
R('1) .UzA2 SÜPÜRME (skipdata) → [esi|edi] yükleme adayları:')
aday = []
md_swp = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md_swp.skipdata = True
buf = sing_imaj(S_UZA2[0], S_UZA2[1] - S_UZA2[0])
for i in md_swp.disasm(buf, S_UZA2[0]):
    m = YUKLE_RE.match(f'{i.mnemonic} {i.op_str}')
    if m:
        aday.append((i.address, m.group(1), m.group(2)))
R(f'   {len(aday):,} aday (not: .UzA2 %96,6 şifreli akım — adayların çoğu akım-örtüşmesi)')

R('')
R('2) YÜRÜYÜŞ — dispatch/mutasyon/kırılma sınıflaması:')
sinif = Counter()
kirilmalar = Counter()
tablo = {}
gorulen = set()
for (a, Rg, kaynak) in aday:
    if (a, Rg, kaynak) in gorulen:
        continue
    gorulen.add((a, Rg, kaynak))
    sonuc = statik_yuru(a, Rg, kaynak)
    if sonuc[0] == 'dispatch':
        _, boru, xor_eip, add_eip, kuyruk, belirsiz, son_load, ilerleme, coklu = sonuc
        tablo[f'0x{a:08x}|{Rg}|{kaynak}'] = {
            'load_eip': f'0x{a:08x}', 'R': Rg, 'kaynak': kaynak,
            'sinif': 'dispatch', 'boru': [list(x) for x in boru],
            'xor_eip': f'0x{xor_eip:08x}', 'add_eip': f'0x{add_eip:08x}' if add_eip else None,
            'belirsizlik': belirsiz, 'son_yukleme': f'0x{son_load:08x}',
            'kaynak_ilerleme': ilerleme, 'coklu_yukleme': coklu,
            'canli_bolge': canli_bolgede(a)}
        sinif['dispatch'] += 1
    elif sonuc[0] == 'mutasyon':
        _, boru, xor_eip, belirsiz, son_load, ilerleme, coklu = sonuc
        tablo[f'0x{a:08x}|{Rg}|{kaynak}'] = {
            'load_eip': f'0x{a:08x}', 'R': Rg, 'kaynak': kaynak,
            'sinif': 'mutasyon', 'boru': [list(x) for x in boru],
            'xor_eip': f'0x{xor_eip:08x}', 'add_eip': None,
            'belirsizlik': belirsiz, 'son_yukleme': f'0x{son_load:08x}',
            'kaynak_ilerleme': ilerleme, 'coklu_yukleme': coklu,
            'canli_bolge': canli_bolgede(a)}
        sinif['mutasyon'] += 1
    else:
        sinif['kirildi'] += 1
        kirilmalar[sonuc[1]] += 1
R(f'   dispatch: {sinif["dispatch"]} · mutasyon: {sinif["mutasyon"]} · '
  f'kırıldı: {sinif["kirildi"]}')
R(f'   kırılma nedenleri: {dict(kirilmalar)}')

canli_d = sum(1 for v in tablo.values() if v['canli_bolge'] and v['sinif'] == 'dispatch')
canli_m = sum(1 for v in tablo.values() if v['canli_bolge'] and v['sinif'] == 'mutasyon')
R(f'   CANLI-BÖLGEDE: dispatch {canli_d} · mutasyon {canli_m} '
  f'(toplam {canli_d+canli_m}/{len(tablo)})')

# ---------- doğrulama pilleri ----------
R('')
R('3) YAPISAL DOĞRULAMA PILLERİ:')
alf_d = Counter(o[0] for v in tablo.values() if v['sinif'] == 'dispatch' for o in v['boru'])
alf_m = Counter(o[0] for v in tablo.values() if v['sinif'] == 'mutasyon' for o in v['boru'])
R(f'   alfabesi: dispatch {sorted(alf_d)} · mutasyon {sorted(alf_m)}')
R(f'   alfabe özdeşliği (dispatch ⊙ mutasyon): '
  f'{"EVET" if set(alf_d) == set(alf_m) else "HAYIR"}')
# .UzA0 envanteriyle aile karşılaştırması
uza0_disp = json.load(open(f'{WORK}/v380/v391_sing_site_boru.json'))['tablo']
uza0_mut = json.load(open(f'{WORK}/v380/v394_sing_mutasyon_tablosu.json'))['tablo']
alf_uza0 = set(o[0] for v in uza0_disp.values() for o in v['boru']) | \
           set(o[0] for v in uza0_mut.values() for o in v['boru'])
alf_uza2 = set(alf_d) | set(alf_m)
R(f'   .UzA0 ⊙ .UzA2 alfabe: ortak {sorted(alf_uza0 & alf_uza2)} · '
  f'.UzA2-fazlası {sorted(alf_uza2 - alf_uza0)} · .UzA0-fazlası {sorted(alf_uza0 - alf_uza2)}')
# xor_eip tekliği
xorlar = [v['xor_eip'] for v in tablo.values()]
cift = [x for x, c in Counter(xorlar).items() if c > 1]
R(f'   xor_eip tekliği: {len(xorlar)-len(cift)}/{len(xorlar)} tekil'
  f'{"" if not cift else " · çift: " + str(cift[:5])}')
# boru uzunluğu
uz_d = Counter(len(v['boru']) for v in tablo.values() if v['sinif'] == 'dispatch')
uz_m = Counter(len(v['boru']) for v in tablo.values() if v['sinif'] == 'mutasyon')
R(f'   boru uzunluğu dispatch: {dict(sorted(uz_d.items()))}')
R(f'   boru uzunluğu mutasyon: {dict(sorted(uz_m.items()))}')

SONUC = {
    'istatistik': {
        'supurme_aday': len(aday), 'sinif': dict(sinif),
        'kirilma_nedenleri': dict(kirilmalar),
        'canli_bolge': {'dispatch': canli_d, 'mutasyon': canli_m},
        'alfabe_dispatch': dict(alf_d), 'alfabe_mutasyon': dict(alf_m),
        'alfabe_ozdeslik': set(alf_d) == set(alf_m),
        'uza0_ortak_alfabe': sorted(alf_uza0 & alf_uza2),
        'uza2_fazla_alfabe': sorted(alf_uza2 - alf_uza0),
        'uza0_fazla_alfabe': sorted(alf_uza0 - alf_uza2),
        'xor_tekil': len(xorlar) - len(cift), 'xor_toplam': len(xorlar),
        'ring_eip_kaynak': len(RING_EIP_SET),
    },
    'tablo': tablo,
    'rapor': RAP,
}
json.dump(SONUC, open(f'{WORK}/v380/v395_uza2_tablo.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R(f'→ work/v380/v395_uza2_tablo.json ({len(tablo)} site)')
