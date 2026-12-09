#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V446-1: STACK-VM HANDLER GÖVDE SEMANTİĞİ — 105 L1 + 113 L2 handler'ın
TAM talimat dökümü + anlamsal çekirdek çıkarımı (V445-2'nin 'ilk komut'
sınıflandırmasının derinleştirilmesi).

YÖNTEM (Y425 — gövde-izolasyonu):
  1) iz akışı: dispatch olayları (L1: 0x1056e150 push edi/ret · hedef=EDI;
     L2: 0x1074c9a0 push esi/ret · hedef=ESI) segment sınırlarıdır;
  2) herhandler çalışması = dispatch ret-inişinden sonraki satırdan bir
     sonraki dispatch satırına kadar olan EIP dizisi (ret/push hariç);
  3) (katman, giriş) çifti için TÜM çalışmalarda EIP dizisi aynı mı?
     (yorumlayıcı determinizması — yol tek mi, dallanan mı?);
  4) en sık yol statik disasm'e girer (tam mnemonic + operand dökümü);
  5) anlamsal sınıflandırma:
       FETCH   — imleç belleğinden okuma (mov r32,[cur])
       ADVANCE — imleç ilerletme (add/lea cur ±)
       STORE   — imlece yazma (mov [cur], r32)
       KEY     — EBX yazan talimatlar (anahtar evrimi)
       TRANS   — eax/ecx/edx üstünde xor/add/sub/rol/ror/bswap/not/neg/adc…
       CMP     — cmp/test (bayrak üretimi)
       ÖLÜ     — ch/cl/ecx'şey yazan ve sonra yeniden yüklenen (junk)
  6) sabit tablosu: her handler'ın xor/add/sub anında sabitleri.

Çıktı: v446_1_handler_govde.json
"""
import gzip
import json
import struct
import time
from collections import Counter, defaultdict

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt.gz'
t0 = time.time()

L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0

# ---------- DLL statik disasm altyapısı ----------
D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
         'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


# ---------- 1) İZ AKIŞI: dispatch + gövde yolları ----------
govde_yol = Counter()          # (katman, giriş, eip-dizisi) -> sayı
katman_sayac = Counter()       # (katman, giriş) -> toplam çalışma
dispatch_sira = []             # (insn, katman, hedef) — dönem yapısı için
aktif = None                   # (katman, giriş, [eipler], başlangıç insn)
n_satir = 0

with gzip.open(IZ, 'rt', errors='replace') as f:
    for line in f:
        n_satir += 1
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip == L1_DISP:
            if aktif is not None:
                govde_yol[(aktif[0], aktif[1], tuple(aktif[2]))] += 1
            hedef = int(p[7], 16)          # EDI
            aktif = ('L1', hedef, [], n_satir)
            dispatch_sira.append((int(p[0]), 'L1', hedef))
        elif eip == L2_DISP:
            if aktif is not None:
                govde_yol[(aktif[0], aktif[1], tuple(aktif[2]))] += 1
            hedef = int(p[6], 16)          # ESI
            aktif = ('L2', hedef, [], n_satir)
            dispatch_sira.append((int(p[0]), 'L2', hedef))
        elif aktif is not None:
            if eip == 0x1056e151 or eip == 0x1074c9a1:
                continue                   # ret satırı — atla
            aktif[2].append(eip)
if aktif is not None:
    govde_yol[(aktif[0], aktif[1], tuple(aktif[2]))] += 1

print(f'1) iz: {n_satir:,} satır · dispatch {len(dispatch_sira):,} · '
      f'benzersiz (katman,giriş,yol) {len(govde_yol):,} ({time.time()-t0:.0f} sn)')

for (kat, gir, _), c in govde_yol.items():
    katman_sayac[(kat, gir)] += c
print(f'   handler: L1 {sum(1 for k in katman_sayac if k[0]=="L1")} · '
      f'L2 {sum(1 for k in katman_sayac if k[0]=="L2")} tekil giriş')

# ---------- 2) yol determinizması ----------
cok_yollu = {k: v for k, v in govde_yol.items()}
yol_sayisi = defaultdict(int)
for (kat, gir, yol), c in govde_yol.items():
    yol_sayisi[(kat, gir)] += 1
dallanan = {k: v for k, v in yol_sayisi.items() if v > 1}
print(f'2) yol determinizması: {len(dallanan)} handler birden fazla yola sahip')

# ---------- 3) statik döküm + anlamsal sınıflandırma ----------
SABIT_OPSIYON = {'xor', 'add', 'sub', 'adc', 'sbb', 'or', 'and', 'imul'}
TRANS_OPS = {'rol', 'ror', 'shl', 'shr', 'sar', 'bswap', 'not', 'neg',
             'rcl', 'rcr', 'xchg'}


def govde_disasm(giris, yol):
    """Yol EIP'lerini statik disasm ile birleştir: (mnemonic, op_str)
    listesi. Yol EIP'leri kesintisiz talimat akışı verir."""
    dizi = []
    for a in yol:
        o = va2off(a)
        if o is None:
            dizi.append((a, '???', ''))
            continue
        i = next(md.disasm(D[o:o + 16], a), None)
        if i is None:
            dizi.append((a, '???', ''))
        else:
            dizi.append((a, i.mnemonic, i.op_str))
    return dizi


