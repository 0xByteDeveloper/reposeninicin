#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V389-2: STATİK SİTE→BORU TABLOSU — imaj-içi TÜM dispatch kuyruk sitelerinin
statik taranması (V389 önerisi madde 2) + dinamik (ring) doğrulaması + V379
mutasyon tablosu çapraz kontrolü (madde 1'in ön adımı).

Model (Y156, V388): dispatch kuyruğu =
    mov R, dword ptr [esi|edi]        ← akış yüklemesi (site başı)
    xor R, ebx                        ← anahtar-karışımı (boru DIŞI — modelde [kaynak]⊕k)
    <R üzerinde operasyonlar...>      ← boru (sub/add/xor/rol/ror/not/neg/inc/dec/
    ...                                  bswap/and/or/shr/lea[R±imm]/rot-cl)
    xor ebx, R                        ← anahtar evrimi (k ⊕= δ)
    add ebp, R                        ← VIP evrimi (VIP += δ)
    jmp ebp  /  push ebp; ret         ← dispatch (iki kuyruk varyantı)

Bu betik:
  0) UNPACKED dosya .retard1 ↔ runtime dump eşitliği (anti-statik kapanış kanıtı)
  1) iki ring'den (v379a-b + v378m-c) DİNAMİK dispatch olayları: (load_eip, R,
     kaynak, boru, xor_eip) — v388_1a'nın operasyon alfabelik genişletilmişi
     (bswap/and/or/shr/rot-cl eklendi — V388 kataloğunda eksikti)
  2) HİZALI statik boru çıkarma: her dinamik load_eip'ten imaj bytesıyla yürüyüş
     (koşulsuz jmp takip + jcc düşüş) → statik boru ↔ ring boru birebirliği
  3) TAM ENVANTER: .retard1 doğrusal süpürme → tüm [esi/edi] yükleme adayları →
     statik yürüyüş → kuyruğa ulaşanlar = statik dispatch siteleri (hiç
     yürütülmemişler dahil — payload programının site haznesi)
  4) V379 mutasyon tablosuyla çapraz kontrol (xor_eip anahtarıyla)
  5) work/v380/v389_site_boru.json + konsol raporu
"""
import json, re, struct
from collections import Counter, defaultdict
import capstone
import pefile

WORK = '/home/z/my-project/work'
BASE = 0x10000000
M32 = 0xFFFFFFFF
DOSYA = f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll'
DUMP = open(f'{WORK}/v378/sing_runtime_dump.bin', 'rb').read()

_pe = pefile.PE(DOSYA)
SEC = {}
for s in _pe.sections:
    SEC[s.Name.decode().rstrip('\0')] = (s.VirtualAddress, s.Misc_VirtualSize,
                                         s.PointerToRawData, s.SizeOfRawData)
R1_VA, R1_VSZ, R1_PTR, R1_RSZ = SEC['.retard1']
R1_LO = BASE + R1_VA
R1_HI = min(BASE + R1_VA + R1_VSZ, BASE + len(DUMP))   # dump 0xC00000'de kesik (V388)
_BILGI = (f'dump {len(DUMP):,} bayt (RVA 0x{len(DUMP):x}) · '
          f'SizeOfImage 0x{_pe.OPTIONAL_HEADER.SizeOfImage:x} — .retard1 taranan uç: 0x{R1_HI:08x}')

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


def imaj(va, n=16):
    return DUMP[va - BASE: va - BASE + n]


R(_BILGI)


# ---------- 0) UNPACKED dosya .retard1 ↔ dump eşitliği ----------
_r1_dosya = open(DOSYA, 'rb').read()[R1_PTR:R1_PTR + R1_RSZ]
_r1_dump = DUMP[R1_VA:R1_VA + len(_r1_dosya)]
_ayni = sum(1 for a, b in zip(_r1_dosya, _r1_dump) if a == b)
R(f'0) .retard1 STATİK DOSYA ↔ RUNTIME DUMP: {_ayni:,}/{len(_r1_dosya):,} bayt eşit '
  f'(%{100*_ayni/len(_r1_dosya):.3f}) — statik unpack imajı = yürütülen imaj')
SONUC['retard1_statik_dump_esitlik'] = {'esit': _ayni, 'toplam': len(_r1_dosya)}

# ---------- capstone ----------
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False

YUKLE_RE = re.compile(r'^mov (e(?:ax|cx|dx|si|di)), dword ptr \[(esi|edi)\]$')
OP_RE = re.compile(r'^(sub|add|xor|rol|ror|not|neg|dec|inc|bswap|and|or|shr)\s+(.+)$')
LEA_RE = re.compile(r'^lea (e(?:ax|cx|dx|si|di)), \[(e(?:ax|cx|dx|si|di)) ([+-]) (0x[0-9a-f]+)\]$')
JMP_RE = re.compile(r'^0x[0-9a-f]+$')      # op_str ('jmp' mnemonic'ı ayırında)
JCC_RE = re.compile(r'^j[a-z]+ ')


def rol(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x & M32


def ror(x, n):
    n &= 31
    return ((x >> n) | (x << (32 - n))) & M32 if n else x & M32


def c3(v):
    return struct.unpack('<I', struct.pack('<I', v))[0]  # no-op netlik


def bswap32(x):
    return struct.unpack('<I', struct.pack('>I', x))[0]


def coz_ve_uygula(x, boru):
    """boru: [(op,arg)]; x = [kaynak]⊕k. δ döndürür (rot-cl varsa None)."""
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


# ---------- talimat önbelleği + yürüyüş ----------
_dis_cache = {}


def insn_ala(va):
    """va'daki tek talimatı (mnemonic, op_str, boy) döndür."""
    if va in _dis_cache:
        return _dis_cache[va]
    for i in md.disasm(imaj(va, 16), va):
        r = (i.mnemonic, i.op_str, i.size)
        break
    else:
        r = None
    if len(_dis_cache) > 400_000:
        _dis_cache.clear()
    _dis_cache[va] = r
    return r


