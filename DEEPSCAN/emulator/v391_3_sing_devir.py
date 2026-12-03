#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-3: MOB YÖNTEMLERİNİN SING (Singularity_final) DÖKÜMÜNE DEVİRİ.
V390 raporundaki görev: "uzak-zincir kataloğu + SafVM yöntemlerini SING
dökümüne uygula (fark tablosu: boru alfabeleri + tramplen adresleri)".

MOB'da geliştirilen ve buraya taşınan yöntemler:
  Y156 (V388): dispatch-kuyruğu modeli  mov R,[esi|edi] → boru → xor ebx,R →
               add ebp,R → jmp ebp / push ebp;ret
  Y159 (V389): statik site→boru tam envanteri (doğrusal skipdata süpürme +
               hizalı yürüyüş) — dispatch vs mutasyon-only ayrımı
  Y161 (V390): uzak-zincir kuyruk kataloğu (add ebp,R'den terminale sembolik
               yürüyüş) + mutlak-VIP çapaları
  Y162 (V391-1): 16-bit idiom ailesi (D1-D5) — name-fazı mini-dispatch

SING tarafında runtime kanal YOK (yalnız statik imaj) ⟹ taşıma tamamen
statik. Kanıt temeli: v389_1a, MOB'da .retard1 statik-dosya ≡ runtime-dump
eşitliğini göstermişti — statik imaj = yürütülen imaj (anti-statik kapanmış).

Çıktılar:
  work/v380/v391_sing_site_boru.json    SING site→boru envanteri
  work/v380/v391_sing_uzak_zincir.json  SING uzak-zincir kuyruk kataloğu
  work/v380/v391_mob_sing_fark.json     MOB↔SING fark tablosu (ana teslim)
"""
import json, re, struct
from collections import Counter
import capstone
import pefile

WORK = '/home/z/my-project/work'
BASE = 0x10000000
M32 = 0xFFFFFFFF

MOB_DOSYA = f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll'
MOB_DUMP = open(f'{WORK}/v378/sing_runtime_dump.bin', 'rb').read()   # MOB runtime imajı
SING_DOSYA = f'{WORK}/binaries/Singularity_final.UNPACKED.dll'
SING_B = open(SING_DOSYA, 'rb').read()

_pe = pefile.PE(SING_DOSYA)
SEC = {}
for s in _pe.sections:
    SEC[s.Name.decode().rstrip('\0')] = (s.VirtualAddress, s.Misc_VirtualSize,
                                         s.PointerToRawData, s.SizeOfRawData)
IMG_HI = BASE + _pe.OPTIONAL_HEADER.SizeOfImage

# dosya-destekli VA aralıkları (yürüyüş sınırı)
BOLGELER = []
for va0, vs, ptr, rs in SEC.values():
    if rs > 0:
        BOLGELER.append((BASE + va0, BASE + va0 + min(vs, rs)))
BOLGELER.sort()


def dosyede(va):
    return any(lo <= va < hi for lo, hi in BOLGELER)


def sing_imaj(va, n=16):
    """SING statik dosyadan va'dan n bayt (dosya-destekliyse)."""
    for lo, hi in BOLGELER:
        if lo <= va < hi:
            ptr = None
            for name, (va0, vs, p, rs) in SEC.items():
                if BASE + va0 == lo:
                    ptr = p
                    break
            if ptr is None:
                return None
            off = ptr + (va - lo)
            return SING_B[off:off + n]
    return None


# MOB tarafı: .retard1 sınırları (16-bit idiom sayımı için)
_peM = pefile.PE(MOB_DOSYA)
for s in _peM.sections:
    if s.Name.decode().rstrip('\0') == '.retard1':
        M_R1 = (BASE + s.VirtualAddress, BASE + s.VirtualAddress + min(s.Misc_VirtualSize, s.SizeOfRawData))
UZ0, VS0, RP0, RS0 = SEC['.UzA0']
S_UZA0 = (BASE + UZ0, BASE + UZ0 + min(VS0, RS0))

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


R(f'SING imaj: {SING_DOSYA.split("/")[-1]} · SizeOfImage {IMG_HI - BASE:#x} · '
  f'.UzA0 [{S_UZA0[0]:#x},{S_UZA0[1]:#x}) = {S_UZA0[1]-S_UZA0[0]:,} bayt')
