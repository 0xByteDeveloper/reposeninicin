#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V473-2: AŞAMA H ADIM-1 — IMGUIM 153 import-koçanı: envanter + VM hedef çözümü
+ VIP başlangıç serimi (Y73/Y34-Y35: VIP = RETADDR+1).

Girdi : work/vmpliproje/ImguimDemo.vmp.exe (paketli) + ImguimDemo.exe (özgün referans)
Çıktı : work/v473/v473_2_kocan_envanteri.json
  · her koçan bölgesi: rva, uzunluk, özgün IAT-slot hedefleri (ff25/ff15 dword'ları),
    çözülmüş VM-giriş hedefleri (e8 rel32), VIP ilk-8-bayt (RETADDR+1 = koçan sonu)
  · VM giriş noktalarının kümelenmesi (tek entry mi, koçan-başına ayrı mı)
  · özgün IAT-slot → API adı çözümü (import dizininden — V471-0c Ö38: .idata
    yok-edilmiş; API adları ÖZGÜN dosyanın .idata'sından)
Kanıt: Ö36/Ö38/Ö39 + BL_07 Aşama H planı adım-5 (Y73 VIP serimi).
"""
import json
import os
import re
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394 import pe32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul

KOK = '/home/z/my-project'
PAK = f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe'
ORJ = f'{KOK}/work/vmpliproje/ImguimDemo.exe'

kb = kb_modul.kb_yukle()

# ImageBase (ff25/ff15 operandları VA — V473-2 keşfi: 0x4e4074 = 0x400000 + .idata)
_d = open(ORJ, 'rb').read()
_pe_off = struct.unpack('<I', _d[0x3c:0x40])[0]
IMAGE_BASE = struct.unpack('<I', _d[_pe_off + 0x18 + 0x1c:_pe_off + 0x18 + 0x20])[0]
print(f'ImageBase: {IMAGE_BASE:#x}')


# --- iki dosyanın .text'i: paketli→decode, özgün→ham ---
pak = pe32.PE32(open(PAK, 'rb').read())
orj = pe32.PE32(open(ORJ, 'rb').read())

akislar, detay, _ = lzma_asamasi(pak, kb)
text_p = akislar[0x1000]          # paketli decode .text (Ö28: %99,5 özdeş)
text_o = orj.veri[orj.metin_bolumu().ham:orj.metin_bolumu().ham + orj.metin_bolumu().rsz]
print(f'decode .text: {len(text_p)} B · özgün .text: {len(text_o)} B')

# --- özgün .idata'dan IAT-slot → API adı çözümü ---
# Özgün PE import dizini (standart IMAGE_IMPORT_DESCRIPTOR)
def rva_ham(pe, rva):
    for b in pe.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None


def iat_tablosu(pe):
    """Özgün import dizinini çöz → {IAT_slot_rva: 'dll!api'}.

    IMGUIM özgününde DataDirectory.ImportTable RVA=0 (başlık sıfırlanmış) —
    descriptor dizisi .idata içinde 0xe4620'de bulunur (V473-2 keşfi):
    her DLL adının NameRVA işaretinden geri bulunur; thunk dizileri OFT/IAT
    alanlarından okunur.
    """
    d = pe.veri
    idat = [b for b in pe.bolumler if b.ad == '.idata'][0]
    ham = d[idat.ham:idat.ham + idat.rsz]
    base = idat.va

    def rva_oku(rva):
        o = rva - base
        if 0 <= o <= len(ham) - 4:
            return struct.unpack_from('<I', ham, o)[0]
        return None

    # descriptor başlangıcı: .idata içindeki ilk geçerli [OFT,TS,FC,NameRVA,IAT]
    # — NameRVA .idata içinde ASCII dll adına işaret etmeli
    desc = None
    for i in range(0, len(ham) - 20, 4):
        oft, ts, fc, nrva, iatrva = struct.unpack_from('<5I', ham, i)
        if oft == 0 and nrva == 0:
            continue
        o = nrva - base
        if not (0 <= o < len(ham) - 12):
            continue
        parca = ham[o:o + 40]
        if re.match(rb'^[A-Za-z0-9_\-\.]{3,40}\x00', parca) and \
                re.search(rb'\.(dll|DLL|exe|EXE)\x00', parca):
            desc = i
            break
    if desc is None:
        return {}

    sonuc = {}
    j = 0
    while True:
        oft, ts, fc, nrva, iatrva = struct.unpack_from('<5I', ham, desc + j * 20)
        if oft == 0 and nrva == 0 and iatrva == 0:
            break
        o = nrva - base
        dll = b''
        while 0 <= o < len(ham) and ham[o]:
            dll += ham[o:o + 1]
            o += 1
        dll = dll.decode('ascii', 'replace')
        # HER İKİ thunk dizisi de sözlüğe girer: OFT (lookup) ve IAT
        # (loader'ın yazdığı dizi — ff25/ff15 operandları BURAYA işaret eder)
        for thunk_rva in (oft, iatrva):
            if not thunk_rva:
                continue
            k = 0
            while True:
                val = rva_oku(thunk_rva + k * 4)
                if val is None or val == 0:
                    break
                slot = thunk_rva + k * 4
                if val & 0x80000000:
                    api_ad = f'{dll}#{val & 0xFFFF}'
                else:
                    ih = val - base
                    api = b''
                    while 0 <= ih < len(ham) and ham[ih + 2]:
                        api += ham[ih + 2:ih + 3]
                        ih += 1
                    api_ad = f'{dll}!{api.decode("ascii", "replace")}'
                if slot not in sonuc:      # OFT değerini koru, IAT aynıysa sessiz
                    sonuc[slot] = api_ad
                k += 1
        j += 1
        if j > 64:
            break
    return sonuc


IAT = iat_tablosu(orj)
print(f'özgün IAT-slot→API: {len(IAT)} girdi')


# --- koçan bölgesi bulma: özgünde ff25/ff15 olan ve paketlide farklı olan bölgeler ---
def ff_bolgeleri(text):
    """ff25/ff15 <dword: geçerli IAT-slot> konumları."""
    out = []
    i = 0
    while True:
        i = text.find(b'\xff\x25', i)
        if i < 0:
            break
        if i + 6 <= len(text):
            out.append(('ff25', i))
        i += 2
    i = 0
    while True:
        i = text.find(b'\xff\x15', i)
        if i < 0:
            break
        if i + 6 <= len(text):
            out.append(('ff15', i))
        i += 2
    return sorted(out, key=lambda x: x[1])


ff_o = ff_bolgeleri(text_o)
print(f'özgün ff25/ff15 sayısı: {len(ff_o)} (ff25: '
      f'{sum(1 for t, _ in ff_o if t == "ff25")} · ff15: '
      f'{sum(1 for t, _ in ff_o if t == "ff15")})')

# özgün IAT-slot'ları (dword'lar — VA → RVA: ImageBase düş, V473-2)
ozgun_slotlar = []
for tip, ofset in ff_o:
    va = struct.unpack_from('<I', text_o, ofset + 2)[0]
    slot = va - IMAGE_BASE
    if slot in IAT:
        ozgun_slotlar.append((tip, ofset, slot))
print(f'geçerli IAT-slotlu: {len(ozgun_slotlar)}')

# --- çözülmüş .text'te aynı ofsette ne var? ---
sonuclar = []
for tip, ofset, slot in ozgun_slotlar:
    rva = 0x1000 + ofset
    p6 = text_p[ofset:ofset + 8] if ofset + 8 <= len(text_p) else b''
    o6 = text_o[ofset:ofset + 6]
    ayni = text_p[ofset:ofset + 6] == o6
    # çözülmüşte e8 rel32 ara (koçan ofsetinin hemen civarında: ±16 bayt kayma olabilir)
    vm_hedefler = []
    for delta in range(-8, 24):
        j = ofset + delta
        if 0 <= j and j + 5 <= len(text_p) and text_p[j] == 0xe8:
            rel = struct.unpack_from('<i', text_p, j + 1)[0]
            hedef = 0x1000 + j + 5 + rel
            # .Okv aralığında mı? (0x27efd7 civarı — özgünde VM bölümü .Okv)
            okv = [b for b in pak.bolumler if b.vsz >= 0x100000]
            if okv and okv[0].va <= hedef < okv[0].va + okv[0].vsz:
                vm_hedefler.append({'kayma': delta, 'e8_rva': 0x1000 + j,
                                    'vm_rva': hedef})
    sonuclar.append({
        'tip': tip, 'rva': hex(rva), 'ofset': ofset,
        'slot': hex(slot), 'api': IAT.get(slot),
        'paketli_ayni': ayni,
        'paketli_ilk8': p6.hex() if p6 else '',
        'vm_girisleri': [{'e8_rva': hex(v['e8_rva']),
                          'vm_rva': hex(v['vm_rva']),
                          'kayma': v['kayma']} for v in vm_hedefler[:4]],
    })

# özet
ayni_olan = [s for s in sonuclar if s['paketli_ayni']]
vm_yonlenen = [s for s in sonuclar if not s['paketli_ayni'] and s['vm_girisleri']]
kayipsiz = [s for s in sonuclar if not s['paketli_ayni'] and not s['vm_girisleri']]
print(f'\nayni kalan: {len(ayni_olan)} · VM-e8 yönelen: {len(vm_yonlenen)} '
      f'· e8-bulunamayan: {len(kayipsiz)}')

# VM giriş noktalarının kümelenmesi
vm_set = {}
for s in vm_yonlenen:
    for v in s['vm_girisleri']:
        vm_set.setdefault(v['vm_rva'], []).append(s['rva'])
print(f'benzersiz VM-giriş RVA: {len(vm_set)}')
for vm, cag in sorted(vm_set.items(), key=lambda x: -len(x[1]))[:10]:
    print(f'  {vm}: {len(cag)} koçan → ilk 3: {cag[:3]}')

json.dump({
    'ozet': {'ff_toplam': len(ff_o), 'gecerli_slotlu': len(ozgun_slotlar),
             'ayni': len(ayni_olan), 'vm_yonlenen': len(vm_yonlenen),
             'e8_bulunamayan': len(kayipsiz),
             'benzersiz_vm_giris': len(vm_set)},
    'kocanlar': sonuclar,
    'vm_giris_kumesi': {k: v[:8] for k, v in vm_set.items()},
}, open(f'{KOK}/work/v473/v473_2_kocan_envanteri.json', 'w'),
    ensure_ascii=False, indent=1)
print('\nkaydedildi → work/v473/v473_2_kocan_envanteri.json')
