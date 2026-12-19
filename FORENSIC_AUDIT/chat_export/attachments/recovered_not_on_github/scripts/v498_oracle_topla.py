#!/usr/bin/env python3
"""V498 — ORACLE: gerçek PC'deki loader sürecinden IAT slot değerleri, .text doğrulama
ve modül tablosu topla. Çıktı: scripts/v498_kanit/oracle_toplama.json"""
import importlib.util, json, base64, struct, binascii

spec = importlib.util.spec_from_file_location('zbx', '/home/z/my-project/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)
PID = 4764

def hex2b(h):
    return binascii.unhexlify(h.replace(' ', '').replace('\r', '').replace('\n', ''))

k = zbx.Kopru(bekle=60); k.ac()
try:
    # 1) modüller
    r = k.cagri('vm.mem.modules', {'pid': PID}, 40)
    mods = (r.get('ret') or {}).get('modules', [])
    print(f'modüller: {len(mods)}')
    kayit = {'pid': PID, 'moduller': mods, 'slotlar': {}, 'text_ornek': None, 'stack': {}}

    # 2) slot okumaları (VA aralıkları)
    bolgeler = [
        ('rdata_iat', 0x48f000, 0x600),     # .rdata IAT sayfası (11 slot)
        ('dumbass_iat1', 0x4d9000, 0x600),  # 0x4d90a8..0x4d9144 + 0x4d9448
        ('dumbass_iat2', 0x4e3100, 0x40),    # 0x4e3110, 0x4e3114
        ('tek_6524b0', 0x6524b0, 0x10),
        ('tek_655e80', 0x655e80, 0x10),
        ('tek_aa2bf0', 0xaa2bf0, 0x20),
        ('tek_b91100', 0xb91100, 0x10),
        ('impdir_7328f0', 0x7328f0, 0x220), # VMP çapa import dizini
        ('iat_88d000', 0x88d000, 0x100),    # DD[12] IAT bölgesi
    ]
    for ad, va, boyut in bolgeler:
        r = k.cagri('vm.mem.read', {'pid': PID, 'addr': hex(va), 'len': boyut}, 40)
        ret = r.get('ret') or {}
        ham = None
        if isinstance(ret.get('hex'), str) and ret['hex']:
            ham = hex2b(ret['hex'])
        elif isinstance(ret.get('b64'), str):
            ham = base64.b64decode(ret['b64'])
        if ham is None:
            print(f'  {ad}: OKUNAMADI {str(ret)[:80]}')
            kayit['slotlar'][ad] = None
            continue
        if len(ham) < boyut:
            ham = ham + b'\x00' * (boyut - len(ham))
        kayit['slotlar'][ad] = {'va': hex(va), 'boyut': len(ham), 'b64': base64.b64encode(ham).decode()}
        # hızlı değer dökümü (4'erli)
        degerler = [struct.unpack_from('<I', ham, i)[0] for i in range(0, min(len(ham), 0x60), 4)]
        print(f'  {ad} @0x{va:x}: {len(ham)}B — ilk dwordler: {[hex(v) for v in degerler[:12]]}')

    # 3) .text doğrulama örnekleri (baş + string bölgesi)
    for ad, va, boyut in (('text_bas', 0x401000, 0x200), ('text_str', 0x47e100, 0x200)):
        r = k.cagri('vm.mem.read', {'pid': PID, 'addr': hex(va), 'len': boyut}, 40)
        ret = r.get('ret') or {}
        if isinstance(ret.get('hex'), str):
            ham = hex2b(ret['hex'])
            kayit[ad] = base64.b64encode(ham).decode()
            print(f'  {ad}: {len(ham)}B alındı')

    # 4) yığın taraması için bölgeler
    r = k.cagri('vm.mem.regions', {'pid': PID}, 40)
    ret = r.get('ret') or {}
    regions = ret.get('regions') or ret.get('bolgeler') or []
    kayit['bolgeler'] = str(ret)[:400]
    print('bölgeler özet:', str(ret)[:200])

    with open('/home/z/my-project/scripts/v498_kanit/oracle_toplama.json', 'w') as f:
        json.dump(kayit, f, indent=1)
    print('KAYIT: scripts/v498_kanit/oracle_toplama.json')
finally:
    k.kapat()