R(f'MOB karşılaştırma tarafı: v389_site_boru.json + v390_uzak_zincir.json + '
  f'.retard1 [{M_R1[0]:#x},{M_R1[1]:#x})')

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
    if len(_dis_cache) > 500_000:
        _dis_cache.clear()
    _dis_cache[va] = r
    return r


# ---------------- Y156/Y159: statik site→boru yürüyücüsü (V389 taşıması) ----------------
YUKLE_RE = re.compile(r'^mov (e(?:ax|cx|dx|si|di)), dword ptr \[(esi|edi)\]$')
OP_RE = re.compile(r'^(sub|add|xor|rol|ror|not|neg|dec|inc|bswap|and|or|shr)\s+(.+)$')
LEA_RE = re.compile(r'^lea (e(?:ax|cx|dx|si|di)), \[(e(?:ax|cx|dx|si|di)) ([+-]) (0x[0-9a-f]+|\d+)\]$')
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


def add_kuyruk_bul(va, Rg, adim=14, kuyruk_adim=40):
    gorus = 0
    while gorus < adim:
        ins = insn_ala(va)
        if not ins:
            return None
        mn, ops, boy = ins
        if mn == 'jmp':
            if not JMP_RE.match(ops):
                return None
            va = int(ops, 16)
            gorus += 1
            continue
        if mn == 'add' and ops == f'ebp, {Rg}':
            va3, g3 = va + boy, 0
            while g3 < kuyruk_adim:
                ins3 = insn_ala(va3)
                if not ins3:
                    return (va, 'uzak-bilinmiyor')
                mn3, ops3, boy3 = ins3
                if mn3 == 'jmp' and ops3 == 'ebp':
                    return (va, 'jmp-ebp')
                if mn3 == 'push' and ops3 == 'ebp':
                    ins4 = insn_ala(va3 + boy3)
                    if ins4 and ins4[0] == 'ret':
                        return (va, 'push-ebp-ret')
                    return (va, 'uzak-bilinmiyor')
                if mn3 == 'jmp':
                    if not JMP_RE.match(ops3):
                        return (va, 'uzak-jmp-reg')
                    va3 = int(ops3, 16)
                    g3 += 1
                    continue
                va3 += boy3
                g3 += 1
            return (va, 'uzak-zincir')
        va += boy
        gorus += 1
    return None


def statik_boru(load_va, Rg, kaynak, maks_adim=120):
    if not dosyede(load_va):
        return None
    va = load_va
    ins = insn_ala(va)
    if not ins or ins[0] != 'mov' or ins[1] != f'{Rg}, dword ptr [{kaynak}]':
        return None
    va += ins[2]
    boru, belirsiz = [], 0
    son_load, ilerleme, coklu = load_va, 0, False
    for _ in range(maks_adim):
        ins = insn_ala(va)
        if not ins:
            return None
        mn, ops, boy = ins
        if mn == 'mov' and re.match(rf'^{Rg}, dword ptr \[(esi|edi)\]$', ops):
            boru, son_load, ilerleme, coklu = [], va, 0, True
            kaynak = re.match(rf'^{Rg}, dword ptr \[(esi|edi)\]$', ops).group(1)
            va += boy
            continue
        if mn == 'mov' and ops.startswith(Rg + ','):
            return None
        if mn == 'xchg' and Rg in ops:
            return None
        if mn == 'xor' and ops == f'{Rg}, ebx':
            va += boy
            continue
        if mn == 'xor' and ops == f'ebx, {Rg}':
            k = add_kuyruk_bul(va + boy, Rg)
            if not k:
                return ('MUTASYON', va, None, None, belirsiz, son_load, ilerleme, coklu)
            return (tuple(boru), va, k[0], k[1], belirsiz, son_load, ilerleme, coklu)
        if mn == 'jmp':
            if not JMP_RE.match(ops):
                return None
            va = int(ops, 16)
            if not dosyede(va):
                return None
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
    return None


