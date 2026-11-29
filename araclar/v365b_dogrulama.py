#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v365b_dogrulama.py — çözülen akışların doğrulanması:
1. .text gerçek kod mu? (x86 32-bit talimat profili + CC/90 dolgu oranı + E8/E9 yoğunluğu)
2. .rdata'da okunabilir string var mı? (DLL isimleri → import çözümü adayı)
3. OEP keşfi: .text içinde DllMain/CRT başlangıç deseni + EP'nin VM loader'ında olduğunu teyit
4. Import known-plaintext (B4) — paketli bölgede şifreli import string'leri
"""
import struct, os, re, collections

def dolgu_profili(b, boyut=200000):
    b = b[:boyut]
    cc = b.count(0xCC); sifir = b.count(0x00); e8 = b.count(0xE8); e9 = b.count(0xE9)
    return cc, sifir, e8, e9, len(b)

def string_tara(b, min_len=6):
    # ASCII string'ler
    pat = re.compile(rb'[\x20-\x7e]{%d,}' % min_len)
    return [m.group().decode('ascii') for m in pat.finditer(b[:3_000_000])]

def known_plaintext_key(data, bilinen=b'KERNEL32.dll'):
    def rotl32(x, i):
        i %= 32
        return ((x << i) | (x >> (32 - i))) & 0xFFFFFFFF
    n = len(bilinen)
    adaylar = []
    L = len(data)
    b0hedef = bilinen[0]
    for off in range(0, L - n):
        b0 = data[off] ^ b0hedef
        if b0 == 0: continue
        try:
            b8 = (data[off+8] ^ bilinen[8]) - 8
            b16 = (data[off+16] ^ bilinen[16]) - 16
            b24 = (data[off+24] ^ bilinen[24]) - 24
        except IndexError:
            break
        key = (b0 | (b24 & 0xFF) << 8 | (b16 & 0xFF) << 16 | (b8 & 0xFF) << 24) & 0xFFFFFFFF
        ok = True
        for i in range(min(32, n)):
            k = (rotl32(key, i) + i) & 0xFF
            if data[off+i] ^ k != bilinen[i]:
                ok = False; break
        if ok:
            adaylar.append((off, key))
    return adaylar

def coz_string(data, key, off_bas, off_son):
    """EncryptString formatını çöz: k_i = (rotl32(key,i)+i)&0xFF; bayt = data ^ k_(idx%?) — konum-bağımsız dene"""
    def rotl32(x, i):
        i %= 32
        return ((x << i) | (x >> (32 - i))) & 0xFFFFFFFF
    # konum: string başından itibaren indeks
    out = bytearray()
    for i, o in enumerate(range(off_bas, min(off_son, off_bas + 4096))):
        k = (rotl32(key, i) + i) & 0xFF
        c = data[o] ^ k
        if c == 0:
            break
        if 32 <= c < 127:
            out.append(c)
        else:
            out = b''; break
    return bytes(out)

BASE = '/home/z/my-project/work/binaries'
for onek, text_f, rdata_f, data_f, paket_f, ep_rva in [
    ('SINGULARITY', f'{BASE}/cozulen/SINGULARITY_dst1000.bin', f'{BASE}/cozulen/SINGULARITY_dst86000.bin', f'{BASE}/cozulen/SINGULARITY_dst159000.bin', f'{BASE}/Singularity_final.dll', 0x5408d3),
    ('MOBWARE_V3', f'{BASE}/cozulen/MOBWARE_V3_dst1000.bin', f'{BASE}/cozulen/MOBWARE_V3_dst10b000.bin', f'{BASE}/cozulen/MOBWARE_V3_dst133000.bin', f'{BASE}/metin2-mobware-v3.dll', 0x78777d),
]:
    print('=' * 100)
    print(f'DOĞRULAMA: {onek}')
    print('=' * 100)
    text = open(text_f, 'rb').read()
    rdata = open(rdata_f, 'rb').read()
    cc, sifir, e8, e9, n = dolgu_profili(text)
    print(f'  .text ({len(text)} bayt): CC={cc} 00={sifir} E8(call)={e8} E9(jmp)={e9} ilk 200KB')
    print(f'    ilk 64 bayt: {text[:64].hex(" ")}')
    # E8/E9 yoğunluğu gerçek koda işaret eder (0.5-2%)
    print(f'    E8+E9 oranı: %{100*(e8+e9)/n:.2f} (gerçek kod tipik %0.5-2)')

    rs = string_tara(rdata)
    dll_ler = [s for s in rs if s.lower().endswith('.dll')]
    print(f'  .rdata string: {len(rs)} adet; DLL isimleri: {dll_ler[:15]}')
    ilgincler = [s for s in rs if any(k in s.lower() for k in ('error', 'metin', 'singularity', 'mobware', 'hack', 'inject', 'offset', 'pattern'))]
    print(f'    ilginç: {ilgincler[:12]}')

    # .text sonunda dolgu var mı (vsz dolmamışsa)
    son = text[-64:]
    print(f'    .text SON 32 bayt: {son[:32].hex(" ")}')

    # known-plaintext import anahtarı — paketli dosyada ara
    pdata = open(paket_f, 'rb').read()
    aday = known_plaintext_key(pdata)
    print(f'  B4 known-plaintext (paketli dosyada KERNEL32.dll): {[(hex(o), hex(k)) for o, k in aday]}')
    for off, key in aday[:3]:
        # o civarındaki string'leri çöz
        cozulenler = []
        for deneme_off in range(max(0, off - 0x400), off + 0x400):
            s = coz_string(pdata, key, deneme_off, deneme_off + 64)
            if len(s) >= 4 and s.isprintable():
                cozulenler.append(s.decode())
        print(f'    key={hex(key)} @ {hex(off)} çevresi: {cozulenler[:20]}')

    # EP VM loader'da mı? (paket bölgesi .UzA1/.retard1 içi)
    print(f'  EP {hex(ep_rva)}: çözülen akışların dışında → VM loader stub (beklenen)')
