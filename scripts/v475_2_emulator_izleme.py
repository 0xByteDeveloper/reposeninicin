#!/usr/bin/env python3
# v475_2_emulator_izleme.py — H4: stub gerçek-yol izleme (IMGUIM canlı)
# 411 doğrulanmış koçan girişini emülatörle koş → durum dağılımı,
# VIP-aday yakınsaması, kimlik (leke) istatistiği.
import sys, os, struct, json
from collections import Counter
sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import referanssız_envanter, vm_bolumu_bul
from vmp394.emulatu import Bellek, Emulator

KOK = '/home/z/my-project'
pak_yolu = os.path.join(KOK, 'work/vmpliproje/ImguimDemo.vmp.exe')
veri = open(pak_yolu, 'rb').read()
pe = PE32(veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pe, kb)

IB = struct.unpack_from('<I', veri, 0x3c)[0]
pe_off = IB
gercek_IB = struct.unpack_from('<I', veri, pe_off + 0x18 + 0x1c)[0]
print(f"ImageBase = {hex(gercek_IB)}")

girisler, ozet = referanssız_envanter(pe, akislar)
vm = vm_bolumu_bul(pe, akislar)
print(f"envanter: {ozet['aday_giris']} giriş · VM: {vm.ad} {hex(vm.va)}")


def bellek_kur():
    b = Bellek()
    # başlıklar
    b.ata(gercek_IB, veri[:0x400])
    for blg in pe.bolumler:
        icerik = akislar.get(blg.va)
        if icerik is None:
            icerik = veri[blg.ham:blg.ham + blg.rsz] if blg.rsz else b''
        if len(icerik) < blg.vsz:
            icerik = icerik + b'\x00' * (blg.vsz - len(icerik))
        b.ata(gercek_IB + blg.va, icerik[:blg.vsz])
    return b


bel = bellek_kur()
# koçan-tarzı girişleri koş (sınır: ilk 80 — hız ölçümü)
kt = [g for g in girisler if g['kocan_tarzi']]
print(f"koçan-tarzı: {len(kt)}")

sonuclar = []
for n, g in enumerate(kt[:80]):
    e = Emulator(bel, gercek_IB + g['vm_rva'],
                 gercek_IB + g['e8_rva'] + 5, butce=30000)
    try:
        r = e.calis()
    except Exception as ex:            # savunma: beklenmedik python hatası
        r = {'durum': 'python', 'hata': repr(ex), 'adim': 0,
             'vip_aday': None, 'kimlik_yazmaclar': [], 'dallar': []}
    sonuclar.append({
        'e8_rva': hex(g['e8_rva']), 'vm_rva': hex(g['vm_rva']),
        'durum': r['durum'], 'vip': (hex(r['vip_aday'])
                                     if r.get('vip_aday') is not None else None),
        'adim': r['adim'], 'hata': r.get('hata'),
        'kimlik': [(ad, hex(v), hex(lk)) for ad, v, lk
                   in r.get('kimlik_yazmaclar', [])],
        'dallar_sayisi': len(r.get('dallar', [])),
    })

print("\n=== DURUM DAĞILIMI (ilk 80) ===")
for k, v in Counter(s['durum'] for s in sonuclar).most_common():
    print(f"  {k:<14} {v}")

print("\n=== HATA DAĞILIMI ===")
for k, v in Counter((s['hata'] or '')[:60] for s in sonuclar
                    if s['durum'] == 'hata').most_common(12):
    print(f"  {v:>3} × {k}")

print("\n=== VIP-ADAY DAĞILIMI (dolaylı duruşlar) ===")
for k, v in Counter(s['vip'] for s in sonuclar
                    if s['vip'] is not None).most_common(12):
    print(f"  {v:>3} × {k}")

print("\n=== ADIM İSTATİSTİĞİ ===")
adimlar = [s['adim'] for s in sonuclar]
print(f"  min {min(adimlar)} · ort {sum(adimlar)//len(adimlar)} · "
      f"maks {max(adimlar)}")

print("\n=== ÖRNEK SONUÇLAR ===")
for s in sonuclar[:10]:
    print(f"  e8={s['e8_rva']:<9} vm={s['vm_rva']:<9} {s['durum']:<13}"
          f" vip={s['vip']} adım={s['adim']:<5} kimlik={s['kimlik'][:2]}")

with open(os.path.join(KOK, 'out/v475/emulator_izleme.json'), 'w',
          encoding='utf-8') as f:
    json.dump(sonuclar, f, ensure_ascii=False, indent=1)
print("\nJSON → out/v475/emulator_izleme.json")
