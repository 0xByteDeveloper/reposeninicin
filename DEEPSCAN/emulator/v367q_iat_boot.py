#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V367q — OTOMATİK IAT ÖNYÜKLEME: crash-analiz-doldur-tekrar döngüsü.
Her turda: koş → crawl/crash olursa çağrılan disk-değerini bul → hangi slot →
shim doldur → tekrar. Uygulama iskelet slotları (0x5CD000-0x5CD068) MÜMKÜN
OLDUĞUNCA disk değerinde kalır → bütünlük kontrolü geçilebilir.
"""
import sys, struct, time
sys.path.insert(0, 'scripts')
from v367_kzincir import KHarness, BASE
from unicorn import *
from unicorn.x86_const import *

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
MAX_ROUNDS = 15

for round_no in range(1, MAX_ROUNDS+1):
    h = KHarness(DLL, verbose=False)
    pe = h.pe
    # disk değerlerine döndür (hepsini)
    slots = {}  # rva → (disk_değer, shim_adresi, dll, fname)
    imp = pe.import_rva
    while True:
        o = pe.rva2off(imp)
        if o is None: break
        oft, ts, fc, name_rva, ft = struct.unpack_from('<IIIII', pe.data, o)
        if name_rva == 0: break
        idx = 0
        while True:
            ao = pe.rva2off(ft + idx*4)
            if ao is None: break
            v = struct.unpack_from('<I', pe.data, ao)[0]
            if v == 0: break
            shim = struct.unpack('<I', h.uc.mem_read(BASE+ft+idx*4, 4))[0]
            slots[ft+idx*4] = (v, shim, None, None)
            h.uc.mem_write(BASE+ft+idx*4, struct.pack('<I', v))
            idx += 1
        imp += 20
    # isimleri de ata (iat_slots'tan)
    for slot, dll, fname in h.iat_slots:
        rva = slot - BASE
        if rva in slots:
            slots[rva] = (slots[rva][0], slots[rva][1], dll, fname)

    # önceki turlarda gerekli bulunan slotları doldur
    with open('/tmp/needed_slots.txt') as f:
        needed = [int(x) for x in f.read().split() if x]
    for rva in needed:
        if rva in slots:
            h.uc.mem_write(BASE+rva, struct.pack('<I', slots[rva][1]))

    print(f"\n===== TUR {round_no}: {len(needed)} slot dolu =====")
    h.run(h.pe.entry_rva, max_insn=200_000_000)
    eax = h.uc.reg_read(UC_X86_REG_EAX)
    eip = h.uc.reg_read(UC_X86_REG_EIP)
    wts = [f for f,d,ar,r in h.api_log if 'WTSSend' in f]
    print(f"TUR {round_no}: EAX=0x{eax:08x} EIP=0x{eip:08x} insn={h.insn:,} API={len(h.api_log)} WTS={'VAR' if wts else 'yok'}")

    if eip == 0x0F000010:
        print(">>> DllMain TEMİZ TAMAMLANDI!")
        if eax:
            print(">>> VE TRUE DÖNDÜ — TAM BAŞARI!!!")
        else:
            print(">>> ama FALSE — bütünlük/baraj devam")
        break
    if not h.crash or 'FETCH-UNMAPPED' not in str(h.crash):
        print(f">>> crash yok/unknown: {h.crash}")
        break
    # hangi adrese patladı?
    crash_addr = int(str(h.crash).split('0x')[1].split(' ')[0], 16)
    # crawl bölgesi 0x00B00000-0x00C10000 → çağrılan disk değerini bul:
    # EIP patlamadan önce talimat geçmişinden çağrılan adres
    # basit yaklaşım: hangi slotun DISK DEĞERİ bir code-jmp üretti?
    # geçmişteki son .retard1 adresi = çağrılan disk değeri (hint/name bölgesi)
    called = None
    for a, sz in reversed(h.hist[-60:]):
        if 0x105CD000 <= a < 0x10C01000 and a != 0x0F000010:
            called = a
            break
    if called is None:
        print(f">>> çağrılan disk değeri bulunamadı (crash 0x{crash_addr:08x})")
        break
    # bu adres hangi slotun değeri?
    found = None
    for rva, (disk, shim, dll, fname) in slots.items():
        if BASE + disk == called or (disk and called - BASE == disk):
            found = (rva, disk, dll, fname)
            break
    if not found:
        # yaklaşık eşleşme: disk değeri RVA olarak
        for rva, (disk, shim, dll, fname) in slots.items():
            if abs(disk - (called - BASE)) < 0x200:
                found = (rva, disk, dll, fname)
                break
    if not found:
        print(f">>> 0x{called:08x} (RVA 0x{called-BASE:x}) hiçbir IAT slotuyla eşleşmedi")
        # yine de durumu raporla
        break
    rva, disk, dll, fname = found
    print(f">>> çağrılan: 0x{called:08x} = IAT slotu RVA 0x{rva:x} ({dll}!{fname}) — dolduruluyor")
    needed.append(rva)
    with open('/tmp/needed_slots.txt', 'w') as f:
        f.write(' '.join(hex(x) for x in needed))