def op_ayristir(mn, ops, Rg):
    """talimat Rg üzerinde işlem yapıyorsa (op, arg) döndür; yoksa None.
    imm hem 0x-hem ondalık biçimde (capstone küçük değerleri ondalık yazar).
    lea Rg,[Rg±imm] → add/sub olarak alınır (v388_1a'daki kural)."""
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
    if op in ('sub', 'add', 'xor', 'and', 'or') and re.match(r'^(0x[0-9a-f]+|\d+)$', arg):
        return (op, int(arg, 0) & M32)
    if op == 'shr' and re.match(r'^(0x[0-9a-f]+|\d+)$', arg):
        return (op, int(arg, 0))
    if op in ('rol', 'ror'):
        if arg == 'cl':
            return ('rot-cl', None)
        try:
            return (op, int(arg, 0) & 31)
        except ValueError:
            return None
    return None


IMM_RE = re.compile(r'^(0x[0-9a-f]+|\d+)$')


def ilerleme_hesapla(mn, ops, kaynak):
    """kaynak (esi/edi) akış işaretçisini ilerleten talimat → imzalı delta, yoksa None."""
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
    """xor ebx,Rg'den SONRAKI va'dan: add ebp,Rg ara (sınıflama KOŞULU).
    Kuyruk tipi (jmp ebp / push ebp;ret) yalnız BİLGİDİR: VIP-birikimli
    dispatch'lerde jmp ebp sonraki handler zincirinin sonunda gelebilir.
    (add_eip, kuyruk_tipi) veya None (add yoksa → mutasyon-sitesi)."""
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
            return (va, 'uzak-zincir')      # add ebp VAR, jmp ebp pencere dışında
        va += boy
        gorus += 1
    return None


def statik_boru(load_va, Rg, kaynak, maks_adim=120):
    """load_va'dan statik yürüyüş: (boru, xor_eip, add_eip, kuyruk, belirsiz, son_load,
    ilerleme, coklu_yukleme) veya None. SON aynı-Rg yüklemesi kazanır (çok-yüklemeli
    handler'lar); kaynak (esi/edi) ilerlemesi izlenir (stream adresi = reg@xor − ilerleme)."""
    if not (R1_LO <= load_va < R1_HI):
        return None
    va = load_va
    ins = insn_ala(va)
    if not ins or ins[0] != 'mov' or ins[1] != f'{Rg}, dword ptr [{kaynak}]':
        return None                      # hizalama/yükleme uyuşmuyor
    va += ins[2]
    boru, belirsiz = [], 0
    son_load, ilerleme, coklu = load_va, 0, False
    for _ in range(maks_adim):
        ins = insn_ala(va)
        if not ins:
            return None
        mn, ops, boy = ins
        # aynı-Rg yeniden yüklemesi → boru reset (son yükleme kazanır)
        if mn == 'mov' and re.match(rf'^{Rg}, dword ptr \[(esi|edi)\]$', ops):
            boru, son_load, ilerleme, coklu = [], va, 0, True
            kaynak = re.match(rf'^{Rg}, dword ptr \[(esi|edi)\]$', ops).group(1)
            va += boy
            continue
        if mn == 'mov' and ops.startswith(Rg + ','):
            return None                  # Rg ezildi → veri-akışı kırılır
        if mn == 'xchg' and Rg in ops:
            return None
        if mn == 'xor' and ops == f'{Rg}, ebx':
            va += boy                    # anahtar-karışımı (modelde örtük)
            continue
        if mn == 'xor' and ops == f'ebx, {Rg}':
            k = add_kuyruk_bul(va + boy, Rg)
            if not k:
                return None              # mutasyon-sitesi (dispatch değil)
            return (tuple(boru), va, k[0], k[1], belirsiz, son_load, ilerleme, coklu)
        if mn == 'jmp':
            if not JMP_RE.match(ops):
                return None              # jmp reg/[mem] — izlenemez
            va = int(ops, 16)
            if not (R1_LO <= va < R1_HI):
                return None
            continue
        if JCC_RE.match(mn + ' '):
            belirsiz += 1
            va += boy                    # düşüş kolunu izle (dinamikte ~%99.6)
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


