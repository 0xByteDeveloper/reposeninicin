#!/usr/bin/env python3
"""V378 Görev 1g: mflip96 vs v377b verdict-sonrası akış karşılaştırması.
İki farklı çatlak (farklı anahtar?) aynı handler akışını mı izliyor?
Anahtar farklıysa VM decode farklı olmalı → akış erken ayrılır."""
import re

WORK = '/home/z/my-project/work'

def ring_yukle(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

def verdict_sonrasi(kayit, cmp_adr=0x1077055c):
    for i, (n, a, t) in enumerate(kayit):
        if a == cmp_adr and 'cmp' in t and '0x5c454bb9' in t:
            return kayit[i+1:]
    return None

mf = ring_yukle(f'{WORK}/v374/mflip96_olay_ring.txt')
vb = ring_yukle(f'{WORK}/v377/v377b_olay_ring.txt')
print(f"mflip96 ring: {len(mf):,} talimat (son #{mf[-1][0]:,})")
print(f"v377b   ring: {len(vb):,} talimat (son #{vb[-1][0]:,})")

mf_s = verdict_sonrasi(mf)
vb_s = verdict_sonrasi(vb)
print(f"\nverdict-sonrası akış: mflip96 {len(mf_s):,} talimat, v377b {len(vb_s):,} talimat")

# akışları karşılaştır: EIP dizisi olarak
ayni = 0
for i in range(min(len(mf_s), len(vb_s))):
    if mf_s[i][1] == vb_s[i][1]:
        ayni += 1
    else:
        print(f"\n=== İLK AYRILMA NOKTASI: verdict-sonrası #{i+1}. talimat ===")
        print(f"  mflip96: #{mf_s[i][0]:,} 0x{mf_s[i][1]:08x}: {mf_s[i][2]}")
        print(f"  v377b  : #{vb_s[i][0]:,} 0x{vb_s[i][1]:08x}: {vb_s[i][2]}")
        # bağlam: 6 önceki
        print("  bağlam (v377b):")
        for j in range(max(0, i-6), i+3):
            if j < len(vb_s):
                print(f"    #{vb_s[j][0]:,} 0x{vb_s[j][1]:08x}: {vb_s[j][2]}")
        break
else:
    print(f"\nAKIŞLAR BİREBİR AYNI: {ayni}/{min(len(mf_s), len(vb_s))} talimat (kısa olan kadar)")

if ayni and ayni == min(len(mf_s), len(vb_s)):
    print(f"  → İki farklı çatlak, verdict-sonrası akışı SATIR-SATIR aynı!")
    print(f"  → FAIL-yolu anahtar-bağımsız VEYA anahtarlar aynı")

# Ek kontrol: verdict ÖNCESİ akış da aynı mı? (ayrılma noktasını bul)
# ring'lerin başlangıç talimat numaraları:
print(f"\nring başlangıçları: mflip96 #{mf[0][0]:,}, v377b #{vb[0][0]:,}")
# ortak pencere: aynı insn numaralarında EIP karşılaştırması
mf_map = {n: a for n, a, t in mf}
ortak = ortak_ayni = 0
ilk_ayrilma = None
for n, a, t in vb:
    if n in mf_map:
        ortak += 1
        if mf_map[n] == a:
            ortak_ayni += 1
        elif ilk_ayrilma is None:
            ilk_ayrilma = n
print(f"ortak talimat no: {ortak:,}, aynı EIP: {ortak_ayni:,} (%{100*ortak_ayni/max(1,ortak):.1f})")
if ilk_ayrilma:
    print(f"ilk EIP ayrılması: #{ilk_ayrilma:,}")
