#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V401-1c: KESİN SEGMENT TABLOSU + KAPSAM-DELİK HARİTASI (img-ring NPZ'den).
v401a img_rd (IMGSZ=1 — yalnız bayt-okumalar, tam imaj filtresi):
  1) Süpürme dizisi: ardışık addr+1 koşuları → segmentler (bayt-düzeyi kesin)
  2) EIPS 197 segmentiyle çapraz doğrulama (başlangıç/uzunluk birebir?)
  3) Delik haritası: imajda süpürülmeyen baytlar (4-bayt segment-araları + IAT deliği
     + diger) — süpürmenin iş-listesi VM akışından bağımsız kurulur."""
import numpy as np, json

z = np.load('/home/z/my-project/work/v378/v401a_img_okuma.npz')
n, a, s = z['n'], z['a'], z['s']
print(f"img-ring kaydı: {len(n):,} (boyut dağılımı: {dict(zip(*np.unique(s, return_counts=True)))})")
print(f"insn aralığı: #{n.min():,} — #{n.max():,}")
print(f"adres aralığı: 0x{a.min():08x} — 0x{a.max():08x}")

# ---- segment kümeleme: insn-sırasında ardışık adres koşuları ----
# not: dizi insn-sıralı (append sırası); koşu = a[i+1] == a[i]+1
devam = (a[1:] == a[:-1] + 1)
kirilma = np.where(~devam)[0]
baslar_idx = np.concatenate(([0], kirilma + 1))
bitis_idx = np.concatenate((kirilma, [len(a) - 1]))
seg_runs = []
for bi, si in zip(baslar_idx, bitis_idx):
    seg_runs.append((int(n[bi]), int(a[bi]), int(a[si]), int(si - bi + 1)))
print(f"\nham koşu sayısı: {len(seg_runs)}")
# büyük koşular (>=16 bayt) = süpürme segmentleri; küçükler = gürültü (KDF vb.)
buyuk = [r for r in seg_runs if r[3] >= 16]
kucuk = [r for r in seg_runs if r[3] < 16]
print(f"büyük koşu (>=16 B): {len(buyuk)} · küçük: {len(kucuk)} (toplam {sum(r[3] for r in kucuk)} bayt)")

# EIPS segmentleriyle karşılaştır
eips_bas = json.load(open('/home/z/my-project/work/v380/v401a_baslar_eax_edx.json'))
eips_seg = [(r[0], r[2], r[5]) for r in eips_bas]  # (insn, start, len)
es = 0
for insn, st, ln in eips_seg:
    hit = [r for r in buyuk if r[1] == st and r[3] == ln]
    if hit: es += 1
print(f"\nEIPS 197 segment ↔ img-ring koşu eşleşmesi: {es}/197")
if es < 197:
    eslesmeyen = [(i, hex(st), ln) for i, (insn, st, ln) in enumerate(eips_seg)
                  if not any(r[1] == st and r[3] == ln for r in buyuk)]
    print("  eşleşmeyen (ilk 10):", eslesmeyen[:10])

# img-ring'de EIPS'e olmayan büyük koşular var mı?
eips_set = {(st, ln) for _, st, ln in eips_seg}
fazla = [r for r in buyuk if (r[1], r[3]) not in eips_set]
print(f"img-ring'e özgü büyük koşu: {len(fazla)}")
for r in fazla[:8]:
    print(f"  #{r[0]:,} [0x{r[1]:08x}-0x{r[2]:08x}] {r[3]} bayt")

# ---- kapsam-delik haritası ----
# süpürülen bayt kümesi (büyük koşulardan)
supurulen = set()
for insn, st, fi, ln in buyuk:
    supurulen.update(range(st, st + ln))
print(f"\nsüpürülen toplam: {len(supurulen):,} bayt")

# tam-kapsam bölgeleri: PE-başlık [0x10000000,0x10000400) + .retard1 + .reloc + .rsrc
BOLGELER = [(0x10000000, 0x10000400, 'PE-başlık'),
            (0x10550000, 0x10550000 + 0x6b0320, '.retard1'),
            (0x10c01000, 0x10c01000 + 0x5cc, '.reloc'),
            (0x10c02000, 0x10c02000 + 0xe9, '.rsrc')]
toplam_alan = sum(hi - lo for lo, hi, _ in BOLGELER)
print(f"kapsam-alanı toplam: {toplam_alan:,} bayt")
delikler = {}
for lo, hi, ad in BOLGELER:
    delik = [va for va in range(lo, hi) if va not in supurulen]
    delikler[ad] = delik
    print(f"  {ad}: {len(delik)} delik-bayt / {hi-lo}")
    if delik:
        # kümele
        kume = []
        for va in delik:
            if kume and va == kume[-1][1] + 1: kume[-1][1] = va
            else: kume.append([va, va])
        print(f"    {len(kume)} delik-küme; ilk 12: " + ', '.join(f'[0x{x:08x}-0x{y:08x}]({y-x+1}B)' for x, y in kume[:12]))

# IAT deliği özel rapor
iat_delik = delikler['.retard1']
iat_bolge = [va for va in iat_delik if 0x105cc000 <= va < 0x105ce000]
print(f"\nIAT sayfası (0x105CD000) delik-baytları: {len(iat_bolge)}")
if iat_bolge:
    print(f"  aralık: 0x{min(iat_bolge):08x} — 0x{max(iat_bolge):08x}")
    kume = []
    for va in sorted(iat_bolge):
        if kume and va == kume[-1][1] + 1: kume[-1][1] = va
        else: kume.append([va, va])
    for x, y in kume[:10]:
        print(f"  [0x{x:08x}-0x{y:08x}] {y-x+1} bayt")

json.dump({'buyuk_kosu': [(r[0], hex(r[1]), hex(r[2]), r[3]) for r in buyuk],
           'eips_seg': [(i, hex(s), l) for i, s, l in eips_seg],
           'delikler': {ad: [hex(v) for v in d] for ad, d in delikler.items()}},
          open('/home/z/my-project/work/v380/v401_segment_delik_harita.json', 'w'))
print("\n→ v401_segment_delik_harita.json")