# ---------- 1) dinamik dispatch olayları (ring'lerden) ----------
KAYIT = re.compile(r'^#(\d+) 0x([0-9a-f]+): (.*)$')


def ring_oku(yol):
    s = []
    for line in open(yol):
        m = KAYIT.match(line.strip())
        if m:
            s.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return s


def dinamik_olaylar(satir):
    """ring yürütme-sırası boru çıkarma (v388_1a genişletilmiş alfabe).
    DISPATCH koşulu: xor ebx,R'den sonraki ≤8 ring girişinde add ebp,R var.
    SON aynı-Rg [esi/edi] yüklemesi kazanır; kaynak ilerlemesi izlenir."""
    olaylar, mutasyon = [], 0
    n = len(satir)
    for i in range(n - 60):
        m = YUKLE_RE.match(satir[i][2])
        if not m:
            continue
        Rg = m.group(1)
        boru, load_j, ilerleme, coklu = [], i, 0, False
        kaynak = m.group(2)
        for j in range(i + 1, min(i + 61, n)):
            t = satir[j][2]
            m2 = YUKLE_RE.match(t)
            if m2 and m2.group(1) == Rg:
                boru, load_j, ilerleme, coklu, kaynak = [], j, 0, True, m2.group(2)
                continue
            if t == f'xor {Rg}, ebx':
                continue
            if t == f'xor ebx, {Rg}':
                dispatch = any(satir[j2][2] == f'add ebp, {Rg}'
                               for j2 in range(j + 1, min(j + 9, n)))
                if dispatch:
                    olaylar.append({'load_eip': satir[load_j][1], 'R': Rg,
                                    'kaynak': kaynak, 'boru': tuple(boru),
                                    'xor_eip': satir[j][1], 'xor_j': j,
                                    'ilerleme': ilerleme, 'coklu': coklu,
                                    'insn': satir[i][0]})
                else:
                    mutasyon += 1
                break
            mn, _, rest = t.partition(' ')
            il = ilerleme_hesapla(mn, rest, kaynak)
            if il is not None:
                ilerleme += il
                continue
            o = op_ayristir(mn, rest, Rg)
            if o:
                boru.append(o)
    return olaylar, mutasyon


R('')
R('1) DİNAMİK DISPATCH OLAYLARI (ring yürütme-sırası, genişletilmiş alfabe):')
DYN = []
for yol, et in ((f'{WORK}/v379/v379a_olay_ring.txt', 'v379a-b'),
                (f'{WORK}/v378/v378m_olay_ring.txt', 'v378m-c')):
    ov, mut = dinamik_olaylar(ring_oku(yol))
    for o in ov:
        o['kanal'] = et
    DYN += ov
    R(f'   {et}: {len(ov)} dispatch olayı · {mut} mutasyon-only (add ebpsiz)')
dyn_site = {}
for o in DYN:
    k = (o['load_eip'], o['R'], o['kaynak'])
    dyn_site.setdefault(k, {'borular': Counter(), 'xor': set(), 'kanal': set()})
    dyn_site[k]['borular'][o['boru']] += 1
    dyn_site[k]['xor'].add(o['xor_eip'])
    dyn_site[k]['kanal'].add(o['kanal'])
R(f'   tekil dinamik site (load_eip,R,kaynak): {len(dyn_site)} · '
  f'tekil dinamik boru: {len(set(o["boru"] for o in DYN))}')
