#!/usr/bin/env python3
"""V381-1k: K akış-baytı modellemesi — enc dizisi LCG mi? K = enc'in lineer fonksiyonu mu?
20 (enc, char, K) çifti + V380 kanıtlarıyla model araması."""
import json

d = json.load(open('/home/z/my-project/work/v380/v381_1j_tamfaz.json'))
ciftler = [c for c in d['ciftler'] if c['enc'] is not None]
enc = [c['enc'] for c in ciftler]
char = [c['char'] for c in ciftler]
K = [e & 0xFF ^ ch for e, ch in zip(enc, char)]
n = len(enc)
print(f'{n} çift; enc[0]={enc[0]:#06x} K[0]={K[0]:#04x}')

# ---- 1) LCG testi mod 2^16: enc[i+1] = a*enc[i] + c ----
def modinv(a, m):
    # m = 2^16, a tek
    return pow(a, -1, m)

M = 1 << 16
# ardışık üç çiftten a,c çöz
try:
    e0, e1, e2 = enc[0], enc[1], enc[2]
    d1 = (e1 - e0) % M
    d2 = (e2 - e1) % M
    # d2 = a * d1 → a = d2 * d1^{-1} (d1 tek olmalı)
    if d1 % 2 == 1:
        a = (d2 * modinv(d1, M)) % M
        c = (e1 - a * e0) % M
        print(f'LCG aday: a={a:#06x} c={c:#06x}')
        ok = all((a * enc[i] + c) % M == enc[i+1] for i in range(n - 1))
        print(f'  tüm {n-1} geçiş: {"✓ BİREBİR" if ok else "✗"}')
    else:
        print(f'd1={d1:#06x} çift — klasik çözüm yok, alternatif aranır')
except Exception as ex:
    print('LCG çözüm hatası:', ex)

# ---- 2) LCG testi mod 2^16 ama low/high ayrı: high dizisi, low dizisi ----
H = [e >> 8 for e in enc]
L = [e & 0xFF for e in enc]
print('\nhigh:', [f'{h:02x}' for h in H[:12]])
print('low :', [f'{l:02x}' for l in L[:12]])
print('K   :', [f'{k:02x}' for k in K[:12]])

# ---- 3) K = lineer(enc parçaları)? brute: K[i] = enc[i+k].p1 op enc[i+k].p2 ----
print('\nK kaynak araması (k=−2..+2, parçalar low/high, işlemler xor/add/sub):')
bulundu = False
for k in range(-2, 3):
    for p1 in ('low', 'high'):
        for p2 in ('low', 'high', None):
            for op in ('xor', 'add', 'sub'):
                for sabit_arama in (True,):
                    # K[i] = (enc[i+k].p1 op enc[i+k].p2) + sabit? — sabit = K[0] - f[0]
                    def parca(e, p): return (e & 0xFF) if p == 'low' else (e >> 8)
                    def fh(i):
                        j = i + k
                        if j < 0 or j >= n: return None
                        v1 = parca(enc[j], p1)
                        if p2 is None: return v1
                        v2 = parca(enc[j], p2)
                        if op == 'xor': return v1 ^ v2
                        if op == 'add': return (v1 + v2) & 0xFF
                        return (v1 - v2) & 0xFF
                    f0 = fh(0)
                    if f0 is None: continue
                    sabit = (K[0] - f0) & 0xFF
                    if all(fh(i) is not None and ((fh(i) + sabit) & 0xFF) == K[i] for i in range(n)):
                        print(f'  BULUNDU: K[i] = ({p1} {op} {p2})[i{k:+d}] + {sabit:#04x}')
                        bulundu = True

# ---- 4) K dizisi kendi LCG'si mi? (8-bit) ----
print('\nK dizisi ardışık geçişler:')
for i in range(min(10, n-1)):
    print(f'  K[{i}]={K[i]:#04x} → K[{i+1}]={K[i+1]:#04x}  (xor {K[i]^K[i+1]:#04x}, fark {(K[i+1]-K[i])&0xFF:#04x})')

# ---- 5) char = f(enc) tüm-bit testleri: rol/ror/xor-sabit ----
print('\nchar = boru(enc_low) testleri:')
for i in range(5):
    print(f'  enc={enc[i]:#06x} low={L[i]:#04x} high={H[i]:#04x} char={char[i]:#04x} K={K[i]:#04x}')

json.dump({'enc': enc, 'char': char, 'K': K}, open('/home/z/my-project/work/v380/v381_1k_ciftler.json','w'))
