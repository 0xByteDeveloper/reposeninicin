#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V419-2d: 3-bayt tarayıcı DOĞRULAMA birimi profili — bit-exact hedef
birim 0x1070e213 (s0 satırı: lane=5.02e7 fork3=7.61e8 c3=103 sure=124.3s).
Amaç: fork kurulumu vs kuyruk materializasyonu vs flush yürüyüşü vs calistir
içi maliyet ayrımı — 2D kardeş-paylaşımı optimizasyonunun hedefini ölçmek.
Yöntem: bağlam-duyarlı faz sarmalayıcıları (iç içe çağrılarda çift-sayımdan
arındırma: her sarmal, çağrı süresince alt-fazlarda biriken süreyi düşer)."""
import importlib.util
import sys
import time

sys.argv = ['v419_2d', 'profil']

t0 = time.time()
spec = importlib.util.spec_from_file_location(
    'v2a', '/home/z/my-project/scripts/v417_2a_sing_tekbayt.py')
v2a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2a)
print(f'motor kurulum: {time.time()-t0:.0f} sn', flush=True)

# v2c yapılarını kur (tam tarama bloğu olmadan)
kod = open('/home/z/my-project/scripts/v418_2c_sing_ucbayt.py').read()
kes = kod.split('# ==================== TAM TARAMA ====================')[0]
g = {'__name__': 'v419_2d_prof',
     '__file__': '/home/z/my-project/scripts/v418_2c_sing_ucbayt.py'}
sys.argv = ['v418_2c_sing_ucbayt.py', 'profil']
exec(compile(kes, 'v418_2c', 'exec'), g)

ISTAT = g['ISTAT']
HITS = g['HITS']

FAZ = {'calistir': 0.0, 'bz4_yap': 0.0, 'kuyruk_ek': 0.0,
       'flush': 0.0, 'cocuk_tablo': 0.0}
SK = {'calistir_adim': 0, 'bz4_cagri': 0, 'kuyruk_paket': 0,
      'cocuk_cagri': 0, 'flush_cagri': 0}

# ---- 1) vadimlar: calistir sarmalayıcı ----
class VAdimSayac:
    def __init__(self, inner):
        self.inner = inner
        self.fetch = inner.fetch
    def calistir(self, b4, ebx):
        t = time.perf_counter()
        r = self.inner.calistir(b4, ebx)
        FAZ['calistir'] += time.perf_counter() - t
        SK['calistir_adim'] += 1
        return r
g['vadimlar'] = [VAdimSayac(v) for v in g['vadimlar']]

# ---- 2) bz4_yap sarmalayıcı ----
_bz4 = g['bz4_yap']
def bz4_sarmal(n, j, pos1, val1, pos2=None, val2=None, pos3=None, val3=None):
    t = time.perf_counter()
    r = _bz4(n, j, pos1, val1, pos2, val2, pos3, val3)
    FAZ['bz4_yap'] += time.perf_counter() - t
    SK['bz4_cagri'] += 1
    return r
g['bz4_yap'] = bz4_sarmal

# ---- 3) cocuk_tablo sarmalayıcı ----
_ct = g['cocuk_tablo']
def ct_sarmal(p_listesi):
    t = time.perf_counter()
    r = _ct(p_listesi)
    FAZ['cocuk_tablo'] += time.perf_counter() - t
    SK['cocuj_cagri'] = SK['cocuk_cagri'] + 1
    return r
g['cocuk_tablo'] = ct_sarmal

# ---- 4) kuyruk_flush sarmalayıcı (içindeki calistir/bz4 düş) ----
_kf = g['kuyruk_flush']
def kf_sarmal():
    t = time.perf_counter()
    c0, b0 = FAZ['calistir'], FAZ['bz4_yap']
    _kf()
    dt = time.perf_counter() - t
    ic = (FAZ['calistir'] - c0) + (FAZ['bz4_yap'] - b0)
    FAZ['flush'] += dt - ic
    SK['flush_cagri'] += 1
g['kuyruk_flush'] = kf_sarmal

# ---- 5) kuyruk_ek sarmalayıcı (içindeki flush düş) ----
_ke = g['kuyruk_ek']
def ke_sarmal(j, ebx, ebp, pos1, val1, pos2, val2, pos3, val3):
    t = time.perf_counter()
    f0, c0, b0 = FAZ['flush'], FAZ['calistir'], FAZ['bz4_yap']
    _ke(j, ebx, ebp, pos1, val1, pos2, val2, pos3, val3)
    dt = time.perf_counter() - t
    ic = (FAZ['flush'] - f0) + (FAZ['calistir'] - c0) + (FAZ['bz4_yap'] - b0)
    FAZ['kuyruk_ek'] += dt - ic
    SK['kuyruk_paket'] += 1
g['kuyruk_ek'] = ke_sarmal

# ---- çalıştır ----
p1 = 0x1070e213
print(f'profil birimi: p1=0x{p1:x} (j1={min(g["kapsam"][p1])})', flush=True)
t1 = time.time()
g['birim_isle'](p1)
g['kuyruk_flush']()
toplam = time.time() - t1

print(f'\n=== BİRİM SÜRE AYRIMI (toplam {toplam:.1f} sn) ===')
for ad in ('calistir', 'bz4_yap', 'kuyruk_ek', 'flush', 'cocuk_tablo'):
    print(f'{ad:12s}: {FAZ[ad]:7.2f} sn ({100*FAZ[ad]/toplam:5.1f}%)')
kalan = toplam - sum(FAZ.values())
print(f'{"KALAN":12s}: {kalan:7.2f} sn ({100*kalan/toplam:5.1f}%) '
      f'← fork tile/repeat/mask/gather + c1/c2 buda + döngü')
print(f'\nsayaç: calistir_adim={SK["calistir_adim"]} bz4={SK["bz4_cagri"]} '
      f'kuyruk_paket={SK["kuyruk_paket"]} flush={SK["flush_cagri"]} '
      f'cocuk={SK["cocuk_cagri"]}')
print(f'ISTAT: {ISTAT}')
print(f'HITS: {HITS}')
