#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v364b_mutasyon_birebir.py — Sıralı akış takibiyle mutasyon gövdesinden 42 satırın
birebir çıkarımı + dal hedefi doğrulaması + junk sınıflandırması.
Y13 yönteminin tam uygulaması: imza = (opkod, RIP-göreli hedefin ÇÖZÜLMÜŞ adresi) + eşdeğerler.
"""
import struct, os
from capstone import *
from capstone.x86 import *

# Referans 42 satır: (ref_ofset, metin, opkod-başı veya None, RIP-hedef sembolü veya None)
R = [
    (0x00, "push rsi",                     "push", "rsi", None),
    (0x01, "push rdi",                     "push", "rdi", None),
    (0x02, "sub rsp, 0x28",                "sub",  "rsp, 0x28", None),
    (0x06, "mov eax, ecx",                 "mov",  "eax, ecx", None),
    (0x08, "dec eax",                      "dec",  "eax", None),
    (0x0A, "xor ecx, ecx",                 "xor",  "ecx, ecx", None),   # esdeger: sub ecx,ecx
    (0x0C, "mov edi, 0",                   "mov",  "edi, 0", None),
    (0x11, "cmp eax, 3",                   "cmp",  "eax, 3", None),
    (0x14, "ja $+2C",                      "ja",   None, None),         # hedef: ref+2C talimati
    (0x16, "mov eax, eax",                 "mov",  "eax, eax", None),
    (0x18, "lea rcx, [dx]",                "lea",  None, 0x140003230),
    (0x1F, "mov ecx, [rcx+rax*4]",         "mov",  "ecx, dword ptr [rcx + rax*4]", None),
    (0x22, "lea rdx, [dy]",                "lea",  None, 0x140003240),
    (0x29, "mov edi, [rdx+rax*4]",         "mov",  "edi, dword ptr [rdx + rax*4]", None),
    (0x2C, "add ecx, [g_px]",              "add",  None, 0x140004008),
    (0x32, "add edi, [g_py]",              "add",  None, 0x14000400C),
    (0x38, "mov edx, 0xF",                 "mov",  "edx, 0xf", None),
    (0x3D, "call WrapPos",                 "call", None, 0x140001470),
    (0x42, "mov esi, eax",                 "mov",  "esi, eax", None),
    (0x44, "mov ecx, edi",                 "mov",  "ecx, edi", None),
    (0x46, "mov edx, 0xB",                 "mov",  "edx, 0xb", None),
    (0x4B, "call WrapPos",                 "call", None, 0x140001470),
    (0x50, "movsxd rdx, eax",              "movsxd", "rdx, eax", None),
    (0x53, "shl rdx, 4",                   "shl",  "rdx, 4", None),
    (0x57, "lea rcx, [g_maze]",            "lea",  None, 0x140004010),
    (0x5E, "add rcx, rdx",                 "add",  "rcx, rdx", None),   # esdeger: lea rcx,[rcx+rdx]
    (0x61, "movsxd rdx, esi",              "movsxd", "rdx, esi", None),
    (0x64, "movzx r8d, byte [rdx+rcx]",    "movzx", "r8d, byte ptr [rdx + rcx]", None),
    (0x69, "cmp r8b, 0x23",                "cmp",  "r8b, 0x23", None),
    (0x6D, "je $+92",                      "je",   None, None),         # hedef: ref+92
    (0x6F, "mov [g_px], esi",              "mov",  None, 0x140004008),
    (0x75, "mov [g_py], eax",              "mov",  None, 0x14000400C),
    (0x7B, "cmp r8b, 0x2E",                "cmp",  "r8b, 0x2e", None),
    (0x7F, "jne $+92",                     "jne",  None, None),         # hedef: ref+92
    (0x81, "add dword [g_score], 0xA",     "add",  None, 0x140004140),
    (0x88, "mov byte [rcx+rdx], 0x20",     "mov",  "byte ptr [rcx + rdx], 0x20", None),
    (0x8C, "dec dword [g_dots]",           "dec",  None, 0x140004144),
    (0x92, "xor eax, eax",                 "xor",  "eax, eax", None),   # esdeger: sub eax,eax
    (0x94, "add rsp, 0x28",                "add",  "rsp, 0x28", None),
    (0x98, "pop rdi",                      "pop",  "rdi", None),
    (0x99, "pop rsi",                      "pop",  "rsi", None),
    (0x9A, "ret",                          "ret",  "", None),
]
ESDEGERLER = {
    "xor ecx, ecx": {"xor ecx, ecx", "sub ecx, ecx"},
    "xor eax, eax": {"xor eax, eax", "sub eax, eax"},
    "add rcx, rdx": {"add rcx, rdx", "lea rcx, [rcx + rdx]"},
}

def pe_yukle(dosya):
    data = open(dosya, 'rb').read()
    e = struct.unpack_from('<I', data, 0x3C)[0]
    machine, nsec, _, _, _, opt_size, _ = struct.unpack_from('<HHIIIHH', data, e+4)
    opt = e + 24
    image_base = struct.unpack_from('<Q', data, opt+24)[0]
    secs = []
    for i in range(nsec):
        so = opt + opt_size + i*40
        ad = data[so:so+8].rstrip(b'\0').decode('ascii','replace')
        vsz, va, rsz, ra = struct.unpack_from('<IIII', data, so+8)
        secs.append((ad, vsz, va, rsz, ra))
    return data, image_base, secs

def govde_ve_dokum(dosya):
    data, ib, secs = pe_yukle(dosya)
    giris = None
    for ad, vsz, va, rsz, ra in secs:
        if va <= 0x14C0 < va + max(vsz, rsz):
            giris = data[ra + (0x14C0-va): ra + (0x14C0-va) + 5]
    rel = struct.unpack_from('<i', giris, 1)[0]
    hedef_rva = 0x14C0 + 5 + rel
    for ad, vsz, va, rsz, ra in secs:
        if va <= hedef_rva < va + max(vsz, rsz):
            d = hedef_rva - va
            govde = data[ra+d:ra+rsz]
            return govde, hedef_rva, ib
    return None, hedef_rva, ib

def dogrusal_dokum(govde, govde_rva, ib, max_insn=400):
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    out, off = [], 0
    while off < len(govde) and len(out) < max_insn:
        try:
            insn = next(md.disasm(govde[off:off+15], ib + govde_rva + off, 1))
            out.append(insn)
            off += insn.size
        except StopIteration:
            break  # mutasyon gövdesi dogrusal — cozulemeyen bayt = son
    return out

def rip_hedef(insn):
    for op in insn.operands:
        if op.type == CS_OP_MEM and op.mem.base == X86_REG_RIP:
            return insn.address + insn.size + op.mem.disp
    if insn.group(CS_GRP_JUMP) or insn.group(CS_GRP_CALL):
        for op in insn.operands:
            if op.type == CS_OP_IMM:
                return op.imm
    return None

def birebir(dosya, etiket):
    govde, govde_rva, ib = govde_ve_dokum(dosya)
    dokum = dogrusal_dokum(govde, govde_rva, ib)
    print(f"\n{'='*100}")
    print(f"{etiket}: {os.path.basename(dosya)}")
    print(f"  govde RVA {hex(govde_rva)} | dogrusal talimat: {len(dokum)} | govde bayt: {len(govde)}")
    print(f"{'='*100}")
    # her referans icin dokumde SIRALI ara
    eslesme, i_dokum = [], 0
    for ref_off, ref_metin, mnem, opstr, sem in R:
        bulundu = None
        j = i_dokum
        while j < len(dokum):
            insn = dokum[j]
            tam = f"{insn.mnemonic} {insn.op_str}".strip()
            # 1) mnemonik + operand eslesmesi
            ok = False
            if insn.mnemonic == mnem:
                if opstr is not None:
                    ok = (insn.op_str == opstr)
                elif sem is not None:
                    ht = rip_hedef(insn)
                    ok = (ht == sem)
                else:
                    ok = True
            # 2) esdeger formlari
            if not ok and ref_metin in ESDEGERLER:
                for es in ESDEGERLER[ref_metin]:
                    mn2, _, op2 = es.partition(' ')
                    if insn.mnemonic == mn2 and (insn.op_str == op2 or es == tam):
                        ok = True; break
            # 3) opkodsuz esdegerler (mov eax,eax vs) zaten opstr ile
            if ok:
                bulundu = (j, insn); i_dokum = j + 1; break
            j += 1
        eslesme.append((ref_off, ref_metin, bulundu))
    # dal hedefi dogrulamasi: ja/je/jne hedefleri ref+2C ve ref+92 talimatlarina dusmeli
    konum = {ref_off: (b[0] if b else None) for ref_off, _, b in eslesme}
    dal_raporu = []
    for ref_off, ref_metin, b in eslesme:
        if b and ref_metin.startswith(('ja', 'je', 'jne')):
            ht = rip_hedef(b[1])
            hedef_ref = 0x2C if ref_metin.startswith('ja') else 0x92
            hedef_index = konum.get(hedef_ref)
            hedef_va = (dokum[hedef_index].address if hedef_index is not None and hedef_index < len(dokum) else None)
            dogru = (ht == hedef_va)
            dal_raporu.append((ref_off, ref_metin, hex(ht) if ht else None, hex(hedef_va) if hedef_va else None, dogru))
    # rapor
    eslesen = sum(1 for _, _, b in eslesme if b)
    print(f"\n  BIREBIR SONUC: {eslesen}/{len(R)} talimat")
    print(f"  {'REF':>5s} {'REFERANS':34s} {'GOVDEDE':>10s} {'VA':>12s}  GOVDE TALIMATI")
    for ref_off, ref_metin, b in eslesme:
        if b:
            j, insn = b
            print(f"  +{ref_off:02X}  {ref_metin:34s} govde[{j:3d}] {hex(insn.address):>12s}  {insn.mnemonic} {insn.op_str}")
        else:
            print(f"  +{ref_off:02X}  {ref_metin:34s} {'BULUNAMADI':>10s}")
    print(f"\n  DAL HEDEFI DOGRULAMASI:")
    for ref_off, metin, ht, hedef, dogru in dal_raporu:
        print(f"    +{ref_off:02X} {metin:10s} -> {ht} (beklenen {hedef}) {'DOGRU' if dogru else 'FARK!'}")
    # junk siniflandirmasi
    kullanilan = {b[0] for _, _, b in eslesme if b}
    junk = [(j, insn) for j, insn in enumerate(dokum) if j not in kullanilan]
    sinif = {"olumlu-isim": 0}
    detay = []
    for j, insn in junk:
        t = f"{insn.mnemonic} {insn.op_str}"
        if insn.mnemonic == 'jmp' and insn.op_str.startswith('0x'):
            k = "akış-jmp"
        elif insn.mnemonic in ('clc','stc','cmc','cdq','sahf','nop','cwde','cwd'):
            k = "ölü-bayrak"
        else:
            k = "ölü-yazmaç/genel"
        detay.append((j, t, k))
    print(f"\n  JUNK: {len(junk)} talimat ({100*len(junk)/max(1,len(dokum)):.0f}%)")
    for j, t, k in detay[:40]:
        print(f"    [{k:18s}] {t}")
    if len(detay) > 40: print(f"    ... +{len(detay)-40} daha")
    return eslesen

if __name__ == '__main__':
    base = '/home/z/my-project/work/binaries/derlenen'
    n1 = birebir(f'{base}/VMProtect3.9.4/test641.MovePlayer_Mutation.vmp.exe', 'ORJ 3.9.4 MUTASYON')
    n2 = birebir(f'{base}/v341_3.5.1_yukselt_3.9.4e/test641.MovePlayer_Mutation.vmp.exe', 'V341 MUTASYON')
    print(f"\n#### OZET: ORJ {n1}/42 | V341 {n2}/42")
