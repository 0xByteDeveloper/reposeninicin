#!/usr/bin/env python3
"""V380 Analiz A5 (determinizmin GERÇEK testi): handler başına ziyaret-bazlı yazar dizisi.
Model: her handler yürütmesi = [W_b (bayt-adımı), W_d (dword-adımı)] yazar çifti.
Determinizm: aynı handler'ın her ziyareti aynı yazar DİZİSİNİ üretiyor mu?
+ ESI tüketim deseni (çift başına -1/-4) + dispatch delta yapıları.
"""
import json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))

def faz(r):
    n, eip, ebx, esi, ebp = r
    if 128_056_200 <= n <= 128_067_000 and 0x10615b00 <= esi <= 0x10616000:
        return 'slot'
    if n > 128_067_000:
        return 'bytecode-son'
    return 'bytecode'   # ESI 0x10b87f54+ → bytecode akışı, slot fazından ÖNCE!

# ---- ziyaret dilimleme: ardışık aynı-EBP kayıtları = bir handler yürütmesi ----
ziyaretler = []   # (ebp, faz, [(yazar_eip, esi, insn)])
for r in kl:
    n, eip, ebx, esi, ebp = r
    if ziyaretler and ziyaretler[-1][0] == ebp and n - ziyaretler[-1][2][-1][2] < 200:
        ziyaretler[-1][2].append((eip, esi, n))
    else:
        ziyaretler.append((ebp, faz(r), [(eip, esi, n)]))

uzunluk = Counter(len(z[2]) for z in ziyaretler)
print(f"handler ziyaretleri: {len(ziyaretler)}")
print(f"ziyaret başına yazar sayısı dağılımı: {dict(uzunluk)}")

# ---- determinizm: handler → ziyaret yazar-dizileri ----
h2seq = defaultdict(list)
for ebp, f, wr in ziyaretler:
    h2seq[ebp].append(tuple(w[0] for w in wr))
deterministik = sum(1 for ebp, seqs in h2seq.items() if len(set(seqs)) == 1)
cakisan_h = {ebp: seqs for ebp, seqs in h2seq.items() if len(set(seqs)) > 1}
print(f"\nbenzersiz handler: {len(h2seq)}")
print(f"yazar-dizisi DETERMİNİSTİK: {deterministik}/{len(h2seq)}")
print(f"çakışan handler: {len(cakisan_h)}")
for ebp, seqs in sorted(cakisan_h.items())[:10]:
    print(f"  handler {ebp:#x}:")
    for s in sorted(set(seqs)):
        print(f"     {[hex(x) for x in s]}  ({seqs.count(s)}×)")

# ---- ESI tüketim deseni: ziyaret içi ve ziyaretler arası ----
esi_adim_ici = Counter()
for ebp, f, wr in ziyaretler:
    for a, b in zip(wr, wr[1:]):
        esi_adim_ici[b[1] - a[1]] += 1
print(f"\nziyaret İÇİ ESI adımları: {dict(esi_adim_ici.most_common(6))}")
esi_ziyaretler_arasi = Counter()
ayni_h = []
for ebp, f, wr in ziyaretler:
    ayni_h.append((ebp, f, wr))
for (e1, f1, w1), (e2, f2, w2) in zip(ayni_h, ayni_h[1:]):
    esi_ziyaretler_arasi[(w2[-1][1] - w1[-1][1], f1)] += 1
print(f"ziyaretler ARASI ESI adımları (faz→): {dict(sorted(esi_ziyaretler_arasi.items(), key=lambda x: -x[1])[:10])}")

# ---- faz bazlı yazar-çifti yapısı ----
for f in ('bytecode', 'slot'):
    fz = [z for z in ziyaretler if z[1] == f]
    cift = Counter()
    for ebp, _, wr in fz:
        cift[tuple(hex(x[0]) for x in wr)] += 1
    print(f"\nfaz={f}: {len(fz)} ziyaret, {len(cift)} benzersiz yazar-dizisi")
    # dizinin ilk ve ikinci yazarları farklı adreslerde mi (serpme)?
    farkli = sum(1 for ebp, _, wr in fz if len(wr) == 2 and (wr[1][0] - wr[0][0]) > 0x10000)
    print(f"  W_b→W_d uzak adres (serpme >64KB): {farkli}/{sum(1 for ebp,_,wr in fz if len(wr)==2)}")

# ---- EBP delta yapısı: ziyaret giriş EBP'leri arasındaki fark ----
deltas = Counter()
ziy_ebp = [z[0] for z in ziyaretler]
for a, b in zip(ziy_ebp, ziy_ebp[1:]):
    deltas[b - a] += 1
print(f"\nziyaret-girişi EBP delta dağılımı (en sık 12): {[(hex(d), c) for d, c in deltas.most_common(12)]}")
print(f"toplam benzersiz delta: {len(deltas)}")

json.dump({
    'ziyaret_sayisi': len(ziyaretler),
    'ziyaret_uzunluk': {str(k): v for k, v in uzunluk.items()},
    'benzersiz_handler': len(h2seq),
    'deterministik_handler': deterministik,
    'cakisan_handler': len(cakisan_h),
    'cakisan_detay': {hex(e): [[hex(x) for x in s] for s in sorted(set(seqs))] for e, seqs in sorted(cakisan_h.items())[:15]},
    'esi_adim_ici': {str(k): v for k, v in esi_adim_ici.most_common()},
    'ebp_delta_dağılım': {hex(d): c for d, c in deltas.most_common(20)},
}, open(f'{WORK}/v380/v380_a5_determinizm.json', 'w'), indent=1)
print(f"\n→ v380/v380_a5_determinizm.json")
