#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V395-4: 790 JMP-REG KIRIĞININ DİNAMİK-HEDEF ÇÖZÜMÜ (farm envanteri tamamlama).

V394-4 F4: statik yürüyüşçü jmp-reg'de kırılıyor (mov R,[esi|edi] → ... →
jmp esi/edi/ebp/ebx — hedef yazmaçta, statikte bilinemez). MOB dersi (V389):
"kırık" sitelerin bir kısmı gerçekte handler — hedef dinamikte belli olur.

Yöntem:
  1) Ring kanallarından (v392b/c) YÜRÜTÜLEN jmp-reg talimatları ve HEDEFLERİ:
     ring'de ardışık iki kayıt: jmp-reg @E1 → sonraki EIP = hedef
  2) Statik süpürme (.UzA0 + .UzA2) kırık adaylarını jmp-eip ile topla
  3) Eşleşme: kırık adayın jmp-reg sitesi dinamikte yürütüldüyse →
     hedef(ler)den yürüyüşe DEVAM (boru tamamlanır → tabloya giriş)
  4) Çoklu-hedef jmp-reg'ler = gerçek dinamik-dispatch kanalları (sınıflandır)

Çıktı: work/v380/v395_jmpreg_cozum.json
"""
import json, re
from collections import Counter, defaultdict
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
JMPREG_RE = re.compile(r'^jmp (e(?:si|di|bp|bx|ax|cx|dx|sp))$')
JMPREG_OPS = re.compile(r'^(e(?:si|di|bp|bx|ax|cx|dx|sp))$')

RAP, SONUC = [], []


def R(s):
    print(s, flush=True)
    RAP.append(s)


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


# ---------- 1) dinamik jmp-reg hedef haritası (ring'lerden) ----------
R('1) RING\'DEN DİNAMİK JMP-REG HEDEF HARİTASI:')
jmp_hedef = defaultdict(Counter)     # jmp_eip → Counter(hedef_eip)
for tag in ('v392b', 'v392c'):
    ring = []
    for line in open(f'{WORK}/v379/{tag}_olay_ring.txt'):
        m = re.match(r'^#(\d+) 0x([0-9a-f]+): (.*)$', line.strip())
        if m:
            ring.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    for (n1, e1, t1), (n2, e2, t2) in zip(ring, ring[1:]):
        m = JMPREG_RE.match(t1)
        if m:
            jmp_hedef[e1][e2] += 1
top_jmp = sum(sum(c.values()) for c in jmp_hedef.values())
tekil_jmp = len(jmp_hedef)
coklu = sum(1 for c in jmp_hedef.values() if len(c) > 1)
R(f'   yürütülen jmp-reg: {top_jmp:,} kez · tekil jmp-site: {tekil_jmp} · '
  f'çoklu-hedefli: {coklu}')
hedef_dag = Counter()
for e1, c in jmp_hedef.items():
    for h in c:
        hedef_dag['.UzA0' if h < 0x10505000 else
                   '.UzA2' if h < 0x10bf7000 else 'diğer'] += 1
R(f'   hedef (site×yol) bölüm dağılımı: {dict(hedef_dag)}')

# ---------- 2) statik süpürme + jmp-reg kırık adayları ----------
R('')
R('2) STATİK SÜPÜRME — jmp-reg kırık adayları (.UzA0 + .UzA2):')


def statik_yuru_kayit(load_va, Rg, kaynak, maks_adim=120):
    """V394-1 yürüyüşçüsü + kırık anında durum kaydı."""
    if not dosyede(load_va):
        return ('kirildi', 'bolge-disi', None)
    va = load_va
    ins = insn_ala(va)
    if not ins or ins[0] != 'mov' or ins[1] != f'{Rg}, dword ptr [{kaynak}]':
        return ('kirildi', 'hizalama', None)
    va += ins[2]
    boru, belirsiz = [], 0
    son_load, ilerleme, coklu = load_va, 0, False
    kirik_durum = None
    for _ in range(maks_adim):
        ins = insn_ala(va)
        if not ins:
            return ('kirildi', 'insn-yok', None)
        mn, ops, boy = ins
        if mn == 'mov' and re.match(rf'^{Rg}, dword ptr \[(esi|edi)\]$', ops):
            boru, son_load, ilerleme, coklu = [], va, 0, True
            kaynak = re.match(rf'^{Rg}, dword ptr \[(esi|edi)\]$', ops).group(1)
            va += boy
            continue
        if mn == 'mov' and ops.startswith(Rg + ','):
            return ('kirildi', 'Rg-ezildi', None)
        if mn == 'xchg' and Rg in ops:
            return ('kirildi', 'xchg', None)
        if mn == 'xor' and ops == f'{Rg}, ebx':
            va += boy
            continue
        if mn == 'xor' and ops == f'ebx, {Rg}':
            if add_kuyruk_var(va + boy, Rg):
                return ('dispatch', tuple(boru), va, None, None, belirsiz,
                        son_load, ilerleme, coklu)
            return ('mutasyon', tuple(boru), va, belirsiz, son_load, ilerleme, coklu)
        if mn == 'jmp':
            m = JMPREG_OPS.match(ops)
            if m:
                kirik_durum = (va, m.group(1), list(boru), ilerleme, son_load,
                               coklu, kaynak, belirsiz)
                return ('kirildi', f'jmp-{m.group(1)}', kirik_durum)
            if not JMP_RE.match(ops):
                return ('kirildi', f'jmp-{ops}', None)
            va = int(ops, 16)
            if not dosyede(va):
                return ('kirildi', 'jmp-disari', None)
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
    return ('kirildi', 'adim-limiti', None)


def surepurme(bolum_adi, lo, hi):
    aday = []
    md_swp = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md_swp.skipdata = True
    buf = sing_imaj(lo, hi - lo)
    for i in md_swp.disasm(buf, lo):
        m = YUKLE_RE.match(f'{i.mnemonic} {i.op_str}')
        if m:
            aday.append((i.address, m.group(1), m.group(2)))
    kiriklar, sinif = [], Counter()
    gorulen = set()
    for (a, Rg, kaynak) in aday:
        if (a, Rg, kaynak) in gorulen:
            continue
        gorulen.add((a, Rg, kaynak))
        sonuc = statik_yuru_kayit(a, Rg, kaynak)
        if sonuc[0] == 'kirildi' and sonuc[1].startswith('jmp-') and \
           sonuc[2] is not None:
            kiriklar.append({'load_eip': a, 'R': Rg, 'kaynak': kaynak,
                             'jmp_eip': sonuc[2][0], 'jmp_reg': sonuc[2][1],
                             'boru': sonuc[2][2], 'ilerleme': sonuc[2][3],
                             'son_load': sonuc[2][4], 'coklu': sonuc[2][5],
                             'kaynak2': sonuc[2][6], 'belirsiz': sonuc[2][7]})
        else:
            sinif[sonuc[0] if sonuc[0] != 'kirildi' else sonuc[1]] += 1
    R(f'   {bolum_adi}: {len(aday):,} aday · jmp-reg kırığı: {len(kiriklar)} · '
      f'diğer: {dict(sinif)}')
    return kiriklar


UZ0 = (BASE + SEC['.UzA0'][0], BASE + SEC['.UzA0'][0] + min(SEC['.UzA0'][1], SEC['.UzA0'][3]))
UZ2 = (BASE + SEC['.UzA2'][0], BASE + SEC['.UzA2'][0] + min(SEC['.UzA2'][1], SEC['.UzA2'][3]))
kiriklar = surepurme('.UzA0', *UZ0) + surepurme('.UzA2', *UZ2)
R(f'   TOPLAM jmp-reg kırık aday: {len(kiriklar)}')
R(f'   kırık dağılımı: {Counter(k["jmp_reg"] for k in kiriklar)}')

# ---------- 3) dinamik hedefle devam ----------
R('')
R('3) DİNAMİK HEDEFLE YÜRÜYÜŞE DEVAM:')


def yuruyen_devam(va, Rg, kaynak, boru, ilerleme, son_load, coklu, belirsiz,
                  maks_adim=120):
    """jmp-reg hedefinden yürüyüşe devam — aynı kurallar."""
    if not dosyede(va):
        return ('kirildi', 'hedef-dosya-dışı', None)
    for _ in range(maks_adim):
        ins = insn_ala(va)
        if not ins:
            return ('kirildi', 'insn-yok', None)
        mn, ops, boy = ins
        if mn == 'mov' and re.match(rf'^{Rg}, dword ptr \[(esi|edi)\]$', ops):
            boru, son_load, ilerleme, coklu = [], va, 0, True
            kaynak = re.match(rf'^{Rg}, dword ptr \[(esi|edi)\]$', ops).group(1)
            va += boy
            continue
        if mn == 'mov' and ops.startswith(Rg + ','):
            return ('kirildi', 'Rg-ezildi', None)
        if mn == 'xchg' and Rg in ops:
            return ('kirildi', 'xchg', None)
        if mn == 'xor' and ops == f'{Rg}, ebx':
            va += boy
            continue
        if mn == 'xor' and ops == f'ebx, {Rg}':
            if add_kuyruk_var(va + boy, Rg):
                return ('dispatch', tuple(boru), va, None, None, belirsiz,
                        son_load, ilerleme, coklu)
            return ('mutasyon', tuple(boru), va, belirsiz, son_load, ilerleme, coklu)
        if mn == 'jmp':
            m = JMPREG_OPS.match(ops)
            if m:
                return ('kirildi', f'jmp-{m.group(1)}-2', None)
            if not JMP_RE.match(ops):
                return ('kirildi', f'jmp-{ops}', None)
            va = int(ops, 16)
            if not dosyede(va):
                return ('kirildi', 'jmp-disari', None)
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
    return ('kirildi', 'adim-limiti', None)


sonuc_say = Counter()
cozulen_tablo = {}
coklu_hedef_say = 0
for k in kiriklar:
    hedefler = jmp_hedef.get(k['jmp_eip'])
    if not hedefler:
        sonuc_say['dinamik-yürütülmedi'] += 1
        continue
    if len(hedefler) > 1:
        coklu_hedef_say += 1
    tamam = None
    for hedef in hedefler:
        s = yuruyen_devam(hedef, k['R'], k['kaynak2'], list(k['boru']),
                          k['ilerleme'], k['son_load'], k['coklu'],
                          k['belirsiz'])
        if s[0] in ('dispatch', 'mutasyon'):
            tamam = s
            break
    if tamam:
        sinif = tamam[0]
        boru = [list(x) for x in tamam[1]]
        xor_eip = tamam[2]
        sonuc_say[f'ÇÖZÜLDÜ→{sinif}'] += 1
        cozulen_tablo[f'0x{k["load_eip"]:08x}|{k["R"]}|{k["kaynak"]}'] = {
            'load_eip': f'0x{k["load_eip"]:08x}', 'R': k['R'],
            'kaynak': k['kaynak'], 'sinif': sinif, 'boru': boru,
            'xor_eip': f'0x{xor_eip:08x}',
            'jmp_eip': f'0x{k["jmp_eip"]:08x}', 'jmp_reg': k['jmp_reg'],
            'dinamik_hedef': [f'0x{h:08x}' for h in hedefler],
            'coklu_hedef': len(hedefler) > 1,
            'kaynak_ilerleme': tamam[6] if sinif == 'dispatch' else tamam[5],
            'coklu_yukleme': tamam[7] if sinif == 'dispatch' else tamam[6]}
    else:
        sonuc_say['hedeften-de-kırıldı'] += 1

R(f'   {dict(sonuc_say)}')
R(f'   çoklu-hedefli jmp-reg: {coklu_hedef_say}')

# ---------- 4) farm envanter güncellemesi ----------
R('')
R('4) FARM/ENVANTER GÜNCELLEMESİ:')
FARM_LO, FARM_HI = 0x10bee200, 0x10bf6200
farm_ic = [k for k in cozulen_tablo.values()
           if FARM_LO <= int(k['load_eip'], 16) < FARM_HI or
           FARM_LO <= int(k['xor_eip'], 16) < FARM_HI]
R(f'   çözülen sitelerden farm bölgesinde: {len(farm_ic)}')
# jmp-reg hedeflerinden farm'a düşenler
farm_hedef = sum(1 for e1, c in jmp_hedef.items()
                 for h in c if FARM_LO <= h < FARM_HI)
R(f'   dinamik jmp-reg hedeflerinden farm bölgesine: {farm_hedef}')

SONUC = {
    'dinamik_jmpreg': {'toplam_yurutme': int(top_jmp), 'tekil_site': tekil_jmp,
                       'coklu_hedefli_site': coklu,
                       'hedef_bolum': dict(hedef_dag)},
    'kirik_aday': len(kiriklar),
    'kirik_dagilim': dict(Counter(k['jmp_reg'] for k in kiriklar)),
    'cozum': dict(sonuc_say),
    'coklu_hedef_jmpreg': coklu_hedef_say,
    'cozulen_tablo_say': len(cozulen_tablo),
    'farm_icinde_cozulen': len(farm_ic),
    'farm_hedef_sayisi': farm_hedef,
    'tablo': cozulen_tablo,
    'rapor': RAP,
}
json.dump(SONUC, open(f'{WORK}/v380/v395_jmpreg_cozum.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R(f'→ work/v380/v395_jmpreg_cozum.json ({len(cozulen_tablo)} site çözüldü)')
