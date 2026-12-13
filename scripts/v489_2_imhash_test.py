#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V489 · 2 — ImHashStr portu doğrulaması: C (kalkan_v489 içindeki) vs Python referansı.
LUT varyantı (0xEDB88320) zlib.crc32 ile birebir aynı olmalı (### yoksa);
SSE varyantı (0x82F63B78) CRC32C; ### sıfırlama davranışı imgui.cpp ile aynı olmalı."""
import subprocess, zlib, sys

C_TEST = r'''
#include <stdio.h>
#include <string.h>
/* kalkan_v489.c'den BİREBİR kopya */
static unsigned int g_crc32_lut[256], g_crc32c_lut[256];
static void crc_lut_yap(void){
    for (unsigned int i=0;i<256;i++){unsigned int c=i,cc=i;
        for(int k=0;k<8;k++){c=(c&1)?(0xEDB88320u^(c>>1)):(c>>1);cc=(cc&1)?(0x82F63B78u^(cc>>1)):(cc>>1);}
        g_crc32_lut[i]=c;g_crc32c_lut[i]=cc;}
}
static unsigned int imhash_str(const char* s, int sse, int maxLen){
    unsigned int seed=~0u, crc=seed;
    const unsigned char* d=(const unsigned char*)s; int n=0;
    while(*d && n<maxLen){unsigned char c=*d++; n++;
        if(c=='#' && d[0]=='#' && d[1]=='#') crc=seed;
        crc=(crc>>8)^(sse?g_crc32c_lut[(crc&0xFF)^c]:g_crc32_lut[(crc&0xFF)^c]);}
    return ~crc;
}
int main(void){
    crc_lut_yap();
    const char* tests[]={"Debug##Default","pmenu","Form1","Form 2","Settings","Main","###A","a###b##c","ImGuiDemo","x","AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"};
    for (int i=0;i<11;i++) printf("%08X %08X %s\n", imhash_str(tests[i],0,64), imhash_str(tests[i],1,64), tests[i]);
    return 0;
}
'''
open('/tmp/imhash_test.c','w').write(C_TEST)
r = subprocess.run(['/home/z/.venv/lib/python3.12/site-packages/ziglang/zig','cc','-target','x86_64-linux-gnu','-O2','-o','/tmp/imhash_test','/tmp/imhash_test.c'], capture_output=True, text=True)
if r.returncode: print('DERLEME HATASI:', r.stderr); sys.exit(1)
out = subprocess.run(['/tmp/imhash_test'], capture_output=True, text=True).stdout

def imhash_py(s, poly, sse=False, maxlen=64):
    lut = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (poly ^ (c >> 1)) if (c & 1) else (c >> 1)
        lut.append(c)
    seed = 0xFFFFFFFF; crc = seed
    d = s.encode()
    n = 0
    i = 0
    while i < len(d) and n < maxlen:
        c = d[i]; i += 1; n += 1
        if c == 0x23 and i+1 < len(d)+1 and i-1+2 < len(d):
            if d[i:i+2] == b'##':
                crc = seed
        crc = (crc >> 8) ^ lut[(crc & 0xFF) ^ c]
    return (~crc) & 0xFFFFFFFF

ok, hata = 0, 0
for satir in out.strip().split('\n'):
    lut_h, sse_h, ad = satir.split(' ', 2)
    # referans 1: zlib.crc32 (### yoksa LUT varyantı ile AYNI olmalı)
    if '###' not in ad:
        z = zlib.crc32(ad.encode().ljust(65, b'\x00')[:65].rstrip(b'\x00')) & 0xFFFFFFFF
        if '###' not in ad and len(ad) <= 64:
            z = zlib.crc32(ad.encode()) & 0xFFFFFFFF
            if z != int(lut_h, 16):
                print(f'FAIL-LUT(zlib) {ad}: C={lut_h} zlib={z:08X}'); hata += 1
            else: ok += 1
    # referans 2: kendi python LUT implementasyonumuz (### dahil)
    p = imhash_py(ad, 0xEDB88320)
    p2 = imhash_py(ad, 0x82F63B78)
    if p != int(lut_h, 16): print(f'FAIL-PYLUT {ad}: C={lut_h} py={p:08X}'); hata += 1
    else: ok += 1
    if p2 != int(sse_h, 16): print(f'FAIL-SSE {ad}: C={sse_h} py={p2:08X}'); hata += 1
    else: ok += 1

print(f'SONUÇ: {ok} doğrulama OK, {hata} hata')
sys.exit(1 if hata else 0)
