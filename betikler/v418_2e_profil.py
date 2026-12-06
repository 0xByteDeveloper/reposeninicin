#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-2e: 3-bayt tarayıcının ilk birimi profille — darboğaz nerede?
(c1 yürüyüşü / c2 yürüyüşü / c3 sonek flush)"""
import importlib.util
import sys
import time
import cProfile
import pstats
import io

sys.argv = ['v418_2e', 'profil']
pr = cProfile.Profile()

# v2a motorunu kur (modül içi taramaları atlamak için hızlı yol: doğrudan import)
t0 = time.time()
spec = importlib.util.spec_from_file_location(
    'v2a', '/home/z/my-project/scripts/v417_2a_sing_tekbayt.py')
v2a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2a)
print(f'motor: {time.time()-t0:.0f} sn')

# v2c'nin yapılarını kur (modülü MOD=profil ile yükle — tam tarama bloğu çalışmaz)
import runpy
g = {'__name__': 'v418_2c_prof', '__file__':
     '/home/z/my-project/scripts/v418_2c_sing_ucbayt.py'}
sys.argv = ['v418_2c_sing_ucbayt.py', 'profil']
kod = open('scripts/v418_2c_sing_ucbayt.py').read()
# tam tarama bloğunu kes
kes = kod.split('# ==================== TAM TARAMA ====================')[0]
exec(compile(kes, 'v418_2c', 'exec'), g)

UZAY = g['UZAY']
kapsam = g['kapsam']
birim_isle = g['birim_isle']
kuyruk_flush = g['kuyruk_flush']
ISTAT = g['ISTAT']

p1 = min(UZAY, key=lambda p: min(kapsam[p]))
print(f'profil birimi: p1=0x{p1:x} (j1={min(kapsam[p1])})')

pr.enable()
t1 = time.time()
birim_isle(p1)
kuyruk_flush()
pr.disable()
print(f'süre: {time.time()-t1:.1f} sn · ISTAT: {ISTAT}')

s = io.StringIO()
ps = pstats.Stats(pr, stream=s).sort_stats('cumulative')
ps.print_stats(22)
print(s.getvalue())