SONUC['dinamik'] = {'olay': len(DYN), 'site': len(dyn_site),
                    'tekil_boru': len(set(o['boru'] for o in DYN))}

# ---------- 2) hizalı statik boru ↔ ring boru ----------
R('')
R('2) HİZALI STATİK ÇIKARMA (dinamik sitelerde statik↔ring birebirliği):')
esit, farkli, cozulemedi = 0, [], []
statik_site = {}
for (load_eip, Rg, kaynak), info in dyn_site.items():
    s = statik_boru(load_eip, Rg, kaynak)
    if not s:
        cozulemedi.append((load_eip, Rg, kaynak))
        continue
    boru_s, xor_s, add_s, kuyruk, belirsiz, son_load, iler_s, coklu_s = s
    statik_site[(load_eip, Rg, kaynak)] = {'boru': boru_s, 'xor_eip': xor_s,
                                           'add_eip': add_s, 'kuyruk': kuyruk,
                                           'belirsiz': belirsiz, 'son_load': son_load,
                                           'ilerleme': iler_s, 'coklu': coklu_s}
    ring_borulari = set(info['borular'])
    if ring_borulari == {boru_s}:
        esit += 1
    elif boru_s in ring_borulari:
        esit += 1              # ring içinde varyasyon var ama statik olan gözlenenlerden
    else:
        farkli.append((load_eip, Rg, kaynak, boru_s, sorted(ring_borulari)))
R(f'   birebir: {esit}/{len(dyn_site)} · farklı: {len(farkli)} · statik çözülemedi: {len(cozulemedi)}')
for f in farkli[:8]:
    R(f'     FARK 0x{f[0]:08x} {f[1]},{f[2]}: statik={list(f[3])} ring={[list(b) for b in f[4]]}')
for c in cozulemedi[:8]:
    R(f'     ÇÖZÜLEMEDİ 0x{c[0]:08x} {c[1]},{c[2]}')
SONUC['hizali_dogrulama'] = {'esit': esit, 'farkli': len(farkli),
                             'cozulemedi': len(cozulemedi), 'toplam': len(dyn_site)}

# ---------- 3) TAM ENVANTER (.retard1 doğrusal süpürme) ----------
R('')
R('3) TAM STATİK ENVANTER (.retard1 süpürme → aday yükleme → yürüyüş):')
aday = []
buf = imaj(R1_LO, R1_HI - R1_LO)
md_swp = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md_swp.skipdata = True            # geçersiz baytta durma — atla ve sürdür
for i in md_swp.disasm(buf, R1_LO):
    m = YUKLE_RE.match(f'{i.mnemonic} {i.op_str}')
    if m:
        aday.append((i.address, m.group(1), m.group(2)))
R(f'   süpürme (skipdata): .retard1 [{R1_LO:#x},{R1_HI:#x}) → {len(aday):,} [esi/edi] yükleme adayı')
envanter = {}
kuyruk_say = Counter()
for (a, Rg, kaynak) in aday:
    if (a, Rg, kaynak) in envanter or (a, Rg, kaynak) in dyn_site:
        continue
    s = statik_boru(a, Rg, kaynak)
    if s:
        envanter[(a, Rg, kaynak)] = {'boru': s[0], 'xor_eip': s[1], 'add_eip': s[2],
                                     'kuyruk': s[3], 'belirsiz': s[4],
                                     'son_load': s[5], 'ilerleme': s[6], 'coklu': s[7]}
# dinamikte doğrulanmış siteleri de envantere kat (statik borularıyla)
for k, v in statik_site.items():
    envanter[k] = v
for k in dyn_site:
    if k not in envanter:
        # statik çözülemedi ama dinamik boru var — envantere dinamik boruyla gir
        b = dyn_site[k]['borular'].most_common(1)[0][0]
        envanter[k] = {'boru': b, 'xor_eip': sorted(dyn_site[k]['xor'])[0],
                       'add_eip': None, 'kuyruk': 'dinamik', 'belirsiz': -1,
                       'son_load': k[0], 'ilerleme': 0, 'coklu': False}
for v in envanter.values():
    kuyruk_say[v['kuyruk']] += 1
hic_yurutulmemis = [k for k in envanter if k not in dyn_site]
R(f'   statik dispatch sitesi (TOPLAM envanter): {len(envanter)} · kuyruk tipleri: {dict(kuyruk_say)}')
R(f'   bunların hiç yürütülmemiş olanı (payload/vardiya haznesi): {len(hic_yurutulmemis)}')
boru_tekil = Counter(v['boru'] for v in envanter.values())
R(f'   tekil boru (envanter): {len(boru_tekil)} — en sık 5: ')
for b, c in boru_tekil.most_common(5):
    R(f'     ×{c}: {list(b)}')
