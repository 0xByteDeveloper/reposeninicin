#!/usr/bin/env python3
"""V379 Görev 3: IAT REBUILD ÜRETİMİ — standart import tablosu sentezi.
Girdi: mob_import_manifesti.json (V376: 521 isim, 21 modül, KDF çözülmüş)
       + PE import dizini BOŞ (RVA=0 — VMP tam sanallaştırma kanıtı)
       + doğal akış çıpaları (v378c: 3 yürüyüş + 40 yığın-slot yazması + 1 BULUNAMADI)
Üretim:
  1) modül-başı IMPORT DESCRIPTOR dizilimi (standart PE yapısı)
  2) alfabetik isim listeleri (MS linker düzeni) + Hint=0 yer tutucuları
  3) .idata yerleşim planı (RVA tahsisi, thunk tabloları)
  4) runtime çıpaları + kullanım notları
Çıktı: mob_iat_rebuild.json + mob_iat_rebuild.def"""
import json, struct

WORK = '/home/z/my-project/work'
OUT = '/home/z/my-project/download'
BASE = 0x10000000

man_kaynak = json.load(open(f'{OUT}/mob_import_manifesti.json'))
manifest = man_kaynak['manifest']          # modül → [isimler]
konumlar = man_kaynak['konumlar']          # modül → [[adres, isim]]

# ---------- modül listesi (loader grubu hariç gerçek modüller) ----------
moduller = []
for mod in manifest:
    isimler = [i for i in manifest[mod] if i != mod]   # modül adı referansını çıkar
    if mod.startswith('('):
        continue   # '(başlangıç/loader)' sanal grup — isimlerini en sık modüle değil, ayrı tut
    moduller.append((mod, sorted(set(isimler))))
moduller.sort()
print(f"gerçek modül: {len(moduller)}, toplam isim: {sum(len(i) for _, i in moduller)}")

loader_isimler = sorted(set(i for i in manifest.get('(başlangıç/loader)', []) if not i.startswith('(')))
print(f"loader grubu isimleri: {len(loader_isimler)} (ilk 8: {loader_isimler[:8]})")

# ---------- .idata yerleşim planı ----------
# Yeni bölüm RVA 0xC03000'den başlar (son bölüm .rsrc 0xC02000+0xE9 → hizalı)
IDATA_RVA = 0x00C03000
ALIGN = 4
rva = IDATA_RVA
def ilerle(n):
    global rva
    bas = rva
    rva += (n + ALIGN - 1) & ~(ALIGN - 1)
    return bas

# 1) descriptor dizisi (n+1 null terminator)
n_mod = len(moduller)
desc_rva = ilerle((n_mod + 1) * 20)
# 2) modül adları
mod_ad_rva = {}
for mod, _ in moduller:
    bayt = mod.encode() + b'\x00'
    mod_ad_rva[mod] = ilerle(len(bayt))
# 3) isim blokları (Hint/Name: 2 bayt hint + isim + null + pad)
isim_rva = {}
for mod, isimler in moduller:
    for isim in isimler:
        bayt = struct.pack('<H', 0) + isim.encode() + b'\x00'
        if len(bayt) % 2: bayt += b'\x00'
        isim_rva[(mod, isim)] = ilerle(len(bayt))
# 4) thunk dizileri (OriginalFirstThunk = FirstThunk = aynı dizi; n+1 null)
oft_rva = {}
for mod, isimler in moduller:
    oft_rva[mod] = ilerle((len(isimler) + 1) * 4)
boyut = rva - IDATA_RVA
print(f".idata planı: RVA 0x{IDATA_RVA:08x}, boyut 0x{boyut:x} ({boyut} bayt)")

# ---------- descriptor tablosu ----------
descriptorlar = []
for i, (mod, isimler) in enumerate(moduller):
    descriptorlar.append({
        'sira': i,
        'modul': mod,
        'OriginalFirstThunk_rva': hex(oft_rva[mod]),
        'TimeDateStamp': 0, 'ForwarderChain': 0,
        'Name_rva': hex(mod_ad_rva[mod]),
        'FirstThunk_rva': hex(oft_rva[mod]),   # tek dizi (OFT=FT)
        'isim_sayisi': len(isimler),
        'isimler': isimler,
        'thunk_rvlar': [hex(isim_rva[(mod, i2)]) for i2 in isimler],
    })

