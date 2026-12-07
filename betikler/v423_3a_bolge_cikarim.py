#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-3a: 32M İZ-UFKU BÖLGE ÇIKARIMI — bölge-66 zemin gerçekliği +
bölge 67+ keşfi + sonlanma oranı.

V422-3b dersleri uygulanır:
  · commit talimatı: EIP 0x106141e9 → SONRAKİ satırın ECX'i = yazılan crc
    (previous-line deseni — yazma-halkası 8.36M'de döndü, iz bağımsız kaynak)
  · yürüyüş-başı: komşu-commit'ler arasındaki döngü-A (EIP 0x10721d6d)
    girişlerinden MAKS-EDX'li olan (bölge-30 dersi: ilk-giriş heuristic'i
    kaçırabilir; EDX=boyut başta en büyük, sonra azalır)
  · statik değer-kanıtı: crc_aile(oku(taban, boyut)) == commit crc
    (CRC-32 init=0 final=^FF — V411; zlib.crc32 KULLANILMAZ)
  · PE-başlık sınıfı (b63 dersi): VA < ilk-bölüm (0x1000) → dosya-başı
    okuması (bölüm-eşlemeli okuyucu başlığı kaçırır)

Çıktılar:
  1) bölge-66 zemin: commit insn + crc — öngörü 0x9d6e2a6d @~#16.073.007
     VE emülasyon serbest-koşu (v423_1a) ile üçlü karşılaştırma
  2) bölge 67+ tablosu (yürüyüş-başı, taban, boyut, statik kanı)
  3) zamanlama yasası: komşu-commit aralığı = 39.499 + 16×boyut
  4) sonlanma oranı: 4M→16 · 8M→28 · 16M→65 · 32M→N
