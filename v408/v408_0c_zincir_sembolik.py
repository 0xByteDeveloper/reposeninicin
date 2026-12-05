#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-0c: SVM okuyucu zincirlerinin JMP-TAKİPLİ sembolik çözümü.

Her okuma EIP'si bir polimorfik zincirin BAŞI. Zincir: okuma → ilerletme →
xor ebx → dönüşümler (rol/ror/add/sub/xor/not/neg/inc/bswap) → ESI'ye devam
yazımı (bağlı-liste). JMP'ler takip edilir, junk (hedef-yazmaç dışına dokunan)
talimatlar atılır, hedef yazmacın SİMGESEL dönüşümü kurulur.

ÇIKTI: her zincir için (kaynak_tür, xor_eip, formül_string, kapalı_form_lambda)
→ v408_1b deşifresinde canlı EBX ile uygulanacak.
"""
import json, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

UP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
data = open(UP, 'rb').read()

pe_off = struct.unpack('<I', data[0x3c:0x40])[0]
nsec = struct.unpack('<H', data[pe_off+6:pe_off+8])[0]
opt_size = struct.unpack('<H', data[pe_off+0x14:pe_off+0x16])[0]
sec0 = pe_off + 0x18 + opt_size
secs = []
for i in range(nsec):
    o = sec0 + i*40
    name = data[o:o+8].rstrip(b'\0').decode('ascii', 'replace')
    vsz, va, rsz, ro = struct.unpack('<IIII', data[o+8:o+24])
    secs.append((name, va, vsz, ro, rsz))


def va2off(va):
    rva = va - BASE
    for name, sva, vsz, ro, rsz in secs:
        if sva <= rva < sva + max(vsz, rsz):
            return ro + (rva - sva)
    return None


md = Cs(CS_ARCH_X86, CS_MODE_32)

okpreg = json.load(open('/home/z/my-project/work/v385/v407k2_oku_pencere_reg.json'))
kayit = [r for r in okpreg if r[1] != '0x10721d6d']
eip_sira = []
for r in kayit:
    if r[1] not in eip_sira:
        eip_sira.append(r[1])

# Hedef yazmaçları tanımla: dword zinciri ECX, bayt zinciri AL
REG32 = {'eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp'}
REG8_AL = {'al'}
REG16 = {'ax', 'cx', 'dx', 'bx', 'sp', 'bp', 'si', 'di'}


def zincir_coz(bas_eip, maks_adim=90):
    """JMP-takipli zincir yürüyüşü. Döndürür: (talimatlar, sembolik_donusum).
    Sembolik: X = okunan değer; dönüşüm listesi [(op, arg), ...]
    op ∈ {'xor_ebx','ror','rol','add','sub','xor','not','neg','inc','dec',
          'bswap','shr','shl','xchg'} — hepsi hedef yazmaçta."""
    talimatlar = []
    islemler = []
    eip = bas_eip
    hedef = None          # 'ecx' veya 'al'
    gorulen = set()
    adim = 0
    while adim < maks_adim:
        adim += 1
        if eip in gorulen:
            break
        gorulen.add(eip)
        off = va2off(eip)
        if off is None:
            break
        try:
            insn = next(md.disasm(data[off:off+16], eip))
        except StopIteration:
            break
        m, o = insn.mnemonic, insn.op_str
        talimatlar.append((insn.address, m, o))
        # --- zincir sonu koşulları ---
        if m in ('ret', 'retf', 'call') or m.startswith('j'):
            if m in ('jmp', 'call') and '0x' in o and not o.startswith('dword'):
                try:
                    eip = int(o, 16)
                    continue
                except ValueError:
                    break
            if m == 'call':
                break
            break
        # doğrusal ilerleme (jmp değilse sonraki talimat)
        eip = insn.address + insn.size
        # --- hedef yazmaç tespiti (ilk okuma talimatından) ---
        if m == 'mov' and o.replace(' ', '') in ('ecx,dwordptr[edi]', 'edx,dwordptr[edi]',
                                                 'eax,dwordptr[edi]', 'esi,dwordptr[edi]'):
            hedef = o.split(',')[0].strip()
            islemler.append(('okuma', 4))
            continue
        if m == 'movzx' and o.replace(' ', '').endswith(',byteptr[edi]'):
            hedef = o.split(',')[0].strip()
            islemler.append(('okuma', 1))
            continue
        if m == 'mov' and o.replace(' ', '').endswith(',byteptr[edi]'):
            hedef = o.split(',')[0].strip()
            islemler.append(('okuma', 1))
            continue
        if hedef is None:
            continue    # hedef belirlenmeden junk
        # --- EDI ilerletme ---
        if m in ('add', 'lea') and 'edi' in o.split(',')[0]:
            islemler.append(('ilerle', 4 if (m == 'add' and '4' in o) or '4]' in o or 'edi + 4]' in o else 1))
            continue
        # --- hedef yazmaç dönüşümleri ---
        parca = [p.strip() for p in o.split(',')]
        bl_ailesi = ('bl', 'bx', 'ebx')
        hedef_uygun = (parca[0] == hedef or
                       (hedef in ('al', 'ax', 'eax') and parca[0] in ('al', 'ax', 'eax')) or
                       (hedef in ('ecx', 'cx', 'cl') and parca[0] in ('ecx', 'cx', 'cl')) or
                       (hedef in ('edx', 'dx', 'dl') and parca[0] in ('edx', 'dx', 'dl')))
        if len(parca) == 1 and hedef_uygun and m in ('not', 'neg', 'inc', 'dec', 'bswap'):
            islemler.append((m, None)); continue
        def sayi(src):
            """'0x..' veya düz desimal → int; değilse None"""
            try:
                return int(src, 0)
            except ValueError:
                return None

        if len(parca) == 2 and hedef_uygun:
            src = parca[1]
            n = sayi(src)
            if m == 'xor' and src in bl_ailesi:
                islemler.append(('xor_ebx', None)); continue
            if m in ('ror', 'rol', 'shr', 'shl') and n is not None:
                islemler.append((m, n & 31)); continue
            if m == 'add' and n is not None:
                islemler.append(('add', n)); continue
            if m == 'sub' and n is not None:
                islemler.append(('sub', n)); continue
            if m == 'xor' and n is not None:
                islemler.append(('xor', n)); continue
            if m in ('not', 'neg', 'inc', 'dec', 'bswap'):
                islemler.append((m, None)); continue
        # anahtar güncellemesi / ESI ilerletmesi / bayt tüketicisi / zincir sonu
        if m == 'xor' and o.replace(' ', '') in ('ebx,ecx', 'ebx,edx', 'ebx,eax',
                                                  'ebx,esi', 'ebx,al', 'bl,al', 'bl,ecx',
                                                  'bl,dl', 'bl,ah'):
            islemler.append(('anahtar_guncelle', o)); continue
        if m == 'add' and o.replace(' ', '') in ('esi,ecx', 'esi,edx', 'esi,eax',
                                                 'edi,ecx', 'edi,edx', 'edi,eax',
                                                 'esi,al'):
            islemler.append(('esi_ilerlet', o)); continue
        if m == 'mov' and o.replace(' ', '').startswith('dwordptr[esp'):
            islemler.append(('vm_yazin', o)); continue
        if m == 'mov' and o.replace(' ', '').startswith(('dwordptr[ebp', 'byteptr[ebp', 'dwordptr[esi', 'dwordptr[edi')):
            islemler.append(('vm_yazin', o)); continue
        if m == 'jmp' and o.strip() == 'esi':
            islemler.append(('jmp_esi', None))
            break
        # ESI yazımı = zincir sonu (devam noktası)
        if m == 'mov' and o.startswith('esi,'):
            islemler.append(('esi_yazim', o))
            break
        if m == 'mov' and o.startswith('ebp'):
            break
    return talimatlar, islemler, hedef


def kapali_form(islemler, ebx):
    """İşlem listesini uygula → deşifre fonksiyonu (offline, verilen ebx ile)."""
    def ror(x, n):
        return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF
    def rol(x, n):
        return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF
    x = None
    for op, arg in islemler:
        if op == 'okuma':
            x = 'X'    # sembol
    return x


print("=== 77 ZİNCİRİN SEMBOLİK DÖNÜŞÜMÜ ===")
ozet = []
for eip_s in eip_sira:
    eip = int(eip_s, 16)
    t, i, h = zincir_coz(eip)
    tur = 'dword' if (i and i[0] == ('okuma', 4)) else ('bayt' if (i and i[0] == ('okuma', 1)) else '?')
    form = ' → '.join(f"{op}{(' ' + hex(arg)) if arg is not None and isinstance(arg, int) and op not in ('okuma', 'ilerle') else (' ' + str(arg)) if arg is not None and not isinstance(arg, int) else ''}"
                      for op, arg in i)
    ozet.append({'eip': eip_s, 'tur': tur, 'islemler': i, 'talimat_sayisi': len(t)})
    print(f"{eip_s} [{tur:5s}] {form[:130]}")

# dağılım
from collections import Counter
print("\nTür dağılımı:", Counter(o['tur'] for o in ozet))
json.dump(ozet, open('/home/z/my-project/work/v385/v408_zincir_sembolik.json', 'w'), indent=1)
print("→ work/v385/v408_zincir_sembolik.json")