# ---------- runtime çıpaları ----------
cipyalar = {
    'doğal_çözülenler': [
        {'faz': '#151k (loader)', 'modul': 'ntdll.dll', 'sonuç': 'BULUNAMADI — hedef isim sahte listede yok, koşu toleranslı (tembel/opsiyonel model kanıtı)'},
        {'faz': '#216k (loader)', 'modul': 'kernel32.dll', 'isim': 'IsWow64Process', 'sonuç': 'ÇÖZÜLDÜ (ikili-arama, harf-harf)'},
        {'faz': '#128.12M (verdict-öncesi)', 'modul': 'user32.dll', 'isim': 'MessageBoxW', 'sonuç': 'ÇÖZÜLDÜ (FAIL yolu)'},
    ],
    'yığın_slot_yazmaları': 40,
    'kalıcı_IAT': 'YOK — çözümleme çağrı-başına tembel (V378c kanıtı: 128M talimatta 3 yürüyüş)',
    'pe_import_dizini': 'RVA=0 SIZE=0 (VMP tam sanallaştırma)',
}

rebuild = {
    'arac': 'V379 Görev 3 — IAT rebuild üretimi',
    'kaynak': 'mob_import_manifesti.json (V376 KDF çözümü: dec[i] = ((rol32(0x37a93a62, i%32)&0xFF)+i) ^ enc[i])',
    'hedef_dosya': 'metin2-mobware-v3.UNPACKED.dll',
    'görüntü_tabanı': hex(BASE),
    'modül_sayısı': n_mod,
    'isim_sayısı': sum(len(i) for _, i in moduller),
    'idata_plan': {'rva': hex(IDATA_RVA), 'boyut': hex(boyut),
                   'hizalama': 4, 'bölüm_adı': '.idata',
                   'karakteristik': 'IMAGE_SCN_MEM_READ | IMAGE_SCN_CNT_INITIALIZED_DATA'},
    'import_descriptorlar': descriptorlar,
    'loader_grubu_notu': {
        'isimler': loader_isimler,
        'açıklama': '-loader grubundaki isimler imajdaki ŞİFRELİ isim tablosundan (bold97 köprüsü) çözüldü; '
                    'hangi gerçek modüle ait oldukları runtime\'da tembel arama ile belirlenir — rebuild tablosuna '
                    'modül-atamasız envanter olarak dahil edildi.',
    },
    'hint_notu': 'Hint değerleri 0 bırakıldı — gerçek hint için hedef sistem DLL\'lerinin export sırası gerekir '
                 '(çalışma-zamanı bağlamı bizde yok). Yükleyiciler hint\'i yalnızca hızlandırıcı olarak kullanır.',
    'runtime_çıpaları': cipyalar,
    'kullanım': [
        '1) Yeniden-inşa DLL\'i kendi tembel çözümleyicisini korur (VM akışı değişmez).',
        '2) Bu IAT statik araçlar (IDA/Ghidra/x64dbg import listesi) ve opsiyonel bind için hizmet eder.',
        '3) FirstThunk dizisini DLL kendi çözümleyicisi doldurabilir (standart yükleyici davranışı).',
        '4) OEP sonrası çağrı yerleri VM-devirtualize edilerek bu tabloya bağlanır (Y93/Y99 motoru).',
    ],
}
json.dump(rebuild, open(f'{OUT}/mob_iat_rebuild.json', 'w'), indent=1, ensure_ascii=False)
print(f"→ mob_iat_rebuild.json ({n_mod} modül, {sum(len(i) for _, i in moduller)} isim)")

# ---------- .def özeti ----------
with open(f'{OUT}/mob_iat_rebuild.def', 'w') as f:
    f.write(f"; V379 IAT rebuild özeti — metin2-mobware-v3.UNPACKED.dll\n")
    f.write(f"; {n_mod} modül, {sum(len(i) for _, i in moduller)} isim + loader envanteri {len(loader_isimler)}\n")
    f.write(f"; .idata RVA 0x{IDATA_RVA:08x} boyut 0x{boyut:x}\n; PE import dizini orijinalde BOŞ (RVA=0) — VMP sanallaştırması\n\n")
    for mod, isimler in moduller:
        f.write(f"; {mod} ({len(isimler)} isim)\n")
        for i in isimler:
            f.write(f";   {i}\n")
    f.write(f"\n; --- loader grubu (modül-atamasız envanter, {len(loader_isimler)}) ---\n")
    for i in loader_isimler:
        f.write(f";   {i}\n")
print(f"→ mob_iat_rebuild.def")
