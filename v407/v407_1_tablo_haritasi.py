#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-1 (Görev 1): TABLOLU MİMARİNİN TAM HARİTASI — MOB + SING.

V406 bulgusu: `mov esi,[esi*4+imm32]` (8b 34 b5) deseni → 101 site × 101 farklı
256-girişli tablo. V407-0a kalibrasyon: tablo değerleri ADRES DEĞİL (hizalı 64/256,
imajda 1/256) ve lookup sonrası jmp SABİT hedefe → V406'nın "dispatch" okuması
REVİZYON GEREKTİRİR.

V407-0c bulgusu (iz3): lookup tüketicisi = `shr ecx,8; xor ecx,esi; inc eax;
xor ecx,0x23824eda; dec edx; jmp ...; jne <fetch>` — TABLO-SÜRÜKLÜ HASH DÖNGÜSÜ:
    yeni_anahtar = (anahtar >> 8) ^ S[bayt ^ (anahtar & 0xff)] ^ SABİT
ve SABİT = 0x23824eda = TABLO[0] (!!) — S[0]-KANUNU hipotezi.

YÖNTEM (öngörü-kanıt):
  Ö1: Desen-ailesi (tüm 8 hedef × 7 indeks kodlaması) V406'nın tek kodlamasından
      ÇOK daha fazla ham eşleşme bulur; tüketici-imzalı (hash/switch) olanlar azdır.
  Ö2: Tüm gerçek sitelerde tüketici inline sabiti = TABLO[0] (S[0]-kanunu).
  Ö3: Anahtar-yazmaç dağılımı ECX ağırlıklı ama EDX/EBX varyantları da var.
  Ö4: Tablolar birbirinden BAĞIMSIZ rastgele (çapraz-ilinti: XOR-delta yok,
      permütasyon yok) — "anahtar-mutasyon S-kutuları".
