#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V457-1: HANDLER VERİ-AKIŞ GRAFİĞİ — L1 KÜMESİ (105 handler).

V447/V448 önerisinin derinleştirilmesi: tur-düzeyi veri akışı (V448-1)
handler-düzeyine iner. YÖNTEM:
  1) iz akışı: dispatch olayları (L1: 0x1056e150 push edi/ret · hedef=EDI;
     L2: 0x1074c9a0 push esi/ret · hedef=ESI) — v446-1 konvansiyonu;
     çalışma penceresi = (n_i, n_{i+1}] (ret-inişi sonrası, sonraki
     dispatch'e kadar — v446-1);
  2) olay_okuma/olay_yazma kayıtları (yalnız <16MB = YIĞIN bölgesi —
     v448-1 notu) pencerelere atanır (insn-merge);
  3) okuma genişliği: eip → statik disasm (capstone) bellek işleneni
     boyutu; yazma genişliği kayıtta var (4. alan);
  4) L1 handler başına (105): yığın HÜCRE okuma/yazma kümeleri (adres,
     sayı, genişlik) + EBP imleç deltası (L1 imleci) + omurga sınıf
     profili (v446_1 bud — çapraz);
  5) DEĞİŞMEZLİK: handler hücre kümeleri turdan tura karşılaştırılır —
     çekirdek (kesişim) / saçak (birleşim−çekirdek) + Jaccard;
  6) roller: kaynak (yalnız okur) / dönüştürücü (okur+yazar) /
     yazıcı (yalnız yazar) / izole;
  7) tur bileşimi: 238 slotun birleşimi → tur-düzey hücre I/O haritası;
     değer-düzlemi: hücreye yazılan değer turdan tura değişiyor mu?
Çıktı: work/v393/v457_1_handler_dfg_l1.json
"""
import bisect
import gzip
import json
import struct
import time
from collections import Counter, defaultdict

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86_const import X86_OP_MEM

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt.gz'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0
BAS, SON = 123_230_564, 127_450_058
PERIYOT, KAYMA_SABIT = 238, None   # kayma runtime'da N%238

# ---------- DLL statik disasm (okuma genişliği için) ----------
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


GEN_CACHE = {}


def okuma_genisligi(eip):
    """eip'deki talimatın bellek işleneni boyutu (bayt)."""
    if eip in GEN_CACHE:
        return GEN_CACHE[eip]
    g = 0
    off = va2off(eip)
    if off:
        try:
            ins = next(md.disasm(D[off:off + 16], eip))
            for op in ins.operands:
                if op.type == X86_OP_MEM:
                    g = {1: 1, 2: 2, 4: 4, 8: 8}.get(op.size, 0)
                    break
        except StopIteration:
            pass
    GEN_CACHE[eip] = g
    return g