SONUC['envanter'] = {'site': len(envanter), 'kuyruk': dict(kuyruk_say),
                     'hic_yurutulmemis': len(hic_yurutulmemis),
                     'tekil_boru': len(boru_tekil),
                     'aday_yukleme': len(aday)}

# ---------- 4) V379 mutasyon tablosu çapraz kontrol ----------
R('')
R('4) V379 MUTASYON TABLOSU ÇAPRAZ KONTROL (xor_eip anahtarıyla):')
mt = json.load(open(f'{WORK}/v379/v379_mutasyon_tablosu.json'))['tablo']
mt_hex = {int(k): v for k, v in mt.items()}
karsilasti, tam, kismi, tabloda_yok = 0, 0, 0, 0


def tablo_boru_norm(b):
    """V379 tablo borusu → bizim (op,arg) formatına (rot-cl jokerli)."""
    out = []
    for e in b:
        if len(e) >= 2 and e[0] == 'BİLİNMEYEN-ROT':
            out.append(('rot-cl', None))
        elif e[0] == 'xor' and len(e) >= 3 and e[2] == 'ebx':
            continue                      # anahtar-karışımı
        elif e[0] in ('sub', 'add', 'xor', 'and', 'or') and isinstance(e[2], int):
            out.append((e[0], e[2] & M32))
        elif e[0] in ('rol', 'ror') and isinstance(e[2], int):
            out.append((e[0], e[2] & 31))
        elif e[0] in ('not', 'neg', 'inc', 'dec', 'bswap'):
            out.append((e[0], None))
        elif e[0] == 'shr' and isinstance(e[2], int):
            out.append(('shr', e[2]))
        else:
            return None
    return tuple(out)


def boru_eslesir(a, b):
    """rot-cl jokerleriyle boru eşleşmesi."""
    if len(a) != len(b):
        return False
    for (oa, aa), (ob, ab) in zip(a, b):
        if oa != ob:
            return False
        if oa == 'rot-cl':
            continue
        if aa != ab:
            return False
    return True


for (load_eip, Rg, kaynak), v in envanter.items():
    xe = v['xor_eip']
    if xe not in mt_hex:
        tabloda_yok += 1
        continue
    tb = tablo_boru_norm(mt_hex[xe].get('boru') or [])
    if tb is None:
        kismi += 1
        continue
    karsilasti += 1
    if boru_eslesir(v['boru'], tb):
        tam += 1
    else:
        kismi += 1
R(f'   karşılaştırılabilir: {karsilasti} · TAM eşleşme: {tam} · kısmi/farklı: {kismi} · '
  f'tabloda olmayan xor_eip: {tabloda_yok}')
SONUC['v379_capraz'] = {'karsilastirilabilir': karsilasti, 'tam': tam,
                        'kismi': kismi, 'tabloda_yok': tabloda_yok}

# ---------- 5) kayıt ----------
def anahtar(k):
    return f'0x{k[0]:08x}|{k[1]}|{k[2]}'


tablo_cikti = {}
for k, v in sorted(envanter.items()):
    tablo_cikti[anahtar(k)] = {
        'load_eip': hex(k[0]), 'R': k[1], 'kaynak': k[2],
        'boru': [list(o) for o in v['boru']], 'xor_eip': hex(v['xor_eip']),
        'add_eip': hex(v['add_eip']) if v['add_eip'] else None,
        'kuyruk': v['kuyruk'], 'belirsizlik': v['belirsiz'],
        'son_yukleme': hex(v['son_load']) if v.get('son_load') else hex(k[0]),
        'kaynak_ilerleme': v.get('ilerleme', 0),
        'coklu_yukleme': v.get('coklu', False),
        'dinamik_goruldu': k in dyn_site,
        'dinamik_sayi': sum(dyn_site[k]['borular'].values()) if k in dyn_site else 0}
json.dump({'istatistik': SONUC, 'tablo': tablo_cikti},
          open(f'{WORK}/v380/v389_site_boru.json', 'w'), indent=1, ensure_ascii=False)
R('')
R(f'→ work/v380/v389_site_boru.json ({len(tablo_cikti)} site)')
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v389_site_boru_ozet.json', 'w'),
          indent=1, ensure_ascii=False)
