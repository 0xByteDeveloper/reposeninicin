"""ortak — test fikstür yardımcıları: sentetik PE üretimi."""
import lzma
import os
import struct
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(KOK, 'work', 'binaries')
FILTRE = [{'id': lzma.FILTER_LZMA1, 'dict_size': 1 << 24,
           'lc': 3, 'lp': 0, 'pb': 2}]
LZMA_PROPS = b'\x5d\x00\x00\x00\x01'


def lzma_sikistir(icerik):
    """Aile formatında raw LZMA1 akışı üret (end-marker'lı)."""
    return lzma.compress(icerik, format=lzma.FORMAT_RAW, filters=FILTRE)


def pe_uret(bolumler, ep_rva, dll=True, dosya_uzunlugu=None):
    """Sentetik PE32 üret.

    bolumler: [{'ad', 'vsz', 'va', 'rsz', 'icerik'}] — rsz>0 ise içerik yazılır;
    rsz==0 ise sanal bölüm (packed benzeri). ep_rva: AddressOfEntryPoint.
    """
    n = len(bolumler)
    opt_boyut = 224
    bt = 0x80 + 24 + opt_boyut
    ham = (bt + n * 40 + 0x1FF) // 0x200 * 0x200
    # ham yerleşim
    ham_ofsetler = []
    for b in bolumler:
        ham_ofsetler.append(ham if b['rsz'] > 0 else 0)
        if b['rsz'] > 0:
            ham += (b['rsz'] + 0x1FF) // 0x200 * 0x200
    buf = bytearray(ham)
    # DOS
    buf[0:2] = b'MZ'
    struct.pack_into('<I', buf, 0x3c, 0x80)
    # PE imza + COFF
    buf[0x80:0x84] = b'PE\0\0'
    struct.pack_into('<H', buf, 0x84, 0x14c)            # makine i386
    struct.pack_into('<H', buf, 0x86, n)
    struct.pack_into('<H', buf, 0x80 + 20, opt_boyut)   # SizeOfOptionalHeader
    struct.pack_into('<H', buf, 0x80 + 22, 0x2000 if dll else 0x0002)
    # opt başlık
    opt = 0x98
    struct.pack_into('<H', buf, opt, 0x10b)
    struct.pack_into('<I', buf, opt + 16, ep_rva)
    struct.pack_into('<I', buf, opt + 28, 0x10000000)   # taban
    struct.pack_into('<I', buf, opt + 32, 0x1000)       # bölüm hizası
    struct.pack_into('<I', buf, opt + 36, 0x200)        # dosya hizası
    struct.pack_into('<H', buf, opt + 92, 16)           # alt sistem
    # bölüm tablosu
    for i, b in enumerate(bolumler):
        o = bt + i * 40
        buf[o:o + 8] = b['ad'].encode().ljust(8, b'\0')
        struct.pack_into('<III', buf, o + 8, b['vsz'], b['va'], b['rsz'])
        struct.pack_into('<I', buf, o + 20, ham_ofsetler[i])
        struct.pack_into('<I', buf, o + 36, 0x60000020)  # kod+yaz+oku
    # içerikler
    for i, b in enumerate(bolumler):
        if b['rsz'] > 0:
            buf[ham_ofsetler[i]:ham_ofsetler[i] + len(b['icerik'])] = \
                b['icerik']
    return bytes(buf)


def temiz_pe():
    """3 gerçek bölümlü, props içermeyen temiz DLL."""
    return pe_uret([
        {'ad': '.text', 'vsz': 0x1000, 'va': 0x1000, 'rsz': 0x200,
         'icerik': b'\x55\x8b\xec' + b'\x90' * 0x1fd},
        {'ad': '.rdata', 'vsz': 0x800, 'va': 0x2000, 'rsz': 0x200,
         'icerik': b'sentetik temiz dll\0' + b'\x00' * 0x1ec},
        {'ad': '.data', 'vsz': 0x400, 'va': 0x3000, 'rsz': 0x200,
         'icerik': b'\x00' * 0x200},
    ], ep_rva=0x1000)


def paketli_pe_uret(bolum_icerikleri, tablo_ekstra=b''):
    """Packed-benzeri sentetik DLL üret (5-adım reçetenin hedef biçimi).

    bolum_icerikleri: {'ad','vsz','va','icerik'} — rsz=0 olacak bölümler.
    .vmp1 bölümü: props + PACKER_INFO + LZMA akışları + tablo_ekstra içerir.
    Dönüş: (pe_baytları, props_rva, tablo_konumu_ham, akis_srcleri)
    """
    # akışları sıkıştır
    akislar = {}
    for ad, blg in bolum_icerikleri.items():
        akislar[ad] = lzma_sikistir(blg['icerik'])

    # .vmp1 ham içerik düzeni: [dolgu][props][akış1][akış2]...[tablo][ekstra]
    parca = bytearray()
    parca += b'\x00' * 0x40
    props_ham_yerel = len(parca)
    parca += LZMA_PROPS
    akis_ham_yerel = {}
    for ad, akis in akislar.items():
        akis_ham_yerel[ad] = len(parca)
        parca += akis
    tablo_yerel = len(parca)

    # bölüm VA'ları: sanal bölümler + .vmp1
    va = 0x1000
    bolumler = []
    for ad, blg in bolum_icerikleri.items():
        bolumler.append({'ad': blg['ad'], 'vsz': blg['vsz'], 'va': va,
                         'rsz': 0, 'icerik': b''})
        va += (blg['vsz'] + 0xFFF) // 0x1000 * 0x1000
    vmp1_va = va
    vmp1_vs = 0x40000
    vmp1_rsz = (len(parca) + 0x1FF) // 0x200 * 0x200

    # RVA hesapları: .vmp1 içinde yerel ofset → RVA = va + yerel_ofset
    n = len(bolumler) + 1
    bt = 0x80 + 24 + 224
    vmp1_ham = (bt + n * 40 + 0x1FF) // 0x200 * 0x200
    props_rva = vmp1_va + props_ham_yerel
    tablo = bytearray()
    tablo += struct.pack('<II', props_rva, 5)
    akis_srcleri = {}
    for ad, blg in bolum_icerikleri.items():
        src_rva = vmp1_va + akis_ham_yerel[ad]
        akis_srcleri[ad] = src_rva
        tablo += struct.pack('<II', src_rva, blg['va'])
    parca += tablo + tablo_ekstra
    vmp1_rsz = (len(parca) + 0x1FF) // 0x200 * 0x200
    # S3 için vm akış bölümü >= 0x100000 olmalı (gerçek VM bölümleri devdir)
    vmp1_rsz = max(vmp1_rsz, 0x100400)
    parca += b'\x00' * (vmp1_rsz - len(parca))

    ep_rva = vmp1_va + 0x80                      # EP .vmp1 içinde (S3)
    pe = pe_uret(bolumler + [{'ad': '.vmp1', 'vsz': vmp1_vs, 'va': vmp1_va,
                              'rsz': vmp1_rsz, 'icerik': bytes(parca)}],
                 ep_rva=ep_rva, dll=True)
    return pe, props_rva, vmp1_ham + tablo_yerel, akis_srcleri, vmp1_ham
