#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-5: BİRLEŞİK CRC analizi — v407k (erken 21 bölge) + v407k2 (geç 10 bölge)
= 31/31 zincir-TAM + 161-sonuç yazma haritası → v407_crc_analiz.json (güncelleme).
"""
import json
import zlib

FETCH_EIP = 0x10721d6d
TANIM_EIP = 0x106141f1
poly = 0xEDB88320
T = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ (poly if c & 1 else 0)
    T.append(c)


def bolgeleri_cikar(cf):
    fetch = [r for r in cf if int(r[1], 16) == FETCH_EIP]
    bolgeler, cur = [], None
    for r in fetch:
        insn = int(r[0]); addr = int(r[2], 16); val = int(r[4], 16)
        ecx = int(r[7], 16); edx = int(r[8], 16); edi = int(r[10], 16)
        ebp = int(r[11], 16)
        if cur and cur['son_adr'] + 1 == addr and insn - cur['son_insn'] < 400:
            cur['baytlar'].append(val & 0xff); cur['ecxler'].append(ecx)
            cur['son_adr'], cur['son_insn'] = addr, insn
        else:
            cur = dict(bas_adr=addr, son_adr=addr, bas_insn=insn, son_insn=insn,
                       baytlar=[val & 0xff], ecxler=[ecx], ilk_ecx=ecx,
                       ilk_edx=edx, ilk_edi=edi, ilk_ebp=ebp)
            bolgeler.append(cur)
    return bolgeler


birlesik = []
for tag in ('v407k', 'v407k2'):
    cf = json.load(open(f'/home/z/my-project/work/v385/{tag}_crc_fetch.json'))
    cw = json.load(open(f'/home/z/my-project/work/v385/{tag}_crc_write.json'))
    for b in bolgeleri_cikar(cf):
        c = b['ilk_ecx']; tamam = True
        for i in range(len(b['baytlar'])):
            if i > 0 and b['ecxler'][i] != c:
                tamam = False
                break
            c = (c >> 8) ^ T[(b['baytlar'][i] ^ c) & 0xff]
        saklanan = (~c) & 0xFFFFFFFF
        zlib_es = (zlib.crc32(bytes(b['baytlar']), 0xFFFFFFFF)
                   if b['ilk_ecx'] == 0 else None)
        birlesik.append(dict(
            kosu=tag, bas=f"0x{b['bas_adr']:08x}", son=f"0x{b['son_adr']:08x}",
            n=len(b['baytlar']), ilk_ecx=f"0x{b['ilk_ecx']:08x}",
            ilk_edx=b['ilk_edx'], ilk_edi=f"0x{b['ilk_edi']:08x}",
            ilk_ebp=f"0x{b['ilk_ebp']:08x}",
            bas_insn=b['bas_insn'], son_insn=b['son_insn'],
            zincir=('TAM' if tamam else 'KIRIK'),
            saklanan=f"0x{saklanan:08x}",
            zlib=f"0x{zlib_es:08x}" if zlib_es is not None else None,
            zlib_eslesme=(saklanan == zlib_es if zlib_es is not None else None),
            ilk8_bayt=[hex(x) for x in b['baytlar'][:8]]))
    if tag == 'v407k':
        yazma161 = [dict(insn=int(r[0]), slot=r[2], crc=r[4], eax_son=r[5],
                         ebp=r[11]) for r in cw]

tam_sayi = sum(1 for b in birlesik if b['zincir'] == 'TAM')
zlib_sayi = sum(1 for b in birlesik if b.get('zlib_eslesme'))
zlib_test = sum(1 for b in birlesik if b.get('zlib_eslesme') is not None)
print(f"bölgeler: {len(birlesik)} · zincir TAM: {tam_sayi}/{len(birlesik)} · "
      f"zlib eşleşme: {zlib_sayi}/{zlib_test}")

json.dump(dict(
    aciklama=('V407 birleşik CRC analizi: v407k (erken, fetch-cap 300k) + '
              'v407k2 (geç, LO=109.5M) — 31 bölge zincir doğrulaması + 161-sonuç '
              'yazma haritası (tam liste v407/cikti/v407k_crc_write.json)'),
    bolgeler=birlesik,
    ozet=dict(bolge=len(birlesik), zincir_tam=f"{tam_sayi}/{len(birlesik)}",
              zlib_es=f"{zlib_sayi}/{zlib_test}",
              kayit_bolgesi='[0x106e453e, 0x106f6d89) = 75.852 bayt, CRC=0x06b4bc93',
              yazma_sayisi=len(yazma161)),
    yazma161=[dict(insn=w['insn'], slot=w['slot'], crc=w['crc'],
                   eax_bolge_sonu=w['eax_son']) for w in yazma161]),
    open('/home/z/my-project/download/v407_crc_analiz.json', 'w'),
    ensure_ascii=False, indent=1)
print('yazıldı: v407_crc_analiz.json (birleşik)')
