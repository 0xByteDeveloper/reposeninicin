#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-3a: SING tanımlayıcı adayı [0x10ae344f, 0x10ae35d1) semantik analizi.
Aday: 380 B = 76 (dword, byte) çifti — izde 3 tam geçiş, 2424-geçit ve
83K-geçitle iç içe; akış yönü AŞAĞI yürüyen (MOB'un (bayt,dword) yukarı
düzeninin aynası).
Sorular: (1) dword'lar ne — imaj adresi / boyut / beklenen-CRC / anahtar?
(2) baytlar ne — işaret/sayıç? (3) MOB tanımlayıcı-akış yöntemi uygulanır mı?
"""
import json
import struct

BASE = 0x10000000
UNP = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
D = open(UNP, 'rb').read()
print(f'SING unpacked: {len(D):,} B — imaj son VA = 0x{BASE+len(D):x}')

ADAY = 0x10ae344f
ADAY_SON = 0x10ae35d1
off = ADAY - BASE
blok = D[off:ADAY_SON - BASE]
print(f'\naday blok [{hex(ADAY)}, {hex(ADAY_SON)}) = {len(blok)} B')

# (dword, byte) çiftleri
ciftler_db = []
for i in range(76):
    dw = struct.unpack_from('<I', blok, i * 5)[0]
    b = blok[i * 5 + 4]
    ciftler_db.append((dw, b))
# ayna düzen (byte, dword)
ciftler_bd = []
for i in range(76):
    b = blok[i * 5]
    dw = struct.unpack_from('<I', blok, i * 5 + 1)[0]
    ciftler_bd.append((b, dw))

print('\n--- düzen (dword, byte) ilk 16 ---')
for i, (dw, b) in enumerate(ciftler_db[:16]):
    print(f'  #{i:2d}: dword={hex(dw)}  byte={hex(b)}')
print('--- son 6 ---')
for i, (dw, b) in enumerate(ciftler_db[-6:], 70):
    print(f'  #{i:2d}: dword={hex(dw)}  byte={hex(b)}')

dws = [dw for dw, _ in ciftler_db]
icte = sum(1 for d in dws if BASE <= d < BASE + len(D))
print(f'\n(dword,byte): dword imaj-içi: {icte}/76 · benzersiz: {len(set(dws))}/76')
# dword değer sınıfları
kucuk = sum(1 for d in dws if d < 0x10000)
print(f'dword < 0x10000 (boyut/sayaç sınıfı): {kucuk}/76')
buyuk = sum(1 for d in dws if d >= 0x80000000)
print(f'dword >= 0x80000000 (CRC/hash sınıfı): {buyuk}/76')

print('\n--- düzen (byte, dword) ilk 12 ---')
for i, (b, dw) in enumerate(ciftler_bd[:12]):
    print(f'  #{i:2d}: byte={hex(b)}  dword={hex(dw)}')
icte2 = sum(1 for _, d in ciftler_bd if BASE <= d < BASE + len(D))
print(f'(byte,dword): dword imaj-içi: {icte2}/76')

# çevre — başlık/işaretçi var mı?
print('\n--- çevre ---')
print('öncesi 32 B:', D[off-32:off].hex())
print('blok ilk 32 B:', blok[:32].hex())
print('blok son 16 B:', blok[-16:].hex())
print('sonrası 16 B:', D[off+len(blok):off+len(blok)+16].hex())

# ikinci aday 0x10603f6a+ (328 çift)
ADAY2 = 0x10603f6a
off2 = ADAY2 - BASE
blok2 = D[off2:off2 + 328 * 5]
print(f'\n--- ikinci aday [0x10603f6a+) {len(blok2)} B ---')
c2 = []
for i in range(min(328, len(blok2)//5)):
    dw = struct.unpack_from('<I', blok2, i * 5)[0]
    b = blok2[i * 5 + 4]
    c2.append((dw, b))
print('ilk 10 (dword,byte):', [(hex(d), hex(b)) for d, b in c2[:10]])
icte_c2 = sum(1 for d, _ in c2 if BASE <= d < BASE + len(D))
print(f'dword imaj-içi: {icte_c2}/{len(c2)}')

# SING slot-yazım sözlüğü ile karşılaştırma (v410_3a düzeltilmiş program)
try:
    sp = json.load(open('/home/z/my-project/work/v392/v410_3a_sing_program.json'))
    if isinstance(sp, dict):
        print('\nv410_3a_sing_program anahtarları:', list(sp.keys())[:14])
        # slot değerlerinden 32-bit sözlük kur
        degerler = set()
        for k, v in sp.items():
            if isinstance(v, list):
                for item in v:
                    if isinstance(item, dict) and 'deger' in item:
                        try:
                            degerler.add(int(str(item['deger']), 16))
                        except Exception:
                            pass
        es = sum(1 for d in dws if d in degerler)
        print(f'aday dword == slot-yazım değeri: {es}/76')
except Exception as e:
    print('sing_program okunamadı:', e)