def siniflandir(kat, dizi):
    """Gövde talimatlarını anlamsal sınıflara ayır.
    Ölü-kod tespiti: yazdığı yazmaç sonraki 'mov r,[..]' veya saf yeniden
    yükleme ile eziliyorsa ve başka hiçbir talimat okumuyorsa ÖLÜ."""
    # yazmaç son-okuma/son-yazma analizi (kaba ama bu gövdeler için yeterli)
    reg_yaz = defaultdict(list)   # reg -> [idx]
    reg_oku = defaultdict(list)
    for idx, (a, m, ops) in enumerate(dizi):
        yazilar, okunanlar = set(), set()
        if m == 'mov' and ops.startswith('dword ptr ['):
            pass  # belleğe yazma — reg etkisi yok (kaynağı okunur)
        # hedef (ilk operand)
        parca = ops.split(',', 1)
        hedef = parca[0].strip()
        kaynak = parca[1].strip() if len(parca) > 1 else ''
        if m in ('mov', 'movzx', 'movsx', 'lea', 'pop'):
            if not hedef.startswith('[') and 'ptr' not in hedef:
                yazilar.add(hedef.split()[0])
        elif m in ('xor', 'add', 'sub', 'adc', 'sbb', 'and', 'or', 'rol',
                   'ror', 'shl', 'shr', 'sar', 'rcl', 'rcr', 'not', 'neg',
                   'inc', 'dec', 'bswap', 'xchg', 'imul'):
            if not hedef.startswith('['):
                yazilar.add(hedef.split()[0])
        elif m in ('cmp', 'test', 'push'):
            pass
        for r in yazilar:
            reg_yaz[r].append(idx)
        # okuma: kaynak tarafındaki yazmaçlar + hedef-okunanlar
        for tok in (kaynak + ' ' + hedef).replace(',', ' ').split():
            t = tok.strip('[]')
            if t in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp',
                     'ax', 'bx', 'cx', 'dx', 'al', 'bl', 'cl', 'dl', 'ah',
                     'bh', 'ch', 'dh'):
                reg_oku[t].append(idx)
    sinif = {}
    for idx, (a, m, ops) in enumerate(dizi):
        parca = ops.split(',', 1)
        hedef = parca[0].strip()
        kaynak = parca[1].strip() if len(parca) > 1 else ''
        # 1) FETCH: mov r32, [imleç]
        if m == 'mov' and kaynak.startswith('dword ptr ['):
            sinif[idx] = 'FETCH'
        # 2) STORE: mov [imleç], r32
        elif m == 'mov' and hedef.startswith('dword ptr ['):
            sinif[idx] = 'STORE'
        elif m == 'mov' and hedef.startswith('word ptr ['):
            sinif[idx] = 'STORE16'
        elif m == 'mov' and hedef.startswith('byte ptr ['):
            sinif[idx] = 'STORE8'
        elif m == 'mov' and kaynak.startswith('word ptr ['):
            sinif[idx] = 'FETCH16'
        elif m == 'mov' and kaynak.startswith('byte ptr ['):
            sinif[idx] = 'FETCH8'
        # 3) imleç ilerletme
        elif (m in ('add', 'sub') and hedef in ('esi', 'edi', 'ebp', 'esp')):
            sinif[idx] = 'ADVANCE'
        elif m == 'lea' and hedef in ('esi', 'edi', 'ebp', 'esp'):
            sinif[idx] = 'ADVANCE'
        # 4) KEY: EBX'yi değiştiren
        elif hedef in ('ebx', 'bx', 'bl', 'bh') and m not in ('cmp', 'test'):
            sinif[idx] = 'KEY'
        # 5) CMP
        elif m in ('cmp', 'test'):
            sinif[idx] = 'CMP'
        # 6) saf sabit yükleme
        elif m in ('mov', 'movzx', 'movsx') and kaynak.startswith('0x'):
            sinif[idx] = 'KONS'
        elif m in ('push', 'pop', 'pushfd', 'popfd', 'ret', 'jmp',
                   'clc', 'stc', 'cmc', 'nop', 'cbw', 'cwd', 'wait', 'aas'):
            sinif[idx] = 'YGN'
        else:
            sinif[idx] = 'TRANS?'
    return sinif


# Ölü kod analizi: saf yazmaç-öbe (ch/cl) talimatları — ecx ailesi son
# kullanımdan sonra yeniden yükleniyorsa ÖLÜ işaretlenir
def ilkok(ops):
    """İlk operand'ı güvenle döndür ('' olabilir — stc/clc/nop gibi)."""
    p = ops.split(',')[0].strip()
    return p.split()[0] if p.split() else ''


def kaynaklar(ops):
    return ops.replace(',', ' ').split()