# ---------------- 1) TAM ENVANTER: .UzA0 süpürme ----------------
R('')
R('1) SING STATİK SİTE→BORU ENVANTERİ (.UzA0 skipdata süpürme):')
aday = []
md_swp = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md_swp.skipdata = True
buf = sing_imaj(S_UZA0[0], S_UZA0[1] - S_UZA0[0])
for i in md_swp.disasm(buf, S_UZA0[0]):
    m = YUKLE_RE.match(f'{i.mnemonic} {i.op_str}')
    if m:
        aday.append((i.address, m.group(1), m.group(2)))
R(f'   süpürme → {len(aday):,} [esi/edi] yükleme adayı')

envanter, mutasyon_site = {}, {}
for (a, Rg, kaynak) in aday:
    if (a, Rg, kaynak) in envanter:
        continue
    s = statik_boru(a, Rg, kaynak)
    if not s:
        continue
    if s[0] == 'MUTASYON':
        mutasyon_site[(a, Rg, kaynak)] = {'xor_eip': s[1]}
    else:
        envanter[(a, Rg, kaynak)] = {'boru': s[0], 'xor_eip': s[1], 'add_eip': s[2],
                                     'kuyruk': s[3], 'belirsiz': s[4],
                                     'son_load': s[5], 'ilerleme': s[6], 'coklu': s[7]}
kuyruk_say = Counter(v['kuyruk'] for v in envanter.values())
R(f'   DISPATCH sitesi: {len(envanter)} · mutasyon-only (add ebpsiz): {len(mutasyon_site)}')
R(f'   kuyruk tipleri: {dict(kuyruk_say)}')
boru_tekil = Counter(v['boru'] for v in envanter.values())
R(f'   tekil boru: {len(boru_tekil)} · en sık 5:')
for b, c in boru_tekil.most_common(5):
    R(f'     ×{c}: {list(b)}')

SONUC['envanter'] = {
    'aday_yukleme': len(aday), 'dispatch_site': len(envanter),
    'mutasyon_site': len(mutasyon_site), 'kuyruk': dict(kuyruk_say),
    'tekil_boru': len(boru_tekil),
    'boru_uzunluk_dagilim': dict(sorted(Counter(len(v['boru']) for v in envanter.values()).items())),
    'R_dagilim': dict(Counter(k[1] for k in envanter)),
    'kaynak_dagilim': dict(Counter(k[2] for k in envanter)),
    'en_sik_boru': [[list(b), c] for b, c in boru_tekil.most_common(10)],
}

tablo_cikti = {}
for k, v in sorted(envanter.items()):
    tablo_cikti[f'0x{k[0]:08x}|{k[1]}|{k[2]}'] = {
        'load_eip': hex(k[0]), 'R': k[1], 'kaynak': k[2],
        'boru': [list(o) for o in v['boru']], 'xor_eip': hex(v['xor_eip']),
        'add_eip': hex(v['add_eip']) if v['add_eip'] else None,
        'kuyruk': v['kuyruk'], 'belirsizlik': v['belirsiz'],
        'son_yukleme': hex(v['son_load']), 'kaynak_ilerleme': v['ilerleme'],
        'coklu_yukleme': v['coklu']}
json.dump({'istatistik': SONUC['envanter'], 'tablo': tablo_cikti},
          open(f'{WORK}/v380/v391_sing_site_boru.json', 'w'), indent=1, ensure_ascii=False)

# ---------------- 2) UZAK-ZİNCİR KUYRUK KATALOĞU (Y161 taşıması) ----------------
R('')
R('2) UZAK-ZİNCİR KUYRUK KATALOĞU (add ebp,R → terminal sembolik yürüyüş):')
add_index = {}
for k, v in envanter.items():
    if v['add_eip']:
        add_index[v['add_eip']] = k

LEA_ESP_RE = re.compile(r'^(e(?:ax|bx|cx|dx|si|di)), \[esp ([+-]) (0x[0-9a-f]+|\d+)\]$')
LEA_EBP_ABS = re.compile(r'^ebp, \[(0x[0-9a-f]+)\]$')
LEA_EBP_REL = re.compile(r'^ebp, \[ebp ([+-]) (0x[0-9a-f]+|\d+)\]$')
LEA_ESI_REL = re.compile(r'^(esi|edi), \[(esi|edi) ([+-]) (0x[0-9a-f]+|\d+)\]$')
REGS = ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')


