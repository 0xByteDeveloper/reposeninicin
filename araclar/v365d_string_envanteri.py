#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v365d_string_envanteri.py — çözülen .rdata'lardan koruma hedefi envanteri:
hook isimleri, pattern'ler, menü öğeleri, Python modülleri (mobware), sürüm izleri.
"""
import re, collections, os

BASE = '/home/z/my-project/work/binaries/cozulen'

def strings(b, min_len=5):
    pat = re.compile(rb'[\x20-\x7e]{%d,}' % min_len)
    return [m.group().decode('ascii') for m in pat.finditer(b)]

def utf16_strings(b, min_len=5):
    # UTF-16LE string taraması (Qt/Python wstring)
    pat = re.compile((rb'(?:[\x20-\x7e]\x00){%d,}' % min_len))
    return [m.group().decode('utf-16le') for m in pat.finditer(b)]

for onek, rdata_f in (('SINGULARITY', 'SINGULARITY_dst86000.bin'), ('MOBWARE_V3', 'MOBWARE_V3_dst10b000.bin')):
    print('=' * 100)
    print(f'STRING ENVANTERİ: {onek}')
    print('=' * 100)
    data = open(f'{BASE}/{rdata_f}', 'rb').read()
    ss = strings(data) + utf16_strings(data)
    print(f'toplam string: {len(ss)}')

    # kategori taraması
    kategoriler = {
        'hook/cheat API': ('hook', 'hack', 'cheat', 'wallhack', 'aimbot', 'speed', 'teleport', 'inject', 'pattern', 'signature', 'offset'),
        'metin2 oyun': ('metin2', 'mobware', 'singularity', 'combo', 'target', 'skill', 'attack', 'player', 'mob', 'yang', 'item', 'inventory', 'party', 'guild'),
        'Python (mobware)': ('import ', '.py', 'python', 'module', 'traceback'),
        'Qt/GUI': ('QPushButton', 'QWidget', 'QMainWindow', 'Form', '.ui', 'clicked', 'comboBox'),
        'anti-debug/koruma': ('debug', 'vmprotect', 'detect', 'protect', 'license', 'serial'),
        'ağ': ('http', 'socket', 'packet', 'server', 'login', 'auth'),
    }
    for kat, anahtarlar in kategoriler.items():
        eslesen = [s for s in ss if any(a in s.lower() for a in anahtarlar)]
        eslesen = list(dict.fromkeys(eslesen))[:18]
        if eslesen:
            print(f'\n  [{kat}] {len(eslenen) if False else len(eslesen)} örnek:')
            for s in eslesen:
                print(f'    "{s[:90]}"')

    # uzun string'ler (yapılandırma/metin blokları)
    uzunlar = [s for s in ss if 40 <= len(s) <= 200]
    print(f'\n  uzun string örnekleri ({len(uzunlar)} adet):')
    for s in uzunlar[:15]:
        print(f'    "{s[:120]}"')
    print()