def olu_isaretle(kat, dizi, sinif):
    # ecx ailesinin 'yaşayan' son okuması: idx sırasına göre; ondan SONRAKI
    # ecx yazan talimat, kendisinden sonraki hiçbir okuma yoksa ÖLÜ
    olu = set()
    for reg in ('ecx', 'cx', 'ch', 'cl'):
        yaz_idx = [i for i, (a, m, o) in enumerate(dizi)
                   if ilkok(o) == reg and m not in ('cmp', 'test', 'push')]
        for i in yaz_idx:
            okuma_sonra = False
            for j in range(i + 1, len(dizi)):
                m2, o2 = dizi[j][1], dizi[j][2]
                tok = o2.replace(',', ' ').split()
                if m2 in ('cmp', 'test', 'push'):
                    okuma = reg in tok                    # her iki taraf okunur
                elif m2 in ('mov', 'movzx', 'movsx', 'lea', 'pop'):
                    parca = o2.split(',', 1)
                    okuma = (len(parca) > 1 and
                             reg in parca[1].replace(',', ' ').split())
                else:
                    okuma = reg in tok                    # rmw: hedef de okunur
                if okuma:
                    okuma_sonra = True
                    break
            if not okuma_sonra:
                olu.add(i)
    for i in olu:
        if sinif.get(i) == 'TRANS?':
            sinif[i] = 'ÖLÜ'
    return olu


SONUC = {'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
         'iz': 'v445u1_tamiz.txt (25.026.050 satır)',
         'dispatch_toplam': len(dispatch_sira),
         'yol_benzersiz': len(govde_yol),
         'dallanan_handler': len(dallanan),
         'l1': {'tekil': 0, 'govdeler': []},
         'l2': {'tekil': 0, 'govdeler': []}}

# her handler'ın en sık yolu
en_sik = {}
for (kat, gir, yol), c in govde_yol.items():
    k = (kat, gir)
    if k not in en_sik or c > en_sik[k][1]:
        en_sik[k] = (yol, c)

for kat in ('L1', 'L2'):
    girisler = sorted([g for (k, g) in katman_sayac if k == kat],
                      key=lambda g: -katman_sayac[(kat, g)])
    SONUC[kat.lower()]['tekil'] = len(girisler)
    for gir in girisler[:len(girisler)]:
        yol, c = en_sik[(kat, gir)]
        dizi = govde_disasm(gir, yol)
        sinif = siniflandir(kat, dizi)
        olu = olu_isaretle(kat, dizi, sinif)
        # anlamsal özet: sınıf dizisi (ÖLÜ çıkarılmış)
        omurg = [(m, o) for i, (a, m, o) in enumerate(dizi)
                 if sinif.get(i) not in ('ÖLÜ',)]
        sabitler = []
        for a, m, o in dizi:
            parca = o.split(',')
            for pk in parca[1:]:
                pk = pk.strip()
                if pk.startswith('0x') and m in SABIT_OPSIYON:
                    sabitler.append((m, pk))
        SONUC[kat.lower()]['govdeler'].append({
            'giris': hex(gir), 'calisma': katman_sayac[(kat, gir)],
            'yol_uzunluk': len(yol), 'yol_sayisi': yol_sayisi[(kat, gir)],
            'talimatlar': [
                {'eip': hex(a), 'm': m, 'op': o, 's': sinif.get(i, '?')}
                for i, (a, m, o) in enumerate(dizi)],
            'omurga': [f'{m} {o}' for m, o in omurg],
            'sabitler': sabitler,
        })

# ---------- 4) genel istatistikler ----------
aile = Counter()
for kat in ('l1', 'l2'):
    for g in SONUC[kat]['govdeler']:
        for t in g['talimatlar']:
            aile[t['s']] += 1
SONUC['sinif_dagilimi'] = dict(aile)

# omurga imza kümesi — VM komut seti çeşitliliği
imzalar = Counter()
for kat in ('l1', 'l2'):
    for g in SONUC[kat]['govdeler']:
        imzalar[tuple(g['omurga'])] += 1
SONUC['benzersiz_omurga'] = len(imzalar)

# FETCH/STORE/ADVANCE imza özeti (yaygın kalıplar)
kalip = Counter()
for kat in ('l1', 'l2'):
    for g in SONUC[kat]['govdeler']:
        sira = [t['s'] for t in g['talimatlar'] if t['s'] != 'ÖLÜ']
        kalip[tuple(sira)] += 1
SONUC['en_sik_sinif_kalibi'] = [
    {'kalip': ' '.join(k), 'adet': v} for k, v in kalip.most_common(12)]

# dönem yapısı: dispatch dizisinden L1/L2 geçişleri
donem = 0
onceki = None
for _, kat, _h in dispatch_sira:
    if onceki is not None and kat != onceki:
        donem += 1
    onceki = kat
SONUC['donem_gecisi'] = donem
SONUC['dispatch_ilk'] = dispatch_sira[0]
SONUC['dispatch_son'] = dispatch_sira[-1]

json.dump(SONUC, open(f'{W}/v446_1_handler_govde.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"3) omurga imza: {len(imzalar)} benzersiz · dönem geçişi {donem}")
print(f"4) sınıf dağılımı: {dict(aile)}")
print(f"5) tamam ({time.time()-t0:.0f} sn) → v446_1_handler_govde.json")