def kuyruk_yuru(add_eip, Rg, maks_adim=900, maks_ziplama=90):
    va = add_eip
    ins = insn_ala(va)
    if not ins or not (ins[0] == 'add' and ins[1] == f'ebp, {Rg}'):
        return None
    va += ins[2]
    sabitler, ic_ice, kararlar = [], [], []
    esi_net, ebp_sinif, sabit_toplam = 0, 'const', 0
    reg_sinif = {'esi': 'stream', 'edi': 'stream', 'esp': 'stack', 'ebp': 'vip'}
    yigin = []
    ziplama = adim = jcc_say = 0
    bekleyen = None
    while adim < maks_adim and ziplama < maks_ziplama:
        ins = insn_ala(va)
        if not ins:
            return {'durum': 'cozulemedi', 'neden': 'insn-yok', 'adim': adim}
        mn, ops, boy = ins
        adim += 1
        nxt = va + boy
        if mn == 'jmp' and ops == 'ebp':
            return {'durum': 'cozuldu', 'kuyruk_tip': 'jmp-ebp', 'kuyruk_eip': va,
                    'sabitler': sabitler, 'sabit_toplam': sabit_toplam, 'ic_ice': ic_ice,
                    'esi_net': esi_net, 'ebp_sinif': ebp_sinif, 'adim': adim,
                    'jcc': jcc_say, 'kararlar': kararlar}
        if mn == 'push' and ops == 'ebp':
            i2 = insn_ala(nxt)
            if i2 and i2[0] == 'ret':
                return {'durum': 'cozuldu', 'kuyruk_tip': 'push-ebp-ret', 'kuyruk_eip': va,
                        'sabitler': sabitler, 'sabit_toplam': sabit_toplam, 'ic_ice': ic_ice,
                        'esi_net': esi_net, 'ebp_sinif': ebp_sinif, 'adim': adim,
                        'jcc': jcc_say, 'kararlar': kararlar}
        if mn == 'jmp':
            if not JMP_RE.match(ops):
                return {'durum': 'cozulemedi', 'neden': f'jmp {ops}', 'adim': adim,
                        'kuyruk_eip': va, 'ic_ice': ic_ice, 'sabitler': sabitler}
            va = int(ops, 16)
            if not dosyede(va):
                return {'durum': 'cozulemedi', 'neden': 'jmp-disari', 'adim': adim,
                        'ic_ice': ic_ice, 'sabitler': sabitler}
            ziplama += 1
            continue
        if mn in ('ret', 'retf', 'iret', 'hlt', 'int3', 'ud2', 'syscall', 'sysenter'):
            return {'durum': 'cozulemedi', 'neden': mn, 'adim': adim,
                    'kuyruk_eip': va, 'ic_ice': ic_ice, 'sabitler': sabitler}
        if mn.startswith('j'):
            jcc_say += 1
            if bekleyen and JMP_RE.match(ops):
                tur = bekleyen
                alinir = mn in ('ja', 'jae', 'jg', 'jge', 'jnbe', 'jnb')
                alinmaz = mn in ('jb', 'jbe', 'jl', 'jle', 'jnae', 'jna')
                if tur == 'above' and alinir:
                    kararlar.append((hex(va), mn, 'kesin-alindi'))
                    va = int(ops, 16)
                    ziplama += 1
                    bekleyen = None
                    continue
                if tur == 'below' and alinmaz:
                    kararlar.append((hex(va), mn, 'kesin-alinmadi'))
                    bekleyen = None
                    va = nxt
                    continue
            va = nxt
            bekleyen = None
            continue
        if mn in ('add', 'sub') and ops.startswith('ebp, '):
            arg = ops[5:].strip()
            if IMM_RE.match(arg):
                v = int(arg, 0) * (1 if mn == 'add' else -1)
                sabitler.append((hex(va), mn, v))
                sabit_toplam += v
            elif va in add_index:
                ic_ice.append(add_index[va])
                ebp_sinif = 'dinamik' if ebp_sinif == 'const' else ebp_sinif
            else:
                ebp_sinif = 'dinamik'
                sabitler.append((hex(va), f'add-ebp-{arg}', None))
            va = nxt
            continue
        if mn in ('inc', 'dec') and ops == 'ebp':
            v = 1 if mn == 'inc' else -1
            sabitler.append((hex(va), mn, v))
            sabit_toplam += v
            va = nxt
            continue
        if mn == 'xchg' and 'ebp' in ops:
            ebp_sinif = 'ezildi'
            va = nxt
            continue
        if mn == 'mov' and ops.startswith('ebp, '):
            arg = ops[5:].strip()
            if arg == 'esp':
                ebp_sinif = 'stack'
                sabitler.append((hex(va), 'mov-ebp-esp', None))
            elif IMM_RE.match(arg):
                ebp_sinif = 'anchor'
                sabitler.append((hex(va), 'mov-ebp-imm', int(arg, 0)))
            else:
                ebp_sinif = 'ezildi'
                sabitler.append((hex(va), 'mov-ebp', arg))
            va = nxt
            continue
        if mn == 'lea' and ops.startswith('ebp, '):
            m = LEA_EBP_ABS.match(ops)
            if m:
                sabitler.append((hex(va), 'lea-ebp-abs', int(m.group(1), 16)))
                ebp_sinif = 'anchor'
                va = nxt
                continue
            m = LEA_EBP_REL.match(ops)
            if m:
                v = int(m.group(2), 0) * (1 if m.group(1) == '+' else -1)
                sabitler.append((hex(va), 'lea', v))
                sabit_toplam += v
                va = nxt
                continue
            ebp_sinif = 'ezildi'
            va = nxt
            continue
        if mn in ('inc', 'dec') and ops in ('esi', 'edi'):
            if ops == 'esi' and esi_net is not None:
                esi_net += 1 if mn == 'inc' else -1
            va = nxt
            continue
        if mn in ('add', 'sub') and ops[:4] in ('esi,', 'edi,'):
            if ops[:3] == 'esi':
                arg = ops[5:].strip()
                if esi_net is not None and IMM_RE.match(arg):
                    esi_net += int(arg, 0) * (1 if mn == 'add' else -1)
                elif not IMM_RE.match(arg):
                    esi_net = None
            va = nxt
            continue
        if mn == 'lea':
            m = LEA_ESI_REL.match(ops)
            if m:
                if m.group(1) == 'esi' and m.group(2) == 'esi' and esi_net is not None:
                    esi_net += int(m.group(4), 0) * (1 if m.group(3) == '+' else -1)
                va = nxt
                continue
        if mn == 'push' and ops in REGS:
            yigin.append(ops)
            va = nxt
            continue
        if mn == 'pop' and ops in REGS:
            if ops == 'esi':
                if esi_net is not None:
                    if 'esi' in yigin:
                        yigin.remove('esi')
                    else:
                        esi_net = None
            elif ops == 'ebp' and ebp_sinif == 'stack':
                ebp_sinif = 'ezildi'
            va = nxt
            continue
        if (mn in ('mov', 'xchg')) and re.match(r'^(esi|edi), ', ops):
            esi_net = None
            va = nxt
            continue
        if mn == 'mov' and ops.endswith(', esp') and ops.count(', ') == 1:
            hedef = ops.split(', ')[0]
            if hedef in ('eax', 'ebx', 'ecx', 'edx'):
                reg_sinif[hedef] = 'stackish'
            va = nxt
            continue
        if mn == 'lea':
            m = LEA_ESP_RE.match(ops)
            if m and m.group(1) in ('eax', 'ebx', 'ecx', 'edx'):
                reg_sinif[m.group(1)] = 'stackish'
            va = nxt
            continue
        if mn == 'cmp':
            bekleyen = None
            parca = [p.strip() for p in ops.split(', ')]
            if len(parca) == 2:
                s0 = reg_sinif.get(parca[0], '?')
                s1 = reg_sinif.get(parca[1], '?')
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
                reg_sinif[parca[0]] = 'sifir'
            elif len(parca) == 2:
                if parca[1] in reg_sinif and parca[0] in ('eax', 'ebx', 'ecx', 'edx'):
                    reg_sinif[parca[0]] = reg_sinif[parca[1]]
                elif parca[0] in ('eax', 'ebx', 'ecx', 'edx'):
                    reg_sinif.pop(parca[0], None)
            va = nxt
            continue
        if mn == 'mov' and ops.count(', ') == 1:
            parca = [p.strip() for p in ops.split(', ')]
            if len(parca) == 2:
                hedef, kaynak2 = parca
                if hedef in ('eax', 'ebx', 'ecx', 'edx'):
                    if kaynak2 in reg_sinif:
                        reg_sinif[hedef] = reg_sinif[kaynak2]
                    else:
                        reg_sinif.pop(hedef, None)
            va = nxt
            continue
        if mn.startswith('rep') or mn in ('movsb', 'movsw', 'movsd', 'stosb', 'lodsb'):
            esi_net = None
            va = nxt
            continue
        va = nxt
    return {'durum': 'limit', 'adim': adim, 'ic_ice': ic_ice, 'sabitler': sabitler}


