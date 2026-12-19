#!/usr/bin/env python3
# Şifre tipi teşhisi: tekrarlayan anahtar (IoC/Kasiski) + konumsal-anahtar testi
import struct, json
from collections import Counter

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
dd = data[DATA_RAW:DATA_RAW+0x400000]

tablo = json.load(open('/home/z/my-project/scripts/tablolr.json'))
# 1) Tüm havuz baytlarını birleştir (yalnız sağlam görünen, küçük tablolar)
pools = []
for t in tablo:
    if t['pool_len'] <= 400 and len(t['offs']) >= 3:
        pools.append((t, dd[t['pool_off']:t['pool_off']+t['pool_len']]))
print("kullanılan havuz:", len(pools))
allb = b''.join(p[1] for p in pools)
print("toplam havuz baytı:", len(allb))

# 2) IoC — anahtar uzunluğu taraması
def ioc(bs):
    if len(bs) < 2: return 0
    c = Counter(bs); n = len(bs)
    return sum(v*(v-1) for v in c.values()) / (n*(n-1)) if n > 1 else 0

print("\nanahtar-uzunluğu IoC taraması (İngilizce ~0.066, rastgele ~0.004):")
best = []
for k in range(1, 33):
    cols = [allb[i::k] for i in range(k)]
    avg = sum(ioc(c) for c in cols)/k
    best.append((avg, k))
for avg, k in sorted(best, reverse=True)[:8]:
    print(f"  k={k:2d}: IoC={avg:.4f}")

# 3) Her string için AYNI GÖRELİ KONUMDA bayt frekansı (konumsal-anahtar testi)
# stringleri çıkar: implicit 0 ofsetiyle
strings = []
for t, pool in pools:
    bounds = [0] + t['offs']
    for a, b in zip(bounds, bounds[1:]):
        s = pool[a:b]
        if s: strings.append((t['va'], a, s))
    # son string havuz sonuna kadar değil — atla (güvenli taraf)
print("\ntoplam string:", len(strings))
lens = Counter(len(s[2]) for s in strings)
print("uzunluk dağılımı (ilk 15):", sorted(lens.items())[:15])

# görelü konum frekansları (ilk 12 konum, yalnız >=6 baytlık stringler)
print("\ngörelü konum bayt istatistikleri (en sık 6 değer):")
for pos in range(12):
    col = [bs[pos] for _,_,bs in strings if len(bs) > pos]
    if len(col) < 10: break
    c = Counter(col)
    print(f"  pos {pos:2d} (n={len(col):3d}):", ' '.join(f"{b:02x}×{n}" for b,n in c.most_common(6)))

# 4) ilk-bayt dağılımı: baş harf hipotezi (menü etiketleri büyük/küçük harf?)
print("\nilk bayt değerleri:", Counter(s[2][0] for s in strings).most_common(12))
print("son bayt değerleri:", Counter(s[2][-1] for s in strings).most_common(12))
