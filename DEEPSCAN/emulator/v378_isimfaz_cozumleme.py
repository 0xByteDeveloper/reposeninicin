#!/usr/bin/env python3
"""V378 EK-B: İSİM-FAZI ÇÖZÜMLEME OLAYLARI — yığına yazılan shim adresleri.
mname1 (isim-odaklı koşu) olay_yazma günlüğünde shim-aralığı (0x75000000-0x79000000)
değerli YAZMALAR = import çözümleme olayları (slot dolumları!).
Çıktı: (insn, slot_adresi, api_adı) — isim→slot zaman çizelgesi!"""
import sys, json, struct
sys.path.insert(0, '/home/z/my-project/scripts')
from v367b_fake_modules import make_module_image, K32_EXPORTS, NT_EXPORTS, U32_EXPORTS

WORK = '/home/z/my-project/work'

FAKE_MODULES = {
    'kernel32.dll': (0x77800000, K32_EXPORTS),
    'ntdll.dll':    (0x77C00000, NT_EXPORTS),
    'user32.dll':   (0x77A00000, U32_EXPORTS),
    'kernelbase.dll': (0x77E00000, K32_EXPORTS),
    'msvcrt.dll':   (0x77600000, ['malloc','free','memcpy','memset','memmove','strlen','strcpy','strcmp','strncmp','_stricmp','printf','sprintf','qsort','bsearch','_errno','tolower','fseek','strtod','localeconv','_dsign','_lock','_unlock','_iob','calloc','realloc','wcslen','wcscpy']),
    'advapi32.dll': (0x77400000, ['RegOpenKeyExA','RegOpenKeyExW','RegQueryValueExA','RegQueryValueExW','RegCloseKey','RegSetValueExA','RegCreateKeyExA','RegDeleteKeyA','RegEnumKeyExA','SystemFunction036']),
}
stub_to_api = {}
for ad, (taban, apis) in FAKE_MODULES.items():
    img, stubs = make_module_image(taban, ad, sorted(apis) if apis else ['DllMain'])
    for api, adres in stubs.items():
        stub_to_api[adres] = (ad, api)
print(f"{len(stub_to_api)} stub haritalandı")

# mname1 yığın yazmaları: shim değerli olanlar
oy = json.load(open(f'{WORK}/v376/mname1_olay_yazma.json'))
print(f"mname1 olay_yazma: {len(oy):,} kayıt")
M32 = 0xFFFFFFFF
shim_yazma = []
for r in oy:
    insn, adr_s, boy, deger_s, eip_s = r
    deger = int(deger_s, 16) & M32
    if deger in stub_to_api:
        shim_yazma.append((insn, int(adr_s, 16), deger, int(eip_s, 16), stub_to_api[deger]))
print(f"shim-değerli yazma: {len(shim_yazma)}")
for insn, adr, v, eip, (mod, api) in shim_yazma[:40]:
    print(f"  #{insn:,} [0x{adr:05x}] = 0x{v:08x} → {mod}!{api} (yazar 0x{eip:08x})")

# zaman dağılımı
if shim_yazma:
    from collections import Counter
    faz = Counter()
    for insn, *_ in shim_yazma:
        faz[insn // 10000] += 1
    print("\nzaman dağılımı (10k talimat kovaları):")
    for k in sorted(faz):
        print(f"  #{k*10_000:,}: {faz[k]}")

# benzersiz API'ler
api_set = {}
for insn, adr, v, eip, (mod, api) in shim_yazma:
    api_set.setdefault((mod, api), []).append((insn, adr))
print(f"\nbenzersiz çözümlenen API: {len(api_set)}")
json.dump([[i, hex(a), hex(v), m, ap] for i, a, v, e, (m, ap) in shim_yazma],
          open(f'{WORK}/v378/isimfaz_cozumleme.json', 'w'), ensure_ascii=False, indent=1)
print("→ isimfaz_cozumleme.json yazıldı")