uzak = {k: v for k, v in envanter.items() if v['kuyruk'] == 'uzak-zincir'}
katalog, durum_say, terminal_say = {}, Counter(), Counter()
for k, v in uzak.items():
    sonuc = kuyruk_yuru(v['add_eip'], k[1])
    katalog[f'0x{k[0]:08x}|{k[1]}|{k[2]}'] = sonuc if sonuc else {'durum': 'hata'}
    durum_say[katalog[f'0x{k[0]:08x}|{k[1]}|{k[2]}']['durum']] += 1
    if katalog[f'0x{k[0]:08x}|{k[1]}|{k[2]}']['durum'] == 'cozuldu':
        terminal_say[(katalog[f'0x{k[0]:08x}|{k[1]}|{k[2]}']['kuyruk_tip'],
                      katalog[f'0x{k[0]:08x}|{k[1]}|{k[2]}']['kuyruk_eip'])] += 1
cozuldu = [k for k in katalog if katalog[k]['durum'] == 'cozuldu']
sabitli = [k for k in cozuldu if katalog[k]['sabitler']]
ic_ice_toplam = sum(len(katalog[k]['ic_ice']) for k in cozuldu)
dinamik_ebp = [k for k in cozuldu if katalog[k]['ebp_sinif'] != 'const']
kararli = [k for k in cozuldu if any(kd[2].startswith('kesin') for kd in katalog[k]['kararlar'])]
R(f'   uzak-zincir site: {len(uzak)} · çözüldü: {len(cozuldu)} · durumlar: {dict(durum_say)}')
R(f'   terminal yakınsaması (tip,eip) en sık 8: '
  + ', '.join(f'({t[0]},0x{t[1]:x})×{c}' for t, c in terminal_say.most_common(8)))
