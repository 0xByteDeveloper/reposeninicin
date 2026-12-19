# Geçiş (Migration) Planı — Sıralı ve Doğrulanabilir Adımlar

**İlke:** Her adım bitince test koşulmadan sonraki adıma geçilmez. Her adım tek PR/commit; rapor değil kod + test teslimi.

## Faz 0 — Dondurma ve Temizlik (yarım gün)
1. `main` dalı korunur; `cpp-migration` dalı açılır.
2. v404-v417, DEEPSCAN, betikler, kök scripts/, teslimatlar → `archive/` (taşıma, silme değil).
3. Kök `vmp394/` → arşiv (TEK_PROJE kopyası kanonik).
4. `tools/check_duplicates.py` (hash-dublikat CI kontrolü) eklenir — ikinci kopya artık imkânsız.

## Faz 1 — C++20 iskeleti + core/pe (1-2 gün)
1. CMake + GTest + CLI11 + liblzma + yaml-cpp + unicorn FetchContent.
2. `pe/` (pe32.py çevirisi) + `core/`.
3. **Kanıt:** PE çözümleme birim testleri (RVA↔offset, bölüm tablosu) + MOB/SING fixture'ları açılır.

## Faz 2 — analysis + unpack statik boru hattı (2-3 gün)
1. asama_tespit/surum/lzma/bolum/oep/tohum çevirisi.
2. **Kanıt (regresyon):** MOB/SING/SING2/IMGUIM packed → teşhis 5/5; LZMA akışları çözülür; OEP 32/32; UNPACKED çıktı bayt karşılaştırması Python çıktısıyla birebir.

## Faz 3 — bütünlük modülü (1-2 gün)
1. Δk hesaplayıcı + EBX patch koşusu (emulator'da).
2. KozCRC ROL7 tablo yeniden-kodlayıcı.
3. **Kanıt:** emulator'da MOB Δk koşusu → "File corrupted" hiç; tablo 4/4 kayıt; 2-bayt yama → tablo yeniden-kodlama sonrası SHA-doğru.

## Faz 4 — emulator (livestep) (2-3 gün)
1. Unicorn C API sarmalayıcı; REGPATCH/MEMPATCH; ring kuyruğu; keylog.
2. **Kanıt:** V493 k4/s4 koşularının C++ tekrarı — 128M+ talimat, aynı EBX evrimi, aynı verdict.

## Faz 5 — runtime (zaten C olan parçalar) (1-2 gün)
1. kalkan_v529c + kalkan_inject + bd_test → `runtime/` (neredeyse birebir).
2. mwh host (DYNAMIC_BASE + çift swapchain + çift-SS).
3. **Kanıt:** Windows'ta kalkan DLL yüklenir; GSFT→0; host 150+ sn; bd_test backdoor raporu. (VMware gerekir — kullanıcı ortamında.)

## Faz 6 — knowledge + app + rapor disiplini (1 gün)
1. anti_vm.yaml (5 bacak + .vmx reçetesi), anti_debug.yaml (13 kontrol), integrity_keys.yaml (Δk değerleri, seed 0x66d152a1, import anahtarları), samples.yaml.
2. `vmp_tool` CLI: unpack|matris|izleme|test.
3. Rapor şablonu: commit SHA + test çıktısı; A/B/C seviyesi zorunlu alan.

## Faz 7 — uçtan uca hedef (sürekli)
1. VMware'de: .vmx `monitor_control.restrict_backdoor = "TRUE"` + kalkan + orijinal DLL → menü ekran kanıtı (INSERT).
2. IAT rebuild + devirt — **hâlâ çözülmemiş gerçek hedefler**; yeni çalışma buradan başlar (mevcut durumda A-seviye bilgiyle).

## Toplam tahmini efor
Çekirdek (Faz 0-4, 6-8 gün) tek başına mevcut kanıtlı yeteneğin tamamını C++'a taşır. Faz 5-6 (+2-3 gün) canlı araç zincirini kapatır. Uçtan uca menü (Faz 7) ortam bağımlıdır.
