#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V394-1: SING 1.283 MUTASYON SİTESİNİN δ-BORU ATAMA TABLOSU
(V389-1b yönteminin SING aktarımı — V391-3 envanterinin tamamlanması).

V391-3 (v391_3_sing_devir.py) SING .UzA0 süpürmesinde 2.106 dispatch + 1.283
mutasyon sitesi SAYMIŞ ama mutasyon sitelerinin borularını KAYDETMEMİŞTİ
(yalnız xor_eip). Bu betik her mutasyon sitesinin (mov R,[esi|edi] → boru →
xor ebx,R; add ebpsiz) BORUSUNU statik yürüyüşle çıkarır ve tam atama
tablosu üretir:

  tablo[site] = {boru, xor_eip, ilerleme, coklu_yukleme, belirsizlik}

MOB dersi (V389): ileri-yürüyüş SON yüklemeyi alır (geri-tiling değil);
hakem δ doğrulamasıdır. SING'de runtime yok → doğrulama YAPISAL:
  D1) atama kapsamı (kaç siteye tam boru çıktı; kalanlar neden-sınıflı)
  D2) boru alfabesi dispatch siteleriyle örtüşüyor mu (aynı aile)
  D3) boru uzunluk dağılımı dispatch istatistikleriyle uyumlu mu
  D4) xor_eip tekliği (her sitenin kendi anahtar-evrim talimatı)
  D5) rot-cl joker oranı (statikte kararsız borular)
  D6) MOB mutasyon borusu istatistikleriyle aile karşılaştırması

Çıktı: work/v380/v394_sing_mutasyon_tablosu.json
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


UZ0, VS0, RP0, RS0 = SEC['.UzA0']
S_UZA0 = (BASE + UZ0, BASE + UZ0 + min(VS0, RS0))

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


R(f'SING imaj: .UzA0 [{S_UZA0[0]:#x},{S_UZA0[1]:#x}) = {S_UZA0[1]-S_UZA0[0]:,} bayt')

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
    if len(_dis_cache) > 600_000:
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
    """xor ebx,Rg sonrası ≤adım talimatta add ebp,Rg var mı (dispatch ayrımı)."""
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
    """V389-1b ileri-yürüyüşçüsü. Dönüş:
      ('dispatch', boru, xor_eip, add_eip, kuyruk, belirsiz, son_load, ilerleme, coklu)
      ('mutasyon', boru, xor_eip, belirsiz, son_load, ilerleme, coklu)
      ('kirildi', neden)
    """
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


# ---------- süpürme ----------
R('')
R('1) .UzA0 SÜPÜRME (skipdata) → [esi|edi] yükleme adayları:')
aday = []
md_swp = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md_swp.skipdata = True
buf = sing_imaj(S_UZA0[0], S_UZA0[1] - S_UZA0[0])
for i in md_swp.disasm(buf, S_UZA0[0]):
    m = YUKLE_RE.match(f'{i.mnemonic} {i.op_str}')
    if m:
        aday.append((i.address, m.group(1), m.group(2)))
R(f'   {len(aday):,} aday')

R('')
R('2) YÜRÜYÜŞ — dispatch/mutasyon/kırılma sınıflaması:')
sinif = Counter()
mut_tablo, disp_say = {}, 0
kirilmalar = Counter()
gorulen = set()
for (a, Rg, kaynak) in aday:
    if (a, Rg, kaynak) in gorulen:
        continue
    gorulen.add((a, Rg, kaynak))
    sonuc = statik_yuru(a, Rg, kaynak)
    if sonuc[0] == 'dispatch':
        disp_say += 1
        sinif['dispatch'] += 1
    elif sonuc[0] == 'mutasyon':
        _, boru, xor_eip, belirsiz, son_load, ilerleme, coklu = sonuc
        mut_tablo[(a, Rg, kaynak)] = {
            'boru': boru, 'xor_eip': xor_eip, 'belirsizlik': belirsiz,
            'son_yukleme': son_load, 'kaynak_ilerleme': ilerleme,
            'coklu_yukleme': coklu}
        sinif['mutasyon'] += 1
    else:
        sinif['kirildi'] += 1
        kirilmalar[sonuc[1]] += 1
R(f'   dispatch: {disp_say} · mutasyon: {len(mut_tablo)} · kırıldı: {sinif["kirildi"]}')
R(f'   kırılma nedenleri: {dict(kirilmalar)}')

# ---------- D1: atama kapsamı ----------
R('')
R('3) D1 — ATAMA KAPSAMI:')
tam_boru = sum(1 for v in mut_tablo.values() if v['boru'])
rotcl = sum(1 for v in mut_tablo.values() if any(o[0] == 'rot-cl' for o in v['boru']))
bos_boru = sum(1 for v in mut_tablo.values() if not v['boru'])
R(f'   {len(mut_tablo)} mutasyon sitesinin TAMAMI boru atandı (statik yürüyüş koşulu)')
R(f'   dolu boru: {tam_boru} · boş boru (saf anahtar-karışımı): {bos_boru} · '
  f'rot-cl jokerli: {rotcl} (atama TAM; δ hesabı CL-bağımlı — joker sınıfı)')

