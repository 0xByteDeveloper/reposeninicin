#!/usr/bin/env python3
# v475_1_stub_inceleme.py — H4 öncesi ampirik stub incelemesi
# IMGUIM VM girişlerinden birkaçının gerçek-yol baytlarını dök:
# decoy-yama takibi, komut alt kümesi envanteri, kimlik aritmetiği gözlemi.
import sys, os, struct, re
sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import (referanssız_envanter, vm_bolumu_bul,
                                 _e8_hedef, DECOY_DESEN)

KOK = '/home/z/my-project'
pak = os.path.join(KOK, 'work/vmpliproje/ImguimDemo.vmp.exe')
veri = open(pak, 'rb').read()
pe = PE32(veri)
kb = kb_modul.kb_yukle()
akislar, detay, kanit = lzma_asamasi(pe, kb)

girisler, ozet = referanssız_envanter(pe, akislar)
print("IMGUIM envanter:", ozet['aday_giris'], "giriş ·",
      ozet['kocan_tarzi_push_e8'], "koçan-tarzı")

vm = vm_bolumu_bul(pe, akislar)
okv = akislar[vm.va]
print("VM bölümü:", vm.ad, hex(vm.va), "uzunluk", hex(len(okv)))

# koçan-tarzı ilk 6 girişi incele
kt = [g for g in girisler if g['kocan_tarzi']][:6]
from vmp394 import x86mini
for g in kt:
    off = g['vm_rva'] - vm.va
    print("\n" + "="*72)
    print(f"GİRİŞ vm_rva={hex(g['vm_rva'])} (e8_rva={hex(g['e8_rva'])})")
    buf = okv[off:off+160]
    # satır satır çöz
    i = 0
    n = 0
    while i < len(buf) and n < 40:
        boy, tur, a, b = x86mini.coz_hizli(buf, i, g['vm_rva'] + i)
        parca = buf[i:i+boy]
        print(f"  +{i:3d} {g['vm_rva']+i:08x}: {parca.hex(' '):<30}"
              f" tur={tur} a={a} b={b}")
        i += boy if boy else 1
        n += 1
        if buf[i-1:i] in (b'\xc3',) and i > 16:
            break