R(f'   sabit-katkılı: {len(sabitli)} · iç-içe δ-segment: {ic_ice_toplam} · '
  f'EBP sabit-dışı: {len(dinamik_ebp)} · kesin-jcc kararlı: {len(kararli)}')
ebp_sinif_dag = Counter(katalog[k]['ebp_sinif'] for k in cozuldu)
R(f'   EBP sınıf dağılımı: {dict(ebp_sinif_dag)}')
SONUC['uzak_zincir'] = {
    'site': len(uzak), 'cozuldu': len(cozuldu), 'durumlar': dict(durum_say),
    'terminal_en_sik': [[t[0], hex(t[1]), c] for t, c in terminal_say.most_common(10)],
    'sabitli': len(sabitli), 'ic_ice_toplam': ic_ice_toplam,
    'ebp_dinamik_sinif': len(dinamik_ebp), 'kesin_jcc_kararli': len(kararli),
    'ebp_sinif_dagilim': dict(ebp_sinif_dag)}
json.dump(katalog, open(f'{WORK}/v380/v391_sing_uzak_zincir.json', 'w'),
          indent=1, ensure_ascii=False)

# ---------------- 3) MUTLAK-VIP ÇAPALARI + 16-BİT İDİOM SAYIMI ----------------
R('')
R('3) MUTLAK-VIP ÇAPALARI (.UzA0 süpürme) + 16-BİT İDİOM AİLESİ (Y162):')
capa_lea, capa_movesp = [], []
for i in md_swp.disasm(buf, S_UZA0[0]):
    t = f'{i.mnemonic} {i.op_str}'
    m = re.match(r'^lea ebp, \[(0x[0-9a-f]+)\]$', t)
    if m:
        capa_lea.append((i.address, int(m.group(1), 16)))
    if t == 'mov ebp, esp':
        capa_movesp.append(i.address)