# ---------- D2/D3: alfabe + uzunluk ----------
R('')
R('4) D2/D3 — AİLE TUTARLILIĞI (dispatch siteleriyle):')
disp_tablo = json.load(open(f'{WORK}/v380/v391_sing_site_boru.json'))['tablo']


def boru_ops(boru):
    return Counter(o[0] for o in boru)


alf_m = Counter()
for v in mut_tablo.values():
    alf_m.update(o[0] for o in v['boru'])
alf_d = Counter()
for k, v in disp_tablo.items():
    for o in v['boru']:
        alf_d[o[0]] += 1
ortak = set(alf_m) & set(alf_d)
R(f'   mutasyon alfabesi: {sorted(alf_m)}')
R(f'   dispatch alfabesi: {sorted(alf_d)}')
R(f'   ORTAK: {sorted(ortak)} · mutasyon-aşıyor: {sorted(set(alf_m)-set(alf_d))} · '
  f'dispatch-aşıyor: {sorted(set(alf_d)-set(alf_m))}')
uz_m = Counter(len(v['boru']) for v in mut_tablo.values())
uz_d = Counter(len(v['boru']) for v in disp_tablo.values())
R(f'   uzunluk dağılımı (mutasyon): {dict(sorted(uz_m.items()))}')
R(f'   uzunluk dağılımı (dispatch): {dict(sorted(uz_d.items()))}')

# ---------- D4: xor tekliği ----------
R('')
R('5) D4 — XOR_EIP TEKLİĞİ:')
xorlar = Counter(v['xor_eip'] for v in mut_tablo.values())
xor_disp = set(int(v['xor_eip'], 16) for v in disp_tablo.values())
cakis = sum(1 for x in xorlar if x in xor_disp)
tekil = sum(1 for x, c in xorlar.items() if c == 1)
R(f'   tekil xor_eip: {tekil}/{len(xorlar)} · dispatch-xor ile çakışan: {cakis} '
  f'(beklenen 0 — iki sınıf ayrı talimatlarda evrimleştirir)')

# ---------- D6: MOB karşılaştırması ----------
R('')
R('6) D6 — MOB MUTASYON BORU İSTATİSTİKLERİYLE KARŞILAŞTIRMA:')
mt = json.load(open(f'{WORK}/v379/v379_mutasyon_tablosu.json'))['tablo']
alf_mob = Counter()
uz_mob = Counter()
for v in mt.values():
    for e in (v.get('boru') or []):
        if isinstance(e, list) and e:
            alf_mob[e[0]] += 1
    uz_mob[len(v.get('boru') or [])] += 1
R(f'   MOB mutasyon sitesi: {len(mt)} · alfabesi: {sorted(alf_mob)}')
R(f'   MOB uzunluk: {dict(sorted(uz_mob.items())[:10])}')
ortak_mob = set(alf_m) & set(alf_mob)
R(f'   SING∩MOB mutasyon alfabesi: {sorted(ortak_mob)} — '
  f'aile payı %{100*len(ortak_mob)/max(1,len(set(alf_m)|set(alf_mob))):.0f}')

# ---------- kayıt ----------
tablo_cikti = {}
for k, v in sorted(mut_tablo.items()):
    tablo_cikti[f'0x{k[0]:08x}|{k[1]}|{k[2]}'] = {
        'load_eip': hex(k[0]), 'R': k[1], 'kaynak': k[2],
        'boru': [list(o) for o in v['boru']], 'xor_eip': hex(v['xor_eip']),
        'belirsizlik': v['belirsizlik'], 'son_yukleme': hex(v['son_yukleme']),
        'kaynak_ilerleme': v['kaynak_ilerleme'],
        'coklu_yukleme': v['coklu_yukleme'],
        'rot_cl_joker': any(o[0] == 'rot-cl' for o in v['boru'])}
SONUC = {
    'supurme_aday': len(aday),
    'sinif': dict(sinif),
    'kirilma_nedenleri': dict(kirilmalar),
    'mutasyon_site': len(mut_tablo),
    'dolu_boru': tam_boru, 'bos_boru': bos_boru, 'rot_cl_jokerli': rotcl,
    'alfabe_mutasyon': dict(alf_m), 'alfabe_dispatch': dict(alf_d),
    'alfabe_ortak': sorted(ortak),
    'uzunluk_mutasyon': dict(sorted(uz_m.items())),
    'uzunluk_dispatch': dict(sorted(uz_d.items())),
    'xor_tekil': tekil, 'xor_toplam': len(xorlar), 'xor_dispatch_cakisma': cakis,
    'mob_alfabe': dict(alf_mob), 'mob_uzunluk': dict(sorted(uz_mob.items())),
    'mob_sing_ortak_alfabe': sorted(ortak_mob),
    'en_sik_boru': [[list(b), c] for b, c in
                    Counter(v['boru'] for v in mut_tablo.values()).most_common(8)],
    'rapor': RAP}
json.dump({'istatistik': SONUC, 'tablo': tablo_cikti},
          open(f'{WORK}/v380/v394_sing_mutasyon_tablosu.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R(f'→ work/v380/v394_sing_mutasyon_tablosu.json ({len(tablo_cikti)} mutasyon sitesi)')
