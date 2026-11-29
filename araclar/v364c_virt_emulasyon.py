#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v364c_virt_emulasyon.py — Y9-Y12 yontemleri:
1) ORACLE: orijinal test641.exe MovePlayer (dogal x86-64) emulasyonu -> .data olay dizisi
2) KORUMAL: ORJ 3.9.4 Virtualization varyanti emulasyonu -> ayni olay kanallari
3) Deger-deger birebir karsilastirma (Y12)
Kurulum (Y9): yigin 0x7FFF00000000+0x200000, donus adresi yigina, TUM GP gecerli isaretciler,
RCX=yon, RDX=0x11, dusuk bellek eslenmis, eslenmemis erisim kancasi sayfa acar.
"""
import struct, sys, json
from unicorn import *
from unicorn.x86_const import *

SEMBOLLER = {
    'dx': 0x140003230, 'dy': 0x140003240, 'g_px': 0x140004008, 'g_py': 0x14000400C,
    'g_maze': 0x140004010, 'g_score': 0x140004140, 'g_dots': 0x140004144,
    'WrapPos': 0x140001470, 'MovePlayer': 0x1400014C0,
}

def pe_yukle(dosya):
    data = open(dosya, 'rb').read()
    e = struct.unpack_from('<I', data, 0x3C)[0]
    machine, nsec, _, _, _, opt_size, _ = struct.unpack_from('<HHIIIHH', data, e+4)
    opt = e + 24
    ep = struct.unpack_from('<I', data, opt+16)[0]
    ib = struct.unpack_from('<Q', data, opt+24)[0]
    secs = []
    for i in range(nsec):
        so = opt + opt_size + i*40
        ad = data[so:so+8].rstrip(b'\0').decode('ascii','replace')
        vsz, va, rsz, ra = struct.unpack_from('<IIII', data, so+8)
        secs.append((ad, vsz, va, rsz, ra))
    return data, ib, ep, secs

def emulasyon(dosya, yon=1, maks_adim=8_000_000, iz_kayit=False):
    """MovePlayer'i emule et; olay kanallarini topla."""
    data, ib, ep, secs = pe_yukle(dosya)
    uc = Uc(UC_ARCH_X86, UC_MODE_64)
    # 1) goruntuyu ser (tum bolumler)
    son_bolum_sonu = max(va + max(vsz, rsz) for _, vsz, va, rsz, ra in secs)
    IMAGE_SIZE = ((son_bolum_sonu + 0xFFFFF) & ~0xFFFFF) + 0x100000  # bolum sonu + pay
    uc.mem_map(ib, IMAGE_SIZE, UC_PROT_ALL)
    # PE header
    uc.mem_write(ib, data[:0x1000])
    for ad, vsz, va, rsz, ra in secs:
        if rsz:
            uc.mem_write(ib + va, data[ra:ra+rsz])
    # 2) yigin (Y9)
    STACK = 0x7FFF00000000
    uc.mem_map(STACK, 0x400000, UC_PROT_ALL)
    RSP = STACK + 0x200000
    DONUS = 0xDEADBEEFCAFE  # ozel donus adresi
    uc.mem_write(RSP - 8, struct.pack('<Q', DONUS))
    RSP -= 8
    # 3) dusuk bellek (Y9)
    uc.mem_map(0, 0x100000, UC_PROT_ALL)
    # 4) TUM GP yazmaclarina gecerli isaretciler (Y9)
    gecerli = 0x500000
    for reg in (UC_X86_REG_RAX, UC_X86_REG_RBX, UC_X86_REG_RDI, UC_X86_REG_RSI,
                UC_X86_REG_R8, UC_X86_REG_R9, UC_X86_REG_R10, UC_X86_REG_R11,
                UC_X86_REG_R12, UC_X86_REG_R13, UC_X86_REG_R14, UC_X86_REG_R15):
        uc.reg_write(reg, gecerli)
    uc.reg_write(UC_X86_REG_RCX, yon)      # konuk parametresi
    uc.reg_write(UC_X86_REG_RDX, 0x11)
    uc.reg_write(UC_X86_REG_RSP, RSP)
    uc.reg_write(UC_X86_REG_RBP, gecerli)

    olaylar = []
    adim = [0]
    dispatch = [0]
    simge_adlari = {v: k for k, v in SEMBOLLER.items()}

    # bellek erisim kancasi: .data/.rdata olaylari
    def kanca_mem(uc, erisim, adres, boyut, deger, kullanici):
        adim[0] += 1
        if adim[0] > maks_adim:
            uc.emu_stop(); return
        # olay kanallari
        if 0x140003000 <= adres < 0x140004200:
            tip = 'OKU' if erisim == UC_MEM_READ else 'YAZ'
            simge = None
            for s_ad, s_adres in sorted(SEMBOLLER.items(), key=lambda kv: kv[1]):
                genislik = 0x100 if s_ad == 'g_maze' else (0x4 if s_ad in ('g_px','g_py','g_score','g_dots') else 8)
                if s_adres <= adres < s_adres + genislik:
                    simge = s_ad
                    if s_ad == 'g_maze':
                        simge = f"g_maze+{adres - s_adres:#x}"
                    break
            if simge:
                if erisim == UC_MEM_READ:
                    okunan = int.from_bytes(uc.mem_read(adres, min(boyut, 8)), 'little')
                    olaylar.append((adim[0], 'READ', simge, adres, okunan & ((1 << (8*min(boyut,8))) - 1)))
                else:
                    olaylar.append((adim[0], 'WRITE', simge, adres, deger & ((1 << (8*min(boyut,8))) - 1)))
        return True

    def kanca_kod(uc, adres, boyut, kullanici):
        adim[0] += 1
        if adim[0] > maks_adim:
            uc.emu_stop(); return
        # dispatch sayaci: jmp rbx (FF E3) / jmp rsi / jmp rbp ham bayt eslesmesi (Y38.4)
        try:
            b = uc.mem_read(adres, 2)
            if bytes(b) == b'\xff\xe3' or bytes(b) == b'\xff\xe6' or bytes(b) == b'\xff\xe5':
                dispatch[0] += 1
        except Exception:
            pass
        # WrapPos girisi olayi
        if adres == SEMBOLLER['WrapPos']:
            olaylar.append((adim[0], 'CALL', 'WrapPos', adres,
                            uc.reg_read(UC_X86_REG_RCX), uc.reg_read(UC_X86_REG_RDX)))

    def kanca_eslenmemis(uc, tur, adres, boyut, deger, kullanici):
        # Y9: eslenmemis erisim -> sayfayi ac ve devam (self-decrypting bolumler icin)
        try:
            sayfa = adres & ~0xFFF
            uc.mem_map(sayfa, 0x1000, UC_PROT_ALL)
            return True
        except Exception:
            return False
    uc.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, kanca_mem)
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, kanca_eslenmemis)
    uc.hook_add(UC_HOOK_CODE, kanca_kod)

    try:
        uc.emu_start(SEMBOLLER['MovePlayer'], DONUS, timeout=0, count=maks_adim)
        hata = None
    except UcError as ex:
        hata = str(ex)

    rax = uc.reg_read(UC_X86_REG_RAX)
    return dict(olaylar=olaylar, adim=adim[0], dispatch=dispatch[0], rax=rax, hata=hata,
                rip=uc.reg_read(UC_X86_REG_RIP))

