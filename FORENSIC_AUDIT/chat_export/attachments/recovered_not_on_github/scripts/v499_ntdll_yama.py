#!/usr/bin/env python3
"""V499 — wine PE ntdll stub yaması: Win10-WOW deseni.
   B8 XX 00 00 00 | BA <imm32> | FF D2 | C2 NN 00   (15 B)
→  B8 XX 00 00 00 | 64 FF 15 C0 00 00 00 | C2 NN 00 (15 B)  call fs:[0xC0]
Uzunluk korunur; TEB+0xC0 (WOW32Reserved) = wine'ın syscall dispatcher'ı ise
anlam birebir aynı kalır (Win10 32-bit görünümü)."""
import sys, re, shutil

YOL = '/home/z/my-project/work/w32root/usr/lib/i386-linux-gnu/wine/i386-windows/ntdll.dll'
YEDEK = YOL + '.orij'

desen = re.compile(rb'\xB8[\x00-\xFF]{2}\x00\x00'   # mov eax, imm32 (syscall# < 0x10000)
                   rb'\xBA(....)'                    # mov edx, imm32 (dispatcher)
                   rb'\xFF\xD2'                      # call edx
                   rb'\xC2(....)')                    # ret imm16

veri = bytearray(open(YOL, 'rb').read())
# yedek (ilk sefer)
import os
if not os.path.exists(YEDEK):
    shutil.copy(YOL, YEDEK)
    print('yedek: ntdll.dll.orij')

# Eğer zaten yamalıysa orijinali kullan kaynak olarak
kaynak = open(YEDEK, 'rb').read()
veri = bytearray(kaynak)

bulunan = desen.findall(bytes(veri))
print(f'stub deseni bulundu: {len(bulunan)} adet')

yeni = bytearray(veri)
off = 0
say = 0
for m in desen.finditer(bytes(veri)):
    o = m.start()
    # BA imm32 FF D2 (7 bayt) → 64 FF 15 C0 00 00 00 (7 bayt)
    yeni[o+5:o+12] = b'\x64\xFF\x15\xC0\x00\x00\x00'
    say += 1
print(f'yamalandı: {say} stub → call fs:[0xC0]')
open(YOL, 'wb').write(bytes(yeni))
print('yazıldı:', YOL)
