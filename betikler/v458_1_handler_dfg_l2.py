#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V458-1: HANDLER VERİ-AKIŞ GRAFİĞİ — L2 KÜMESİ (113 handler).

V457-1'in L2 uyarlaması (V457 raporunun önerisi): L2 dispatch
0x1074c9a0 (push esi/ret · hedef=ESI) · L2 imleci EDI (dword fetch).
  1) L2 çalışma pencereleri → olay ataması (okuma/yazma hücreleri);
  2) tur-değişmezlik (Jaccard) — L1'deki 1,0 aynası mı?;
  3) roller + ikili graf + EDI imleç deltası;
  4) L1+L2 BİRLEŞİK tur grafı: 238 slotun tamamının hücre I/O'su.
Çıktı: work/v393/v458_1_handler_dfg_l2.json
"""
import bisect
import gzip
import json
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0
BAS, SON = 123_230_564, 127_450_058
PERIYOT = 238

disp = []
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip in (L1_DISP, L2_DISP):
            n = int(p[0])
            if BAS - 1000 <= n <= SON + 100000:
                disp.append((n, 'L1' if eip == L1_DISP else 'L2',
                             int(p[7] if eip == L1_DISP else p[6], 16),
                             int(p[9], 16), int(p[7], 16)))
bolge = [d for d in disp if BAS <= d[0] <= SON]
N = len(bolge)
KAYMA = N % PERIYOT
TUR_SAYI = N // PERIYOT
n_dizi = [d[0] for d in bolge]
sp = disp[-1][0]


def pencere(insn):
    i = bisect.bisect_right(n_dizi, insn) - 1
    if i < 0:
        return None
    return i if insn <= (n_dizi[i + 1] if i + 1 < len(n_dizi) else sp) else None


def tur_of(i):
    return (i - KAYMA) // PERIYOT if i >= KAYMA else -1


yaz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
i0y = bisect.bisect_left([r[0] for r in yaz], BAS)
i1y = bisect.bisect_right([r[0] for r in yaz], SON)
by = [r for r in yaz[i0y:i1y]]
oku = json.load(open(f'{W}/v445u1_olay_okuma.json'))
i0o = bisect.bisect_left([r[0] for r in oku], BAS)
i1o = bisect.bisect_right([r[0] for r in oku], SON)
bo = [r for r in oku[i0o:i1o]]
print(f'olaylar: {len(bo):,} okuma · {len(by):,} yazma')

# L2 agregasyon
aggr = {}


def kayit(taban, addr):
    k = taban.setdefault(addr, 0)
    taban[addr] = k + 1


okuma_win = defaultdict(list)
for r in bo:
    i = pencere(r[0])
    if i is not None:
        okuma_win[i].append(int(r[1], 16))
yazma_win = defaultdict(list)
for r in by:
    i = pencere(r[0])
    if i is not None:
        yazma_win[i].append(int(r[1], 16))
for i, d in enumerate(bolge):
    if d[1] != 'L2':
        continue
    h = aggr.setdefault(d[2], {'oku': Counter(), 'yaz': Counter(),
                               'calisma': 0, 'edi_delta': []})
    h['calisma'] += 1
    for a in okuma_win.get(i, []):
        h['oku'][a] += 1
    for a in yazma_win.get(i, []):
        h['yaz'][a] += 1
    sonraki = bolge[i + 1] if i + 1 < len(bolge) else None
    h['edi_delta'].append(((sonraki[3] if sonraki else d[3]) - d[3]) & 0xffffffff)

print(f'L2 handler görülen: {len(aggr)} · toplam çalışma: '
      f'{sum(h["calisma"] for h in aggr.values()):,}')

# tur-değişmezlik
tur_hucre = defaultdict(lambda: defaultdict(list))
for i, d in enumerate(bolge):
    if d[1] != 'L2':
        continue
    t = tur_of(i)
    if t < 0:
        continue
    tur_hucre[d[2]][t].append(
        (frozenset(okuma_win.get(i, [])), frozenset(yazma_win.get(i, []))))
degismezlik = {}
for h, turlar in tur_hucre.items():
    tur_oku = {t: set().union(*[c[0] for c in cl]) if cl else set()
               for t, cl in turlar.items()}
    tur_yaz = {t: set().union(*[c[1] for c in cl]) if cl else set()
               for t, cl in turlar.items()}
    ok = list(tur_oku.values())
    yz = list(tur_yaz.values())
    oc = set.intersection(*ok) if ok else set()
    ob = set.union(*ok) if ok else set()
    yc = set.intersection(*yz) if yz else set()
    yb = set.union(*yz) if yz else set()
    degismezlik[h] = {
        'tur': len(turlar),
        'oku': {'cekirdek': len(oc), 'birlesim': len(ob),
                'jaccard': round(len(oc) / len(ob), 4) if ob else 1.0},
        'yaz': {'cekirdek': len(yc), 'birlesim': len(yb),
                'jaccard': round(len(yc) / len(yb), 4) if yb else 1.0}}

tam_cek = sum(1 for v in degismezlik.values()
              if v['oku']['jaccard'] == 1.0 and v['yaz']['jaccard'] == 1.0)
print(f'L2 tam-çekirdek (Jaccard 1,0/1,0): {tam_cek}/{len(degismezlik)}')

# roller
roller = {}
for h, k in aggr.items():
    edi_ort = sum(k['edi_delta']) / len(k['edi_delta']) if k['edi_delta'] else None
    roller[hex(h)] = {
        'rol': ('dönüştürücü' if k['oku'] and k['yaz'] else
                'kaynak' if k['oku'] else 'yazıcı' if k['yaz'] else 'izole'),
        'calisma': k['calisma'],
        'oku_hucre': len(k['oku']), 'yaz_hucre': len(k['yaz']),
        'edi_delta_ort': round(edi_ort, 2) if edi_ort is not None else None,
        'degismezlik': degismezlik.get(h)}
rol_d = Counter(v['rol'] for v in roller.values())
print(f'L2 roller: {dict(rol_d)}')

# L1+L2 birleşik tur grafı
birlesik_oku = Counter()
birlesik_yaz = Counter()
for i, d in enumerate(bolge):
    t = tur_of(i)
    if t < 0:
        continue
    for a in okuma_win.get(i, []):
        birlesik_oku[a] += 1
    for a in yazma_win.get(i, []):
        birlesik_yaz[a] += 1
ortak = set(birlesik_oku) & set(birlesik_yaz)
print(f'birleşik (L1+L2): {len(birlesik_oku)} oku · {len(birlesik_yaz)} yaz '
      f'· {len(ortak)} ortak hücre')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'l2_handler': len(aggr),
    'l2_calisma_toplam': sum(h['calisma'] for h in aggr.values()),
    'tam_cekirdek': tam_cek, 'degismezlik_adet': len(degismezlik),
    'rol_dagilim': dict(rol_d),
    'roller': roller,
    'birlesik_tur_grafi': {
        'oku_hucre': len(birlesik_oku), 'yaz_hucre': len(birlesik_yaz),
        'ortak_hucre': len(ortak),
        'oku_hucreler': [hex(a) for a in sorted(birlesik_oku)],
        'yaz_hucreler': [hex(a) for a in sorted(birlesik_yaz)]},
}
json.dump(SONUC, open(f'{W}/v458_1_handler_dfg_l2.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn) → v458_1_handler_dfg_l2.json')