kendi = [(a, imm) for a, imm in capa_lea if imm == a]
R(f'   lea ebp,[imm]: {len(capa_lea)} · KENDİ-ADRESİNE eşiti: {len(kendi)} '
  f'→ {[hex(a) for a, _ in kendi]}')
R(f'   mov ebp,esp (aday): {len(capa_movesp)}')
SONUC['capalar'] = {'lea_ebp_imm': len(capa_lea), 'kendi_adresine': len(kendi),
                    'kendi_adresler': [hex(a) for a, _ in kendi],
                    'mov_ebp_esp_aday': len(capa_movesp)}


def idiom_sayim(imaj_buf, lo):
    """16-bit mini-dispatch idiom ailesi (V391-1 D1-D5) + temel yapı taşları."""
    say = Counter()
    for i in md_swp.disasm(imaj_buf, lo):
        t = f'{i.mnemonic} {i.op_str}'
        if re.match(r'^movzx e?(ax|bx|cx|dx|si|di), word ptr \[(esi|edi)\]$', t):
            say['movzx R16,[esi/edi]'] += 1
        elif re.match(r'^mov (ax|bx|cx|dx|si|di), word ptr \[(esi|edi)\]$', t):
            say['mov R16,[esi/edi]'] += 1
        elif re.match(r'^xor (ax|cx|dx|si|di), bx$', t):
            say['xor R16,bx (keymix)'] += 1
        elif re.match(r'^xor bx, (ax|cx|dx|si|di)$', t):
            say['xor bx,R16 (anahtar evrimi D1)'] += 1
        elif re.match(r'^(add|sub) bx, (ax|cx|dx|si|di)$', t):
            say['add/sub bx,R16 (D1)'] += 1
        elif re.match(r'^mov (word|byte) ptr \[(esi|edi)\], ', t):
            say['mov [esi/edi],R geri-yazma (D4)'] += 1
    return say


sing_idiom = idiom_sayim(buf, S_UZA0[0])
mob_buf = MOB_DUMP[M_R1[0] - BASE:M_R1[1] - BASE]
mob_idiom = idiom_sayim(mob_buf, M_R1[0])
R('   idiom                     SING(.UzA0)   MOB(.retard1-dump)')
for k in sorted(set(sing_idiom) | set(mob_idiom)):
    R(f'   {k:34s} {sing_idiom.get(k,0):8d} {mob_idiom.get(k,0):10d}')
SONUC['idiom_16bit'] = {'sing': dict(sing_idiom), 'mob': dict(mob_idiom)}

# ---------------- 4) MOB↔SING FARK TABLOSU ----------------
R('')
R('4) FARK TABLOSU: MOB (.retard1, V389/V390 katalogları) ↔ SING (.UzA0):')
mob_tablo = json.load(open(f'{WORK}/v380/v389_site_boru.json'))
mob_env = mob_tablo['tablo']
mob_ist = mob_tablo['istatistik']['envanter']   # site/aday/tekil_boru/kuyruk bloğu
mob_zincir = json.load(open(f'{WORK}/v380/v390_uzak_zincir.json'))


def boru_alfabe(tablo):
    op_say, op_site = Counter(), Counter()
    for v in tablo.values():
        site_op = set()
        for o in v['boru']:
            op_say[o[0]] += 1
            site_op.add(o[0])
        for op in site_op:
            op_site[op] += 1
    return op_say, op_site


mob_op, mob_opsite = boru_alfabe(mob_env)
sing_op, sing_opsite = boru_alfabe(tablo_cikti)
tum_op = sorted(set(mob_op) | set(sing_op))
R('   boru-op      MOB:toplam  MOB:site  |  SING:toplam  SING:site')
for op in tum_op:
    R(f'   {op:10s} {mob_op.get(op,0):9d} {mob_opsite.get(op,0):8d} | '
      f'{sing_op.get(op,0):11d} {sing_opsite.get(op,0):9d}')
