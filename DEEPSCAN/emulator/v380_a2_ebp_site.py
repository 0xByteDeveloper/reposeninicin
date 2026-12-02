#!/usr/bin/env python3
"""V380 Analiz A2 (düzeltilmiş): EBP-değer-izli handler giriş tespiti.
Yöntem: yazar_i'nin EBP_i değeri = bir sonraki handler'ın GİRİŞ adresi (değişmez hipotezi).
Ring'de yazar_i'den ileriye ilk EIP==EBP_i talimatını ara → handler girişi.
Sonra dispatch mekanizmasını (girişten geriye) tespit et ve EBP→yazar-site determinizmini ölç.
"""
import re, json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'

def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
ridx = {n: i for i, (n, a, t) in enumerate(ring)}
kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
pos = [(ridx[r[0]], r) for r in kl if r[0] in ridx]
print(f"ring: {len(ring)}, ring'deki yazar: {len(pos)}")

# faz sınıflandırma (V379 motoruyla aynı filtreler)
def faz(r):
    n, eip, ebx, esi, ebp = r
    if 128_056_200 <= n <= 128_067_000 and 0x10615b00 <= esi <= 0x10616000:
        return 'slot'
    if n >= 128_067_000:
        return 'bytecode'
    return 'öncü'

faz_say = Counter(faz(r) for _, r in pos)
print(f"faz dağılımı: {dict(faz_say)}")

# ---- her yazar için: EBP değeri ring'de yazar sonrası ilk NEREDE görünüyor? ----
bulunan, bulunamayan = 0, 0
ebp2site = defaultdict(list)   # ebp değeri -> [(sonraki yazar EIP, insn#, faz)]
dispatch_sekiller = Counter()
dispatch_ornek = defaultdict(list)
giris_yazar_arasi = []          # handler girişi ile yazar arası talimat sayısı

for k in range(len(pos) - 1):
    i0, r0 = pos[k]
    i1, r1 = pos[k + 1]
    ebp_val = r0[4]
    # yazar_i sonrası, yazar_{i+1}'e kadar (dahil değil) EIP==ebp_val ara
    giris_idx = None
    for j in range(i0 + 1, i1 + 1):
        if ring[j][1] == ebp_val:
            giris_idx = j
            break
    if giris_idx is None:
        bulunamayan += 1
        continue
    bulunan += 1
    # dispatch = handler girişinden önceki talimat (ve gerekirse 2 önceki: push ebp; ret)
    onceki1 = ring[giris_idx - 1][2] if giris_idx >= 1 else ''
    onceki2 = ring[giris_idx - 2][2] if giris_idx >= 2 else ''
    if onceki1 == 'jmp ebp':
        sekil = 'jmp ebp'
    elif onceki1.startswith('ret') and onceki2 == 'push ebp':
        sekil = 'push ebp; ret'
    elif re.match(r'jmp\s+0x', onceki1):
        sekil = f'jmp sabit ({onceki1})'
    elif re.match(r'ja\b', onceki1):
        sekil = f'ja ({onceki1})'
    else:
        sekil = f'DİĞER: {onceki1} / {onceki2}'
    dispatch_sekiller[sekil] += 1
    if len(dispatch_ornek[sekil]) < 3:
        bag = [f'#{ring[j][0]} {ring[j][1]:x}: {ring[j][2]}' for j in range(max(0, giris_idx - 4), giris_idx + 3)]
        dispatch_ornek[sekil].append(bag)
    ebp2site[ebp_val].append((r1[1], r0[0], faz(r0)))
    giris_yazar_arasi.append(i1 - giris_idx)

print(f"\nEBP==handler-girişi bulundu: {bulunan}, bulunamayan: {bulunamayan}")
print(f"\ndispatch şekilleri:")
for s, c in dispatch_sekiller.most_common(15):
    print(f"  {c:4d}× {s}")

print(f"\n_dispatch örnekleri (ilk şekil):")
for s, lst in list(dispatch_ornek.items())[:3]:
    print(f"  === {s}")
    for bag in lst[:2]:
        for sat in bag: print(f"     {sat}")
        print(f"     ---")

# ---- EBP→site determinizmi ----
cakisan_ebp = {v: lst for v, lst in ebp2site.items() if len({x[0] for x in lst}) > 1}
print(f"\nbenzersiz EBP (handler) değeri: {len(ebp2site)}")
print(f"EBP→yazar-site ÇAKIŞAN: {len(cakisan_ebp)}")
for v, lst in sorted(cakisan_ebp.items())[:10]:
    print(f"  EBP={v:#x}: {[(hex(a), n, f) for a, n, f in lst]}")

# giriş→yazar mesafesi dağılımı
print(f"\nhandler-girişi→yazar mesafesi (talimat): min={min(giris_yazar_arasi)}, max={max(giris_yazar_arasi)}, ort={sum(giris_yazar_arasi)/len(giris_yazar_arasi):.1f}")
print(f"mesafe dağılımı: {Counter(giris_yazar_arasi).most_common(8)}")

# ---- site→site determinizmi (aynı handler'dan hep aynı sonraki yazar mı?) ----
site2next = defaultdict(list)
for k in range(len(pos) - 1):
    _, r0 = pos[k]
    _, r1 = pos[k + 1]
    site2next[r0[1]].append(r1[1])
cakisan_site = {s: lst for s, lst in site2next.items() if len(set(lst)) > 1}
print(f"\nyazar-site→sonraki-yazar-site ÇAKIŞAN: {len(cakisan_site)} / {len(site2site_b := site2next)}")
for s, lst in sorted(cakisan_site.items())[:8]:
    print(f"  site {s:#x}: {sorted(set(hex(x) for x in lst))}")

json.dump({
    'bulunan': bulunan, 'bulunamayan': bulunamayan,
    'dispatch_sekiller': dict(dispatch_sekiller.most_common()),
    'benzersiz_ebp': len(ebp2site),
    'ebp_site_cakisan': len(cakisan_ebp),
    'ebp_cakisan_detay': {hex(v): [(hex(a), n, f) for a, n, f in lst] for v, lst in sorted(cakisan_ebp.items())[:20]},
    'site_cakisan': len(cakisan_site),
    'site_cakisan_detay': {hex(s): sorted(set(hex(x) for x in lst)) for s, lst in sorted(cakisan_site.items())[:20]},
}, open(f'{WORK}/v380/v380_a2_ebp_site.json', 'w'), indent=1)
print(f"\n→ v380/v380_a2_ebp_site.json")
