#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V400-2-SİM: ÖZET MAKİNESİ TAM SİMÜLASYON (Görev 2 — CRC32 kanıtı).
Makine (V400 çözümü): ecx' = (ecx>>8) ^ CRC32_tab[(b ^ ecx)&0xFF]
  (S-kutusu = tab^K; komuttaki ^K iptal olur) · çıkışta not ecx (=final XOR).
Sıra modeli: v399b sayfa-harita sayfa ilk-okuma zamanı (sayfalar zamana göre,
sayfa içinde baytlar artan). Kapsam: .retard1 tam-4096 sayfaları + kısmi
sayfaların süpürme payı + PE-başlık + .reloc + .rsrc (basitleştirilmiş model).
ÇIKTILAR:
  A) kuyruk doğrulaması: v400b EIPS kayıtlarıyla (geldiğinde) son N bayt
     durum geçişleri birebir karşılaştırılır
  B) tam-koşu özet değeri: simülasyon finali (init=0xFFFFFFFF ve 0 denemeleri)
  C) tasarım değeriyle ilişki: w=0xe4af1223 · k_design=0x79d9bb98 bağlantı testi
"""
import json
import struct

WORK = '/home/z/my-project/work'
MOB_F = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
BASE = 0x10000000
R1_VA, R1_VS, R1_RA = 0x10550000, 0x6b0320, 0x400
HDR = 632          # PE-başlık süpürme baytı (V399 kapsamı)
RELOC_VS = 1484
RSRC_VS = 233

tab = [0] * 256
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    tab[i] = c
TAB = tab  # yerel

sh = json.load(open(f'{WORK}/v378/v399b_sayfa_harita.json'))


def bayt(va):
    """imaj baytı (dosya-düzeninden; PE-başlık dosya başında, bölümler RA'dan)."""
    if va < BASE + 0x400:
        return MOB_F[va - BASE]
    # bölüm eşle
    for bva, bvs, bra in ((R1_VA, R1_VS, R1_RA),):
        if bva <= va < bva + bvs:
            return MOB_F[bra + (va - bva)]
    # .reloc/.rsrc: dosya içinde bölüm sonrası — kabaca PE bölüm tablosundan
    return 0


def bolum_ra(va):
    """PE bölüm tablosundan RA çöz (tam doğru kaynak için)."""
    import struct as st
    pe = st.unpack_from('<I', MOB_F, 0x3C)[0]
    nsec = st.unpack_from('<H', MOB_F, pe + 6)[0]
    opt = st.unpack_from('<H', MOB_F, pe + 20)[0]
    st0 = pe + 24 + opt
    for k in range(nsec):
        va_s = st.unpack_from('<I', MOB_F, st0 + 40 * k + 12)[0]
        vs_s = st.unpack_from('<I', MOB_F, st0 + 40 * k + 8)[0]
        ra_s = st.unpack_from('<I', MOB_F, st0 + 40 * k + 20)[0]
        if BASE + va_s <= va < BASE + va_s + vs_s:
            return ra_s + (va - BASE - va_s)
    return None


# --- sıra modeli: sayfa ilk-okuma insn'e göre ---
kayitlar = []
for k, v in sh.items():
    pg = int(k, 16)
    ilk, son, sayac, ie, se = v
    kayitlar.append((ilk, pg, sayac))
kayitlar.sort()

# .retard1 tam-4096 sayfaları: tam sayfa süpürülmüş (baytlar artan)
# kısmi sayfalar: süpürme payı = 4096'dan fazla olan kısım hariç — basit model:
#   sayac==4096 → tam sayfa; sayac>4096 → sıcak sayfa (süpürme 4096 dahil,
#   ek okumalar imleç/tablo); sayac<4096 → kısmi (sayac bayt? — ilk geçiş modeli)
R = print
R(f'sayfa-harita kayıt: {len(kayitlar)}')
ret1_sayfalar = [(i, p, c) for i, p, c in kayitlar if R1_VA <= p < R1_VA + R1_VS]
R(f'.retard1 sayfa: {len(ret1_sayfalar)}')
tam = [t for t in ret1_sayfalar if t[2] % 4096 == 0]
R(f'tam-4096: {len(tam)} · toplam süpürme baytı: {sum(t[2] if t[2] < 4096 else 4096 for t in ret1_sayfalar):,}')

# PE-başlık sayfası ve .reloc/.rsrc sayfaları haritada mı?
diger = [(i, p, c) for i, p, c in kayitlar if not (R1_VA <= p < R1_VA + R1_VS)]
R('retard1-dışı sayfalar:')
for i, p, c in diger[:10]:
    R(f'  0x{p:08x} ilk=#{i:,} sayac={c:,}')

# --- tam simülasyon (init denemeleri) ---
def simule(bayt_dizisi, init):
    c = init
    for b in bayt_dizisi:
        c = (c >> 8) ^ TAB[(b ^ c) & 0xFF]
    return c

# bayt sırası: sayfa zamana göre; sayfa içinde artan; kısmi sayfalarda ilk sayac bayt
parca = []
for ilk, p, c in kayitlar:
    if R1_VA <= p < R1_VA + R1_VS:
        n = min(c, 4096) if c >= 4096 else c
        parca.append((p, n))
    elif p == 0x10000000:
        parca.append((p, HDR))
    else:
        # reloc/rsrc: sayfaca bilinmiyorsa atla (özet liste sonuna eklenir)
        parca.append((p, min(c, 4096)))

toplam = sum(n for _, n in parca)
R(f'\nsimülasyon bayt sayısı: {toplam:,} (kısmi sayfa modeliyle)')

for init in (0xFFFFFFFF, 0):
    c = init
    # bellek verimlisi: sayfa sayfa işle
    for p, n in parca:
        for off in range(n):
            va = p + off
            ra = bolum_ra(va)
            b = MOB_F[ra] if ra is not None and ra < len(MOB_F) else 0
            c = (c >> 8) ^ TAB[(b ^ c) & 0xFF]
    R(f'init={init:#x} → simülasyon finali (not öncesi): {c:#010x} · '
      f'not sonrası: {(~c) & 0xFFFFFFFF:#010x}')

R('\n(beklenen: v400b EIPS son ecx değeriyle karşılaştırma — koşu bitince)')