def karsilastir(o1, o2, etiket1, etiket2):
    print(f"\n{'='*100}")
    print(f"KARSILASTIRMA: {etiket1} vs {etiket2}")
    print(f"{'='*100}")
    e1 = [(t, s, v) for _, t, s, _, v, *rest in [(o[0], o[1], o[2], o[3], o[4]) + tuple(o[5:]) for o in o1['olaylar']]]
    e2 = [(t, s, v) for _, t, s, _, v, *rest in [(o[0], o[1], o[2], o[3], o[4]) + tuple(o[5:]) for o in o2['olaylar']]]
    print(f"  {etiket1}: {len(e1)} olay | {etiket2}: {len(e2)} olay")
    eslesen = 0
    for i in range(min(len(e1), len(e2))):
        a, b = e1[i], e2[i]
        ok = a == b
        eslesen += ok
        isaret = 'OK ' if ok else 'FARK'
        print(f"  [{i:2d}] {isaret} {a}  {'' if ok else ' KORUMALI: ' + str(b)}")
    print(f"\n  SONUC: {eslegen}/{max(len(e1), len(e2))} olay birebir" if (eslesen := eslesen) else "")
    print(f"  adim: {o1['adim']} vs {o2['adim']} | dispatch: {o1['dispatch']} vs {o2['dispatch']} | RAX: {o1['rax']} vs {o2['rax']}")
    if o2['hata']: print(f"  KORUMALI HATA: {o2['hata']} (RIP {hex(o2['rip']) if isinstance(o2['rip'],int) else o2['rip']})")