"""
import json
import struct
import sys

W = '/home/z/my-project/work/v393'
CE = '106141e9'          # commit EIP (izde ham-hex dizgi)
DA = '10721d6d'          # döngü-A EIP

# ---- statik imaj okuma (V411 deseni + b63 PE-başlık düzeltmesi) ----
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
ILK_BOLUM_VA = min(b[0] for b in BOL)


def oku(adres, n):
    img = adres - 0x10000000
    if img < ILK_BOLUM_VA:                     # PE başlığı: dosya-başı
        return D[img:img + n] if img + n <= ILK_BOLUM_VA else \
            D[img:] + b'\x00' * (n - (ILK_BOLUM_VA - img))
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al] + b'\x00' * (n - al)
    return b'\x00' * n


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def crc_aile(data):
    s = 0
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF


# ---- 1) geçiş: TÜM commit'leri izden çıkar ----
commits = []       # (insn, ecx_commit)
with open(f'{W}/v423u1_tamiz.txt') as f:
    onceki = None
    for i, line in enumerate(f, 1):
        p = line.split()
        if onceki is not None and onceki[1] == CE:
            commits.append((i - 1, int(p[4], 16)))
        onceki = p
        if i % 4_000_000 == 0:
            print(f'  iz tarama {i:,} · commit {len(commits)}', flush=True)
print(f'TOPLAM commit (32M izi): {len(commits)}')
# yalnız YENİ bölge commit'leri (bölge-65 #15.543.748'den sonra)
commits = [c for c in commits if c[0] > 15_543_748]
print(f'bölge-65 sonrası (bölge 66+): {len(commits)} commit')

# ---- 2) geçiş: pencere-başına maks-EDX döngü-A (yürüyüş-başları) ----
# pencere k = (commits[k-1].insn, commits[k].insn) — k=0 için 15.543.749'dan
# (bölge-65 commit'i +1; v422_3b'den) — bölge-66 penceresi
tum_ref = [(15_543_748, 0x3087b64c)] + commits
pencere_max = {}    # k → (insn, eax, edx) — yürüyüş-başı (maks-EDX)
pencere_son = {}    # k → (insn, eax, edx) — SON döngü-A (imleç durumu)
with open(f'{W}/v423u1_tamiz.txt') as f:
    k = 0
    for i, line in enumerate(f, 1):
        if i <= tum_ref[0][0]:
            continue
        while k + 1 < len(tum_ref) and i > tum_ref[k + 1][0]:
            k += 1
        p = line.split()
        if p[1] == DA:
            eax, edx = int(p[2], 16), int(p[5], 16)
            mevcut = pencere_max.get(k)
            if mevcut is None or edx > mevcut[2]:
                pencere_max[k] = (i, eax, edx)
            pencere_son[k] = (i, eax, edx)
        if i % 4_000_000 == 0:
            print(f'  döngü-A tarama {i:,} · pencere {k}', flush=True)

# ---- 3) bölge tablosu 66+ ----
bolgeler = []
for k, (ci, cv) in enumerate(commits):
    bas = pencere_max.get(k)
    if bas is None:
        bolgeler.append({'bolge': 66 + k, 'commit_insn': ci,
                         'crc': hex(cv), 'yuruyus_basi': None})
        continue
    taban, boyut = bas[1], bas[2]
    statik = crc_aile(oku(taban, boyut))
    bolgeler.append({
        'bolge': 66 + k, 'commit_insn': ci, 'crc': hex(cv),
        'yuruyus_basi': bas[0], 'taban': hex(taban), 'boyut': boyut,
        'statik_crc': hex(statik), 'deger_kaniti': statik == cv})

print(f'\n=== BÖLGE 66+ TABLOSU ({len(bolgeler)}) ===')
kanitli = 0
for b in bolgeler:
    ok = b.get('deger_kaniti')
    if ok:
        kanitli += 1
    print(f"  b{b['bolge']:>3} @{b['commit_insn']:>10,} crc {b['crc']} "
          f"taban {b.get('taban','?'):>10} boyut {b.get('boyut','?'):>7} "
          f"{'✓' if ok else ('? yürüyüş-başı yok' if not b.get('yuruyus_basi') else '✗ '+b.get('statik_crc',''))}")
print(f'değer-kanıtı: {kanitli}/{len(bolgeler)}')

# ---- 3b) 32M'de DEVAM EDEN yürüyüş (bir sonraki bölge öngörüsü) ----
# son pencere (k = len(commits)): commit'i 32M dışında kalan bölge
bekleyen = None
pk = len(commits)
if pk in pencere_max and pk in pencere_son:
    bas = pencere_max[pk]
    son = pencere_son[pk]
    taban, boyut = bas[1], bas[2]
    islenen = son[1] - taban
    kalan = boyut - islenen
    bekleyen = {
        'bolge': 66 + len(bolgeler), 'yuruyus_basi': bas[0],
        'taban': hex(taban), 'boyut': boyut, 'islenen_bayt': islenen,
        'kalan_bayt': kalan, 'son_insn': son[0],
        'commit_ongoru_insn': son[0] + kalan * 16 + 5,
        'not': 'yürüyüş 32M sonunda sürüyor — V424 öngörüsü'}
    print(f"BEKLEYEN BÖLGE {bekleyen['bolge']}: taban {bekleyen['taban']} "
          f"boyut {boyut} · {islenen}/{boyut} bayt işlendi · commit "
          f"~#{bekleyen['commit_ongoru_insn']:,}")

# ---- 4) bölge-66 zemin + üçlü karşılaştırma ----
b66 = bolgeler[0] if bolgeler else None
ongoru = json.load(open(f'{W}/v422_bolge66_ongoru.json'))
ucLu = {'ongoru_crc': ongoru['crc_ongoru'],
        'ongoru_insn': ongoru['commit_ongoru']}
if b66:
    ucLu['zemin_crc'] = b66['crc']
    ucLu['zemin_insn'] = b66['commit_insn']
    ucLu['zemin_ongoru_eslesti'] = (b66['crc'] == ongoru['crc_ongoru'])
try:
    emul = json.load(open(f'{W}/v423_1a_mob_8m16m.json'))
    if emul.get('bolge66_test'):
        ucLu['emulasyon_crc'] = emul['bolge66_test']['crc']
        ucLu['emulasyon_insn'] = emul['bolge66_test']['commit_insn']
        ucLu['emulasyon_ongoru_eslesti'] = emul['bolge66_test']['crc_eslesti']
        if b66:
            ucLu['emulasyon_zemin_eslesti'] = (
                emul['bolge66_test']['crc'] == b66['crc'])
except FileNotFoundError:
    pass
print(f'\nBÖLGE-66 ÜÇLÜ TEST: {json.dumps(ucLu, indent=1)}')
# ---- 5) zamanlama yasası + sonlanma oranı ----
yasalar = []
ref = [(15_543_748, None)] + commits
for k in range(1, len(commits) + 1):
    onceki_ci = ref[k - 1][0] if k - 1 < len(ref) else None
    if onceki_ci is None:
        continue
    b = bolgeler[k - 1]
    if b.get('boyut'):
        aralik = b['commit_insn'] - onceki_ci
        beklenen = 39_499 + 16 * b['boyut']
        yasalar.append({'bolge': b['bolge'], 'aralik': aralik,
                        'beklenen': beklenen,
                        'fark': aralik - beklenen})
print(f'zamanlama yasası (b66+): {len(yasalar)} komşu-çift · '
      f'fark dağılımı {sorted(set(y["fark"] for y in yasalar))[:6]}')
sonlanma = {'4M': 16, '8M': 28, '16M': 65, '32M': 65 + len(bolgeler)}
print(f'sonlanma: {sonlanma}')
print(f'NOT: bölge hızı YAVAŞLIYOR — 12/4M (4-8M) · 37/8M (8-16M) · '
      f'{len(bolgeler)}/16M (16-32M); b84 = 3,9 MB DEV yürüyüş '
      f'(sonlanma yaklaşıyor mu? — .retard0 tüm-yükü doğrulama adayı)')

json.dump({'bolge66_uclu_test': ucLu,
           'bolgeler': bolgeler, 'deger_kanitli': kanitli,
           'bekleyen_bolge': bekleyen,
           'zamanlama': yasalar, 'sonlanma': sonlanma},
          open(f'{W}/v423_3a_bolge_cikarim.json', 'w'), indent=1)
print(f'→ v423_3a_bolge_cikarim.json')