# ---------- 1) İZ: dispatch olayları ----------
print('1) iz akışı — dispatch olayları...')
dispatchler = []
with gzip.open(IZ, 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip == L1_DISP or eip == L2_DISP:
            n = int(p[0])
            if n < BAS - 1000:
                continue
            if n > SON + 100000:
                break
            dispatchler.append({
                'n': n, 'kat': 'L1' if eip == L1_DISP else 'L2',
                'hedef': int(p[7] if eip == L1_DISP else p[6], 16),
                'ebp': int(p[9], 16), 'edi': int(p[7], 16),
                'ebx': int(p[3], 16), 'eax': int(p[2], 16)})
bolge = [d for d in dispatchler if BAS <= d['n'] <= SON]
N = len(bolge)
KAYMA = N % PERIYOT
TUR_SAYI = N // PERIYOT
print(f'   bölge: {N:,} dispatch · {TUR_SAYI} tam tur · kayma {KAYMA}')

# pencereler: i → (n_i, n_{i+1}]
n_dizi = [d['n'] for d in bolge]
son_pencere = dispatchler[-1]['n'] if dispatchler else SON

# ---------- 2) OLAYLAR ----------
print('2) olaylar yükleniyor + pencere ataması...')
okuma = json.load(open(f'{W}/v445u1_olay_okuma.json'))
yazma = json.load(open(f'{W}/v445u1_olay_yazma.json'))
i0 = bisect.bisect_left([r[0] for r in okuma], BAS)
i1 = bisect.bisect_right([r[0] for r in okuma], SON)
bolge_okuma = okuma[i0:i1]
i0y = bisect.bisect_left([r[0] for r in yazma], BAS)
i1y = bisect.bisect_right([r[0] for r in yazma], SON)
bolge_yazma = yazma[i0y:i1y]
print(f'   bölge-içi: {len(bolge_okuma):,} okuma · {len(bolge_yazma):,} yazma')


def pencere_bul(insn):
    i = bisect.bisect_right(n_dizi, insn) - 1
    if i < 0 or insn > (n_dizi[i + 1] if i + 1 < N else son_pencere):
        return None
    return i


# ---------- 3) L1 HANDLER AGREGASYONU ----------
print('3) L1 handler agregasyonu (105)...')
bud = json.load(open(f'{W}/v446_1_handler_govde_bud.json'))
omurga_say = {g['giris']: g for g in bud['l1']['govdeler']}
aggr = {}   # hedef → {'okur': {addr: [say, {gen: say}]}, 'yazar': {...}, 'ebp_delta': [...], 'calisma': n}


def hucre_kayit(taban, addr, gen):
    k = taban.setdefault(addr, [0, Counter()])
    k[0] += 1
    k[1][gen] += 1


for r in bolge_okuma:
    i = pencere_bul(r[0])
    if i is None:
        continue
    d = bolge[i]
    if d['kat'] != 'L1':
        continue
    h = aggr.setdefault(d['hedef'], {'okur': {}, 'yazar': {}, 'ebp_delta': [],
                                    'calisma': 0})
    hucre_kayit(h['okur'], int(r[1], 16), okuma_genisligi(int(r[3], 16)))
for r in bolge_yazma:
    i = pencere_bul(r[0])
    if i is None:
        continue
    d = bolge[i]
    if d['kat'] != 'L1':
        continue
    h = aggr.setdefault(d['hedef'], {'okur': {}, 'yazar': {}, 'ebp_delta': [],
                                    'calisma': 0})
    hucre_kayit(h['yazar'], int(r[1], 16), r[2])
# çalışma sayısı + ebp deltası (pencere başı→sonu)
for i, d in enumerate(bolge):
    if d['kat'] != 'L1':
        continue
    h = aggr.setdefault(d['hedef'], {'okur': {}, 'yazar': {}, 'ebp_delta': [],
                                    'calisma': 0})
    h['calisma'] += 1
    sonraki = bolge[i + 1] if i + 1 < N else None
    h['ebp_delta'].append(((sonraki['ebp'] if sonraki else d['ebp']) -
                           d['ebp']) & 0xffffffff)

print(f'   L1 handler görülen: {len(aggr)} · toplam çalışma: '
      f'{sum(h["calisma"] for h in aggr.values()):,}')

# ---------- 4) DEĞİŞMEZLİK: tur bazında hücre kümeleri ----------
print('4) tur-değişmezliği (L1 handler hücre kümeleri)...')
tur_hucre = defaultdict(lambda: defaultdict(list))   # hedef → tur → [kümeler]
tur_etiket = lambda i: (i - KAYMA) // PERIYOT if i >= KAYMA else -1
okuma_by_win = defaultdict(list)
for r in bolge_okuma:
    i = pencere_bul(r[0])
    if i is not None:
        okuma_by_win[i].append(int(r[1], 16))
yazma_by_win = defaultdict(list)
for r in bolge_yazma:
    i = pencere_bul(r[0])
    if i is not None:
        yazma_by_win[i].append((int(r[1], 16), r[2]))
for i, d in enumerate(bolge):
    if d['kat'] != 'L1':
        continue
    t = tur_etiket(i)
    if t < 0:
        continue
    hucre_kayit_taban = tur_hucre[d['hedef']]
    hucre_kayit_taban[t].append(
        (frozenset(a for a in okuma_by_win.get(i, [])),
         frozenset(a for a, _s in yazma_by_win.get(i, []))))

degismezlik = {}
for h, turlar in tur_hucre.items():
    # tur başına BİRLİŞİM (handler turda çok kez çalışabilir)
    tur_oku, tur_yaz = {}, {}
    for t, calismalar in turlar.items():
        tur_oku[t] = set().union(*[c[0] for c in calismalar]) \
            if calismalar else set()
        tur_yaz[t] = set().union(*[c[1] for c in calismalar]) \
            if calismalar else set()
    oku_setler = list(tur_oku.values())
    yaz_setler = list(tur_yaz.values())
    oku_cekirdek = set.intersection(*oku_setler) if oku_setler else set()
    oku_birlesim = set.union(*oku_setler) if oku_setler else set()
    yaz_cekirdek = set.intersection(*yaz_setler) if yaz_setler else set()
    yaz_birlesim = set.union(*yaz_setler) if yaz_setler else set()
    j = (len(oku_cekirdek) / len(oku_birlesim)) if oku_birlesim else 1.0
    jy = (len(yaz_cekirdek) / len(yaz_birlesim)) if yaz_birlesim else 1.0
    degismezlik[h] = {
        'tur_sayi': len(turlar),
        'oku': {'cekirdek': len(oku_cekirdek), 'birlesim': len(oku_birlesim),
                'sacak': len(oku_birlesim) - len(oku_cekirdek),
                'jaccard': round(j, 4)},
        'yaz': {'cekirdek': len(yaz_cekirdek), 'birlesim': len(yaz_birlesim),
                'sacak': len(yaz_birlesim) - len(yaz_cekirdek),
                'jaccard': round(jy, 4)}}

# ---------- 5) ROLLER ----------
roller = {}
for h, k in aggr.items():
    roller[hex(h)] = {
        'rol': ('dönüştürücü' if k['okur'] and k['yazar'] else
                'kaynak' if k['okur'] else 'yazıcı' if k['yazar'] else 'izole'),
        'calisma': k['calisma'],
        'oku_hucre': len(k['okur']),
        'yaz_hucre': len(k['yazar']),
        'ebp_delta_ort': round(sum(k['ebp_delta']) / len(k['ebp_delta']), 2)
        if k['ebp_delta'] else None,
        'omurga_uzunluk': omurga_say.get(h, {}).get('yol_uzunluk'),
        'okur_hucreler': {hex(a): [c, dict(g)] for a, (c, g) in
                          sorted(k['okur'].items())},
        'yazar_hucreler': {hex(a): [c, dict(g)] for a, (c, g) in
                           sorted(k['yazar'].items())},
        'degismezlik': degismezlik.get(h)}

rol_dagilim = Counter(v['rol'] for v in roller.values())
print(f'   roller: {dict(rol_dagilim)}')

# ---------- 6) TUR BİLEŞİMİ (238 slot birleşimi) ----------
print('6) tur bileşimi...')
tur_io = defaultdict(lambda: {'oku': Counter(), 'yaz': Counter()})
for i, d in enumerate(bolge):
    t = tur_etiket(i)
    if t < 0:
        continue
    for a in okuma_by_win.get(i, []):
        tur_io[t]['oku'][a] += 1
    for a, _s in yazma_by_win.get(i, []):
        tur_io[t]['yaz'][a] += 1
tur0 = tur_io.get(0, {'oku': Counter(), 'yaz': Counter()})
tur_son = tur_io.get(TUR_SAYI - 1, {'oku': Counter(), 'yaz': Counter()})
ortak_oku = set(tur0['oku']) & set(tur_son['oku'])
tum_oku = set(tur0['oku']) | set(tur_son['oku'])
print(f'   tur0: {len(tur0["oku"])} oku / {len(tur0["yaz"])} yaz hücre · '
      f'tur{"" if TUR_SAYI-1==0 else TUR_SAYI-1}: {len(tur_son["oku"])} / '
      f'{len(tur_son["yaz"])}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'bolge': [BAS, SON], 'dispatch': N, 'tur': TUR_SAYI, 'kayma': KAYMA,
    'l1_handler': len(aggr),
    'l1_calisma_toplam': sum(h['calisma'] for h in aggr.values()),
    'rol_dagilim': dict(rol_dagilim),
    'okuma_genisligi_cache': len(GEN_CACHE),
    'degismezlik_ozet': {
        'tam_cekirdek': sum(1 for v in degismezlik.values()
                            if v['oku']['sacak'] == 0 and v['yaz']['sacak'] == 0),
        'jaccard_ort': round(sum(v['oku']['jaccard'] for v in degismezlik.values())
                             / max(1, len(degismezlik)), 4)},
    'roller': roller,
    'tur_bilesim': {
        'tur0': {'oku_hucre': len(tur0['oku']),
                 'yaz_hucre': len(tur0['yaz']),
                 'oku_hucreler': [hex(a) for a in sorted(tur0['oku'])],
                 'yaz_hucreler': [hex(a) for a in sorted(tur0['yaz'])]},
        'tur_son': {'oku_hucre': len(tur_son['oku']),
                    'yaz_hucre': len(tur_son['yaz']),
                    'oku_hucreler': [hex(a) for a in sorted(tur_son['oku'])],
                    'yaz_hucreler': [hex(a) for a in sorted(tur_son['yaz'])]},
        'tur0_vs_son_oku': {'ortak': len(ortak_oku), 'birlesim': len(tum_oku)},
    },
}
json.dump(SONUC, open(f'{W}/v457_1_handler_dfg_l1.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn) → v457_1_handler_dfg_l1.json')