if __name__ == '__main__':
    import io, contextlib
    base = '/home/z/my-project/work/binaries/derlenen'
    HEDEFLER = [
        ('ORJ-VIRT', f'{base}/VMProtect3.9.4/test641.MovePlayer_Virtualization.vmp.exe'),
        ('ORJ-ULTRA', f'{base}/VMProtect3.9.4/test641.MovePlayer_ULTRA.vmp.exe'),
        ('ORJ-ULTRA-C1', f'{base}/VMProtect3.9.4/test641.MovePlayer_ULTRA_COMPLEXITY1.vmp.exe'),
        ('ORJ-ULTRA-C100', f'{base}/VMProtect3.9.4/test641.MovePlayer_ULTRA_COMPLEXITY100.vmp.exe'),
        ('V341-VIRT', f'{base}/v341_3.5.1_yukselt_3.9.4e/test641.MovePlayer_Virtualization.vmp.exe'),
        ('V341-ULTRA', f'{base}/v341_3.5.1_yukselt_3.9.4e/test641.MovePlayer_ULTRA.vmp.exe'),
    ]
    RAPOR = []
    for YON in (1, 2):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            oracle = emulasyon(f'{base}/VMProtect3.9.4/test641.exe', yon=YON, maks_adim=200000)
        print(f"\n{'#'*100}")
        print(f"### YON={YON} | ORACLE: adim={oracle['adim']} olay={len(oracle['olaylar'])} RAX={oracle['rax']}")
        for o in oracle['olaylar']:
            print(f"    {o}")
        for etiket, dosya in HEDEFLER:
            import os
            if not os.path.exists(dosya):
                print(f"  [{etiket}] YOK: {dosya}"); continue
            try:
                buf2 = io.StringIO()
                with contextlib.redirect_stdout(buf2):
                    k = emulasyon(dosya, yon=YON, maks_adim=15_000_000)
                e1 = [(o[1], o[2], o[4]) for o in oracle['olaylar']]
                e2 = [(o[1], o[2], o[4]) for o in k['olaylar']]
                eslesen = sum(1 for a, b in zip(e1, e2) if a == b)
                from collections import Counter
                m1, m2 = Counter(e1), Counter(e2)
                sira_duyarsiz = sum((m1 & m2).values())
                toplam = max(len(e1), len(e2))
                print(f"  [{etiket:16s}] adim={k['adim']:>9} dispatch={k['dispatch']:>5} olay={len(e2):>2} eslesen={eslesen}/{toplam} (sira-duyarsiz: {sira_duyarsiz}/{toplam}) RAX={k['rax']} hata={k['hata']}")
                RAPOR.append(dict(yon=YON, etiket=etiket, adim=k['adim'], dispatch=k['dispatch'],
                                  olay=len(e2), eslesen=eslesen, toplam=toplam, rax=k['rax'],
                                  hata=k['hata'], rip=k['rip']))
                if eslesen != toplam or not e2:
                    for i, o in enumerate(k['olaylar'][:15]):
                        print(f"      {o}")
            except Exception as ex:
                print(f"  [{etiket}] HATA: {ex}")
    json.dump(RAPOR, open('/home/z/my-project/work/binaries/virt_emulasyon_rapor.json','w'), indent=1)
    print("\n[kaydedildi] virt_emulasyon_rapor.json")