"""
import json
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

CIKTI = '/home/z/my-project/download/v407_tablo_haritasi.json'
YOLLAR = [
    ('MOB', '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'),
    ('SING', '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'),
]
md = Cs(CS_ARCH_X86, CS_MODE_32)

# SIB (scale=4, base=disp32): 0x85+idx*8, index != ESP
SIB_IDX = {0x85: 'eax', 0x8d: 'ecx', 0x95: 'edx', 0x9d: 'ebx',
           0xad: 'ebp', 0xb5: 'esi', 0xbd: 'edi'}
# ModRM: mod=00, rm=100 (SIB), reg=hedef → 0x04 + dst*8
MODRM_DST = {0x04: 'eax', 0x0c: 'ecx', 0x14: 'edx', 0x1c: 'ebx',
             0x24: 'esp', 0x2c: 'ebp', 0x34: 'esi', 0x3c: 'edi'}


def pe_yukle(yol):
    pe = pefile.PE(yol)
    base = pe.OPTIONAL_HEADER.ImageBase
    sec = [(base + s.VirtualAddress, s.Misc_VirtualSize,
            s.Name.decode(errors='replace').rstrip('\x00'),
            s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
    veri = pe.__data__
    return base, sec, veri


def va2off(va, sec):
    for (b, vs, ad, ptr, rsz) in sec:
        if b <= va < b + max(vs, rsz):
            o = ptr + (va - b)
            if o < ptr + rsz:
                return o
    return None


def disasm_bolge(veri, sec, va, n):
    o = va2off(va, sec)
    if o is None:
        return []
    return list(md.disasm(veri[o:o + n], va))


def hizali_disasm(veri, sec, son_va, geri, ileri):
    """son_va'da BİTEN bir talimat akışı bul: geriye k kadar başlangıç dene.
    (Talimat akışı [bas..son) aralığını kapsıyorsa ve son talimat son_va'da
    başlıyorsa geçerli say.)"""
    adaylar = []
    for bas in range(son_va - geri, son_va):
        ins = disasm_bolge(veri, sec, bas, son_va - bas + ileri)
        if not ins:
            continue
        # son_va'da başlayan talimat var mı ve bas..son_va kesintisiz mi?
        idx = None
        for j, x in enumerate(ins):
            if x.address == son_va:
                idx = j
                break
        if idx is None:
            continue
        # kesintisizlik: talimatlar bas'tan son_va'ya kadar sıralı ve bitişik
        # (idx. talimat = son_va'daki lookup; ÖNCEKİLER [bas, son_va)'yı doldurmalı)
        ok = True
        beklenen = bas
        for x in ins[:idx]:
            if x.address != beklenen:
                ok = False
                break
            beklenen += x.size
        if ok and beklenen == son_va:
            adaylar.append(ins[:idx + 1])
    return adaylar


def analiz(dll_adi, yol):
    base, sec, veri = pe_yukle(yol)
    img_lo, img_hi = base, base + pe_boyut(yol)
    sayilar = dict(ham=0, tablo_ok=0, sinifli=0)
    siteler = []

    # ---- 1) desen-ailesi taraması ----
    n = len(veri)
    ham = []
    for dosya_off in range(0x400, n - 7):
        if veri[dosya_off] != 0x8b:
            continue
        m = veri[dosya_off + 1]
        if m not in MODRM_DST:
            continue
        sib = veri[dosya_off + 2]
        if sib not in SIB_IDX:
            continue
        tbl = struct.unpack_from('<I', veri, dosya_off + 3)[0]
        if not (base <= tbl < img_hi):
            continue
        tbl_off = va2off(tbl, sec)
        if tbl_off is None or tbl_off + 1024 > n:
            continue
        va = None
        for (b, vs, ad, ptr, rsz) in sec:
            if ptr <= dosya_off < ptr + rsz:
                va = b + (dosya_off - ptr)
                bolum = ad
                break
        if va is None:
            continue
        ham.append((va, bolum, MODRM_DST[m], SIB_IDX[sib], tbl, tbl_off))
    sayilar['ham'] = len(ham)

    # ---- 2) her ham eşleşme için sınıflandırma ----
    for (va, bolum, dst, idx, tbl, tbl_off) in ham:
        tablo = struct.unpack_from('<256I', veri, tbl_off)
        uniq = len(set(tablo))
        # fetch + xor + and imzası: lookup'tan geriye hizalı akış ara
        fetch = anahtar_yazmac = maske = None
        for akis in hizali_disasm(veri, sec, va, 40, 8):
            son = akis[-1]
            txt = [f"{x.mnemonic} {x.op_str}" for x in akis]
            # movzx r32, byte [mem]  →  fetch (VERI)
            for x in akis:
                if x.mnemonic == 'movzx' and ('byte ptr' in x.op_str):
                    fetch = x.address
                    hedef_reg = x.op_str.split(',')[0].strip()
                    # xor hedef, KEYREG
                    for y in akis:
                        if y.mnemonic == 'xor' and y.op_str.startswith(hedef_reg + ','):
                            anahtar_yazmac = y.op_str.split(',')[1].strip()
                    # and hedef, 0xff
                    for y in akis:
                        if y.mnemonic == 'and' and y.op_str == f"{hedef_reg}, 0xff":
                            maske = y.address
                    break
            if fetch:
                break
        # tüketici: lookup'tan ileriye — xor KEY,imm / shr KEY,8 / jmp
        tuketici_va = tuketici_sabit = None
        tip = 'diger'
        sonraki = []
        try:
            insler = disasm_bolge(veri, sec, va + 7, 40)
        except Exception:
            insler = []
        # chunk sınırına kadar (ilk jmp'de dur)
        for x in insler:
            sonraki.append(f"{x.mnemonic} {x.op_str}")
            if x.mnemonic == 'jmp' and x.op_str.startswith('0x'):
                tuketici_va = x.address
                hedef = int(x.op_str, 16)
                # tüketicinin kendisini çözümle
                tins = disasm_bolge(veri, sec, hedef, 32)
                for t in tins:
                    if t.mnemonic == 'xor' and ', 0x' in t.op_str:
                        tuketici_sabit = int(t.op_str.split(', ')[1], 16)
                    if t.mnemonic == 'jmp' and t.op_str.startswith('0x'):
                        break
                break
            if x.mnemonic in ('ret', 'retf', 'call'):
                break
        # sınıflama
        if fetch and anahtar_yazmac and tuketici_va:
            # tüketicide shr KEY,8 + xor KEY,dst imzası → hash döngüsü
            hedef = None
            for x in insler:
                if x.mnemonic == 'jmp' and x.op_str.startswith('0x'):
                    hedef = int(x.op_str, 16)
                    break
            if hedef:
                tins = disasm_bolge(veri, sec, hedef, 40)
                imza = [f"{t.mnemonic} {t.op_str}" for t in tins]
                shr8 = any(t.mnemonic == 'shr' and t.op_str == f"{anahtar_yazmac}, 8"
                           for t in tins)
                xor_dst = any(t.mnemonic == 'xor' and t.op_str.startswith(
                    f"{anahtar_yazmac}, {dst}") for t in tins)
                if shr8 and xor_dst:
                    tip = 'hash-dongusu'
        elif not fetch and tuketici_va is None and len(sonraki) > 0:
            # jmp REG (switch-jump) taraması
            for x in insler[:3]:
                if x.mnemonic == 'jmp' and x.op_str in ('eax', 'ecx', 'edx', 'ebx',
                                                        'esi', 'edi', 'ebp'):
                    tip = 'switch-jmp'
        siteler.append(dict(
            va=f"0x{va:08x}", bolum=bolum, hedef_yazmac=dst, indeks=idx,
            tablo=f"0x{tbl:08x}", tablo_uniq=uniq,
            fetch=(f"0x{fetch:08x}" if fetch else None),
            anahtar=(anahtar_yazmac if anahtar_yazmac in
                     ('eax', 'ecx', 'edx', 'ebx', 'esi', 'edi', 'ebp') else None),
            maske=(f"0x{maske:08x}" if maske else None),
            tuketici=(f"0x{tuketici_va:08x}" if tuketici_va else None),
            tuketici_sabit=(f"0x{tuketici_sabit:08x}" if tuketici_sabit is not None
                            else None),
            s0_kanunu=(tuketici_sabit == tablo[0] if tuketici_sabit is not None
                       else None),
            tip=tip,
            tablo_ilk=[hex(v) for v in tablo[:4]],
            tablo_son=[hex(v) for v in tablo[-2:]],
        ))
        if uniq == 256:
            sayilar['tablo_ok'] += 1
        if tip != 'diger':
            sayilar['sinifli'] += 1
    return siteler, sayilar, sec, veri


def pe_boyut(yol):
    pe = pefile.PE(yol)
    return pe.OPTIONAL_HEADER.SizeOfImage


SONUC = {}
for ad, yol in YOLLAR:
    siteler, sayilar, sec, veri = analiz(ad, yol)
    gercek = [s for s in siteler if s['tip'] != 'diger']
    print(f"\n===== {ad}: ham={sayilar['ham']} tablo-uniq-256={sayilar['tablo_ok']} "
          f"sınıflı={sayilar['sinifli']} =====")
    from collections import Counter
    print("  tipler:", dict(Counter(s['tip'] for s in siteler)))
    print("  anahtar yazmaçlar (sınıflı):",
          dict(Counter(s['anahtar'] for s in gercek if s['anahtar'])))
    s0 = [s for s in gercek if s['s0_kanunu'] is not None]
    print(f"  S[0]-kanunu testi: {sum(1 for s in s0 if s['s0_kanunu'])}/{len(s0)} "
          f"doğru (tüketici sabiti == tablo[0])")
    # 3 bilinen tablo doğrulaması (MOB)
    if ad == 'MOB':
        for tbl in ('0x10780a9c', '0x10b46d28', '0x1075d7e0'):
            k = [s for s in siteler if s['tablo'] == tbl]
            print(f"  bilinen {tbl}: {len(k)} site"
                  + (f" → anahtar={k[0]['anahtar']} tip={k[0]['tip']} "
                     f"S0={k[0]['s0_kanunu']}" if k else ' BULUNAMADI'))
    SONUC[ad] = dict(siteler=siteler, sayilar=sayilar)

json.dump(SONUC, open(CIKTI, 'w'), ensure_ascii=False, indent=1)
print(f"\nyazıldı: {CIKTI}")