SONUC['fark_boru_alfabe'] = {
    'mob': {'toplam': dict(mob_op), 'site': dict(mob_opsite)},
    'sing': {'toplam': dict(sing_op), 'site': dict(sing_opsite)}}

# tramplen yakınsaması karşılaştırması
mob_term = Counter()
for v in mob_zincir.values():
    if v.get('durum') == 'cozuldu':
        mob_term[(v['kuyruk_tip'], v['kuyruk_eip'])] += 1
fark_tablo = {
    'boyut': {
        'MOB': {'vm_bolum': '.retard1', 'bayt': M_R1[1] - M_R1[0],
                'dispatch_site': mob_ist['site'], 'aday_yukleme': mob_ist['aday_yukleme'],
                'tekil_boru': mob_ist['tekil_boru']},
        'SING': {'vm_bolum': '.UzA0', 'bayt': S_UZA0[1] - S_UZA0[0],
                 'dispatch_site': len(envanter), 'aday_yukleme': len(aday),
                 'tekil_boru': len(boru_tekil)},
    },
    'kuyruk_tip_dagilim': {
        'MOB': mob_ist['kuyruk'], 'SING': dict(kuyruk_say)},
    'mutasyon_site': {
        'MOB': 'runtime ayrımı: 49 mutasyon-evrimi (SafVM V390/V391-1 gözlemi)',
        'SING': len(mutasyon_site)},
    'boru_alfabe_sirasi': {
        'MOB': [o for o, _ in mob_op.most_common()],
        'SING': [o for o, _ in sing_op.most_common()],
        'ortak_alfabe': sorted(set(mob_op) & set(sing_op)),
        'yalniz_MOB': sorted(set(mob_op) - set(sing_op)),
        'yalniz_SING': sorted(set(sing_op) - set(mob_op))},
    'tramplen_yakinsama': {
        'MOB': [[t[0], hex(t[1]), c] for t, c in mob_term.most_common(10)],
        'SING': [[t[0], hex(t[1]), c] for t, c in terminal_say.most_common(10)],
        'MOB_ortak_tramplen_payi': (sum(c for _, c in mob_term.most_common(2))
                                    / max(1, sum(mob_term.values()))),
        'SING_ortak_tramplen_payi': (sum(c for _, c in terminal_say.most_common(2))
                                     / max(1, sum(terminal_say.values())))},
    'capalar': {
        'MOB': {'lea_ebp_imm': 48, 'not': 'V390 (dump .retard1 süpürmesi)'},
        'SING': SONUC['capalar']},
    'idiom_16bit': SONUC['idiom_16bit'],
    'R_dagilim': {'MOB': dict(Counter(v['R'] for v in mob_env.values())),
                  'SING': dict(Counter(k[1] for k in envanter))},
    'kaynak_dagilim': {'MOB': dict(Counter(v['kaynak'] for v in mob_env.values())),
                       'SING': dict(Counter(k[2] for k in envanter))},
}
R('')
R(f"   MOB : dispatch {mob_ist['site']} site · tramplen yoğunlaşması: "
  f"{fark_tablo['tramplen_yakinsama']['MOB_ortak_tramplen_payi']*100:.0f}% "
  f"(ilk 2: {[hex(t[0][1]) for t in mob_term.most_common(2)]})")
R(f"   SING: dispatch {len(envanter)} site · tramplen yoğunlaşması: "
  f"{fark_tablo['tramplen_yakinsama']['SING_ortak_tramplen_payi']*100:.0f}% "
  f"(ilk 2: {[hex(t[0][1]) for t in terminal_say.most_common(2)]})")
ortak = fark_tablo['boru_alfabe_sirasi']['ortak_alfabe']
R(f'   ortak boru alfabesi ({len(ortak)}): {ortak}')
R(f"   yalnız MOB: {fark_tablo['boru_alfabe_sirasi']['yalniz_MOB']} · "
  f"yalnız SING: {fark_tablo['boru_alfabe_sirasi']['yalniz_SING']}")
json.dump({'istatistik': SONUC, 'fark_tablosu': fark_tablo},
          open(f'{WORK}/v380/v391_mob_sing_fark.json', 'w'), indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v391_sing_site_boru.json · v391_sing_uzak_zincir.json · '
  'v391_mob_sing_fark.json')
