# Tek C++ Projesi Mimarisi (C++20 + CMake)

## 1. Genel Yapı

```
RepoRoot/
├── CMakeLists.txt                  # C++20, tek üst-seviye build
├── CMakePresets.json               # linux/gcc, windows/msvc, clang preset'leri
├── src/
│   ├── core/                       # ortak tipler, hata, log, manifest
│   ├── pe/                         # PE32/PE32+ çözümleme (başlık, bölüm, RVA↔dosya)
│   ├── analysis/                   # teşhis + sürüm ailesi tespiti + imza/entropy
│   ├── unpack/                     # LZMA akışları, bölüm geri-inşası, OEP, tohum, OKV, idata, bütünlük (Δk), CRC yeniden-kodlama
│   ├── vm/                         # VM protokol katmanı: handler kataloğu, VIP/dispatch, mutasyon boru hattı, CPUID sahteleme
│   ├── emulator/                   # Unicorn C API sarmalayıcı + livestep adım motoru + REGPATCH/MEMPATCH + keylog
│   ├── runtime/                    # environment_shield (kalkan), host harness (mwh), inject, bd_test, ZBX köprüsü
│   ├── diagnostics/                # debug_loop (KozDbg port), vm_probe, rapor üretici
│   └── app/                        # CLI giriş (Project → unpack|matris|izleme|test)
├── include/                        # genel başlıklar (vmp/, pe/, …)
├── tests/
│   ├── unit/                       # her modül için (Python 163 test'in karşılıkları)
│   ├── integration/                # golden sample uçtan uca: teşhis→LZMA→bölüm→OEP
│   ├── regression/                 # V-iddialarının kanıt koşuları (Δk, CRC 4/4, matris 5/5)
│   └── fixtures/                   # MOB, SING, SING2, IMGUIM orijinal+packed, test641
├── knowledge/                      # YAML: anti_vm.yaml, anti_debug.yaml, integrity_keys.yaml, vm394.yaml, samples.yaml
├── docs/                           # mimari + dersler (Yontemler.md'nin yeniden düzenlenmiş hali)
├── reports/                        # raporlar YALNIZCA commit SHA + test sonucu referansıyla
├── tools/                          # qemu yamaları, ZBX ajanı, yardımcı betikler
└── archive/                        # v404-v417, DEEPSCAN, betikler, eski raporlar (salt-okunur)
```

## 2. Mevcut Python Modülleri → C++ Eşlemesi

| C++ modülü | Python kaynağı (TEK_PROJE) | Not |
|---|---|---|
| core | kb.py, manifest.py | YAML → yaml-cpp veya MiniXML |
| pe | pe32.py | doğrudan çeviri |
| analysis | asama_tespit.py, asama_surum.py | imza tabloları knowledge'a |
| unpack | asama_lzma/bolum/import/oep/tohum/okv/idata.py | LZMA: liblzma; tohum/OKV algoritmaları birebir |
| unpack/integrity | koz_crc_kesif.py (V525) + Δk (v481/v484 betikleri) | ROL7 tablo yeniden-kodlama + Δk hesaplayıcı |
| vm | v380 motor dersleri + koz_v523 | handler kataloğu, Y73 mutasyon boru hattı |
| emulator | emulatu.py, x86mini.py | **Unicorn C API** (unicorn-bindings yerine native) |
| runtime | kalkan_v529*.c, kalkan_inject.c, bd_test.c, mwh_v49x | **zaten C — neredeyse birebir taşınır** |
| diagnostics | izleme.py, uretici.py + v526-528 KozDbg port'u | |
| app | cli.py | argparse → CLI11 |

## 3. Kritik Kurallar (kullanıcının 12. madde ilkeleriyle hizalı)

1. Tek kanonik ağaç; aynı modülün ikinci canlı kopyası **yasak** (CI'da hash-dublikat kontrolü: `tools/check_duplicates.py`).
2. Rapora kaynak kod gömme; rapor = commit SHA + test çıktısı referansı.
3. Her özellik `tests/regression/`'da kanıt koşusuyla gelir; kanıtsız özellik "çözüldü" sayılmaz.
4. A/B/C seviyesi etiketleme: her bilgi `knowledge/` girdisinde `level: A|B|C` taşır (A=algoritma kanıtlı, B=entegre ama uçtan uca değil, C=gerçek girdiyle doğrulanmış).
5. Yama yaparken bütünlük tablosu her zaman yeniden kodlanır (KozCRC modülü) — "header'a dokunma" dersi kodlanır.
6. Ortam kancaları (CPUID/firmware/registry/backdoor) tek `environment_shield` modülünde toplanır — 5-bacak envanteri `anti_vm.yaml`'da.

## 4. Build Hedefleri

- `vmp_tool` (app) — CLI
- `vmp_tests` — unit+integration+regression (ctest)
- `vmp_shield` (runtime) — kalkan DLL (Windows hedefi)
- `vmp_host` (runtime) — mwh host (Windows hedefi)
- Bağımlılıklar: liblzma, unicorn (C), CLI11, yaml-cpp, GTest — hepsi FetchContent/vcpkg ile sabitlenir.
